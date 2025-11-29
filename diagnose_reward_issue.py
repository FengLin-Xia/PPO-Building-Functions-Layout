"""
诊断奖励计算问题
分析为什么训练奖励是-300,000+
"""
import numpy as np
from city_building_rl.envs.building_env_1117 import BuildingEnv1117
from city_building_rl.config.loader import load_config

def analyze_episode_reward():
    """运行一个episode并详细分析奖励"""
    print("=" * 80)
    print("奖励诊断分析")
    print("=" * 80)
    
    # 创建环境
    env = BuildingEnv1117(mode="training")
    obs = env.reset()
    
    # 统计信息
    step_rewards = []
    step_info = []
    total_step_reward = 0.0
    episode_end_reward = 0.0
    action_failures = 0
    invalid_actions = 0
    no_slot_penalties = 0
    
    step_count = 0
    done = False
    
    print("\n开始运行episode...")
    print("-" * 80)
    
    while not done and step_count < 2000:  # 安全上限
        # 随机动作
        action = env.action_space.sample()
        
        obs, reward, terminated, truncated, info = env.step(action)
        done = terminated or truncated
        
        step_count += 1
        step_rewards.append(reward)
        total_step_reward += reward
        
        # 记录详细信息
        step_detail = {
            'step': step_count,
            'reward': reward,
            'month': info.get('month', -1),
            'success': info.get('success', None),
            'error': info.get('error', None),
            'waiting_for_new_month': info.get('waiting_for_new_month', False),
        }
        step_info.append(step_detail)
        
        # 统计失败
        if not info.get('success', True):
            if info.get('validation_failed', False):
                invalid_actions += 1
            else:
                action_failures += 1
        
        if info.get('waiting_for_new_month', False):
            no_slot_penalties += 1
        
        # 每100步打印一次
        if step_count % 100 == 0:
            print(f"Step {step_count}: 累计奖励={total_step_reward:.2f}, "
                  f"平均奖励={np.mean(step_rewards[-100:]):.2f}, "
                  f"失败次数={action_failures + invalid_actions}")
    
    # Episode结束时的奖励
    if done:
        final_state = env.get_state()
        episode_end_reward = env.reward_engine.compute_episode_reward(final_state)
        print(f"\nEpisode结束奖励: {episode_end_reward:.2f}")
    
    # 打印详细统计
    print("\n" + "=" * 80)
    print("详细统计")
    print("=" * 80)
    print(f"总步数: {step_count}")
    print(f"Step奖励总和: {total_step_reward:.2f}")
    print(f"Episode结束奖励: {episode_end_reward:.2f}")
    print(f"总奖励: {total_step_reward + episode_end_reward:.2f}")
    print(f"\n奖励统计:")
    print(f"  平均每步奖励: {np.mean(step_rewards):.2f}")
    print(f"  奖励标准差: {np.std(step_rewards):.2f}")
    print(f"  最小奖励: {np.min(step_rewards):.2f}")
    print(f"  最大奖励: {np.max(step_rewards):.2f}")
    print(f"  正奖励步数: {sum(1 for r in step_rewards if r > 0)}")
    print(f"  负奖励步数: {sum(1 for r in step_rewards if r < 0)}")
    print(f"  零奖励步数: {sum(1 for r in step_rewards if r == 0)}")
    
    print(f"\n动作统计:")
    print(f"  动作失败次数: {action_failures}")
    print(f"  无效动作次数: {invalid_actions}")
    print(f"  无slot惩罚次数: {no_slot_penalties}")
    
    # 分析episode结束奖励的组成部分
    if done:
        final_state = env.get_state()
        print(f"\nEpisode结束奖励分析:")
        print(f"  建筑数量: {len(final_state.buildings)}")
        
        # 主功能占比惩罚
        from city_building_rl.reward.rules import MainFunctionRatioRule
        from city_building_rl.config.loader import load_config
        cfg = load_config()
        main_rule = MainFunctionRatioRule(cfg)
        main_penalty = main_rule.on_episode_end(final_state)
        print(f"  主功能占比惩罚: {main_penalty:.2f}")
        
        # 办公连续段奖励
        from city_building_rl.reward.rules import OfficeRule
        office_rule = OfficeRule(cfg)
        office_reward = office_rule.on_episode_end(final_state)
        print(f"  办公连续段奖励: {office_reward:.2f}")
        
        # 车站对齐奖励
        from city_building_rl.reward.rules import StationRule
        station_rule = StationRule(cfg)
        station_reward = station_rule.on_episode_end(final_state)
        print(f"  车站对齐奖励: {station_reward:.2f}")
        
        # 分析每个建筑的主功能占比
        print(f"\n各建筑主功能占比:")
        from city_building_rl.core.types import is_main_function_id
        for i, b in enumerate(final_state.buildings[:10]):  # 只显示前10个
            if hasattr(b, 'layers'):
                total_floors = len(b.layers)
                if total_floors > 0:
                    main_type_ids = cfg.main_types[b.main_type.value].ids
                    main_count = sum(
                        1
                        for func_id in b.layers.values()
                        if is_main_function_id(func_id) and func_id in main_type_ids
                    )
                    ratio = main_count / total_floors
                    print(f"  建筑{i} (类型={b.main_type.value}): {main_count}/{total_floors} = {ratio:.2%} "
                          f"{'(惩罚)' if ratio < 0.5 else ''}")
    
    # 显示前20步和后20步的详细奖励
    print(f"\n前20步奖励详情:")
    for detail in step_info[:20]:
        print(f"  Step {detail['step']}: reward={detail['reward']:.2f}, "
              f"month={detail['month']}, success={detail['success']}, "
              f"error={detail.get('error', 'None')[:50] if detail.get('error') else 'None'}")
    
    if len(step_info) > 20:
        print(f"\n后20步奖励详情:")
        for detail in step_info[-20:]:
            print(f"  Step {detail['step']}: reward={detail['reward']:.2f}, "
                  f"month={detail['month']}, success={detail['success']}, "
                  f"error={detail.get('error', 'None')[:50] if detail.get('error') else 'None'}")

if __name__ == "__main__":
    analyze_episode_reward()


