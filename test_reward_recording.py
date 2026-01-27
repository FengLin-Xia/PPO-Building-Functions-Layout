"""
快速测试奖励明细记录功能
只运行少量steps，验证奖励明细记录是否正常工作
"""
import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from city_building_rl.envs.building_env_1117 import BuildingEnv1117
from city_building_rl.config.loader import load_config
import numpy as np


def main():
    print("="*60)
    print("测试奖励明细记录功能")
    print("="*60)
    
    # 创建输出目录
    output_dir = Path("test_reward_output")
    output_dir.mkdir(exist_ok=True)
    print(f"输出目录: {output_dir}")
    
    # 创建推理模式环境
    config_path = "city_building_rl/config/config.yaml"
    env = BuildingEnv1117(
        config_path=config_path,
        seed=42,
        mode="inference"
    )
    
    # 重置环境
    obs, info = env.reset(options={"output_dir": str(output_dir)})
    
    print(f"\n开始测试，运行10个steps...")
    print(f"当前月份: {env.unwrapped.current_month}")
    
    total_reward = 0.0
    step_count = 0
    max_steps = 10  # 只运行10个steps进行快速测试
    
    while step_count < max_steps:
        # 随机动作
        action = env.action_space.sample()
        
        obs, reward, terminated, truncated, info = env.step(action)
        total_reward += reward
        step_count += 1
        
        month = info.get("month", env.unwrapped.current_month)
        print(f"Step {step_count:3d} | Month {month:2d} | Reward: {reward:7.2f} | Total: {total_reward:8.2f}")
        
        if terminated or truncated:
            print("Episode ended early")
            break
    
    print(f"\n测试完成！")
    print(f"总步数: {step_count}")
    print(f"总奖励: {total_reward:.2f}")
    print(f"当前月份: {env.unwrapped.current_month}")
    
    # 检查奖励明细记录
    print(f"\n检查奖励明细记录...")
    print(f"月度奖励明细记录数量: {len(env.monthly_reward_details)}")
    for month in sorted(env.monthly_reward_details.keys()):
        count = len(env.monthly_reward_details[month])
        print(f"  Month {month}: {count} 个动作记录")
        # 显示第一个动作的奖励明细
        if env.monthly_reward_details[month]:
            first_action = env.monthly_reward_details[month][0]
            print(f"    第一个动作奖励明细: {first_action['rewards']}")
    
    # 输出奖励明细文件
    print(f"\n输出奖励明细文件...")
    env.output_all_reward_details()
    
    # 检查输出文件
    reward_files = list(output_dir.glob("rewards_month_*.txt"))
    print(f"\n生成的奖励明细文件:")
    for f in sorted(reward_files):
        print(f"  - {f.name}")
        # 显示文件前几行
        with open(f, 'r', encoding='utf-8') as file:
            lines = file.readlines()[:10]
            print(f"    前10行预览:")
            for line in lines:
                print(f"      {line.rstrip()}")
    
    if env.episode_end_reward_details:
        episode_end_file = output_dir / "rewards_episode_end.txt"
        if episode_end_file.exists():
            print(f"\nEpisode结束奖励明细文件:")
            print(f"  - {episode_end_file.name}")
            with open(episode_end_file, 'r', encoding='utf-8') as file:
                content = file.read()
                print(f"    内容:\n{content}")
    
    print("\n" + "="*60)
    print("测试完成！")
    print("="*60)


if __name__ == "__main__":
    main()








