# city_building_rl/envs/action_mask_wrapper.py
"""
动作掩码包装器 - 用于在训练和推理时自动应用动作掩码

这个包装器会：
1. 从环境的info中提取动作掩码
2. 如果模型选择了非法动作，自动映射到合法动作（随机选择）
3. 确保模型只能选择合法动作
"""

import numpy as np
from typing import Tuple, Dict, Any, Optional
try:
    import gymnasium as gym
    from gymnasium import spaces
except ImportError:
    import gym
    from gym import spaces


class ActionMaskWrapper(gym.Wrapper):
    """
    动作掩码包装器
    
    功能：
    - 从环境的info中提取动作掩码
    - 如果动作非法，自动映射到合法动作
    - 提供get_action_mask()方法供外部使用
    """
    
    def __init__(self, env):
        super().__init__(env)
        self.last_action_mask = None
    
    def reset(self, *, seed: Optional[int] = None, options: Optional[Dict[str, Any]] = None) -> Tuple[np.ndarray, Dict[str, Any]]:
        """重置环境并获取初始动作掩码"""
        obs, info = self.env.reset(seed=seed, options=options)
        self.last_action_mask = info.get("action_mask", np.ones(self.action_space.n, dtype=bool))
        return obs, info
    
    def step(self, action: int | np.ndarray) -> Tuple[np.ndarray, float, bool, bool, Dict[str, Any]]:
        """
        执行动作，如果动作非法则自动映射到合法动作
        
        采用双重验证机制：
        1. 首先检查动作掩码
        2. 然后直接验证动作对当前slot是否合法（通过action_executor）
        
        Args:
            action: 原始动作（可能是非法的）
        
        Returns:
            (observation, reward, terminated, truncated, info)
        """
        # 处理动作格式
        if isinstance(action, np.ndarray):
            action = int(action.item() if action.size == 1 else action[0])
        else:
            action = int(action)
        
        # 保存原始动作用于调试
        original_action = action
        
        # ========== 第一层验证：动作掩码 ==========
        # 获取当前动作掩码（优先从环境获取最新掩码，如果环境支持）
        action_mask = self.last_action_mask
        
        # 尝试从环境获取最新的动作掩码（如果环境提供了这个方法）
        if hasattr(self.env, '_get_action_mask'):
            try:
                action_mask = self.env._get_action_mask()
            except:
                pass  # 如果获取失败，使用缓存的掩码
        
        # 如果动作掩码显示动作非法，映射到合法动作
        if action_mask is not None and not action_mask[action]:
            # 找到所有合法动作
            valid_actions = np.where(action_mask)[0]
            if len(valid_actions) > 0:
                # 使用环境的随机数生成器选择合法动作
                action = self.np_random.choice(valid_actions)
            else:
                # 如果没有合法动作，选择动作0（不应该发生）
                action = 0
        
        # ========== 第二层验证：直接验证动作对当前slot是否合法 ==========
        # 获取当前选中的slot ID和action_executor
        if hasattr(self.env, 'unwrapped'):
            env = self.env.unwrapped
        else:
            env = self.env
        
        # 获取当前选中的slot ID
        current_slot_id = None
        if hasattr(env, 'current_selected_slot_id'):
            current_slot_id = env.current_selected_slot_id
        
        # 如果能够获取slot ID和action_executor，进行二次验证
        if current_slot_id is not None and hasattr(env, 'action_executor'):
            is_valid, error_msg = env.action_executor.is_action_valid(current_slot_id, action)
            if not is_valid:
                # 动作对当前slot不合法，需要重新映射
                # 获取当前slot的合法动作
                slot = env.slot_pool.get_slot_by_id(current_slot_id)
                if slot is not None:
                    # 获取该slot的合法主功能ID
                    if slot.main_func_id is not None:
                        # 只允许slot自带的具体主功能ID
                        valid_main_func_ids = [slot.main_func_id]
                    else:
                        # 向后兼容：如果没有main_func_id，允许该类型的所有主功能ID
                        valid_main_func_ids = env.config.main_types[slot.main_type.value].ids
                    # 获取合法的层功能ID
                    available_layer_ids = getattr(env.action_executor, '_available_func_ids', [])
                    
                    # 构建合法动作列表
                    valid_actions_for_slot = list(valid_main_func_ids) + available_layer_ids
                    
                    if len(valid_actions_for_slot) > 0:
                        # 从合法动作中随机选择一个
                        action = self.np_random.choice(valid_actions_for_slot)
                    else:
                        # 如果没有合法动作，选择动作0（不应该发生）
                        action = 0
        
        # 执行动作
        obs, reward, terminated, truncated, info = self.env.step(action)
        
        # 更新动作掩码
        self.last_action_mask = info.get("action_mask", np.ones(self.action_space.n, dtype=bool))
        
        # 在info中记录原始动作和映射后的动作（用于调试）
        if "original_action" not in info:
            info["original_action"] = original_action
        if "mapped_action" not in info and original_action != action:
            info["mapped_action"] = action
        
        return obs, reward, terminated, truncated, info
    
    def get_action_mask(self) -> Optional[np.ndarray]:
        """获取当前的动作掩码（优先从环境获取最新掩码）"""
        # 尝试从环境获取最新的动作掩码（如果环境提供了这个方法）
        if hasattr(self.env, '_get_action_mask'):
            try:
                return self.env._get_action_mask()
            except:
                pass  # 如果获取失败，使用缓存的掩码
        return self.last_action_mask

