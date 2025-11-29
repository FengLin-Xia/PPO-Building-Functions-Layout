# test_auto_slot_selection.py
"""测试环境自动选择slot功能"""

from city_building_rl.envs.building_env_1117 import BuildingEnv1117
from city_building_rl.config.loader import load_config
import numpy as np

def main():
    print("="*60)
    print("测试环境自动选择slot功能")
    print("="*60)
    
    # 创建环境
    env = BuildingEnv1117(config_path=None, seed=42, mode="training")
    obs, info = env.reset(seed=42)
    
    print(f"\n1. Reset后状态:")
    print(f"   动作空间: {env.action_space}")
    print(f"   观测空间: {env.observation_space}")
    print(f"   观测维度: {len(obs)} (应该是23)")
    print(f"   当前月份: {env.current_month}")
    print(f"   已加载slot数量: {len(env.slot_pool.get_all_slots())}")
    print(f"   当前月份可用slot: {len(env.slot_pool.get_available_slots_for_month(env.current_month))}")
    
    # 检查slot的月份信息
    all_slots = env.slot_pool.get_all_slots()
    if all_slots:
        print(f"   第一个slot的月份: {all_slots[0].month}")
        print(f"   Slot ID范围: {[s.id for s in all_slots[:5]]}")
    
    # 测试环境自动选择slot
    print(f"\n2. 测试环境自动选择slot:")
    selected_slot = env._select_next_slot()
    if selected_slot:
        print(f"   环境选中的slot: ID={selected_slot.id}, 月份={selected_slot.month}, 高度={selected_slot.height}")
    else:
        print(f"   没有可用slot")
    
    # 测试step（模型只选择功能）
    print(f"\n3. 测试step（模型只选择功能）:")
    action = 13  # 选择功能13（零售）
    print(f"   模型选择功能: {action}")
    
    obs, reward, terminated, truncated, info = env.step(action)
    print(f"   动作执行结果: success={info.get('success', False)}, reward={reward:.2f}")
    if info.get('success'):
        print(f"   建造的slot: {info.get('z', 'N/A')}层")
    
    # 测试观测空间
    print(f"\n4. 测试观测空间:")
    print(f"   观测维度: {len(obs)} (应该是23)")
    print(f"   观测前10个值: {obs[:10]}")
    
    # 测试新月份添加slot
    print(f"\n5. 测试新月份添加slot:")
    print(f"   当前月份: {env.current_month}")
    print(f"   当前slot数量: {len(env.slot_pool.get_all_slots())}")
    
    # 手动触发新月份（模拟）
    env.current_month = 1
    env.monthly_action_count = env.env_1117.monthly_action_budget
    env._start_new_month()
    
    print(f"   新月份: {env.current_month}")
    print(f"   新slot数量: {len(env.slot_pool.get_all_slots())}")
    print(f"   当前月份可用slot: {len(env.slot_pool.get_available_slots_for_month(env.current_month))}")
    
    # 检查新添加的slot
    new_slots = [s for s in env.slot_pool.get_all_slots() if s.month == env.current_month]
    if new_slots:
        print(f"   新月份添加的slot: {[s.id for s in new_slots[:5]]}")
    
    # 测试环境自动选择slot（新月份）
    print(f"\n6. 测试环境自动选择slot（新月份）:")
    selected_slot = env._select_next_slot()
    if selected_slot:
        print(f"   环境选中的slot: ID={selected_slot.id}, 月份={selected_slot.month}, 高度={selected_slot.height}")
        print(f"   是否优先选择新slot: {selected_slot.month == env.current_month}")
    
    # 测试最近建的slot信息
    print(f"\n7. 测试最近建的slot信息:")
    recent_slot = env._get_recent_built_slot()
    if recent_slot:
        print(f"   最近建的slot: ID={recent_slot['slot'].id}, 功能={recent_slot['func_id']}, z={recent_slot['z']}")
    else:
        print(f"   没有最近建的slot（可能是第一步）")
    
    print("\n" + "="*60)
    print("测试完成！")
    print("="*60)

if __name__ == "__main__":
    main()

