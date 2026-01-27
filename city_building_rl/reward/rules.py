# reward/rules.py
from __future__ import annotations
from dataclasses import dataclass
from typing import List
from .base import RewardRule
from ..config.loader import GlobalConfig
from ..core.slot import SlotCityState
from ..core.types import LayerFunction, MainFunctionType


@dataclass
class RetailPublicRule(RewardRule):
    cfg: GlobalConfig

    def on_step(
        self,
        city_state: SlotCityState,
        building_id: int,
        floor_index: int,
        action_func_id: int,
    ) -> float:
        # action_func_id可以是主功能ID (0-11) 或层功能ID (13-17)
        # 只处理层功能ID中的RETAIL和PUBLIC
        func = LayerFunction.from_id(action_func_id)
        if func not in (LayerFunction.RETAIL, LayerFunction.PUBLIC):
            return 0.0

        reward = 0.0
        rp_cfg = self.cfg.reward_retail_public

        # 1) 楼层高度奖励（越靠近地面越高）
        height_reward = max(0.0, 1.0 - rp_cfg.height_alpha * floor_index)
        reward += rp_cfg.height_weight * height_reward

        # 2) 底层外惩罚（禁止出现在底层外，底层定义为最下面两层：floor_index=0和1）
        if floor_index >= 2:
            reward -= rp_cfg.non_ground_penalty

        # 3) 车站靠近奖励（基于当前城市状态）
        building = city_state.get_building_by_id(building_id)
        station_floors = building.get_station_floors()
        if station_floors:
            # 兼容Slot和BuildingState：Slot返回z值（1-based），需要转换
            if hasattr(building, 'max_height') or hasattr(building, 'MAX_HEIGHT'):
                # Slot结构：转换为0-based索引
                station_indices = [z - 1 for z in station_floors]
            else:
                # BuildingState结构：已经是0-based索引
                station_indices = station_floors
            
            if station_indices:
                nearest_station = min(station_indices, key=lambda z_idx: abs(z_idx - floor_index))
                station_prox = max(
                    0.0,
                    1.0 - rp_cfg.station_beta * abs(floor_index - nearest_station),
                )
                reward += rp_cfg.station_weight * station_prox

        return reward

    def on_episode_end(self, city_state: SlotCityState) -> float:
        return 0.0


@dataclass
class OfficeRule(RewardRule):
    cfg: GlobalConfig

    def on_step(
        self,
        city_state: SlotCityState,
        building_id: int,
        floor_index: int,
        action_func_id: int,
    ) -> float:
        # action_func_id可以是主功能ID (0-11) 或层功能ID (13-17)
        # 只处理层功能ID中的OFFICE
        func = LayerFunction.from_id(action_func_id)
        if func != LayerFunction.OFFICE:
            return 0.0

        office_cfg = self.cfg.reward_office
        reward = 0.0

        # 非底层奖励 / 惩罚
        if floor_index > 0:
            reward += office_cfg.non_ground_bonus
        else:
            reward -= office_cfg.ground_penalty

        return reward

    def on_episode_end(self, city_state: SlotCityState) -> float:
        # 处理连续 <=4 层的 stack 奖励
        stack_cfg = self.cfg.reward_stack
        total = 0.0

        for b in city_state.buildings:
            # 兼容Slot和BuildingState：两者都有get_function_segments方法
            segments = b.get_function_segments()
            
            # Slot返回Dict[int, List[int]]，BuildingState返回Dict[LayerFunction, List[int]]
            if hasattr(b, 'layers'):
                # Slot结构：使用功能ID (15 = OFFICE)
                office_segments = segments.get(15, [])
            else:
                # BuildingState结构：使用LayerFunction
                office_segments = segments.get(LayerFunction.OFFICE, [])
            
            for k in office_segments:
                capped_k = min(k, stack_cfg.max_bonus_length)
                total += capped_k * stack_cfg.bonus_per_layer

        return total


