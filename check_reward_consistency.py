"""
检查训练和推理时奖励计算的一致性
"""
from city_building_rl.envs.building_env_1117 import BuildingEnv1117
from city_building_rl.envs.action_mask_wrapper import ActionMaskWrapper
from stable_baselines3.common.monitor import Monitor
import numpy as np

def test_reward_calculation():
    """测试奖励计算，模拟训练和推理的过程"""
    print("=" * 80)
    print("奖励计算一致性检查")
    print("=" * 80)
    
    # 创建环境（训练模式）
    env_training = BuildingEnv1117(mode="training", seed=42)
    env_training = ActionMaskWrapper(env_training)
    env_training = Monitor(env_training)
    
    # 创建环境（推理模式）
    env_inference = BuildingEnv1117(mode="inference", seed=42)
    env_inference = ActionMaskWrapper(env_inference)
    
    print("\n1. 训练模式（带Monitor）")
    print("-" * 80)
    
    obs, info = env_training.reset()
    total_reward_training = 0.0
    step_count = 0
    done = False
    
    while not done and step_count < 100:  # 只运行前100步作为测试
        action = env_training.action_space.sample()
        obs, reward, terminated, truncated, info = env_training.step(action)
        total_reward_training += reward
        step_count += 1
        done = terminated or truncated
        
        if step_count % 20 == 0 or done:
            print(f"Step {step_count}: reward={reward:.2f}, total={total_reward_training:.2f}, done={done}")
    
    # 获取Monitor记录的episode信息
    if hasattr(env_training, 'get_episode_rewards'):
        monitor_rewards = env_training.get_episode_rewards()
        if monitor_rewards:
            print(f"\nMonitor记录的episode奖励: {monitor_rewards[-1]:.2f}")
    
    # 检查env的total_reward
    print(f"环境内部total_reward: {env_training.unwrapped.total_reward:.2f}")
    print(f"手动累加的total_reward: {total_reward_training:.2f}")
    
    print("\n2. 推理模式（不带Monitor）")
    print("-" * 80)
    
    obs, info = env_inference.reset()
    total_reward_inference = 0.0
    step_count = 0
    done = False
    
    while not done and step_count < 100:  # 只运行前100步作为测试
        action = env_inference.action_space.sample()
        obs, reward, terminated, truncated, info = env_inference.step(action)
        total_reward_inference += reward
        step_count += 1
        done = terminated or truncated
        
        if step_count % 20 == 0 or done:
            print(f"Step {step_count}: reward={reward:.2f}, total={total_reward_inference:.2f}, done={done}")
    
    print(f"环境内部total_reward: {env_inference.unwrapped.total_reward:.2f}")
    print(f"手动累加的total_reward: {total_reward_inference:.2f}")
    
    print("\n3. 检查episode结束奖励")
    print("-" * 80)
    
    # 检查最后一步的奖励是否包含episode结束奖励
    if done:
        final_state = env_inference.get_state()
        episode_end_reward = env_inference.unwrapped.reward_engine.compute_episode_reward(final_state)
        print(f"Episode结束奖励: {episode_end_reward:.2f}")
        print(f"最后一步的reward: {reward:.2f}")
        print(f"最后一步reward是否包含episode结束奖励: {abs(reward - episode_end_reward) < 0.01 or reward > episode_end_reward}")
    
    print("\n4. 完整episode对比")
    print("-" * 80)
    
    # 运行完整episode（训练模式）
    env_full_training = BuildingEnv1117(mode="training", seed=42)
    env_full_training = ActionMaskWrapper(env_full_training)
    env_full_training = Monitor(env_full_training)
    
    obs, info = env_full_training.reset()
    total_reward_full_training = 0.0
    step_count = 0
    done = False
    
    while not done:
        action = env_full_training.action_space.sample()
        obs, reward, terminated, truncated, info = env_full_training.step(action)
        total_reward_full_training += reward
        step_count += 1
        done = terminated or truncated
        
        if step_count % 100 == 0:
            print(f"Step {step_count}: total_reward={total_reward_full_training:.2f}")
    
    # 获取Monitor记录的episode信息
    if hasattr(env_full_training, 'get_episode_rewards'):
        monitor_rewards = env_full_training.get_episode_rewards()
        if monitor_rewards:
            print(f"\nMonitor记录的完整episode奖励: {monitor_rewards[-1]:.2f}")
    
    print(f"环境内部total_reward: {env_full_training.unwrapped.total_reward:.2f}")
    print(f"手动累加的total_reward: {total_reward_full_training:.2f}")
    
    # 运行完整episode（推理模式）
    env_full_inference = BuildingEnv1117(mode="inference", seed=42)
    env_full_inference = ActionMaskWrapper(env_full_inference)
    
    obs, info = env_full_inference.reset()
    total_reward_full_inference = 0.0
    step_count = 0
    done = False
    
    while not done:
        action = env_full_inference.action_space.sample()
        obs, reward, terminated, truncated, info = env_full_inference.step(action)
        total_reward_full_inference += reward
        step_count += 1
        done = terminated or truncated
        
        if step_count % 100 == 0:
            print(f"Step {step_count}: total_reward={total_reward_full_inference:.2f}")
    
    print(f"\n环境内部total_reward: {env_full_inference.unwrapped.total_reward:.2f}")
    print(f"手动累加的total_reward: {total_reward_full_inference:.2f}")
    
    # 检查episode结束奖励
    if done:
        final_state = env_full_inference.get_state()
        episode_end_reward = env_full_inference.unwrapped.reward_engine.compute_episode_reward(final_state)
        print(f"Episode结束奖励: {episode_end_reward:.2f}")
        print(f"最后一步的reward: {reward:.2f}")
        
        # 计算应该的总奖励
        expected_total = total_reward_full_inference
        print(f"\n推理总奖励: {expected_total:.2f}")
        print(f"训练总奖励（Monitor）: {monitor_rewards[-1] if monitor_rewards else 'N/A'}")
        print(f"训练总奖励（手动累加）: {total_reward_full_training:.2f}")
        
        if monitor_rewards:
            diff = abs(expected_total - monitor_rewards[-1])
            print(f"\n差异: {diff:.2f}")
            if diff > 100:
                print("⚠️ 警告：训练和推理的奖励差异较大！")

if __name__ == "__main__":
    test_reward_calculation()

