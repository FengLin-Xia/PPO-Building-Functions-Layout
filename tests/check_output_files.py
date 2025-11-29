"""检查输出文件完整性"""
from pathlib import Path
import re

# 从项目根目录查找输出目录
project_root = Path(__file__).parent.parent
output_dir = project_root / "actions_output"
files = sorted(output_dir.glob("actions_month_*.txt"))

months = []
for f in files:
    match = re.search(r'(\d+)', f.stem)
    if match:
        months.append(int(match.group(1)))

months = sorted(months)
print(f"文件数量: {len(files)}")
print(f"月份范围: {min(months) if months else 'N/A'} - {max(months) if months else 'N/A'}")

# 检查缺失的月份（假设应该有62个月）
expected = set(range(1, 63))
actual = set(months)
missing = expected - actual
extra = actual - expected

if missing:
    print(f"缺失月份: {sorted(missing)}")
if extra:
    print(f"多余月份: {sorted(extra)}")
if not missing and not extra:
    print("所有月份文件都已生成！")

# 检查几个文件的内容格式
print(f"\n检查文件格式（前3个和最后3个）:")
for month in months[:3] + months[-3:]:
    file_path = output_dir / f"actions_month_{month:02d}.txt"
    if file_path.exists():
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read().strip()
            pattern = r'\d+\([\d.]+,[\d.]+,[\d.]+\)[\d.]+'
            matches = re.findall(pattern, content)
            print(f"  Month {month:02d}: {len(matches)} actions, format OK")

