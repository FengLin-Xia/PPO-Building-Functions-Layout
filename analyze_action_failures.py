# analyze_action_failures.py
"""分析推理过程中动作失败的原因"""

from city_building_rl.envs.building_env_1117 import BuildingEnv1117
from city_building_rl.config.loader import load_config
from stable_baselines3 import PPO
import numpy as np
from collections import defaultdict

def main():
    print("="*60)
    print("分析动作失败原因")
    print("="*60)
    
    # 加载模型和环境
    model = PPO.load("ppo_building_final.zip")
    env = BuildingEnv1117(config_path=None, seed=42, mode="inference")
    obs, info = env.reset(seed=42)
    
    # 统计信息
    failure_reasons = defaultdict(int)
    month_failures = defaultdict(lambda: {"total": 0, "failed": 0, "success": 0})
    total_steps = 0
    total_failed = 0
    total_success = 0
    
    print("\n开始推理...")
    print("-"*60)
    
    terminated = False
    truncated = False
    
    while not (terminated or truncated):
        # 模型选择动作
        action, _states = model.predict(obs, deterministic=True)
        
        # 记录当前状态
        current_month = env.current_month
        selected_slot = env._select_next_slot()
        
        if selected_slot:
            slot_id = selected_slot.id
            slot_main_type = selected_slot.main_type.value
            slot_height = selected_slot.height
            
            # 检查动作是否合法（在执行前）
            is_valid, error_msg = env.action_executor.is_action_valid(slot_id, action)
            
            if not is_valid:
                failure_reasons[error_msg] += 1
                month_failures[current_month]["failed"] += 1
                month_failures[current_month]["total"] += 1
                total_failed += 1
            else:
                month_failures[current_month]["success"] += 1
                month_failures[current_month]["total"] += 1
                total_success += 1
        
        # 执行动作
        obs, reward, terminated, truncated, info = env.step(action)
        total_steps += 1
        
        # 如果动作失败，记录错误信息
        if not info.get("success", False):
            error_msg = info.get("error", "Unknown error")
            failure_reasons[error_msg] += 1
    
    print("\n" + "="*60)
    print("统计结果")
    print("="*60)
    
    print(f"\n总步数: {total_steps}")
    print(f"成功动作: {total_success}")
    print(f"失败动作: {total_failed}")
    print(f"成功率: {total_success/(total_success+total_failed)*100:.1f}%")
    
    print(f"\n失败原因统计:")
    for reason, count in sorted(failure_reasons.items(), key=lambda x: -x[1]):
        print(f"  {reason}: {count}次")
    
    print(f"\n各月份动作统计（只显示有失败的月份）:")
    for month in sorted(month_failures.keys()):
        stats = month_failures[month]
        if stats["failed"] > 0:
            success_rate = stats["success"] / stats["total"] * 100 if stats["total"] > 0 else 0
            print(f"  月份 {month:2d}: 总计={stats['total']:2d}, 成功={stats['success']:2d}, 失败={stats['failed']:2d}, 成功率={success_rate:5.1f}%")
    
    # 找出空文件的月份
    empty_months = []
    for month in range(1, env.env_1117.episode_months + 1):
        if month not in env.monthly_actions:
            empty_months.append(month)
    
    print(f"\n空文件月份（所有动作都失败）: {len(empty_months)}个")
    if empty_months:
        print(f"  月份列表: {empty_months[:20]}{'...' if len(empty_months) > 20 else ''}")

if __name__ == "__main__":
    main()

