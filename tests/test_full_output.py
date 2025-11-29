"""
测试完整episode的月度动作输出功能
验证所有月份的文件都能正常输出
"""
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from city_building_rl.envs.building_env_1117 import BuildingEnv1117

def main():
    print("="*60)
    print("测试完整episode的月度动作输出功能")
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
    
    print(f"\n开始运行完整episode...")
    print(f"（这将运行 {env.env_1117.episode_months} 个月，每月 {env.env_1117.monthly_action_budget} 个动作）")
    
    # 运行完整episode
    done = False
    step_count = 0
    total_steps = env.env_1117.episode_months * env.env_1117.monthly_action_budget
    
    while not done:
        legal_actions = env.get_legal_actions()
        if not legal_actions:
            print(f"\n没有合法动作了（已执行 {step_count} 步）")
            break
        
        # 选择第一个合法动作
        action = legal_actions[0]
        state, reward, done, info = env.step(action)
        step_count += 1
        
        # 每完成一个月打印进度
        if step_count % env.env_1117.monthly_action_budget == 0:
            month = step_count // env.env_1117.monthly_action_budget
            print(f"  完成第 {month} 个月 ({step_count}/{total_steps} 步)")
        
        if done:
            print(f"\nEpisode结束（已执行 {step_count} 步）")
            break
    
    # 手动输出最后一个月的动作（如果有）
    print(f"\n输出所有月份的动作...")
    all_actions = env.output_all_monthly_actions()
    
    # 检查输出文件
    output_dir = env.output_dir
    if output_dir and output_dir.exists():
        print(f"\n检查输出目录: {output_dir}")
        output_files = sorted(output_dir.glob("actions_month_*.txt"))
        print(f"  找到 {len(output_files)} 个输出文件")
        
        # 验证文件完整性
        expected_months = set(range(1, env.env_1117.episode_months + 1))
        actual_months = set()
        
        for file_path in output_files:
            # 从文件名提取月份号
            month_str = file_path.stem.replace("actions_month_", "")
            try:
                month = int(month_str)
                actual_months.add(month)
            except ValueError:
                continue
        
        missing_months = expected_months - actual_months
        extra_months = actual_months - expected_months
        
        if missing_months:
            print(f"\n⚠️  缺少月份文件: {sorted(missing_months)}")
        if extra_months:
            print(f"\n⚠️  多余的月份文件: {sorted(extra_months)}")
        if not missing_months and not extra_months:
            print(f"\n✅ 所有月份文件都已生成（共 {len(output_files)} 个文件）")
        
        # 检查文件内容
        print(f"\n检查文件内容格式...")
        all_valid = True
        for file_path in output_files[:5]:  # 只检查前5个文件
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read().strip()
                    if not content:
                        print(f"  ⚠️  {file_path.name}: 文件为空")
                        all_valid = False
                    else:
                        # 检查格式：应该包含 a(x,y,z)b 格式
                        import re
                        pattern = r'\d+\([\d.]+,[\d.]+,[\d.]+\)[\d.]+'
                        matches = re.findall(pattern, content)
                        if matches:
                            print(f"  ✅ {file_path.name}: 格式正确，包含 {len(matches)} 个动作")
                        else:
                            print(f"  ⚠️  {file_path.name}: 格式可能不正确")
                            all_valid = False
            except Exception as e:
                print(f"  ❌ {file_path.name}: 读取失败 - {e}")
                all_valid = False
        
        if len(output_files) > 5:
            print(f"  ... 还有 {len(output_files) - 5} 个文件未检查")
        
        # 显示一些示例文件内容
        if output_files:
            print(f"\n示例文件内容（前3个文件）:")
            for i, file_path in enumerate(output_files[:3]):
                print(f"\n  {file_path.name}:")
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read().strip()
                    # 显示完整内容（如果不太长）或前150个字符
                    if len(content) <= 200:
                        print(f"    {content}")
                    else:
                        print(f"    {content[:150]}...")
    else:
        print(f"\n❌ 输出目录不存在: {output_dir}")
    
    print(f"\n测试完成!")

if __name__ == "__main__":
    main()