@dataclass
class GreenRule(RewardRule):
    cfg: GlobalConfig

    def on_step(
        self,
        city_state: SlotCityState,
        building_id: int,
        floor_index: int,
        action_func_id: int,
    ) -> float:
        # action_func_id可以是主功能ID (0-11) 或层功能ID (13-17)
        # 只处理层功能ID中的GREEN
        func = LayerFunction.from_id(action_func_id)
        if func != LayerFunction.GREEN:
            return 0.0

        green_cfg = self.cfg.reward_green
        building = city_state.get_building_by_id(building_id)
        reward = 0.0

        # 获取建筑最大高度（兼容不同结构）
        if hasattr(building, 'max_height'):
            max_height = building.max_height
        elif hasattr(building, 'MAX_HEIGHT'):
            max_height = building.MAX_HEIGHT
        else:
            max_height = building.max_floors

        # 顶层奖励（只有max_height > min_height_for_rooftop时生效）
        # 兼容Slot和BuildingState：
        # - Slot: height是当前高度，max_height是最大高度，顶层是height=max_height-1（对应floor_index=max_height-1，z=max_height）
        # - BuildingState: max_floors是总层数，顶层是max_floors-1
        # 调试：检查顶层奖励条件
        is_high_building = max_height > green_cfg.min_height_for_rooftop
        is_top_floor = floor_index == max_height - 1
        if is_high_building and is_top_floor:
            reward += green_cfg.rooftop_bonus

        # 与车站层相邻奖励
        # Slot的get_station_floors返回z值（1-based），需要转换为0-based索引比较
        station_floors = building.get_station_floors()
        for z in station_floors:
            # z是1-based，floor_index是0-based，所以z-1与floor_index比较
            if abs((z - 1) - floor_index) == 1:
                reward += green_cfg.station_adjacency_bonus
                break

        # 绿地连续段惩罚（针对绿地连续段问题的专门惩罚）
        # 第一层无法形成连续段，跳过检查
        if floor_index > 0:
            prev_z = floor_index  # 上一楼层的z值（1-based，因为floor_index是0-based，所以prev_z = floor_index对应上一层的z）
            # 注意：building.layers的key是1-based的z值，floor_index是0-based
            # 当前层是floor_index，对应z = floor_index + 1
            # 上一层是floor_index - 1，对应z = floor_index
            prev_func_id = building.layers.get(prev_z)
            
            # 如果上一楼层也是绿地，计算连续段长度
            if prev_func_id == action_func_id:
                consecutive_length = 1  # 当前楼层
                # 向上查找连续段
                for z in range(prev_z, 0, -1):  # 从上一楼层向上查找
                    if building.layers.get(z) == action_func_id:
                        consecutive_length += 1
                    else:
                        break
                
                # 检查是否超过阈值，只惩罚超过的部分
                threshold = green_cfg.consecutive_penalty_threshold
                if consecutive_length > threshold:
                    excess = consecutive_length - threshold
                    penalty = -excess * green_cfg.consecutive_penalty_per_layer
                    reward += penalty

        # Green数量控制（限制每栋建筑中green的数量）
        # 统计当前建筑已有多少个green（包括当前动作）
        # 注意：building.layers是已建成的层，不包括当前正在建造的层
        green_count = sum(1 for func_id in building.layers.values() if func_id == 16)  # 16 = GREEN
        if action_func_id == 16:  # 如果当前动作是green
            green_count += 1  # 加上当前层
        
        # 根据建筑高度确定最大允许数量
        if max_height > green_cfg.min_height_for_rooftop:  # 高度>4层
            max_allowed = green_cfg.max_count_high_building  # 2个
        else:  # 高度<=4层
            max_allowed = green_cfg.max_count_low_building  # 1个
        
        # 如果超过阈值，给惩罚
        if green_count > max_allowed:
            excess = green_count - max_allowed
            penalty = -excess * green_cfg.count_exceed_penalty
            reward += penalty

        return reward

    def on_episode_end(self, city_state: SlotCityState) -> float:
        return 0.0


@dataclass
class StationRule(RewardRule):
    cfg: GlobalConfig

    def on_step(
        self,
        city_state: SlotCityState,
        building_id: int,
        floor_index: int,
        action_func_id: int,
    ) -> float:
        # action_func_id可以是主功能ID (0-11) 或层功能ID (13-17)
        # 只处理层功能ID中的STATION (17)
        if action_func_id != 17:  # STATION的ID
            return 0.0

        st_cfg = self.cfg.reward_station
        reward = 0.0

        # 禁止底层
        if st_cfg.forbid_ground and floor_index == 0:
            reward -= st_cfg.ground_penalty

        return reward

    def on_episode_end(self, city_state: SlotCityState) -> float:
        st_cfg = self.cfg.reward_station
        total = 0.0
        station_layer_counts = city_state.get_station_layer_counts()

        for z, count in station_layer_counts.items():
            # count-1 表示对齐效果，1 个站点本身不算对齐
            if count > 1:
                total += st_cfg.alignment_weight * (count - 1)

        return total


