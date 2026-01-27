"""
LLM Actor-Reflection推理脚本

使用LLM Actor-Reflection方法运行推理并输出动作序列。

功能：
- 使用LLM Actor-Reflection方法运行episode
- 输出动作序列到文件（推理模式）
- 显示评估信息（总奖励、episode长度等）
- 与PPO模型对比
"""

import argparse
import os
from pathlib import Path
from datetime import datetime
from typing import Optional
import numpy as np

from city_building_rl.envs.building_env_1117 import BuildingEnv1117
from city_building_rl.envs.action_mask_wrapper import ActionMaskWrapper
from city_building_rl.config.loader import load_config

from llm_actor_reflection import (
    NewAPIClient,
    OpenAIClient,
    StateTranslator,
    Actor,
    Reflector,
    ActionValidator
)


def print_debug_info_when_no_valid_actions(env_unwrapped, step_count: int):
    """
    当检测到没有合法动作时，打印详细的调试信息
    
    Args:
        env_unwrapped: 解包后的环境实例
        step_count: 当前步数
    """
    print("\n" + "="*60)
    print(f"[DEBUG] Step {step_count}: 详细调试信息")
    print("="*60)
    
    # 1. 基本环境信息
    print(f"\n[环境状态]")
    print(f"  当前月份: {env_unwrapped.current_month}")
    print(f"  每月动作计数: {env_unwrapped.monthly_action_count}")
    print(f"  每月动作预算: {env_unwrapped.env_1117.monthly_action_budget}")
    print(f"  总月份数: {env_unwrapped.env_1117.episode_months}")
    
    # 2. 当前选中的 slot 信息
    print(f"\n[当前 Slot]")
    if env_unwrapped.current_selected_slot_id is None:
        print(f"  当前选中的 slot ID: None (没有可用 slot)")
    else:
        print(f"  当前选中的 slot ID: {env_unwrapped.current_selected_slot_id}")
        slot = env_unwrapped.slot_pool.get_slot_by_id(env_unwrapped.current_selected_slot_id)
        if slot:
            monthly_build = env_unwrapped.monthly_build_count.get(slot.id, 0)
            print(f"  Slot {slot.id}:")
            print(f"    - 坐标: ({slot.x:.1f}, {slot.y:.1f})")
            print(f"    - 高度: {slot.height}/{slot.max_height}")
            print(f"    - 主功能: {slot.main_type.value}")
            print(f"    - 加入月份: {slot.month}")
            print(f"    - 本月已建层数: {monthly_build}/2")
        else:
            print(f"  Slot {env_unwrapped.current_selected_slot_id} 不存在")
    
    # 3. 所有 slot 的状态
    print(f"\n[所有 Slot 状态]")
    all_slots = env_unwrapped.slot_pool.get_all_slots()
    print(f"  总 slot 数: {len(all_slots)}")
    
    # 获取当前月份及之前的可用 slot
    available_slots = env_unwrapped.slot_pool.get_available_slots_for_month(env_unwrapped.current_month)
    print(f"  当前月份可用 slot 数: {len(available_slots)}")
    
    if all_slots:
        for slot in sorted(all_slots, key=lambda s: s.id):
            monthly_build = env_unwrapped.monthly_build_count.get(slot.id, 0)
            is_available = slot in available_slots
            is_unbuilt = slot.height < slot.max_height
            can_build_this_month = monthly_build < 2
            
            status = []
            if not is_available:
                status.append("不可用")
            if not is_unbuilt:
                status.append("已建满")
            if not can_build_this_month:
                status.append("本月配额已满")
            
            status_str = ", ".join(status) if status else "可建"
            
            print(f"  Slot {slot.id} ({slot.main_type.value}):")
            print(f"    - 坐标: ({slot.x:.1f}, {slot.y:.1f})")
            print(f"    - 高度: {slot.height}/{slot.max_height} {'(已满)' if not is_unbuilt else ''}")
            print(f"    - 加入月份: {slot.month}")
            print(f"    - 本月已建: {monthly_build}/2 {'(配额已满)' if not can_build_this_month else ''}")
            print(f"    - 状态: {status_str}")
    
    # 4. Action mask 信息
    print(f"\n[Action Mask]")
    action_mask = env_unwrapped._get_action_mask()
    valid_actions = np.where(action_mask)[0]
    print(f"  合法动作数量: {len(valid_actions)}")
    if len(valid_actions) > 0:
        print(f"  合法动作: {valid_actions.tolist()}")
    else:
        print(f"  所有动作都非法")
        print(f"  Action mask: {action_mask}")
    
    # 5. 可能的原因分析
    print(f"\n[可能的原因]")
    if env_unwrapped.current_selected_slot_id is None:
        print(f"  ❌ 当前没有选中的 slot (current_selected_slot_id = None)")
        print(f"     可能原因:")
        print(f"     1. 所有 slot 本月都已建满 2 层（每月配额限制）")
        print(f"     2. 所有 slot 都已达到最大高度")
        print(f"     3. 没有可用的 slot")
    else:
        print(f"  ⚠️  有选中的 slot，但 action_mask 全为 False")
        print(f"     可能原因:")
        print(f"     1. Slot 选择逻辑有问题")
        print(f"     2. Action mask 生成逻辑有问题")
    
    # 检查是否所有 slot 都达到每月配额
    all_reached_monthly_limit = True
    for slot in available_slots:
        if slot.height < slot.max_height:  # 未建满
            monthly_build = env_unwrapped.monthly_build_count.get(slot.id, 0)
            if monthly_build < 2:  # 本月还可以建
                all_reached_monthly_limit = False
                break
    
    if all_reached_monthly_limit and len(available_slots) > 0:
        print(f"\n  ⚠️  所有未建满的 slot 本月都已达到配额（2层/月）")
        print(f"     应该等待月份切换，而不是立即结束 episode")
        print(f"     检查:")
        print(f"     - 本月动作计数: {env_unwrapped.monthly_action_count}/{env_unwrapped.env_1117.monthly_action_budget}")
        if env_unwrapped.monthly_action_count >= env_unwrapped.env_1117.monthly_action_budget:
            print(f"     - ✅ 本月动作预算已满，应该进入新月份")
        else:
            print(f"     - ❌ 本月动作预算未满，但所有 slot 配额已满")
            print(f"       这可能是一个问题：应该继续执行动作直到预算满")
    
    print("="*60 + "\n")


