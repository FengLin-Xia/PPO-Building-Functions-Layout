"""
检查最新的推理输出目录，验证奖励明细文件
"""
from pathlib import Path
from datetime import datetime

def find_latest_inference_output():
    """查找最新的推理输出目录"""
    inference_dir = Path("inference_output")
    if not inference_dir.exists():
        print("❌ inference_output 目录不存在")
        return None
    
    # 查找所有以ppo_building_final开头的目录
    dirs = [d for d in inference_dir.iterdir() if d.is_dir() and d.name.startswith("ppo_building_final")]
    
    if not dirs:
        print("❌ 未找到推理输出目录")
        return None
    
    # 按修改时间排序，获取最新的
    latest_dir = max(dirs, key=lambda d: d.stat().st_mtime)
    return latest_dir

def check_reward_files(output_dir: Path):
    """检查奖励明细文件"""
    print(f"\n检查输出目录: {output_dir.name}")
    print("="*60)
    
    # 查找奖励明细文件
    reward_files = list(output_dir.glob("rewards_month_*.txt"))
    episode_end_file = output_dir / "rewards_episode_end.txt"
    
    print(f"\n奖励明细文件数量: {len(reward_files)}")
    print(f"Episode结束奖励文件: {'✅ 存在' if episode_end_file.exists() else '❌ 不存在'}")
    
    if reward_files:
        print(f"\n奖励明细文件列表:")
        for f in sorted(reward_files)[:5]:  # 只显示前5个
            print(f"  - {f.name}")
        if len(reward_files) > 5:
            print(f"  ... 还有 {len(reward_files) - 5} 个文件")
        
        # 检查第一个文件的内容
        first_file = sorted(reward_files)[0]
        print(f"\n查看第一个奖励明细文件内容: {first_file.name}")
        print("-"*60)
        with open(first_file, 'r', encoding='utf-8') as f:
            content = f.read()
            lines = content.split('\n')
            # 显示前25行
            for i, line in enumerate(lines[:25], 1):
                print(f"{i:3d}: {line}")
            if len(lines) > 25:
                print(f"\n... (共 {len(lines)} 行)")
        
        # 验证主功能信息
        print("\n" + "="*60)
        print("验证主功能信息:")
        print("="*60)
        
        checks = {
            "主功能类型 (MainType=)": "MainType=" in content,
            "主功能ID (MainFuncID=)": "MainFuncID=" in content,
            "功能名称 (station/office等)": any(x in content.lower() for x in ["station", "office", "mainfunction"]),
            "主功能奖励标识 (main_function ())": "main_function (" in content,
        }
        
        all_passed = True
        for check_name, passed in checks.items():
            status = "✅" if passed else "❌"
            print(f"{status} {check_name}")
            if not passed:
                all_passed = False
        
        if all_passed:
            print("\n✅ 所有检查通过！主功能信息记录正确。")
        else:
            print("\n❌ 部分检查失败。")
    
    # 检查episode结束奖励文件
    if episode_end_file.exists():
        print(f"\n查看Episode结束奖励文件:")
        print("-"*60)
        with open(episode_end_file, 'r', encoding='utf-8') as f:
            content = f.read()
            print(content)
    else:
        print("\n⚠️  Episode结束奖励文件不存在（可能推理还未完成）")
    
    return len(reward_files), episode_end_file.exists()

def main():
    print("="*60)
    print("检查最新推理输出 - 验证奖励明细记录")
    print("="*60)
    
    latest_dir = find_latest_inference_output()
    
    if latest_dir is None:
        print("\n❌ 未找到推理输出目录")
        return
    
    print(f"\n最新输出目录: {latest_dir.name}")
    print(f"修改时间: {datetime.fromtimestamp(latest_dir.stat().st_mtime)}")
    
    # 检查奖励文件
    reward_count, has_episode_end = check_reward_files(latest_dir)
    
    print("\n" + "="*60)
    print("检查完成")
    print("="*60)
    print(f"奖励明细文件: {reward_count} 个")
    print(f"Episode结束文件: {'是' if has_episode_end else '否'}")
    
    if reward_count == 0:
        print("\n⚠️  未找到奖励明细文件，可能原因：")
        print("  1. 推理还在运行中")
        print("  2. 推理使用的是旧版本代码（未包含奖励明细功能）")
        print("  3. 推理过程中出现错误")

if __name__ == "__main__":
    main()








