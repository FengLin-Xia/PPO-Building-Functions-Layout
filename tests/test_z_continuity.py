"""
测试z值的连续性，检查是否会出现空中楼阁
"""
import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from city_building_rl.envs.building_env_1117 import BuildingEnv1117

def check_slot_continuity(env):
    """检查所有slot的layers是否连续"""
    issues = []
    
    for slot in env.slot_pool.get_all_slots():
        if slot.height == 0:
            continue
        
        # 获取所有已建的z值
        z_values = sorted(slot.layers.keys())
        
        # 检查是否从1开始
        if z_values[0] != 1:
            issues.append(f"Slot {slot.id}: z值不从1开始，第一个z={z_values[0]}")
        
        # 检查是否连续
        for i in range(len(z_values) - 1):
            if z_values[i+1] != z_values[i] + 1:
                issues.append(f"Slot {slot.id}: z值不连续，{z_values[i]} -> {z_values[i+1]}")
        
        # 检查height和实际层数是否一致
        if slot.height != len(z_values):
            issues.append(f"Slot {slot.id}: height={slot.height}，但实际有{len(z_values)}层")
    
    return issues

def main():
    print("="*60)
    print("测试z值连续性")
    print("="*60)
    
    # 创建环境
    env = BuildingEnv1117(seed=42)
    state = env.reset()
    env._start_new_month()
    
    print(f"\n初始状态检查:")
    issues = check_slot_continuity(env)
    if issues:
        print("  发现问题:")
        for issue in issues:
            print(f"    - {issue}")
    else:
        print("  [OK] 所有slot的z值都是连续的")
    
    # 运行几步动作
    print(f"\n执行10个动作后检查:")
    for i in range(10):
        legal_actions = env.get_legal_actions()
        if not legal_actions:
            break
        action = legal_actions[0]
        state, reward, done, info = env.step(action)
        
        # 每步后检查
        issues = check_slot_continuity(env)
        if issues:
            print(f"  第{i+1}步后发现问题:")
            for issue in issues:
                print(f"    - {issue}")
            break
    
    if not issues:
        print("  [OK] 所有slot的z值都是连续的")
    
    # 显示一些slot的详细信息
    print(f"\n部分slot的详细信息:")
    for slot in env.slot_pool.get_all_slots()[:5]:
        if slot.height > 0:
            z_values = sorted(slot.layers.keys())
            print(f"  Slot {slot.id}: height={slot.height}, z值={z_values}")

if __name__ == "__main__":
    main()

