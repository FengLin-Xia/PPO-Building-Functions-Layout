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

        # 顶层奖励
        # 兼容Slot和BuildingState：
        # - Slot: height是当前高度，max_height是最大高度，顶层是height=max_height-1（对应floor_index=max_height-1，z=max_height）
        # - BuildingState: max_floors是总层数，顶层是max_floors-1
        if hasattr(building, 'max_height'):
            # Slot结构（新版本：使用max_height字段）
            if floor_index == building.max_height - 1:
                reward += green_cfg.rooftop_bonus
        elif hasattr(building, 'MAX_HEIGHT'):
            # Slot结构（向后兼容：如果还有MAX_HEIGHT属性）
            if floor_index == building.MAX_HEIGHT - 1:
                reward += green_cfg.rooftop_bonus
        else:
            # BuildingState结构
            if floor_index == building.max_floors - 1:
                reward += green_cfg.rooftop_bonus

        # 与车站层相邻奖励
        # Slot的get_station_floors返回z值（1-based），需要转换为0-based索引比较
        station_floors = building.get_station_floors()
        for z in station_floors:
            # z是1-based，floor_index是0-based，所以z-1与floor_index比较
            if abs((z - 1) - floor_index) == 1:
                reward += green_cfg.station_adjacency_bonus
                break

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
        """
        # 完全删除 episode_end 惩罚，改为 step 实时惩罚
        # 如果后续发现需要弱兜底，可以在这里添加
        return 0.0
