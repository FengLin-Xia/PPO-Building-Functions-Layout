# reward/engine.py
from __future__ import annotations
from typing import List, Dict
from .base import RewardRule
from ..core.slot import SlotCityState
from .rules import (
    RetailPublicRule,
    OfficeRule,
    GreenRule,
    StationRule,
    MainFunctionRatioRule,
    ConsecutivePenaltyRule,
)


class RewardEngine:
    def __init__(self, rules: List[RewardRule]):
        self.rules = rules

    def compute_step_reward(
        self,
        city_state: SlotCityState,
        building_id: int,
        floor_index: int,
        action_func_id: int,
    ) -> float:
        return sum(
            rule.on_step(city_state, building_id, floor_index, action_func_id)
            for rule in self.rules
        )

    def compute_episode_reward(self, city_state: SlotCityState) -> float:
        return sum(rule.on_episode_end(city_state) for rule in self.rules)

    def compute_step_reward_detailed(
        self,
        city_state: SlotCityState,
        building_id: int,
        floor_index: int,
        action_func_id: int,
    ) -> Dict[str, float]:
        """
        计算每个规则的详细step奖励
        
        Returns:
            Dict[str, float]: 包含每个规则奖励的字典，键为规则名称，值为奖励值
        """
        detailed = {}
        
        for rule in self.rules:
            reward = rule.on_step(city_state, building_id, floor_index, action_func_id)
            
            # 识别规则类型并命名
            if isinstance(rule, MainFunctionRatioRule):
                detailed["main_function"] = reward
            elif isinstance(rule, RetailPublicRule):
                detailed["retail_public"] = reward
            elif isinstance(rule, OfficeRule):
                detailed["office"] = reward
            elif isinstance(rule, GreenRule):
                detailed["green"] = reward
            elif isinstance(rule, StationRule):
                detailed["station"] = reward
            elif isinstance(rule, ConsecutivePenaltyRule):
                detailed["consecutive_penalty"] = reward
            else:
                # 未知规则类型，使用类名
                detailed[rule.__class__.__name__] = reward
        
        # 计算总奖励
        detailed["total"] = sum(detailed.values())
        
        return detailed

    def compute_episode_reward_detailed(
        self,
        city_state: SlotCityState,
    ) -> Dict[str, float]:
        """
        计算每个规则的详细episode结束奖励
        
        Returns:
            Dict[str, float]: 包含每个规则奖励的字典，键为规则名称，值为奖励值
        """
        detailed = {}
        
        for rule in self.rules:
            reward = rule.on_episode_end(city_state)
            
            # 识别规则类型并命名
            if isinstance(rule, MainFunctionRatioRule):
                detailed["main_function"] = reward
            elif isinstance(rule, RetailPublicRule):
                detailed["retail_public"] = reward
            elif isinstance(rule, OfficeRule):
                detailed["office_continuous"] = reward  # Office规则在episode结束时有连续段奖励
            elif isinstance(rule, GreenRule):
                detailed["green"] = reward
            elif isinstance(rule, StationRule):
                detailed["station_alignment"] = reward  # Station规则在episode结束时有对齐奖励
            else:
                # 未知规则类型，使用类名
                detailed[rule.__class__.__name__] = reward
        
        # 计算总奖励
        detailed["total"] = sum(detailed.values())
        
        return detailed
