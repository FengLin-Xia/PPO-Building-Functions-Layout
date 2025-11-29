# reward/base.py
from __future__ import annotations
from typing import Protocol
from ..core.slot import SlotCityState


class RewardRule(Protocol):
    def on_step(
        self,
        city_state: SlotCityState,
        building_id: int,
        floor_index: int,
        action_func_id: int,
    ) -> float:
        """
        在每一步（单层决策）被调用，返回局部奖励。
        """
        ...

    def on_episode_end(self, city_state: SlotCityState) -> float:
        """
        episode 结束时被调用，计算建筑级/全局级奖励。
        """
        ...
