# check_main_function_ratio.py
"""
检查主功能占比脚本

从推理输出文件读取动作序列，统计每个slot的主功能占比，检查是否满足约束（>=50%）
"""
import re
from pathlib import Path
from typing import Dict, List, Tuple
from collections import defaultdict

from city_building_rl.config.loader import load_config
from city_building_rl.core.slot_loader import SlotDataLoader
from city_building_rl.core.types import is_main_function_id


def parse_action_file(action_file: Path) -> List[Tuple[int, float, float, float]]:
    """
    解析动作文件，返回所有动作列表
    
    Args:
        action_file: 动作文件路径
        
    Returns:
        List[(func_id, x, y, z)]
    """
    actions = []
    
    if not action_file.exists():
        print(f"Warning: 文件不存在: {action_file}")
        return actions
    
    with open(action_file, 'r', encoding='utf-8') as f:
        content = f.read().strip()
        if not content:
            return actions
        
        # 解析格式: func_id(x,y,z)b, func_id(x,y,z)b, ...
        # 例如: 3(122.3,74.8,0.0)339.2, 3(122.3,74.8,0.5)339.2, ...
        pattern = r'(\d+)\(([\d.]+),([\d.]+),([\d.]+)\)[\d.]+'
        matches = re.findall(pattern, content)
        
        for match in matches:
            func_id = int(match[0])
            x = float(match[1])
            y = float(match[2])
            z = float(match[3])
            actions.append((func_id, x, y, z))
    
    return actions


def load_slot_data(config, data_dir: Path) -> Dict[int, Dict]:
    """
    加载slot数据，获取每个slot的main_func_id
    
    Args:
        config: 配置对象
        data_dir: 数据目录
        
    Returns:
        Dict[slot_id, {'main_func_id': int, 'main_type': str, ...}]
    """
    loader = SlotDataLoader(config)
    slots_data = {}
    slot_id = 0
    
    # 遍历所有月份文件
    for month_file in sorted(data_dir.glob("export_month_*.txt")):
        slots = loader.load_slots_from_month_file(month_file, start_slot_id=slot_id)
        for slot in slots:
            slots_data[slot.id] = {
                'main_func_id': slot.main_func_id,  # Slot类中使用main_func_id字段
                'main_type': slot.main_type.value if hasattr(slot, 'main_type') else None,
                'x': slot.x,
                'y': slot.y,
            }
        slot_id += len(slots)
    
    return slots_data


def match_actions_to_slots_by_coords(
    all_actions: List[Tuple[int, float, float, float]],
    slots_data: Dict[int, Dict],
    tolerance: float = 1.0
) -> Dict[int, List[Tuple[int, float, float, float]]]:
    """
    通过坐标匹配动作到slot
    
    Args:
        all_actions: 所有动作列表 [(func_id, x, y, z), ...]
        slots_data: slot数据 {slot_id: {'x': float, 'y': float, ...}}
        tolerance: 坐标匹配容差
        
    Returns:
        Dict[slot_id, List[(func_id, x, y, z)]]
    """
    matched_actions = defaultdict(list)
    
    # 对于每个动作，找到最接近的slot
    for func_id, x, y, z in all_actions:
        # 找到坐标最接近的slot
        best_slot_id = None
        min_distance = float('inf')
        
        for slot_id, slot_info in slots_data.items():
            distance = ((x - slot_info['x'])**2 + (y - slot_info['y'])**2)**0.5
            if distance < min_distance:
                min_distance = distance
                best_slot_id = slot_id
        
        if best_slot_id is not None and min_distance <= tolerance:
            matched_actions[best_slot_id].append((func_id, x, y, z))
        else:
            print(f"Warning: 无法匹配动作 func_id={func_id} at ({x}, {y}) 到任何slot (最小距离: {min_distance:.2f})")
    
    return matched_actions


