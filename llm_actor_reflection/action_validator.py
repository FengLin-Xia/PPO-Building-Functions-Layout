"""
动作验证器模块

验证LLM生成的动作，确保其合法并符合环境约束。
"""

import re
from typing import Optional
import numpy as np


def extract_action_id(llm_output: str) -> Optional[int]:
    """
    从LLM输出中提取功能ID
    
    支持的功能ID：
    - 主功能ID：0-11（EDU:0-2, IND:3-5, RES:6-8, RND:9-11）
    - 层功能ID：13-17（零售/公共/办公/绿地/车站）
    - 不包括12（被禁用）
    
    Args:
        llm_output: LLM输出的文本（可能包含功能ID数字）
    
    Returns:
        提取的功能ID（0-11或13-17），如果未找到或无效则返回None
    """
    # 匹配0-11或13-17
    # 正则表达式说明：
    # - (1[0-1]) : 匹配10-11
    # - (1[3-7]) : 匹配13-17
    # - ([0-9]) : 匹配0-9（包括单独的1）
    match = re.search(r'\b(1[0-1]|1[3-7]|[0-9])\b', llm_output)
    if match:
        func_id = int(match.group(1))
        # 验证范围：0-11或13-17（不包括12）
        if (0 <= func_id <= 11) or (13 <= func_id <= 17):
            return func_id
    return None


class ActionValidator:
    """动作验证器"""
    
    def __init__(self):
        """
        初始化动作验证器
        
        支持的功能ID：
        - 主功能ID：0-11（EDU:0-2, IND:3-5, RES:6-8, RND:9-11）
        - 层功能ID：13-17（零售/公共/办公/绿地/车站）
        - 不包括12（被禁用）
        """
        # 支持所有有效功能ID：0-11（主功能）+ 13-17（层功能）
        self.valid_function_ids = list(range(0, 12)) + [13, 14, 15, 16, 17]
        # 等价于：[0,1,2,3,4,5,6,7,8,9,10,11,13,14,15,16,17]
    
    def validate(
        self,
        llm_action_output: str,
        action_mask: np.ndarray,
        fallback_to_first_valid: bool = True
    ) -> int:
        """
        验证并返回合法的动作ID
        
        Args:
            llm_action_output: LLM输出的动作（可能是数字或包含数字的文本）
            action_mask: 环境的动作掩码（18维布尔数组）
            fallback_to_first_valid: 如果不合法，是否使用第一个合法动作作为fallback
        
        Returns:
            验证后的合法动作ID
        
        Raises:
            ValueError: 如果没有合法动作且fallback_to_first_valid为False
        """
        # 1. 从LLM输出中提取功能ID
        action_id = extract_action_id(llm_action_output)
        
        # 2. 检查是否为合法的功能ID
        if action_id not in self.valid_function_ids:
            if fallback_to_first_valid:
                fallback_action = self.get_first_valid_action(action_mask)
                if fallback_action is None:
                    raise ValueError("No valid actions available")
                return fallback_action
            raise ValueError(f"Invalid function ID: {action_id}. Must be one of {self.valid_function_ids}")
        
        # 3. 检查动作掩码（确保动作在当前状态下合法）
        if not action_mask[action_id]:
            if fallback_to_first_valid:
                fallback_action = self.get_first_valid_action(action_mask)
                if fallback_action is None:
                    raise ValueError("No valid actions available")
                return fallback_action
            raise ValueError(f"Action {action_id} is not valid according to action mask")
        
        return action_id
    
    def get_first_valid_action(self, action_mask: np.ndarray) -> Optional[int]:
        """
        获取第一个合法的动作（fallback机制）
        
        Args:
            action_mask: 环境的动作掩码
        
        Returns:
            第一个合法的动作ID，如果没有合法动作则返回None
        
        Raises:
            ValueError: 如果没有任何合法动作（当需要强制返回时）
        """
        valid_actions = np.where(action_mask)[0]
        if len(valid_actions) > 0:
            return int(valid_actions[0])
        # 返回None而不是抛出异常，让调用方决定如何处理
        return None

