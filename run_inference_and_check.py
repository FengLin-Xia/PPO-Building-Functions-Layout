"""
运行推理并实时检查输出
"""
import subprocess
import time
from pathlib import Path

print("="*60)
print("开始运行推理模式")
print("="*60)

# 运行推理脚本
cmd = [
    r"C:\Users\Fenglin\.conda\envs\city-marl\python.exe",
    "inference_ppo.py",
    "--model", "ppo_building_final.zip",
    "--config", "city_building_rl/config/config.yaml",
    "--seed", "42"
]

print(f"\n执行命令: {' '.join(cmd)}")
print("\n推理脚本输出:")
print("-"*60)

# 启动进程
process = subprocess.Popen(
    cmd,
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
    bufsize=1,
    universal_newlines=True,
    encoding='utf-8',
    errors='replace'
)

# 实时输出
output_lines = []
try:
    for line in process.stdout:
        print(line, end='')
        output_lines.append(line)
        # 如果输出包含关键信息，可以在这里检查
        if "Output directory" in line:
            print("\n✅ 推理已开始，输出目录已创建")
        if "Starting inference" in line:
            print("\n✅ 推理正在运行...")
except KeyboardInterrupt:
    print("\n\n推理被中断")
finally:
    # 等待进程结束
    return_code = process.wait()
    print(f"\n{'='*60}")
    print(f"推理完成，返回码: {return_code}")
    print(f"{'='*60}")

# 检查输出目录
print("\n检查输出目录...")
output_dirs = list(Path("inference_output").glob("ppo_building_final_*"))
if output_dirs:
    latest = max(output_dirs, key=lambda d: d.stat().st_mtime)
    print(f"最新输出目录: {latest.name}")
    
    # 检查奖励文件
    reward_files = list(latest.glob("rewards_month_*.txt"))
    episode_end = latest / "rewards_episode_end.txt"
    
    print(f"奖励明细文件: {len(reward_files)} 个")
    print(f"Episode结束奖励文件: {'✅ 存在' if episode_end.exists() else '❌ 不存在'}")
    
    if reward_files:
        print(f"\n查看第一个奖励明细文件:")
        first_file = sorted(reward_files)[0]
        with open(first_file, 'r', encoding='utf-8') as f:
            content = f.read()
            lines = content.split('\n')[:20]
            for line in lines:
                print(line)
else:
    print("❌ 未找到输出目录")