def calculate_main_function_ratio(
    slot_id: int,
    actions: List[Tuple[int, float, float, float]],
    main_func_id: int
) -> Tuple[int, int, float]:
    """
    计算slot的主功能占比
    
    Args:
        slot_id: slot ID
        actions: 该slot的所有动作 [(func_id, x, y, z), ...]
        main_func_id: 该slot的主功能ID
        
    Returns:
        (main_count, total_floors, ratio)
    """
    if not actions:
        return 0, 0, 0.0
    
    total_floors = len(actions)
    main_count = sum(1 for func_id, _, _, _ in actions if func_id == main_func_id)
    ratio = main_count / total_floors if total_floors > 0 else 0.0
    
    return main_count, total_floors, ratio


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="检查主功能占比")
    parser.add_argument(
        "--inference-dir",
        type=str,
        required=True,
        help="推理输出目录（包含actions_month_*.txt文件）"
    )
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="配置文件路径（默认：使用默认config.yaml）"
    )
    parser.add_argument(
        "--data-dir",
        type=str,
        default=None,
        help="Slot数据目录（默认：使用配置文件中的data_dir）"
    )
    
    args = parser.parse_args()
    
    # 加载配置
    config = load_config(args.config)
    
    # 确定数据目录
    if args.data_dir:
        data_dir = Path(args.data_dir)
    elif config.env_1117 and config.env_1117.data_dir:
        data_dir = Path(config.env_1117.data_dir)
    else:
        data_dir = Path("city_building_rl/data")
    
    if not data_dir.exists():
        print(f"Error: 数据目录不存在: {data_dir}")
        return
    
    # 加载slot数据
    print(f"加载slot数据从: {data_dir}")
    slots_data = load_slot_data(config, data_dir)
    print(f"加载了 {len(slots_data)} 个slots")
    
    # 加载推理输出目录
    inference_dir = Path(args.inference_dir)
    if not inference_dir.exists():
        print(f"Error: 推理输出目录不存在: {inference_dir}")
        return
    
    # 收集所有月份的动作
    print(f"解析动作文件从: {inference_dir}")
    all_actions_list = []
    
    for month_file in sorted(inference_dir.glob("actions_month_*.txt")):
        month_actions = parse_action_file(month_file)
        all_actions_list.extend(month_actions)
    
    print(f"解析了 {len(all_actions_list)} 个动作")
    
    # 匹配动作到slot（通过坐标）
    print("匹配动作到slot...")
    matched_actions = match_actions_to_slots_by_coords(all_actions_list, slots_data)
    print(f"匹配了 {len(matched_actions)} 个slot")
    
    # 计算每个slot的主功能占比
    results = []
    for slot_id, slot_info in slots_data.items():
        main_func_id = slot_info.get('main_func_id')
        if main_func_id is None:
            # 不输出警告，因为可能有些slot确实没有main_func_id（旧数据）
            continue
        
        actions = matched_actions.get(slot_id, [])
        if not actions:
            # 没有动作的slot跳过
            continue
        
        main_count, total_floors, ratio = calculate_main_function_ratio(
            slot_id, actions, main_func_id
        )
        
        results.append({
            'slot_id': slot_id,
            'main_func_id': main_func_id,
            'main_type': slot_info.get('main_type', 'Unknown'),
            'main_count': main_count,
            'total_floors': total_floors,
            'ratio': ratio,
            'satisfied': ratio >= 0.5
        })
    
    # 统计分析
    total_slots = len(results)
    if total_slots == 0:
        print("\n" + "=" * 60)
        print("错误：没有找到有效的slot数据")
        print("=" * 60)
        print("可能的原因：")
        print("1. slot数据中没有main_func_id字段")
        print("2. 动作文件无法匹配到slot（坐标不匹配）")
        print("3. 没有动作数据")
        return
    
    satisfied_count = sum(1 for r in results if r['satisfied'])
    unsatisfied_count = total_slots - satisfied_count
    avg_ratio = sum(r['ratio'] for r in results) / total_slots if total_slots > 0 else 0.0
    
    # 输出报告
    print("\n" + "=" * 60)
    print("主功能占比检查报告")
    print("=" * 60)
    print(f"总slot数量: {total_slots}")
    print(f"满足约束的slot: {satisfied_count} ({satisfied_count/total_slots*100:.1f}%)")
    print(f"不满足约束的slot: {unsatisfied_count} ({unsatisfied_count/total_slots*100:.1f}%)")
    print(f"平均主功能占比: {avg_ratio:.2%}")
    print(f"最小主功能占比: {min(r['ratio'] for r in results):.2%}")
    print(f"最大主功能占比: {max(r['ratio'] for r in results):.2%}")
    
    # 主功能占比分布
    print("\n主功能占比分布:")
    bins = [(0.0, 0.3), (0.3, 0.5), (0.5, 0.7), (0.7, 1.0)]
    for bin_min, bin_max in bins:
        count = sum(1 for r in results if bin_min <= r['ratio'] < bin_max)
        print(f"  {bin_min:.1f}-{bin_max:.1f}: {count}个slot")
    
    # 输出不满足约束的slot详情
    unsatisfied = [r for r in results if not r['satisfied']]
    if unsatisfied:
        print(f"\n不满足约束的slot详情 ({len(unsatisfied)}个):")
        for r in sorted(unsatisfied, key=lambda x: x['ratio']):
            print(f"  Slot {r['slot_id']:3d} (主功能ID={r['main_func_id']:2d}, {r['main_type']:3s}): "
                  f"{r['ratio']:5.1%} (主功能: {r['main_count']}/{r['total_floors']})")
    else:
        print("\n✅ 所有slot都满足主功能占比约束！")
    
    print("=" * 60)


if __name__ == "__main__":
    main()

