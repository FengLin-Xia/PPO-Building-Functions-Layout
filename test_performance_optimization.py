"""
测试性能优化效果 - 验证推理模式速度是否恢复正常
"""
import time
import sys
from pathlib import Path
from stable_baselines3 import PPO

sys.path.insert(0, str(Path(__file__).parent))

from city_building_rl.envs.building_env_1117 import BuildingEnv1117
from city_building_rl.envs.action_mask_wrapper import ActionMaskWrapper
from city_building_rl.config.loader import load_config


def test_inference_speed():
    """测试推理速度"""
    print("="*60)
    print("测试推理模式性能优化效果")
    print("="*60)
    
    # 加载配置
    config_path = "city_building_rl/config/config.yaml"
    cfg = load_config(config_path)
    
    # 加载模型
    model_path = "ppo_building_final.zip"
    print(f"\n加载模型: {model_path}")
    try:
        model = PPO.load(model_path)
        print("✅ 模型加载成功")
    except Exception as e:
        print(f"❌ 模型加载失败: {e}")
        return
    
    # 创建推理环境
    env = BuildingEnv1117(
        config_path=config_path,
        seed=42,
        mode="inference"
    )
    env = ActionMaskWrapper(env)
    
    # 创建输出目录
    output_dir = Path("test_perf_output")
    output_dir.mkdir(exist_ok=True)
    
    # 重置环境
    obs, info = env.reset(options={"output_dir": str(output_dir)})
    
    print(f"\n开始推理测试（测试前3个月，约45步）...")
    print(f"每月动作预算: {cfg.env_1117.monthly_action_budget}")
    
    # 限制测试3个月
    max_months = 3
    total_reward = 0.0
    step_count = 0
    done = False
    
    # 记录时间
    start_time = time.time()
    reward_calc_time = 0.0
    
    while not done and env.unwrapped.current_month < max_months:
        step_start = time.time()
        
        # 获取动作掩码
        action_mask = env.get_action_mask()
        
        # 使用模型预测动作
        action, _ = model.predict(obs, deterministic=True)
        
        # 执行动作（这里会计算奖励）
        reward_calc_start = time.time()
        obs, reward, terminated, truncated, info = env.step(action)
        reward_calc_time += time.time() - reward_calc_start
        
        total_reward += reward
        step_count += 1
        done = terminated or truncated
        
        step_time = time.time() - step_start
        
        # 每10步显示一次进度
        if step_count % 10 == 0 or done:
            month = info.get("month", env.unwrapped.current_month)
            print(f"Step {step_count:3d} | Month {month:2d} | Reward: {reward:7.2f} | StepTime: {step_time*1000:.1f}ms")
        
        if done:
            break
    
    total_time = time.time() - start_time
    
    print("\n" + "="*60)
    print("性能测试结果")
    print("="*60)
    print(f"总步数: {step_count}")
    print(f"总奖励: {total_reward:.2f}")
    print(f"总耗时: {total_time:.2f}秒")
    print(f"平均每步: {total_time/step_count*1000:.1f}毫秒" if step_count > 0 else "N/A")
    print(f"奖励计算耗时: {reward_calc_time:.2f}秒 ({reward_calc_time/total_time*100:.1f}%)")
    print(f"其他操作耗时: {total_time-reward_calc_time:.2f}秒 ({(total_time-reward_calc_time)/total_time*100:.1f}%)")
    
    # 检查奖励明细是否记录
    print("\n" + "="*60)
    print("功能验证")
    print("="*60)
    reward_files = list(output_dir.glob("rewards_month_*.txt"))
    print(f"奖励明细文件数量: {len(reward_files)}")
    
    if reward_files:
        print("✅ 奖励明细记录功能正常")
        # 检查第一个文件
        first_file = sorted(reward_files)[0]
        with open(first_file, 'r', encoding='utf-8') as f:
            content = f.read()
            if "MainType=" in content and "main_function (" in content:
                print("✅ 主功能信息记录正常")
            else:
                print("❌ 主功能信息记录异常")
    else:
        print("❌ 未生成奖励明细文件")
    
    print("\n" + "="*60)
    print("优化验证")
    print("="*60)
    avg_step_time_ms = (total_time / step_count * 1000) if step_count > 0 else 0
    if avg_step_time_ms < 100:  # 如果平均每步小于100ms，认为速度正常
        print(f"✅ 推理速度正常（平均每步 {avg_step_time_ms:.1f}ms）")
    else:
        print(f"⚠️  推理速度较慢（平均每步 {avg_step_time_ms:.1f}ms）")
    
    print("\n测试完成！")


if __name__ == "__main__":
    test_inference_speed()








