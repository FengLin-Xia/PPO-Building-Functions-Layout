# test_rewards.py
"""测试奖励系统"""
import sys
import os
from pathlib import Path

# 添加项目根目录到路径
current_file = Path(__file__).resolve()
project_root = current_file.parent.parent
sys.path.insert(0, str(project_root))

from city_building_rl.config.loader import load_config
from city_building_rl.core.slot import Slot, SlotCityState
from city_building_rl.core.types import MainFunctionType, LayerFunction
from city_building_rl.reward.engine import RewardEngine
from city_building_rl.reward.rules import (
    RetailPublicRule,
    OfficeRule,
    GreenRule,
    StationRule,
    MainFunctionRatioRule,
)


def test_step_rewards():
    """测试步骤奖励"""
    print("="*60)
    print("测试步骤奖励")
    print("="*60)
    
    config = load_config()
    
    # 创建测试slot
    slot = Slot(id=0, main_type=MainFunctionType.EDU, height=0, layers={})
    city_state = SlotCityState(slots=[slot])
    
    # 创建奖励引擎
    reward_engine = RewardEngine(
        rules=[
            RetailPublicRule(config),
            OfficeRule(config),
            GreenRule(config),
            StationRule(config),
            MainFunctionRatioRule(config),
        ]
    )
    
    # 测试1: 底层零售（应该有高度奖励）
    print("\n测试1: 底层零售 (z=1, floor_index=0)")
    reward1 = reward_engine.compute_step_reward(
        city_state, building_id=0, floor_index=0, action_func_id=13
    )
    print(f"  奖励: {reward1:.2f}")
    print(f"  预期: 正奖励（高度奖励）")
    
    # 测试2: 高层零售（奖励应该降低）
    slot.height = 3
    slot.layers = {1: 13, 2: 13, 3: 13}
    print("\n测试2: 高层零售 (z=4, floor_index=3)")
    reward2 = reward_engine.compute_step_reward(
        city_state, building_id=0, floor_index=3, action_func_id=13
    )
    print(f"  奖励: {reward2:.2f}")
    print(f"  预期: 奖励降低（高度惩罚）")
    
    # 测试3: 顶层绿地（应该有顶层奖励）
    slot.height = 4
    slot.layers = {1: 13, 2: 15, 3: 15, 4: 15}
    print("\n测试3: 顶层绿地 (z=5, floor_index=4)")
    reward3 = reward_engine.compute_step_reward(
        city_state, building_id=0, floor_index=4, action_func_id=16
    )
    print(f"  奖励: {reward3:.2f}")
    print(f"  预期: 大正奖励（顶层奖励3.0）")
    
    # 测试4: 底层车站（应该有惩罚）
    slot.height = 0
    slot.layers = {}
    print("\n测试4: 底层车站 (z=1, floor_index=0)")
    reward4 = reward_engine.compute_step_reward(
        city_state, building_id=0, floor_index=0, action_func_id=17
    )
    print(f"  奖励: {reward4:.2f}")
    print(f"  预期: 负奖励（底层惩罚-50.0）")
    
    # 测试5: 非底层办公（应该有奖励）
    slot.height = 1
    slot.layers = {1: 13}
    print("\n测试5: 非底层办公 (z=2, floor_index=1)")
    reward5 = reward_engine.compute_step_reward(
        city_state, building_id=0, floor_index=1, action_func_id=15
    )
    print(f"  奖励: {reward5:.2f}")
    print(f"  预期: 正奖励（非底层奖励0.5）")


def test_episode_end_rewards():
    """测试episode结束奖励"""
    print("\n" + "="*60)
    print("测试Episode结束奖励")
    print("="*60)
    
    config = load_config()
    
    # 创建测试场景1: 主功能占比不足（应该惩罚）
    print("\n测试1: 主功能占比不足（应该惩罚）")
    slot1 = Slot(id=0, main_type=MainFunctionType.EDU, height=5, layers={
        1: 13, 2: 13, 3: 13, 4: 13, 5: 13  # 全部是零售，没有主功能ID
    })
    city_state1 = SlotCityState(slots=[slot1])
    
    reward_engine = RewardEngine(
        rules=[MainFunctionRatioRule(config), OfficeRule(config)]
    )
    
    reward1 = reward_engine.compute_episode_reward(city_state1)
    print(f"  主功能占比: {slot1.get_main_function_ratio(config):.2%}")
    print(f"  Episode结束奖励: {reward1:.2f}")
    print(f"  预期: 负奖励（主功能占比0%，惩罚-100.0）")
    
    # 创建测试场景2: 主功能占比足够（无惩罚）
    print("\n测试2: 主功能占比足够（无惩罚）")
    slot2 = Slot(id=1, main_type=MainFunctionType.EDU, height=5, layers={
        1: 0, 2: 0, 3: 1, 4: 13, 5: 13  # 3层主功能ID，占比60%
    })
    city_state2 = SlotCityState(slots=[slot2])
    
    reward2 = reward_engine.compute_episode_reward(city_state2)
    print(f"  主功能占比: {slot2.get_main_function_ratio(config):.2%}")
    print(f"  Episode结束奖励: {reward2:.2f}")
    print(f"  预期: 0.0（占比>50%，无惩罚）")
    
    # 创建测试场景3: 连续办公段奖励（只测试OfficeRule，不测试主功能占比）
    print("\n测试3: 连续办公段奖励")
    slot3 = Slot(id=2, main_type=MainFunctionType.IND, height=5, layers={
        1: 15, 2: 15, 3: 15, 4: 13, 5: 15  # 3层连续办公 + 1层办公
    })
    city_state3 = SlotCityState(slots=[slot3])
    
    # 只使用OfficeRule测试连续段奖励
    office_rule = OfficeRule(config)
    reward3 = office_rule.on_episode_end(city_state3)
    print(f"  办公段: {slot3.get_function_segments().get(15, [])}")
    print(f"  连续段奖励: {reward3:.2f}")
    print(f"  预期: 正奖励（3层连续段=3.0，1层连续段=1.0，总计4.0）")
    
    # 测试完整奖励（包含主功能占比惩罚）
    full_reward_engine = RewardEngine(
        rules=[MainFunctionRatioRule(config), OfficeRule(config)]
    )
    full_reward3 = full_reward_engine.compute_episode_reward(city_state3)
    print(f"  完整Episode奖励: {full_reward3:.2f}")
    print(f"  说明: 包含主功能占比惩罚（IND类型slot没有主功能ID，占比0%）")


if __name__ == "__main__":
    test_step_rewards()
    test_episode_end_rewards()
    print("\n" + "="*60)
    print("奖励系统测试完成")
    print("="*60)

