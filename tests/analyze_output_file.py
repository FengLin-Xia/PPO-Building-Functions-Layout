"""
分析输出文件，检查是否有空中楼阁（同一slot的z值不连续）
"""
from pathlib import Path
import re

def analyze_month_file(file_path):
    """分析月度输出文件"""
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read().strip()
    
    # 解析所有动作: a(x,y,z)b
    pattern = r'(\d+)\(([\d.]+),([\d.]+),([\d.]+)\)([\d.]+)'
    matches = re.findall(pattern, content)
    
    # 按slot分组（使用x,y坐标作为slot标识）
    slots = {}
    for match in matches:
        a = int(match[0])
        x = float(match[1])
        y = float(match[2])
        z = float(match[3])
        b = float(match[4])
        
        slot_key = (x, y)
        if slot_key not in slots:
            slots[slot_key] = []
        slots[slot_key].append((z, a, b))
    
    # 检查每个slot的z值是否连续
    issues = []
    for (x, y), actions in slots.items():
        z_values = sorted([z for z, a, b in actions])
        
        # 检查是否从1开始
        if z_values[0] != 1:
            issues.append(f"Slot ({x}, {y}): z值不从1开始，第一个z={z_values[0]}")
        
        # 检查是否连续
        for i in range(len(z_values) - 1):
            if z_values[i+1] != z_values[i] + 1:
                issues.append(f"Slot ({x}, {y}): z值不连续，{z_values[i]} -> {z_values[i+1]}")
        
        # 显示详细信息
        print(f"Slot ({x:.1f}, {y:.1f}): {len(actions)}个动作, z值={[int(z) for z in z_values]}")
    
    return issues

def main():
    print("="*60)
    print("分析输出文件，检查空中楼阁问题")
    print("="*60)
    
    # 分析几个文件
    for month in [1, 10, 20]:
        file_path = Path(f"actions_output/actions_month_{month:02d}.txt")
        if not file_path.exists():
            continue
        
        print(f"\n分析 {file_path.name}:")
        issues = analyze_month_file(file_path)
        
        if issues:
            print("  发现问题:")
            for issue in issues:
                print(f"    - {issue}")
        else:
            print("  [OK] 所有slot的z值都是连续的")

if __name__ == "__main__":
    main()

