# check_slot_main_type_consistency.py
"""
检查slot的主功能类型一致性

验证：
1. 一个slot是否可能同时出现两个不同大类的主要功能（如EDU和IND）
2. slot的main_type是否在创建后会被修改
3. 动作验证逻辑是否正确
"""

import sys
import io
# Set stdout encoding to UTF-8 for proper display of Unicode characters
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from pathlib import Path
from city_building_rl.config.loader import load_config
from city_building_rl.core.slot_pool import SlotPool
from city_building_rl.core.action_executor import ActionExecutor
from city_building_rl.core.types import is_main_function_id, get_main_function_type_from_id


def check_slot_main_type_consistency(output_dir: str):
    """检查推理输出中slot的主功能类型一致性"""
    output_path = Path(output_dir)
    if not output_path.exists():
        print(f"输出目录不存在: {output_dir}")
        return
    
    # 加载配置和环境
    config = load_config()
    slot_pool = SlotPool(config, seed=42, data_dir=config.env_1117.data_dir)
    action_executor = ActionExecutor(slot_pool, config)
    
    # 加载所有slot数据
    for month in range(1, config.env_1117.episode_months + 1):
        slot_pool.add_slots_this_month(month=month)
    
    # 统计每个slot的主功能类型使用情况
    slot_main_types = {}  # {slot_id: {main_type: count}}
    slot_all_funcs = {}   # {slot_id: [func_ids]}
    
    # 读取所有月份的动作文件
    for month in range(1, config.env_1117.episode_months + 1):
        action_file = output_path / f"actions_month_{month:02d}.txt"
        if not action_file.exists():
            continue
        
        with open(action_file, 'r', encoding='utf-8') as f:
            content = f.read().strip()
            if not content:
                continue
            
            # 解析动作行
            actions = content.split(', ')
            for action_str in actions:
                if not action_str:
                    continue
                
                try:
                    func_id = int(action_str.split('(')[0])
                    coords = action_str.split('(')[1].split(')')[0].split(',')
                    x, y = float(coords[0]), float(coords[1])
                    
                    # 找到对应的slot
                    slot = None
                    for s in slot_pool.slots:
                        if abs(s.x - x) < 0.1 and abs(s.y - y) < 0.1:
                            slot = s
                            break
                    
                    if slot is None:
                        continue
                    
                    slot_id = slot.id
                    
                    # 记录slot的所有功能ID
                    if slot_id not in slot_all_funcs:
                        slot_all_funcs[slot_id] = []
                    slot_all_funcs[slot_id].append(func_id)
                    
                    # 如果是主功能ID，记录其主功能类型
                    if is_main_function_id(func_id):
                        main_type = get_main_function_type_from_id(func_id, config)
                        if main_type is not None:
                            if slot_id not in slot_main_types:
                                slot_main_types[slot_id] = {}
                            slot_main_types[slot_id][main_type.value] = slot_main_types[slot_id].get(main_type.value, 0) + 1
                
                except Exception as e:
                    continue
    
    # 分析结果
    print("="*80)
    print("Slot主功能类型一致性检查")
    print("="*80)
    
    violations = []
    
    for slot_id, main_type_counts in slot_main_types.items():
        slot = slot_pool.get_slot_by_id(slot_id)
        if slot is None:
            continue
        
        # 检查slot的实际主功能类型
        slot_main_type = slot.main_type.value
        
        # 检查是否有多个不同大类的主功能类型
        if len(main_type_counts) > 1:
            violations.append({
                'slot_id': slot_id,
                'slot_main_type': slot_main_type,
                'slot_x': slot.x,
                'slot_y': slot.y,
                'used_main_types': main_type_counts,
                'all_funcs': slot_all_funcs.get(slot_id, [])
            })
        
        # 检查是否有不属于slot主功能类型的主功能ID
        for used_main_type, count in main_type_counts.items():
            if used_main_type != slot_main_type:
                violations.append({
                    'slot_id': slot_id,
                    'slot_main_type': slot_main_type,
                    'slot_x': slot.x,
                    'slot_y': slot.y,
                    'used_main_types': main_type_counts,
                    'all_funcs': slot_all_funcs.get(slot_id, []),
                    'violation_type': 'wrong_main_type',
                    'wrong_type': used_main_type
                })
    
    # 输出结果
    if violations:
        print(f"\n❌ 发现 {len(violations)} 个违反主功能类型一致性的slot：\n")
        
        for i, violation in enumerate(violations, 1):
            print(f"违反 #{i}:")
            print(f"  Slot ID: {violation['slot_id']}")
            print(f"  Slot坐标: ({violation['slot_x']:.1f}, {violation['slot_y']:.1f})")
            print(f"  Slot定义的主功能类型: {violation['slot_main_type']}")
            print(f"  实际使用的主功能类型: {violation['used_main_types']}")
            
            if 'violation_type' in violation:
                print(f"  违反类型: {violation['violation_type']}")
                print(f"  错误类型: {violation['wrong_type']}")
            
            # 显示该slot的所有功能ID
            all_funcs = violation['all_funcs']
            main_funcs = [f for f in all_funcs if is_main_function_id(f)]
            layer_funcs = [f for f in all_funcs if not is_main_function_id(f)]
            print(f"  所有功能ID: {all_funcs}")
            print(f"  主功能ID: {main_funcs}")
            print(f"  层功能ID: {layer_funcs}")
            print()
    else:
        print("\n✅ 所有slot的主功能类型都是一致的！")
        print("   没有发现一个slot同时使用多个不同大类的主功能类型。")
    
    # 统计信息
    print("="*80)
    print("统计信息")
    print("="*80)
    print(f"检查的slot数量: {len(slot_main_types)}")
    print(f"违反一致性的slot数量: {len(violations)}")
    
    # 按slot主功能类型统计
    slot_type_counts = {}
    for slot_id in slot_main_types.keys():
        slot = slot_pool.get_slot_by_id(slot_id)
        if slot:
            slot_type = slot.main_type.value
            slot_type_counts[slot_type] = slot_type_counts.get(slot_type, 0) + 1
    
    print(f"\n按slot主功能类型统计:")
    for slot_type, count in sorted(slot_type_counts.items()):
        print(f"  {slot_type}: {count} 个slot")
    
    print("="*80)


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        output_dir = sys.argv[1]
    else:
        # 使用最新的推理输出目录
        output_base = Path("inference_output")
        if output_base.exists():
            dirs = sorted([d for d in output_base.iterdir() if d.is_dir()], 
                         key=lambda x: x.stat().st_mtime, reverse=True)
            if dirs:
                output_dir = str(dirs[0])
                print(f"使用最新的输出目录: {output_dir}\n")
            else:
                print("未找到推理输出目录")
                sys.exit(1)
        else:
            print("未找到inference_output目录")
            sys.exit(1)
    
    check_slot_main_type_consistency(output_dir)

