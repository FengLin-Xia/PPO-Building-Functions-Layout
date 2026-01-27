# inference_ppo.py
"""
PPO模型推理脚本 - 使用训练好的模型进行推理并输出动作序列

功能：
- 加载训练好的PPO模型
- 使用确定性策略运行episode
- 输出动作序列到文件（推理模式）
- 显示评估信息（总奖励、episode长度等）
"""

from stable_baselines3 import PPO
import numpy as np
import argparse
from pathlib import Path
from datetime import datetime

from city_building_rl.envs.building_env_1117 import BuildingEnv1117
from city_building_rl.envs.action_mask_wrapper import ActionMaskWrapper
from city_building_rl.config.loader import load_config


def main():
    parser = argparse.ArgumentParser(description="Run inference with trained PPO model")
    parser.add_argument(
        "--model",
        type=str,
        required=True,
        help="Path to trained model file (e.g., ppo_building_final.zip)"
    )
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="Path to config file (default: use default config.yaml)"
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=None,
        help="Output directory for action files (default: inference_output/<model_name>_<timestamp>)"
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Random seed for reproducibility"
    )
    parser.add_argument(
        "--deterministic",
        action="store_true",
        default=True,
        help="Use deterministic policy (default: True)"
    )
    parser.add_argument(
        "--render",
        action="store_true",
        help="Render environment during inference"
    )
    
    args = parser.parse_args()
    
    # ========= 1. 加载配置 =========
    cfg = load_config(args.config)
    
    if cfg.env_1117 is None:
        raise ValueError("env_1117 config is required for inference")
    
    # ========= 2. 加载模型 =========
    print(f"Loading model from: {args.model}")
    try:
        model = PPO.load(args.model)
        print(f"Model loaded successfully")
    except Exception as e:
        print(f"Error loading model: {e}")
        return
    
    # ========= 3. 创建推理环境 =========
    # 设置输出目录
    if args.output_dir:
        output_dir = Path(args.output_dir)
    else:
        # 默认输出目录：inference_output/<model_name>_<timestamp>
        model_name = Path(args.model).stem
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_dir = Path("inference_output") / f"{model_name}_{timestamp}"
    
    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"Output directory: {output_dir}")
    
    # 创建推理模式的环境
    env = BuildingEnv1117(
        config_path=args.config,
        seed=args.seed,
        mode="inference"  # 推理模式，会输出动作文件
    )
    # 添加动作掩码包装器（自动过滤非法动作）
    env = ActionMaskWrapper(env)
    
    # ========= 4. 运行推理 =========
    print("\n" + "="*60)
    print("Starting inference...")
    print("="*60)
    
    obs, info = env.reset(options={"output_dir": str(output_dir)})
    
    total_reward = 0.0
    step_count = 0
    done = False
    
    if args.render:
        env.render()
    
    while not done:
        # 获取动作掩码（如果可用）
        action_mask = env.get_action_mask()
        
        # 使用模型预测动作（确定性策略）
        # 注意：ActionMaskWrapper会自动处理非法动作，所以这里可以直接使用模型的输出
        action, _ = model.predict(obs, deterministic=args.deterministic)
        
        # 执行动作（ActionMaskWrapper会自动映射非法动作到合法动作）
        obs, reward, terminated, truncated, info = env.step(action)
        
        total_reward += reward
        step_count += 1
        done = terminated or truncated
        
        # 显示进度
        if step_count % 10 == 0 or done:
            month = info.get("month", env.unwrapped.current_month)  # 优先从info获取，否则从env获取
            action_count = env.monthly_action_count
            budget = env.env_1117.monthly_action_budget
            print(f"Step {step_count:4d} | Month {month:2d} | Action {action_count}/{budget} | Reward: {reward:7.2f} | Total: {total_reward:8.2f}")
        
        if args.render and step_count % 50 == 0:
            env.render()
    
    # ========= 5. 输出最终结果 =========
    print("\n" + "="*60)
    print("Inference completed!")
    print("="*60)
    print(f"Total steps: {step_count}")
    # 使用环境内部的total_reward，确保与训练时一致
    # 环境内部的total_reward已经包含了所有step奖励和episode结束奖励
    env_total_reward = env.unwrapped.total_reward
    print(f"Total reward (manual): {total_reward:.2f}")
    print(f"Total reward (from env): {env_total_reward:.2f}")
    print(f"Final month: {env.unwrapped.current_month}")
    print(f"Output directory: {output_dir}")
    
    # 使用环境内部的total_reward作为最终结果（与训练时一致）
    final_total_reward = env_total_reward
    
    # 确保所有月份的动作都已输出
    env.output_all_monthly_actions()
    
    # 输出所有奖励明细
    env.output_all_reward_details()
    
    # 统计输出文件
    action_files = list(output_dir.glob("actions_month_*.txt"))
    reward_files = list(output_dir.glob("rewards_month_*.txt"))
    episode_end_file = output_dir / "rewards_episode_end.txt"
    
    print(f"\nGenerated {len(action_files)} action files:")
    for f in sorted(action_files):
        print(f"  - {f.name}")
    
    if reward_files or episode_end_file.exists():
        print(f"\nGenerated {len(reward_files)} reward detail files:")
        for f in sorted(reward_files):
            print(f"  - {f.name}")
        if episode_end_file.exists():
            print(f"  - {episode_end_file.name}")
    
    # ========= 6. 保存推理摘要 =========
    summary_file = output_dir / "inference_summary.txt"
    with open(summary_file, 'w', encoding='utf-8') as f:
        f.write("Inference Summary\n")
        f.write("="*60 + "\n")
        f.write(f"Model: {args.model}\n")
        f.write(f"Config: {args.config or 'default'}\n")
        f.write(f"Seed: {args.seed or 'None'}\n")
        f.write(f"Deterministic: {args.deterministic}\n")
        f.write(f"Total steps: {step_count}\n")
        f.write(f"Total reward (manual): {total_reward:.2f}\n")
        f.write(f"Total reward (from env): {env_total_reward:.2f}\n")
        f.write(f"Final month: {env.unwrapped.current_month}\n")
        f.write(f"Action files: {len(action_files)}\n")
        f.write(f"Reward detail files: {len(reward_files)}\n")
    
    print(f"\nSummary saved to: {summary_file}")
    print("\n[OK] Inference completed successfully!")


if __name__ == "__main__":
    main()

