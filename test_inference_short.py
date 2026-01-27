"""
简化的推理测试 - 只运行3个月，快速验证奖励明细功能
"""
import sys
from pathlib import Path
from stable_baselines3 import PPO
import numpy as np
from datetime import datetime

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from city_building_rl.envs.building_env_1117 import BuildingEnv1117
from city_building_rl.envs.action_mask_wrapper import ActionMaskWrapper
from city_building_rl.config.loader import load_config


def main():
    print("="*60)
    print("简化推理测试 - 验证奖励明细记录功能")
    print("="*60)
    
    # 模型路径
    model_path = "ppo_building_final.zip"
    
    # 输出目录
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = Path("test_inference_output") / f"test_{timestamp}"
    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"输出目录: {output_dir}")
    
    # 加载配置
    config_path = "city_building_rl/config/config.yaml"
    cfg = load_config(config_path)
    
    if cfg.env_1117 is None:
        raise ValueError("env_1117 config is required")
    
    # 加载模型
    print(f"\n加载模型: {model_path}")
    try:
        model = PPO.load(model_path)
        print("模型加载成功")
    except Exception as e:
        print(f"模型加载失败: {e}")
        return
    
    # 创建环境（推理模式）
    env = BuildingEnv1117(
        config_path=config_path,
        seed=42,
        mode="inference"
    )
    env = ActionMaskWrapper(env)
    
    # 重置环境
    obs, info = env.reset(options={"output_dir": str(output_dir)})
    
    # 限制只运行3个月（用于快速测试）
    max_months = 3
    target_months = cfg.env_1117.episode_months
    if target_months is None:
        target_months = 66  # 默认值
    
    print(f"\n开始推理（限制为{max_months}个月进行快速测试）...")
    print(f"目标月份数: {target_months}, 每月动作预算: {cfg.env_1117.monthly_action_budget}")
    
    total_reward = 0.0
    step_count = 0
    done = False
    
    while not done and env.unwrapped.current_month < max_months:
        # 获取动作掩码
        action_mask = env.get_action_mask()
        
        # 使用模型预测动作（确定性策略）
        action, _ = model.predict(obs, deterministic=True)
        
        # 执行动作
        obs, reward, terminated, truncated, info = env.step(action)
        
        total_reward += reward
        step_count += 1
        done = terminated or truncated
        
        # 显示进度
        if step_count % 5 == 0 or done:
            month = info.get("month", env.unwrapped.current_month)
            action_count = env.unwrapped.monthly_action_count
            budget = cfg.env_1117.monthly_action_budget
            print(f"Step {step_count:4d} | Month {month:2d} | Action {action_count}/{budget} | Reward: {reward:7.2f} | Total: {total_reward:8.2f}")
        
        if done:
            break
    
    # 强制输出所有动作和奖励明细（即使未完成完整episode）
    print(f"\n推理完成（运行了{env.unwrapped.current_month}个月）")
    print(f"总步数: {step_count}")
    print(f"总奖励: {total_reward:.2f}")
    
    # 输出所有月份的动作
    env.output_all_monthly_actions()
    
    # 输出所有奖励明细
    env.output_all_reward_details()
    
    # 检查输出文件
    print("\n" + "="*60)
    print("输出文件检查:")
    print("="*60)
    
    action_files = list(output_dir.glob("actions_month_*.txt"))
    reward_files = list(output_dir.glob("rewards_month_*.txt"))
    episode_end_file = output_dir / "rewards_episode_end.txt"
    
    print(f"\n动作文件数量: {len(action_files)}")
    print(f"奖励明细文件数量: {len(reward_files)}")
    print(f"Episode结束奖励文件: {'存在' if episode_end_file.exists() else '不存在'}")
    
    # 显示奖励明细文件内容示例
    if reward_files:
        print(f"\n奖励明细文件示例（第一个文件）:")
        first_reward_file = sorted(reward_files)[0]
        print(f"\n文件: {first_reward_file.name}")
        with open(first_reward_file, 'r', encoding='utf-8') as f:
            content = f.read()
            # 显示前30行
            all_lines = content.split('\n')
            lines = all_lines[:30]
            print('\n'.join(lines))
            if len(all_lines) > 30:
                print(f"\n... (共 {len(all_lines)} 行)")
    
    print("\n" + "="*60)
    print("测试完成！")
    print("="*60)
    print(f"输出目录: {output_dir}")


if __name__ == "__main__":
    main()