@dataclass
class MainFunctionRatioRule(RewardRule):
    cfg: GlobalConfig

    def on_step(
        self,
        city_state: SlotCityState,
        building_id: int,
        floor_index: int,
        action_func_id: int,
    ) -> float:
        """
        主功能占比约束惩罚（step实时计算）
        
        逻辑：
        - 主功能 action：返回 0（约束惩罚为 0，基础奖励由现有逻辑处理）
        - 非主功能 action：检查当前 slot 的主功能占比，如果低于 min_ratio 则给线性惩罚
        
        Args:
            action_func_id: 功能ID
            
        Returns:
            约束惩罚值（负数或0）
        """
        from ..core.types import is_main_function_id
        
        # 1. 主功能 action：只输出约束惩罚（这里为0），基础奖励由现有逻辑处理
        if is_main_function_id(action_func_id):
            # 检查该主功能ID是否是该slot的具体主功能ID
            building = city_state.get_building_by_id(building_id)
            if building is None:
                return 0.0
            
            # 检查是否是RES主功能在RND类型slot上使用（特殊规则）
            res_in_rnd_cfg = self.cfg.reward_main.res_in_rnd
            if (res_in_rnd_cfg.enabled and 
                res_in_rnd_cfg.allow_cross_type and
                building.main_type == MainFunctionType.RND):
                res_ids = self.cfg.main_types["RES"].ids
                if action_func_id in res_ids:
                    # RES在RND类型slot上的特殊奖励
                    mf_cfg = self.cfg.reward_main
                    reward = 0.0
                    
                    # 1) 基础奖励
                    reward += mf_cfg.step_bonus  # +5.0
                    
                    # 2) 靠近顶层奖励
                    if res_in_rnd_cfg.top_proximity_weight > 0:
                        # 获取slot的最大高度
                        if hasattr(building, 'max_height'):
                            max_height = building.max_height
                        elif hasattr(building, 'MAX_HEIGHT'):
                            max_height = building.MAX_HEIGHT
                        else:
                            max_height = building.max_floors
                        
                        if floor_index == max_height - 1:
                            # 顶层：不给高度奖励（留给green）
                            height_reward = res_in_rnd_cfg.top_floor_bonus  # 0.0
                        else:
                            # 非顶层：从次顶层向下衰减
                            # 调整距离计算：次顶层距离=0，向下递增
                            adjusted_distance = max_height - 2 - floor_index
                            height_reward = max(0.0, 1.0 - res_in_rnd_cfg.top_proximity_alpha * adjusted_distance)
                        
                        reward += res_in_rnd_cfg.top_proximity_weight * height_reward
                    
                    return reward
            
            # 如果slot有main_func_id，只允许该具体ID
            if hasattr(building, 'main_func_id') and building.main_func_id is not None:
                if action_func_id != building.main_func_id:
                    return 0.0
            else:
                # 向后兼容：如果没有main_func_id，检查是否属于该slot的主功能类型
                main_type_ids = self.cfg.main_types[building.main_type.value].ids
                if action_func_id not in main_type_ids:
                    return 0.0
            
            # 主功能的基础奖励（step_bonus + height_reward）由现有逻辑处理
            # 这里只负责约束惩罚，主功能 action 的约束惩罚为 0
            mf_cfg = self.cfg.reward_main
            reward = 0.0
            
            # 检查是否是IND主功能（工厂）
            from ..core.types import get_main_function_type_from_id
            main_type = get_main_function_type_from_id(action_func_id, self.cfg)
            is_ind = (main_type == MainFunctionType.IND)
            
            # 1) 基础奖励
            reward += mf_cfg.step_bonus
            
            # 2) 高度奖励
            if is_ind:
                # IND（工厂）：使用专门的底层奖励（类似retail/public）
                if mf_cfg.ind_ground_weight > 0:
                    height_reward = max(0.0, 1.0 - mf_cfg.ind_ground_alpha * floor_index)
                    reward += mf_cfg.ind_ground_weight * height_reward
                
                # IND底层外惩罚（禁止出现在底层外，底层定义为最下面两层：floor_index=0和1）
                if floor_index >= 2:
                    reward -= mf_cfg.ind_non_ground_penalty
            else:
                # 其他主功能：使用通用高度奖励（可选，但权重较低）
                if mf_cfg.height_weight > 0:
                    height_reward = max(0.0, 1.0 - mf_cfg.height_alpha * floor_index)
                    reward += mf_cfg.height_weight * height_reward
            
            return reward
        
        # 2. 非主功能 action：检查约束并计算惩罚
        building = city_state.get_building_by_id(building_id)
        if building is None:
            return 0.0
        
        # 3. 早期保护：前N层不惩罚，避免抖动
        # 注意：此时已经是 action 之后的状态（next_state）
        total_floors = building.height
        mf_cfg = self.cfg.reward_main
        if total_floors <= mf_cfg.ratio_penalty_min_floors:
            return 0.0
        
        # 4. 计算 action 之后的主功能占比
        if hasattr(building, 'main_func_id') and building.main_func_id is not None:
            # 只统计slot自带的具体主功能ID
            target_main_func_id = building.main_func_id
            main_count = sum(
                1
                for func_id in building.layers.values()
                if func_id == target_main_func_id
            )
        else:
            # 向后兼容：如果没有main_func_id，统计该类型的所有主功能ID
            main_type_ids = self.cfg.main_types[building.main_type.value].ids
            
            # 特殊处理：对于RND类型slot，只统计RND主功能ID，不统计RES
            # RES在RND类型slot上不算主功能，会被主功能占比约束惩罚
            if building.main_type == MainFunctionType.RND:
                # 只统计RND主功能ID（9、10、11），不统计RES（6、7、8）
                # main_type_ids已经是RND的ID列表，不需要修改
                pass
            
            main_count = sum(
                1
                for func_id in building.layers.values()
                if is_main_function_id(func_id) and func_id in main_type_ids
            )
        
        ratio = main_count / total_floors if total_floors > 0 else 0.0
        
        # 5. 线性惩罚
        if ratio < mf_cfg.min_ratio:
            penalty = -mf_cfg.ratio_penalty_scale * (mf_cfg.min_ratio - ratio)
            return penalty
        
        return 0.0

    def on_episode_end(self, city_state: SlotCityState) -> float:
        """
        episode 结束时的奖励（已改为 step 实时惩罚，这里不再惩罚）
        
        注意：主功能占比约束惩罚已改为在 on_step 中实时计算，
        这里不再需要 episode_end 惩罚。如果后续发现需要弱兜底，
        可以在这里添加。
        
        新增：RND（研发）主功能的连续段奖励
        """
        # 完全删除 episode_end 惩罚，改为 step 实时惩罚
        # 如果后续发现需要弱兜底，可以在这里添加
        
        # RND（研发）主功能的连续段奖励
        # 统计每个slot中连续RND主功能ID（9、10、11）的段长度
        stack_cfg = self.cfg.reward_stack
        rnd_type_ids = self.cfg.main_types["RND"].ids  # [9, 10, 11]
        total = 0.0
        
        for b in city_state.buildings:
            # 获取该slot的所有连续段
            segments = b.get_function_segments()
            
            # 统计RND主功能ID的连续段
            rnd_segments = []
            for func_id, segment_lengths in segments.items():
                if func_id in rnd_type_ids:  # 如果是RND主功能ID（9、10、11）
                    rnd_segments.extend(segment_lengths)
            
            # 对每个连续段，如果长度 <= 4，给予奖励
            for k in rnd_segments:
                capped_k = min(k, stack_cfg.max_bonus_length)  # 封顶为4
                total += capped_k * stack_cfg.bonus_per_layer
        
        return total


