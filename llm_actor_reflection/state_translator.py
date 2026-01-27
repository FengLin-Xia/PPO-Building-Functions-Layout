"""
状态转换器模块

将环境状态转换为极简的自然语言描述，用于LLM理解。
"""

from typing import Dict, Any, Optional, List
import numpy as np

from city_building_rl.envs.building_env_1117 import BuildingEnv1117
from city_building_rl.config.loader import GlobalConfig


class StateTranslator:
    """状态转换器 - 将环境状态转换为极简文本描述"""
    
    def __init__(self, config: Optional[GlobalConfig] = None):
        """
        初始化状态转换器
        
        Args:
            config: 全局配置（可选）
        """
        self.config = config
    
    def translate(
        self,
        env: BuildingEnv1117,
        slot_id: Optional[int] = None,
        include_station_info: bool = True
    ) -> str:
        """
        将当前环境状态转换为极简文本描述
        
        Args:
            env: 环境实例（支持包装后的环境，如ActionMaskWrapper）
            slot_id: 当前选中的slot ID（如果为None，使用env.current_selected_slot_id）
            include_station_info: 是否包含车站分布信息
        
        Returns:
            极简状态描述文本
        """
        # 自动解包到底层环境（支持ActionMaskWrapper等包装器）
        env = self._unwrap_env(env)
        
        if slot_id is None:
            slot_id = env.current_selected_slot_id
        
        if slot_id is None:
            return "状态: 无可用slot"
        
        # 获取slot信息
        slot = env.slot_pool.get_slot_by_id(slot_id)
        if slot is None:
            return "状态: Slot不存在"
        
        # 获取slot的已建楼层
        built_floors = self._get_built_floors(slot)
        
        # 获取当前楼层位置信息
        floor_info = self._get_current_floor_info(slot)
        
        # 计算主功能占比
        main_ratio, main_count = self._calculate_main_function_ratio(slot)
        if slot.height > 0:
            ratio_text = f"主功能{main_ratio:.0%}({main_count}/{slot.height})"
            # 添加主功能占比提示：当占比≥50%时，建议使用层功能ID
            if main_ratio >= 0.5:
                if main_ratio >= 0.7:
                    ratio_text += "(已≥70%,强烈建议使用层功能ID)"
                else:
                    ratio_text += "(已≥50%,建议使用层功能ID)"
            else:
                ratio_text += "(<50%,可使用主功能ID)"
        else:
            ratio_text = "主功能0%"
        
        # 构建增强的状态描述
        state_parts = [
            f"Slot {slot_id}({slot.x:.1f},{slot.y:.1f}):",
            f"{slot.main_type.value}主功能,",
            floor_info + ",",  # 添加当前楼层位置信息
            f"高{slot.height}/{slot.max_height},",
            f"已建{built_floors},",
            ratio_text + ",",  # 添加主功能占比及建议
            f"本月{env.current_month}/{env.env_1117.episode_months},",
            f"动作{env.monthly_action_count}/{env.env_1117.monthly_action_budget}"
        ]
        
        state_text = " ".join(state_parts)
        
        # 添加车站分布信息（如果需要）
        if include_station_info:
            station_floors = self._get_station_floors(env)
            if station_floors:
                state_text += f" 车站:第{','.join(map(str, station_floors))}层"
        
        return state_text
    
    def _get_built_floors(self, slot) -> str:
        """
        获取slot的已建楼层功能列表（极简格式，包含功能分布统计）
        
        Args:
            slot: Slot对象
        
        Returns:
            已建楼层描述，如 "[13,15,15] 分布:零售1层,办公2层" 或 "[]"
        """
        if not slot.layers or len(slot.layers) == 0:
            return "[]"
        
        # 按z值排序，提取功能ID列表
        # slot.layers格式：{z: function_id}，z从1开始
        sorted_zs = sorted(slot.layers.keys())
        func_ids = [slot.layers[z] for z in sorted_zs]
        
        # 计算功能分布统计
        func_counts = {}
        func_names = {
            13: "零售", 14: "公共空间", 15: "办公", 16: "绿地", 17: "车站"
        }
        
        for func_id in func_ids:
            if func_id in func_names:
                func_name = func_names[func_id]
                func_counts[func_name] = func_counts.get(func_name, 0) + 1
        
        # 构建分布描述
        if func_counts:
            distribution_parts = [f"{name}{count}层" for name, count in sorted(func_counts.items())]
            distribution_text = "分布:" + ",".join(distribution_parts)
            return f"[{','.join(map(str, func_ids))}] {distribution_text}"
        else:
            return f"[{','.join(map(str, func_ids))}]"
    
    def _get_station_floors(self, env: BuildingEnv1117) -> List[int]:
        """
        获取全局车站分布的楼层列表
        
        Args:
            env: 环境实例
        
        Returns:
            包含车站的楼层列表（去重并排序）
        """
        station_floors = []
        all_slots = env.slot_pool.get_all_slots()
        
        for slot in all_slots:
            if slot.layers:
                # slot.layers格式：{z: function_id}，z从1开始
                for z, func_id in slot.layers.items():
                    if func_id == 17:  # 17是车站功能ID
                        station_floors.append(z)  # z已经是楼层编号（1-based）
        
        # 去重并排序
        return sorted(list(set(station_floors)))
    
    def get_reward_rules_summary(self) -> str:
        """
        获取增强的奖励规则摘要（明确说明主功能ID和层功能ID的使用）
        
        Returns:
            奖励规则摘要文本（不包含"规则:"前缀，由Prompt模板添加）
        """
        rules = [
            "功能: 主功能ID(0-11,EDU:0-2,IND:3-5,RES:6-8,RND:9-11)可直接作为楼层功能使用; 层功能ID(13-17:零售/公共/办公/绿地/车站)用于功能细化,是功能多样性的关键",
            "主功能占比: 主功能占比=主功能ID楼层数/总楼层数,只需≥50%即可(不需要过高); 当占比<50%时使用主功能ID提高占比; 当占比≥50%时应优先使用层功能ID(13-17)增加多样性",
            "位置: 13/14底层(第1-2层), 15非底层(≥第3层), 16顶层(最高层), 17非底层且对齐",
            "主功能位置规则: IND主功能底层(第1-2层)有奖励+底层外有惩罚,底层可使用主功能ID(3/4/5),但非底层应使用层功能ID; RND主功能建议多样化使用主功能ID(9/10/11)和层功能ID; EDU/RES主功能建议平衡使用主功能ID和层功能ID",
            "约束: 同一功能连续≤3层,超过会惩罚; 功能多样化:避免单一功能占比>70%,主功能占比≥50%后应优先使用层功能ID(13-17)来实现多样化"
        ]
        return "; ".join(rules)
    
    def _calculate_main_function_ratio(self, slot) -> tuple[float, int]:
        """
        计算主功能占比
        
        Args:
            slot: Slot对象
        
        Returns:
            (占比, 主功能楼层数) 元组
        """
        if slot.height == 0:
            return 0.0, 0
        
        if self.config is None:
            return 0.0, 0
        
        # 获取主功能ID列表
        main_type_ids = self.config.main_types[slot.main_type.value].ids
        
        # 统计主功能楼层数
        main_count = sum(
            1 for func_id in slot.layers.values()
            if func_id in main_type_ids
        )
        
        ratio = main_count / slot.height if slot.height > 0 else 0.0
        return ratio, main_count
    
    def _get_current_floor_info(self, slot) -> str:
        """
        获取当前楼层位置信息（下一个要建的楼层）
        
        Args:
            slot: Slot对象
        
        Returns:
            楼层位置描述，如 "第3层(非底层)"
        """
        next_floor_z = slot.height + 1  # 下一个要建的楼层z值（1-based）
        
        # 判断位置
        if next_floor_z <= 2:
            position = "底层"
        elif next_floor_z == slot.max_height:
            position = "顶层"
        else:
            position = "非底层"
        
        return f"第{next_floor_z}层({position})"
    
    def _unwrap_env(self, env):
        """
        解包环境，获取底层BuildingEnv1117实例
        
        支持多种包装器：
        - ActionMaskWrapper (gymnasium Wrapper)
        - 其他可能的包装器
        
        Args:
            env: 环境实例（可能是包装后的）
        
        Returns:
            底层BuildingEnv1117实例
        """
        # gymnasium Wrapper会自动提供unwrapped属性，递归解包到最底层
        if hasattr(env, 'unwrapped'):
            return env.unwrapped
        
        # 如果unwrapped不存在，尝试通过env属性递归解包
        # 这是某些自定义包装器可能使用的模式
        if hasattr(env, 'env'):
            # 递归解包直到到达最底层
            while hasattr(env, 'env') and env.env is not env:
                env = env.env
            return env
        
        # 如果已经是底层环境，直接返回
        return env
    
    def get_diversity_check_info(
        self,
        env: BuildingEnv1117,
        slot_id: int,
        proposed_action: int
    ) -> str:
        """
        获取多样性检查信息（用于Reflector）
        
        计算当前建筑的功能分布，如果单一功能占比过高(>70%)，
        且Actor选择的动作会继续增加该功能，返回警告信息。
        
        Args:
            env: 环境实例（支持包装后的环境，如ActionMaskWrapper）
            slot_id: Slot ID
            proposed_action: Actor提出的动作
        
        Returns:
            多样性检查信息文本，如果功能分布合理则返回空字符串
        """
        # 自动解包到底层环境
        env = self._unwrap_env(env)
        
        slot = env.slot_pool.get_slot_by_id(slot_id)
        if slot is None or slot.height == 0:
            return ""
        
        # 统计功能分布
        func_counts = {}
        func_names = {
            13: "零售", 14: "公共空间", 15: "办公", 16: "绿地", 17: "车站"
        }
        
        # 统计当前已建楼层功能分布
        for func_id in slot.layers.values():
            if func_id in func_names:
                func_name = func_names[func_id]
                func_counts[func_name] = func_counts.get(func_name, 0) + 1
        
        if not func_counts:
            return ""
        
        # 计算各功能占比
        total_floors = slot.height
        diversity_info = []
        
        for func_name, count in sorted(func_counts.items()):
            ratio = count / total_floors if total_floors > 0 else 0.0
            diversity_info.append(f"{func_name}:{count}层({ratio:.0%})")
        
        # 检查单一功能占比是否过高
        max_ratio = max((count / total_floors for count in func_counts.values()), default=0.0)
        max_func = max(func_counts.items(), key=lambda x: x[1])[0] if func_counts else None
        
        # 检查Actor选择的动作是否会继续增加占比过高的功能
        action_name = func_names.get(proposed_action, "未知")
        
        # 如果选择的是占比过高的功能
        if max_ratio > 0.7 and action_name == max_func:
            # 计算选择后的占比
            next_total = total_floors + 1
            next_count = func_counts[max_func] + 1
            next_ratio = next_count / next_total
            
            # 获取其他可选功能
            other_funcs = [name for name in func_counts.keys() if name != max_func]
            # 获取所有未使用的功能
            all_func_names = set(func_names.values())
            unused_funcs = [name for name in all_func_names if name not in func_counts]
            # 合并其他功能
            all_other_funcs = other_funcs + unused_funcs
            
            # 获取其他功能的ID
            other_func_ids = [
                fid for fid, name in func_names.items()
                if name in all_other_funcs
            ]
            
            # 限制建议的功能数量（最多2个）
            suggested_ids = other_func_ids[:2]
            
            return (
                f"多样性检查: 当前{','.join(diversity_info)}; "
                f"⚠️{max_func}占比{max_ratio:.0%}>70%,选择{action_name}后占比{next_ratio:.0%},建议选择其他功能(如:{','.join(map(str, suggested_ids))})"
            )
        else:
            return f"多样性检查: 当前{','.join(diversity_info)},功能分布合理"


