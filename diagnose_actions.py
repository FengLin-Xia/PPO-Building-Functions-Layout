# diagnose_actions.py
"""诊断模型输出的动作，看看为什么都失败了"""

from stable_baselines3 import PPO
import numpy as np
from city_building_rl.envs.building_env_1117 import BuildingEnv1117
from city_building_rl.config.loader import load_config

def main():
    # 加载模型
    model = PPO.load("ppo_building_final.zip")
    print("Model loaded")
    
    # 创建环境
    env = BuildingEnv1117(config_path=None, seed=42, mode="inference")
    obs, info = env.reset(seed=42)
    
    print(f"Initial action space: {env.action_space}")
    print(f"Initial observation shape: {obs.shape}")
    print(f"Initial available slots: {len(env.slot_pool.get_available_slots())}")
    print(f"All slots: {[s.id for s in env.slot_pool.get_all_slots()]}")
    
    # 获取合法动作
    legal_actions = env.action_executor.get_legal_actions()
    print(f"\nLegal actions (first 10): {legal_actions[:10]}")
    print(f"Total legal actions: {len(legal_actions)}")
    
    # 运行几步，看看模型输出什么
    print("\n" + "="*60)
    print("Running first 20 steps...")
    print("="*60)
    
    for step in range(20):
        # 模型预测
        action, _states = model.predict(obs, deterministic=True)
        slot_id, function_choice = int(action[0]), int(action[1])
        
        # 检查动作是否合法
        is_valid, error_msg = env.action_executor.is_action_valid(slot_id, function_choice)
        
        print(f"Step {step+1:2d}: action=[{slot_id:3d}, {function_choice:2d}] | "
              f"Valid: {is_valid} | Error: {error_msg if not is_valid else 'OK'}")
        
        # 执行动作
        obs, reward, terminated, truncated, info = env.step(action)
        
        if terminated or truncated:
            print("Episode ended!")
            break
        
        # 更新动作空间信息
        if step % 5 == 0:
            print(f"  Action space: {env.action_space}")
            print(f"  Available slots: {len(env.slot_pool.get_available_slots())}")

if __name__ == "__main__":
    main()

