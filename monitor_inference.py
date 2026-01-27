"""
监控推理运行状态，检查最新的输出目录和文件
"""
import time
from pathlib import Path
from datetime import datetime

def monitor_inference():
    """监控推理运行状态"""
    print("="*60)
    print("监控推理运行状态")
    print("="*60)
    
    inference_dir = Path("inference_output")
    if not inference_dir.exists():
        print("❌ inference_output 目录不存在")
        return
    
    # 获取当前时间
    start_time = datetime.now()
    
    print(f"\n开始监控时间: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print("等待推理开始...\n")
    
    # 获取初始的最新目录
    initial_dirs = list(inference_dir.glob("ppo_building_final_*"))
    initial_latest = max(initial_dirs, key=lambda d: d.stat().st_mtime) if initial_dirs else None
    initial_time = initial_latest.stat().st_mtime if initial_latest else 0
    
    check_count = 0
    while True:
        check_count += 1
        time.sleep(5)  # 每5秒检查一次
        
        # 检查是否有新目录或文件更新
        current_dirs = list(inference_dir.glob("ppo_building_final_*"))
        
        if current_dirs:
            latest_dir = max(current_dirs, key=lambda d: d.stat().st_mtime)
            latest_time = latest_dir.stat().st_mtime
            
            # 检查是否有新目录或文件更新
            if latest_time > initial_time or (latest_dir != initial_latest if initial_latest else True):
                elapsed = time.time() - start_time.timestamp()
                
                # 统计文件数量
                action_files = list(latest_dir.glob("actions_month_*.txt"))
                reward_files = list(latest_dir.glob("rewards_month_*.txt"))
                episode_end = latest_dir / "rewards_episode_end.txt"
                summary = latest_dir / "inference_summary.txt"
                
                print(f"[{datetime.now().strftime('%H:%M:%S')}] 运行中... ({elapsed:.0f}秒)")
                print(f"  输出目录: {latest_dir.name}")
                print(f"  动作文件: {len(action_files)} 个")
                print(f"  奖励明细文件: {len(reward_files)} 个")
                print(f"  Episode结束文件: {'✅' if episode_end.exists() else '⏳'}")
                print(f"  摘要文件: {'✅' if summary.exists() else '⏳'}")
                
                # 如果生成了摘要文件，说明推理完成
                if summary.exists():
                    print("\n" + "="*60)
                    print("✅ 推理完成！")
                    print("="*60)
                    
                    # 读取摘要
                    with open(summary, 'r', encoding='utf-8') as f:
                        print(f.read())
                    
                    # 验证奖励文件
                    if reward_files:
                        print(f"\n✅ 生成了 {len(reward_files)} 个奖励明细文件")
                        print(f"✅ Episode结束奖励文件: {'存在' if episode_end.exists() else '不存在'}")
                        
                        # 检查第一个奖励文件
                        first_reward = sorted(reward_files)[0]
                        with open(first_reward, 'r', encoding='utf-8') as f:
                            content = f.read()
                            if "MainType=" in content and "main_function (" in content:
                                print("✅ 主功能信息记录正常")
                            else:
                                print("❌ 主功能信息记录异常")
                    
                    total_time = elapsed
                    print(f"\n总耗时: {total_time:.1f}秒")
                    
                    break
                
                print()
                
                # 更新初始时间
                initial_time = latest_time
                initial_latest = latest_dir
        
        # 超时检查（10分钟）
        if check_count > 120:  # 5秒 * 120 = 10分钟
            print("\n⚠️  超时：推理可能还在运行或出现问题")
            print("请手动检查推理输出目录")
            break
    
    print("\n监控结束")


if __name__ == "__main__":
    try:
        monitor_inference()
    except KeyboardInterrupt:
        print("\n\n监控已中断")








