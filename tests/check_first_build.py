"""
检查每个slot第一次建造时，z值是否从1开始
"""
import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from city_building_rl.envs.building_env_1117 import BuildingEnv1117

def main():
    print("="*60)
    print("检查每个slot第一次建造时z值是否从1开始")
    print("="*60)
    
    env = BuildingEnv1117(seed=42)
    state = env.reset()
    env._start_new_month()
    
    # 记录每个slot第一次建造的z值
    first_build_z = {}
    
    # 运行一个月的动作
    for i in range(env.env_1117.monthly_action_budget):
        legal_actions = env.get_legal_actions()
        if not legal_actions:
            break
        
        action = legal_actions[0]
        slot_id, function_choice = action
        
        # 获取slot的当前状态
        slot = env.slot_pool.get_slot_by_id(slot_id)
        if slot.id not in first_build_z:
            # 记录第一次建造前的状态
            first_build_z[slot.id] = {
                'height_before': slot.height,
                'z_before': sorted(slot.layers.keys()) if slot.layers else [],
                'z_to_build': slot.get_next_floor_z()
            }
        
        state, reward, done, info = env.step(action)
        
        # 检查建造后的状态
        slot_after = env.slot_pool.get_slot_by_id(slot_id)
        if slot.id in first_build_z and first_build_z[slot.id]['height_before'] == 0:
            # 这是第一次建造
            z_after = sorted(slot_after.layers.keys())
            expected_z = first_build_z[slot.id]['z_to_build']
            if expected_z != 1:
                print(f"问题: Slot {slot_id} 第一次建造时，z值不是1，而是{expected_z}")
            elif z_after[0] != 1:
                print(f"问题: Slot {slot_id} 第一次建造后，z值不从1开始，而是{z_after[0]}")
    
    print(f"\n检查结果:")
    issues = []
    for slot_id, info in first_build_z.items():
        if info['height_before'] == 0 and info['z_to_build'] != 1:
            issues.append(f"Slot {slot_id}: 第一次建造时z值={info['z_to_build']}，不是1")
    
    if issues:
        print("  发现问题:")
        for issue in issues:
            print(f"    - {issue}")
    else:
        print("  [OK] 所有slot第一次建造时，z值都从1开始")
    
    # 显示详细信息
    print(f"\n前5个slot的第一次建造信息:")
    for slot_id, info in list(first_build_z.items())[:5]:
        print(f"  Slot {slot_id}: height_before={info['height_before']}, z_to_build={info['z_to_build']}")

if __name__ == "__main__":
    main()