def main():
    parser = argparse.ArgumentParser(
        description="Run inference with LLM Actor-Reflection method"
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
        help="Output directory for action files (default: llm_output/llm_actor_<timestamp>)"
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Random seed for reproducibility"
    )
    parser.add_argument(
        "--llm-client-type",
        type=str,
        choices=["newapi", "openai"],
        default="openai",
        help="LLM client type: 'openai' (OpenAI API, default) or 'newapi' (New-API)"
    )
    parser.add_argument(
        "--llm-api-url",
        type=str,
        default=None,
        help="LLM API URL (default depends on client type: New-API uses http://localhost:3000/v1, OpenAI uses https://api.openai.com/v1)"
    )
    parser.add_argument(
        "--llm-api-key",
        type=str,
        default=None,
        help="LLM API Key (default: from OPENAI_API_KEY env for OpenAI, NEW_API_KEY for New-API)"
    )
    parser.add_argument(
        "--model",
        type=str,
        default="gpt-3.5-turbo",
        help="Model name to use (default: gpt-3.5-turbo)"
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=0.1,
        help="Temperature for LLM generation (default: 0.1)"
    )
    parser.add_argument(
        "--max-tokens",
        type=int,
        default=10,
        help="Max tokens for LLM generation (default: 10)"
    )
    parser.add_argument(
        "--no-reflection",
        action="store_true",
        help="Disable reflection (only use Actor, no Reflector)"
    )
    
    args = parser.parse_args()
    
    # ========= 1. 加载配置 =========
    cfg = load_config(args.config)
    
    if cfg.env_1117 is None:
        raise ValueError("env_1117 config is required for inference")
    
    # ========= 2. 创建输出目录 =========
    if args.output_dir:
        output_dir = Path(args.output_dir)
    else:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_dir = Path("llm_output") / f"llm_actor_{timestamp}"
    
    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"Output directory: {output_dir}")
    
    # ========= 3. 创建LLM客户端 =========
    llm_client_type = args.llm_client_type
    
    if llm_client_type == "openai":
        # 使用 OpenAI API (默认)
        llm_api_key = args.llm_api_key or os.getenv("OPENAI_API_KEY")
        llm_api_url = args.llm_api_url or os.getenv("OPENAI_API_BASE_URL", "https://api.openai.com/v1")
        
        if not llm_api_key:
            raise ValueError(
                "OpenAI API Key is required. Provide --llm-api-key or set OPENAI_API_KEY environment variable."
            )
        
        llm_client = OpenAIClient(api_key=llm_api_key, base_url=llm_api_url)
        print(f"Using OpenAI API: {llm_api_url}")
        
    else:
        # 使用 New-API
        llm_api_url = args.llm_api_url or os.getenv("NEW_API_BASE_URL", "http://localhost:3000/v1")
        llm_api_key = args.llm_api_key or os.getenv("NEW_API_KEY")
        
        if not llm_api_key:
            raise ValueError(
                "New-API Key is required. Provide --llm-api-key or set NEW_API_KEY environment variable."
            )
        
        llm_client = NewAPIClient(base_url=llm_api_url, api_key=llm_api_key)
        print(f"Using New-API: {llm_api_url}")
    
    print(f"Model: {args.model}")
    
    # ========= 4. 创建LLM组件 =========
    state_translator = StateTranslator(config=cfg)
    actor = Actor(
        llm_client=llm_client,
        model=args.model,
        max_tokens=args.max_tokens,
        temperature=args.temperature
    )
    reflector = None if args.no_reflection else Reflector(
        llm_client=llm_client,
        model=args.model,
        max_tokens=args.max_tokens,
        temperature=args.temperature
    )
    action_validator = ActionValidator()
    
    # ========= 5. 创建推理环境 =========
    env = BuildingEnv1117(
        config_path=args.config,
        seed=args.seed,
        mode="inference"
    )
    env = ActionMaskWrapper(env)
    
    # 获取解包后的环境引用（用于访问底层环境的属性）
    env_unwrapped = env.unwrapped if hasattr(env, 'unwrapped') else env
    
    # ========= 6. 运行推理 =========
    print("\n" + "="*60)
    print("Starting LLM Actor-Reflection inference...")
    if reflector is None:
        print("Reflection: DISABLED (Actor only)")
    else:
        print("Reflection: ENABLED (Actor + Reflector)")
    print("="*60)
    
    obs, info = env.reset(options={"output_dir": str(output_dir)})
    
    total_reward = 0.0
    step_count = 0
    done = False
    reward_rules = state_translator.get_reward_rules_summary()
    
    while not done:
        # 检查是否在等待新月份（如果action_mask全为False，可能是在等待）
        action_mask = env.get_action_mask()
        valid_actions = np.where(action_mask)[0]
        
        if len(valid_actions) == 0 and env_unwrapped.current_selected_slot_id is None:
            # 没有合法动作且没有选中的slot，可能是在等待新月份
            # 跳过LLM调用，直接使用占位动作，节省token
            print(f"[INFO] Step {step_count}: No valid actions (all slots quota full), "
                  f"skipping LLM calls and using placeholder action to continue")
            final_action = 0  # 占位动作，环境会自己处理
        else:
            # 正常流程：使用LLM生成动作
            # 获取当前状态描述
            state_description = state_translator.translate(env)
            
            # Actor生成初始动作
            actor_action = actor.generate_action(state_description, reward_rules)
            
            if actor_action is None:
                print(f"[Step {step_count}] Actor failed to generate action, using fallback")
                action_mask = env.get_action_mask()
                
                # 调试信息
                valid_actions = np.where(action_mask)[0]
                print(f"[DEBUG] Action mask has {len(valid_actions)} valid actions: {valid_actions}")
                if env_unwrapped.current_selected_slot_id:
                    slot = env_unwrapped.slot_pool.get_slot_by_id(env_unwrapped.current_selected_slot_id)
                    if slot:
                        print(f"[DEBUG] Current slot {slot.id}: height={slot.height}/{slot.max_height}")
                
                if len(valid_actions) == 0:
                    print_debug_info_when_no_valid_actions(env_unwrapped, step_count)
                    print(f"[Step {step_count}] No valid actions available, using placeholder action to continue")
                    final_action = 0  # 占位动作，环境会自己处理
                else:
                    final_action = action_validator.get_first_valid_action(action_mask)
                    if final_action is None:
                        print(f"[Step {step_count}] Failed to get valid action, using placeholder action to continue")
                        final_action = 0  # 占位动作，环境会自己处理
            else:
                # Reflector评估和改进（如果启用）
                if reflector is not None:
                    # 计算多样性检查信息
                    diversity_info = state_translator.get_diversity_check_info(
                        env=env,
                        slot_id=env_unwrapped.current_selected_slot_id,
                        proposed_action=actor_action
                    )
                    
                    final_action = reflector.reflect_and_decide(
                        state_description=state_description,
                        reward_rules=reward_rules,
                        actor_action=actor_action,
                        diversity_info=diversity_info
                    )
                else:
                    final_action = actor_action
                
                # 验证动作
                action_mask = env.get_action_mask()
                
                # 调试：检查action_mask是否有合法动作
                valid_actions = np.where(action_mask)[0]
                if len(valid_actions) == 0:
                    print_debug_info_when_no_valid_actions(env_unwrapped, step_count)
                    print(f"[INFO] Step {step_count}: No valid actions in action_mask, using placeholder action to continue")
                    final_action = 0  # 占位动作，环境会自己处理
                else:
                    try:
                        final_action = action_validator.validate(
                            llm_action_output=str(final_action),
                            action_mask=action_mask,
                            fallback_to_first_valid=True
                        )
                    except ValueError as e:
                        if "No valid actions available" in str(e):
                            print_debug_info_when_no_valid_actions(env_unwrapped, step_count)
                            print(f"[INFO] Step {step_count}: {e}, using placeholder action to continue")
                            final_action = 0  # 占位动作，环境会自己处理
                        else:
                            raise
        
        # 执行动作
        obs, reward, terminated, truncated, info = env.step(final_action)
        
        total_reward += reward
        step_count += 1
        done = terminated or truncated
        
        # 检查是否在等待新月份
        if info.get("waiting_for_new_month", False):
            month = info.get("month", env_unwrapped.current_month)
            action_count = env_unwrapped.monthly_action_count
            budget = env_unwrapped.env_1117.monthly_action_budget
            print(
                f"[INFO] Step {step_count}: Waiting for new month - "
                f"Month {month}, Action {action_count}/{budget}, "
                f"all slots quota full. Continuing to consume action budget..."
            )
        
        # 显示进度
        if step_count % 10 == 0 or done:
            month = info.get("month", env_unwrapped.current_month)
            action_count = env_unwrapped.monthly_action_count
            budget = env_unwrapped.env_1117.monthly_action_budget
            print(
                f"Step {step_count:4d} | Month {month:2d} | "
                f"Action {action_count}/{budget} | "
                f"Reward: {reward:7.2f} | Total: {total_reward:8.2f}"
            )
    
    # ========= 7. 输出最终结果 =========
    print("\n" + "="*60)
    print("Inference completed!")
    print("="*60)
    print(f"Total steps: {step_count}")
    env_total_reward = env.unwrapped.total_reward
    print(f"Total reward (manual): {total_reward:.2f}")
    print(f"Total reward (from env): {env_total_reward:.2f}")
    print(f"Final month: {env_unwrapped.current_month}")
    print(f"Output directory: {output_dir}")
    
    # 确保所有月份的动作都已输出（使用解包后的环境）
    env_unwrapped.output_all_monthly_actions()
    env_unwrapped.output_all_reward_details()
    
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
    
    # ========= 8. 保存推理摘要 =========
    summary_file = output_dir / "inference_summary.txt"
    with open(summary_file, 'w', encoding='utf-8') as f:
        f.write("LLM Actor-Reflection Inference Summary\n")
        f.write("="*60 + "\n")
        f.write(f"Method: LLM Actor-Reflection\n")
        f.write(f"Reflection: {'Enabled' if reflector is not None else 'Disabled'}\n")
        f.write(f"Config: {args.config or 'default'}\n")
        f.write(f"Seed: {args.seed or 'None'}\n")
        f.write(f"LLM API URL: {llm_api_url}\n")
        f.write(f"Model: {args.model}\n")
        f.write(f"Temperature: {args.temperature}\n")
        f.write(f"Total steps: {step_count}\n")
        f.write(f"Total reward (manual): {total_reward:.2f}\n")
        f.write(f"Total reward (from env): {env_total_reward:.2f}\n")
        f.write(f"Final month: {env_unwrapped.current_month}\n")
        f.write(f"Action files: {len(action_files)}\n")
        f.write(f"Reward detail files: {len(reward_files)}\n")
    
    print(f"\nSummary saved to: {summary_file}")
    print("\n[OK] LLM Actor-Reflection inference completed successfully!")


if __name__ == "__main__":
    main()

