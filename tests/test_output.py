"""
测试月度动作输出功能
"""
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from city_building_rl.envs.building_env_1117 import BuildingEnv1117

def main():
    print("="*60)
    print("测试月度动作输出功能")
    print("="*60)
    
    # 创建环境（会自动从配置文件加载并检测）
    env = BuildingEnv1117(seed=42)
    
    # 重置环境（会自动创建actions_output目录）
    state = env.reset()
    
    # 初始化第一个月的slot
    env._start_new_month()
    
    print(f"\n配置信息:")
    print(f"  Episode月数: {env.env_1117.episode_months}")
    print(f"  每月动作预算: {env.env_1117.monthly_action_budget}")
    print(f"  每月新增slot: {env.env_1117.slots_per_month}")
    print(f"  输出目录: {env.output_dir}")
    print(f"  当前月份: {env.current_month}")
    print(f"  当前可用slot数: {len(env.slot_pool.get_available_slots())}")
    
    print(f"\n开始运行episode（只运行前3个月作为测试）...")
    
    # 运行前3个月作为测试
    done = False
    step_count = 0
    max_steps = env.env_1117.monthly_action_budget * 3  # 只运行3个月
    
    while not done and step_count < max_steps:
        legal_actions = env.get_legal_actions()
        if not legal_actions:
            print("没有合法动作了")
            break
        
        # 选择第一个合法动作
        action = legal_actions[0]
        state, reward, done, info = env.step(action)
        step_count += 1
        
        if step_count % env.env_1117.monthly_action_budget == 0:
            print(f"  完成 {step_count // env.env_1117.monthly_action_budget} 个月的动作")
    
    # 手动输出所有月份的动作
    print(f"\n输出所有月份的动作...")
    all_actions = env.output_all_monthly_actions()
    
    # 检查输出文件
    output_dir = env.output_dir
    if output_dir and output_dir.exists():
        print(f"\n检查输出目录: {output_dir}")
        output_files = sorted(output_dir.glob("actions_month_*.txt"))
        print(f"  找到 {len(output_files)} 个输出文件")
        
        if output_files:
            print(f"\n前3个输出文件预览:")
            for i, file_path in enumerate(output_files[:3]):
                print(f"\n  {file_path.name}:")
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read().strip()
                    # 只显示前100个字符
                    if len(content) > 100:
                        print(f"    {content[:100]}...")
                    else:
                        print(f"    {content}")
    else:
        print(f"\n警告: 输出目录不存在: {output_dir}")
    
    print(f"\n测试完成!")

if __name__ == "__main__":
    main()

