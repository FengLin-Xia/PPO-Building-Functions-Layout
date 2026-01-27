# core/action_executor.py
"""
动作执行引擎 - 处理1117版本的动作执行
自动计算z，验证物理约束
"""
from __future__ import annotations
from typing import Tuple, Optional, List
from .slot import Slot
from .slot_pool import SlotPool
from .types import LayerFunction, MainFunctionType
from ..config.loader import GlobalConfig


class ActionExecutor:
    """
    动作执行引擎
    负责执行动作并验证约束
    """
    
    def __init__(self, slot_pool: SlotPool, config: GlobalConfig):
        self.slot_pool = slot_pool
        self.config = config
        self._available_func_ids = [
            lf.id for lf in config.layer_functions if lf.enabled
        ]
    
    def is_action_valid(self, slot_id: int, function_choice: int) -> Tuple[bool, Optional[str]]:
        """
        检查动作是否合法
        
        Args:
            slot_id: slot ID
            function_choice: 功能ID (0-17)，可以是主功能ID或层功能ID
        
        Returns:
            (是否合法, 错误信息)
        """
        from .types import is_valid_function_id, is_main_function_id, is_layer_function_id
        
        # 检查slot是否存在
        slot = self.slot_pool.get_slot_by_id(slot_id)
        if slot is None:
            return False, f"Slot {slot_id} not found"
        
        # 检查是否可以继续建造
        if not slot.can_build():
            return False, f"Slot {slot_id} has reached max height"
        
        # 检查功能ID是否有效 (0-17)
        if not is_valid_function_id(function_choice):
            return False, f"Invalid function ID {function_choice}, must be 0-17"
        
        # 如果是层功能ID，检查是否启用
        if is_layer_function_id(function_choice):
            if function_choice not in self._available_func_ids:
                return False, f"Layer function {function_choice} is not enabled"
        
        # 如果是主功能ID，检查是否是该slot的具体主功能ID
        if is_main_function_id(function_choice):
            if slot.main_func_id is not None:
                # 只允许slot自带的具体主功能ID
                if function_choice != slot.main_func_id:
                    # 特殊规则：允许RES主功能在RND类型slot上使用
                    if slot.main_type == MainFunctionType.RND:
                        res_ids = self.config.main_types["RES"].ids
                        if function_choice in res_ids:
                            res_in_rnd_cfg = self.config.reward_main.res_in_rnd
                            if res_in_rnd_cfg.enabled and res_in_rnd_cfg.allow_cross_type:
                                # 允许使用
                                pass
                            else:
                                return False, f"Function {function_choice} does not match slot's main function ID {slot.main_func_id}"
                        else:
                            return False, f"Function {function_choice} does not match slot's main function ID {slot.main_func_id}"
                    else:
                        return False, f"Function {function_choice} does not match slot's main function ID {slot.main_func_id}"
            else:
                # 向后兼容：如果没有main_func_id，检查是否属于该slot的主功能类型
                main_type_ids = self.config.main_types[slot.main_type.value].ids
                if function_choice not in main_type_ids:
                    # 特殊规则：允许RES主功能在RND类型slot上使用
                    if slot.main_type == MainFunctionType.RND:
                        res_ids = self.config.main_types["RES"].ids
                        if function_choice in res_ids:
                            res_in_rnd_cfg = self.config.reward_main.res_in_rnd
                            if res_in_rnd_cfg.enabled and res_in_rnd_cfg.allow_cross_type:
                                # 允许使用
                                pass
                            else:
                                return False, f"Function {function_choice} does not match slot's main type {slot.main_type.value}"
                        else:
                            return False, f"Function {function_choice} does not match slot's main type {slot.main_type.value}"
                    else:
                        return False, f"Function {function_choice} does not match slot's main type {slot.main_type.value}"
        
        return True, None
    
    def execute_action(self, slot_id: int, function_choice: int) -> Tuple[bool, Optional[str], int]:
        """
        执行动作
        
        Args:
            slot_id: slot ID
            function_choice: 功能ID (0-17)，可以是主功能ID或层功能ID（平级选择）
        
        Returns:
            (是否成功, 错误信息, 实际建造的z值)
        """
        # 验证动作
        is_valid, error_msg = self.is_action_valid(slot_id, function_choice)
        if not is_valid:
            return False, error_msg, -1
        
        slot = self.slot_pool.get_slot_by_id(slot_id)
        
        # 自动计算z
        z = slot.get_next_floor_z()
        
        # 执行建造（直接存储功能ID，主功能ID和层功能ID平级）
        success = slot.build_floor(function_choice)
        if not success:
            return False, f"Failed to build floor at z={z}", -1
        
        return True, None, z
    
    def get_legal_actions(self) -> List[Tuple[int, int]]:
        """
        获取所有合法动作
        
        Returns:
            [(slot_id, function_choice), ...] 列表
            function_choice可以是主功能ID (0-11) 或层功能ID (13-17)
        """
        from .types import is_main_function_id
        
        legal_actions = []
        available_slots = self.slot_pool.get_available_slots()
        
        for slot in available_slots:
            # 添加层功能ID (13-17)
            for func_id in self._available_func_ids:
                is_valid, _ = self.is_action_valid(slot.id, func_id)
                if is_valid:
                    legal_actions.append((slot.id, func_id))
            
            # 添加主功能ID (0-11) - 必须是该slot的具体主功能ID
            if slot.main_func_id is not None:
                # 只允许slot自带的具体主功能ID
                is_valid, _ = self.is_action_valid(slot.id, slot.main_func_id)
                if is_valid:
                    legal_actions.append((slot.id, slot.main_func_id))
                
                # 特殊规则：如果是RND类型slot，也允许RES主功能ID
                if slot.main_type == MainFunctionType.RND:
                    res_in_rnd_cfg = self.config.reward_main.res_in_rnd
                    if res_in_rnd_cfg.enabled and res_in_rnd_cfg.allow_cross_type:
                        res_ids = self.config.main_types["RES"].ids
                        for res_id in res_ids:
                            is_valid, _ = self.is_action_valid(slot.id, res_id)
                            if is_valid:
                                legal_actions.append((slot.id, res_id))
            else:
                # 向后兼容：如果没有main_func_id，允许该类型的所有主功能ID
                main_type_ids = self.config.main_types[slot.main_type.value].ids
                for main_id in main_type_ids:
                    is_valid, _ = self.is_action_valid(slot.id, main_id)
                    if is_valid:
                        legal_actions.append((slot.id, main_id))
                
                # 特殊规则：如果是RND类型slot，也允许RES主功能ID
                if slot.main_type == MainFunctionType.RND:
                    res_in_rnd_cfg = self.config.reward_main.res_in_rnd
                    if res_in_rnd_cfg.enabled and res_in_rnd_cfg.allow_cross_type:
                        res_ids = self.config.main_types["RES"].ids
                        for res_id in res_ids:
                            is_valid, _ = self.is_action_valid(slot.id, res_id)
                            if is_valid:
                                legal_actions.append((slot.id, res_id))
        
        return legal_actions

