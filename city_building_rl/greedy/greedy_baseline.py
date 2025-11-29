# greedy/greedy_baseline.py
"""
贪婪基线算法 - 1117版本
非RL策略，用于验证环境和奖励合理性
"""
from __future__ import annotations
from typing import List, Tuple, Optional
from ..core.slot_pool import SlotPool
from ..core.action_executor import ActionExecutor
from ..core.slot import SlotCityState
from ..config.loader import GlobalConfig
from ..reward.engine import RewardEngine
from ..reward.rules import (
    RetailPublicRule,
    OfficeRule,
    GreenRule,
    StationRule,
    MainFunctionRatioRule,
)


class GreedyBaseline:
    """
    贪婪基线算法
    
    每月：
    1. 枚举所有合法动作
    2. 估算每个动作的奖励增量
    3. 选择最优动作
    4. 执行，直到用完当月预算
    """
    
    def __init__(self, config: GlobalConfig, seed: Optional[int] = None, data_dir: Optional[str | Path] = None):
        self.config = config
        self.slot_pool = SlotPool(config, seed=seed, data_dir=data_dir)
        self.action_executor = ActionExecutor(self.slot_pool, config)
        
        # 创建奖励引擎（复用现有奖励规则）
        self.reward_engine = RewardEngine(
            rules=[
                RetailPublicRule(config),
                OfficeRule(config),
                GreenRule(config),
                StationRule(config),
                MainFunctionRatioRule(config),
            ]
        )
        
        self.env_1117 = config.env_1117
        if self.env_1117 is None:
            raise ValueError("env_1117 config is required")
    
    def estimate_action_reward(
        self, 
        slot_id: int, 
        function_choice: int,
        current_city_state: SlotCityState
    ) -> float:
        """
        估算动作的奖励增量
        
        Args:
            slot_id: slot ID
            function_choice: 功能ID
            current_city_state: 当前城市状态
        
        Returns:
            估算的奖励增量
        """
        slot = self.slot_pool.get_slot_by_id(slot_id)
        if slot is None:
            return -1000.0  # 大惩罚
        
        # 计算将要建造的z值
        z = slot.get_next_floor_z()
        
        # 调用奖励规则的on_step方法估算奖励
        # 注意：z从1开始，但奖励规则期望0-based索引
        # 对于Slot，z=1对应floor_index=0，z=2对应floor_index=1，以此类推
        reward = self.reward_engine.compute_step_reward(
            city_state=current_city_state,
            building_id=slot_id,  # 兼容接口：slot_id当作building_id
            floor_index=z - 1,  # 转换为0-based索引（兼容现有接口）
            action_func_id=function_choice,
        )
        
        return reward
    
    def select_best_action(self, current_city_state: SlotCityState) -> Optional[Tuple[int, int]]:
        """
        选择最优动作（贪婪策略）
        
        Returns:
            (slot_id, function_choice) 或 None（如果没有合法动作）
        """
        legal_actions = self.action_executor.get_legal_actions()
        
        if not legal_actions:
            return None
        
        best_action = None
        best_reward = float('-inf')
        
        for slot_id, function_choice in legal_actions:
            reward = self.estimate_action_reward(
                slot_id, function_choice, current_city_state
            )
            
            if reward > best_reward:
                best_reward = reward
                best_action = (slot_id, function_choice)
        
        return best_action
    
    def execute_month(self, month: int) -> Tuple[float, List[Tuple[int, int]]]:
        """
        执行一个月的动作
        
        Args:
            month: 月份（从1开始）
        
        Returns:
            (总奖励, 执行的动作列表)
        """
        # 本月新增slot（如果data_dir存在，会从文件加载）
        new_slots = self.slot_pool.add_slots_this_month(month=month)
        
        total_reward = 0.0
        executed_actions = []
        
        # 执行K个动作
        for _ in range(self.env_1117.monthly_action_budget):
            # 获取当前城市状态
            current_city_state = SlotCityState(slots=self.slot_pool.get_all_slots())
            
            # 选择最优动作
            best_action = self.select_best_action(current_city_state)
            
            if best_action is None:
                # 没有合法动作了
                break
            
            slot_id, function_choice = best_action
            
            # 执行动作
            success, error_msg, z = self.action_executor.execute_action(
                slot_id, function_choice
            )
            
            if success:
                # 计算奖励
                reward = self.estimate_action_reward(
                    slot_id, function_choice, current_city_state
                )
                total_reward += reward
                executed_actions.append((slot_id, function_choice, z))
            else:
                print(f"Warning: Action failed: {error_msg}")
        
        return total_reward, executed_actions
    
    def run_episode(self) -> Tuple[float, List[Tuple[int, List[Tuple[int, int]]]]]:
        """
        运行完整episode
        
        Returns:
            (总奖励, [(月份, 动作列表), ...])
        """
        total_reward = 0.0
        monthly_actions = []
        
        for month in range(1, self.env_1117.episode_months + 1):
            month_reward, actions = self.execute_month(month)
            total_reward += month_reward
            monthly_actions.append((month, actions))
        
        # 计算episode结束奖励
        final_city_state = SlotCityState(slots=self.slot_pool.get_all_slots())
        episode_end_reward = self.reward_engine.compute_episode_reward(final_city_state)
        total_reward += episode_end_reward
        
        return total_reward, monthly_actions
    
    def get_city_state(self) -> SlotCityState:
        """获取当前城市状态"""
        return SlotCityState(slots=self.slot_pool.get_all_slots())