@dataclass
class ConsecutivePenaltyRule(RewardRule):
    """
    连续段惩罚规则
    
    如果连续同样功能的楼层太多（超过阈值），则给予惩罚。
    惩罚只针对超过阈值的部分，例如：阈值=5，连续6层，惩罚 = -2.0（超过1层）
    """
    cfg: GlobalConfig

    def on_step(
        self,
        city_state: SlotCityState,
        building_id: int,
        floor_index: int,
        action_func_id: int,
    ) -> float:
        """
        在每一步检查连续段长度，如果超过阈值则给予惩罚
        
        Args:
            city_state: 城市状态
            building_id: 当前建筑ID
            floor_index: 当前楼层索引（0-based）
            action_func_id: 当前选择的动作（功能ID）
        
        Returns:
            惩罚值（负数或0）
        """
        # 1. 检查是否启用
        penalty_cfg = self.cfg.reward_consecutive_penalty
        if not penalty_cfg.enabled:
            return 0.0
        
        # 2. 第一层没有上一楼层，无法形成连续段
        if floor_index == 0:
            return 0.0
        
        # 3. 获取当前建筑
        building = city_state.get_building_by_id(building_id)
        if building is None:
            return 0.0
        
        # 4. 检查上一楼层是否与当前动作相同
        # floor_index是0-based（当前要建的楼层），z是1-based（已建楼层的z值）
        # 如果floor_index=1（要建第二层），上一楼层是z=1（第一层）
        # 所以上一楼层的z = floor_index
        prev_z = floor_index  # 上一楼层的z值
        prev_func_id = building.layers.get(prev_z)
        
        if prev_func_id != action_func_id:
            return 0.0  # 不是连续段
        
        # 5. 计算连续段长度
        consecutive_length = 1  # 当前楼层
        # 向上查找连续段
        for z in range(prev_z, 0, -1):  # 从上一楼层向上查找
            if building.layers.get(z) == action_func_id:
                consecutive_length += 1
            else:
                break
        
        # 6. 检查是否超过阈值，只惩罚超过的部分
        threshold = penalty_cfg.threshold
        if consecutive_length > threshold:
            excess = consecutive_length - threshold
            penalty = -excess * penalty_cfg.penalty_per_layer
            return penalty
        
        return 0.0

    def on_episode_end(self, city_state: SlotCityState) -> float:
        """Episode结束时不需要额外计算"""
        return 0.0
