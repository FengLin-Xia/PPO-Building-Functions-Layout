"""
验证奖励明细输出是否正确
检查输出文件是否包含所有必需的信息
"""
from pathlib import Path

def verify_reward_file(file_path: Path):
    """验证奖励明细文件"""
    print(f"\n检查文件: {file_path.name}")
    print("="*60)
    
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    lines = content.split('\n')
    
    # 检查必需的元素
    checks = {
        "月份标题": any("Month" in line and "Reward Details" in line for line in lines),
        "动作总数": any("Total Actions" in line for line in lines),
        "主功能类型信息": any("MainType=" in line for line in lines),
        "主功能ID信息": any("MainFuncID=" in line for line in lines),
        "功能名称": any("station" in line.lower() or "office" in line.lower() or "MainFunction" in line for line in lines),
        "奖励分解": any("Reward Breakdown" in line for line in lines),
        "主功能奖励标识": any("main_function (" in line for line in lines),
        "总奖励": any("total" in line.lower() and ":" in line for line in lines),
    }
    
    all_passed = True
    for check_name, passed in checks.items():
        status = "✅" if passed else "❌"
        print(f"{status} {check_name}")
        if not passed:
            all_passed = False
    
    if all_passed:
        print("\n✅ 所有检查通过！文件格式正确。")
    
    # 显示文件内容示例
    print(f"\n文件内容预览（前20行）:")
    print("-"*60)
    for i, line in enumerate(lines[:20], 1):
        print(f"{i:3d}: {line}")
    if len(lines) > 20:
        print(f"\n... (共 {len(lines)} 行)")
    
    return all_passed


def main():
    print("="*60)
    print("验证奖励明细输出文件")
    print("="*60)
    
    # 检查测试输出文件
    test_dir = Path("test_reward_output")
    
    if not test_dir.exists():
        print(f"❌ 测试输出目录不存在: {test_dir}")
        return
    
    reward_files = list(test_dir.glob("rewards_month_*.txt"))
    
    if not reward_files:
        print(f"❌ 未找到奖励明细文件")
        return
    
    print(f"\n找到 {len(reward_files)} 个奖励明细文件")
    
    # 验证每个文件
    all_passed = True
    for reward_file in sorted(reward_files):
        if not verify_reward_file(reward_file):
            all_passed = False
    
    print("\n" + "="*60)
    if all_passed:
        print("✅ 所有文件验证通过！")
    else:
        print("❌ 部分文件验证失败")
    print("="*60)
    
    # 显示完整示例
    if reward_files:
        print("\n完整文件示例:")
        print("="*60)
        first_file = sorted(reward_files)[0]
        with open(first_file, 'r', encoding='utf-8') as f:
            print(f.read())


if __name__ == "__main__":
    main()








