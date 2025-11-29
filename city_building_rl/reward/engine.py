# reward/engine.py
from __future__ import annotations
from typing import List
from .base import RewardRule
from ..core.slot import SlotCityState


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
