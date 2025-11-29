"""
分析为什么优先选择功能13（RETAIL）
"""
import sys
from pathlib import Path

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from city_building_rl.config.loader import load_config
from city_building_rl.reward.engine import RewardEngine
from city_building_rl.reward.rules import (
    RetailPublicRule,
    OfficeRule,
    GreenRule,
    StationRule,
    MainFunctionRatioRule,
)
from city_building_rl.core.slot import SlotCityState, Slot
from city_building_rl.core.types import MainFunctionType

def main():
    config = load_config()
    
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
    
    # 创建一个简单的城市状态（只有一个slot，高度为0，准备建第一层）
    # 检查MainFunctionType有哪些值
    print(f"可用的主功能类型: {[e.value for e in MainFunctionType]}")
    slot = Slot(
        id=0,
        main_type=list(MainFunctionType)[0],  # 使用第一个主功能类型
        x=100.0,
        y=100.0,
        z=0.0,
        height=0,
        layers={},
        b=100.0
    )
    city_state = SlotCityState(slots=[slot])
    
    print("="*60)
    print("分析不同功能在底层（floor_index=0）的奖励")
    print("="*60)
    
    # 测试不同功能ID在底层的奖励
    test_functions = [
        (13, "RETAIL"),
        (14, "PUBLIC"),
        (15, "OFFICE"),
        (16, "GREEN"),
        (17, "STATION"),
        (0, "主功能ID 0 (RESIDENTIAL)"),
    ]
    
    print(f"\nSlot信息:")
    print(f"  ID: {slot.id}")
    print(f"  主功能类型: {slot.main_type.value}")
    print(f"  当前高度: {slot.height}")
    print(f"  准备建第1层 (floor_index=0, z=1)")
    
    print(f"\n各功能在底层的奖励:")
    print(f"{'功能ID':<8} {'功能名':<15} {'总奖励':<10} {'详细奖励'}")
    print("-" * 70)
    
    for func_id, func_name in test_functions:
        reward = reward_engine.compute_step_reward(
            city_state=city_state,
            building_id=slot.id,
            floor_index=0,  # 底层
            action_func_id=func_id,
        )
        
        # 计算各规则的详细奖励
        details = []
        for rule in reward_engine.rules:
            rule_reward = rule.on_step(city_state, slot.id, 0, func_id)
            if rule_reward != 0.0:
                rule_name = rule.__class__.__name__
                details.append(f"{rule_name}: {rule_reward:.2f}")
        
        detail_str = ", ".join(details) if details else "无奖励"
        print(f"{func_id:<8} {func_name:<15} {reward:<10.2f} {detail_str}")
    
    print(f"\n结论:")
    retail_reward = reward_engine.compute_step_reward(city_state, slot.id, 0, 13)
    main_reward = reward_engine.compute_step_reward(city_state, slot.id, 0, 0)
    print(f"  - RETAIL (13) 在底层奖励: {retail_reward:.2f}")
    print(f"  - 主功能ID (0) 在底层奖励: {main_reward:.2f}")
    if main_reward > retail_reward:
        print(f"  - [OK] 主功能ID现在有更高的奖励，贪婪算法会优先选择主功能ID")
    else:
        print(f"  - RETAIL仍然有更高的奖励，贪婪算法会优先选择RETAIL")
    print(f"\n奖励构成:")
    print(f"  - RETAIL: RetailPublicRule提供高度奖励: 1.0 * (1.0 - 0.15 * 0) = 1.0")
    print(f"  - 主功能ID: MainFunctionRatioRule提供基础奖励(0.8) + 高度奖励(0.5 * (1.0 - 0.1 * 0)) = 1.3")

if __name__ == "__main__":
    main()

