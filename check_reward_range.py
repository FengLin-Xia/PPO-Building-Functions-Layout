#!/usr/bin/env python3
"""
检查实际奖励范围的脚本
运行多个episode，统计单步奖励和累积奖励的范围
"""

import numpy as np
from pathlib import Path
from city_building_rl.envs.building_env_1117 import BuildingEnv1117
from city_building_rl.wrappers.action_mask import ActionMaskWrapper
from city_building_rl.config.loader import load_config

def check_reward_range(num_episodes=10, use_random=True):
    """检查奖励范围"""
    
    # 加载配置
    config_path = Path("city_building_rl/config/config.yaml")
    cfg = load_config(config_path)
    
    # 创建环境
    env = BuildingEnv1117(
        config_path=str(config_path),
        seed=42,
        mode="training"
    )
    env = ActionMaskWrapper(env)
    
    # 统计变量
    step_rewards = []  # 所有单步奖励
    episode_rewards = []  # 所有episode累积奖励
    episode_lengths = []  # 所有episode长度
    
    print(f"开始检查奖励范围（运行 {num_episodes} 个episode）...")
    print("=" * 60)
    
    for episode in range(num_episodes):
        obs, info = env.reset()
        done = False
        episode_step_rewards = []
        episode_total = 0.0
        step_count = 0
        
        while not done:
            if use_random:
                # 随机动作
                action = env.action_space.sample()
            else:
                # 使用动作掩码
                action_mask = env.get_action_mask()
                valid_actions = np.where(action_mask == 1)[0]
                if len(valid_actions) > 0:
                    action = np.random.choice(valid_actions)
                else:
                    action = 0
            
            obs, reward, terminated, truncated, info = env.step(action)
            
            episode_step_rewards.append(reward)
            step_rewards.append(reward)
            episode_total += reward
            step_count += 1
            done = terminated or truncated
        
        # 获取环境内部的total_reward（包含episode结束奖励）
        env_total_reward = env.unwrapped.total_reward
        
        episode_rewards.append(env_total_reward)
        episode_lengths.append(step_count)
        
        # 显示当前episode信息
        print(f"\nEpisode {episode + 1}/{num_episodes}:")
        print(f"  步数: {step_count}")
        print(f"  单步奖励范围: [{min(episode_step_rewards):.2f}, {max(episode_step_rewards):.2f}]")
        print(f"  单步奖励均值: {np.mean(episode_step_rewards):.2f}")
        print(f"  累积奖励 (手动): {episode_total:.2f}")
        print(f"  累积奖励 (环境): {env_total_reward:.2f}")
    
    # 统计总体信息
    print("\n" + "=" * 60)
    print("总体统计:")
    print("=" * 60)
    
    # 单步奖励统计
    print(f"\n单步奖励统计:")
    print(f"  最小值: {min(step_rewards):.2f}")
    print(f"  最大值: {max(step_rewards):.2f}")
    print(f"  均值: {np.mean(step_rewards):.2f}")
    print(f"  中位数: {np.median(step_rewards):.2f}")
    print(f"  标准差: {np.std(step_rewards):.2f}")
    print(f"  25%分位数: {np.percentile(step_rewards, 25):.2f}")
    print(f"  75%分位数: {np.percentile(step_rewards, 75):.2f}")
    
    # Episode累积奖励统计
    print(f"\nEpisode累积奖励统计:")
    print(f"  最小值: {min(episode_rewards):.2f}")
    print(f"  最大值: {max(episode_rewards):.2f}")
    print(f"  均值: {np.mean(episode_rewards):.2f}")
    print(f"  中位数: {np.median(episode_rewards):.2f}")
    print(f"  标准差: {np.std(episode_rewards):.2f}")
    print(f"  25%分位数: {np.percentile(episode_rewards, 25):.2f}")
    print(f"  75%分位数: {np.percentile(episode_rewards, 75):.2f}")
    
    # Episode长度统计
    print(f"\nEpisode长度统计:")
    print(f"  最小值: {min(episode_lengths)}")
    print(f"  最大值: {max(episode_lengths)}")
    print(f"  均值: {np.mean(episode_lengths):.1f}")
    print(f"  中位数: {np.median(episode_lengths):.1f}")
    
    # 奖励范围分析
    print(f"\n奖励范围分析:")
    reward_range = max(episode_rewards) - min(episode_rewards)
    print(f"  Episode奖励范围: {reward_range:.2f}")
    print(f"  相对范围 (max/mean): {max(episode_rewards) / abs(np.mean(episode_rewards)):.2f}")
    
    # Value loss 评估
    print(f"\nValue Loss 评估:")
    mean_reward = np.mean(episode_rewards)
    std_reward = np.std(episode_rewards)
    print(f"  平均累积奖励: {mean_reward:.2f}")
    print(f"  奖励标准差: {std_reward:.2f}")
    print(f"  如果 value_loss = 107:")
    if mean_reward != 0:
        relative_error = 107 / abs(mean_reward) * 100
        print(f"    相对误差: {relative_error:.1f}%")
    print(f"  如果累积奖励范围是 [{min(episode_rewards):.0f}, {max(episode_rewards):.0f}]:")
    print(f"    value_loss 107 相当于 {107 / reward_range * 100:.1f}% 的奖励范围")
    
    return {
        'step_rewards': step_rewards,
        'episode_rewards': episode_rewards,
        'episode_lengths': episode_lengths
    }

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="检查奖励范围")
    parser.add_argument("--episodes", type=int, default=10, help="运行的episode数量")
    parser.add_argument("--random", action="store_true", help="使用随机策略")
    args = parser.parse_args()
    
    check_reward_range(num_episodes=args.episodes, use_random=args.random)


