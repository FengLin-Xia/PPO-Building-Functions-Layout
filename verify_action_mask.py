# verify_action_mask.py
"""
验证动作掩码功能是否生效

检查推理输出中的所有动作是否都是合法的（根据slot的主类型）
"""

import numpy as np
from pathlib import Path
from city_building_rl.config.loader import load_config
from city_building_rl.core.slot_pool import SlotPool
from city_building_rl.core.action_executor import ActionExecutor


def verify_actions_from_file(output_dir: str):
    """验证推理输出文件中的动作是否合法"""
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
    
    total_actions = 0
    invalid_actions = 0
    invalid_details = []
    
    # 读取所有月份的动作文件
    for month in range(1, config.env_1117.episode_months + 1):
        action_file = output_path / f"actions_month_{month:02d}.txt"
        if not action_file.exists():
            continue
        
        with open(action_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            if len(lines) < 1:
                continue
            
            # 解析动作行（第一行）
            action_line = lines[0].strip()
            if not action_line:
                continue
            
            # 解析动作：格式为 "func_id(x,y,z)b"
            actions = action_line.split(', ')
            for action_str in actions:
                if not action_str:
                    continue
                
                # 提取功能ID（第一个数字）
                try:
                    func_id = int(action_str.split('(')[0])
                    # 提取坐标和高度
                    coords = action_str.split('(')[1].split(')')[0].split(',')
                    x, y, z = float(coords[0]), float(coords[1]), int(coords[2])
                    
                    # 找到对应的slot
                    slot = None
                    for s in slot_pool.slots:
                        if abs(s.x - x) < 0.1 and abs(s.y - y) < 0.1:
                            slot = s
                            break
                    
                    if slot is None:
                        print(f"警告: 未找到slot (x={x}, y={y})")
                        continue
                    
                    total_actions += 1
                    
                    # 验证动作是否合法
                    is_valid, error_msg = action_executor.is_action_valid(slot.id, func_id)
                    
                    if not is_valid:
                        invalid_actions += 1
                        invalid_details.append({
                            'month': month,
                            'slot_id': slot.id,
                            'slot_type': slot.main_type.value,
                            'func_id': func_id,
                            'error': error_msg
                        })
                
                except Exception as e:
                    print(f"解析动作失败: {action_str}, 错误: {e}")
                    continue
    
    # 输出结果
    print("="*60)
    print("动作掩码验证结果")
    print("="*60)
    print(f"总动作数: {total_actions}")
    print(f"非法动作数: {invalid_actions}")
    if total_actions > 0:
        print(f"合法动作数: {total_actions - invalid_actions}")
        print(f"动作成功率: {(total_actions - invalid_actions) / total_actions * 100:.2f}%")
    else:
        print("未找到任何动作")
        return
    
    if invalid_actions > 0:
        print(f"\n[ERROR] 发现 {invalid_actions} 个非法动作:")
        for detail in invalid_details[:10]:  # 只显示前10个
            print(f"  月份 {detail['month']}: Slot {detail['slot_id']} ({detail['slot_type']}) "
                  f"选择了功能 {detail['func_id']} - {detail['error']}")
        if len(invalid_details) > 10:
            print(f"  ... 还有 {len(invalid_details) - 10} 个非法动作")
    else:
        print("\n[SUCCESS] 所有动作都是合法的！动作掩码功能正常工作。")
    
    print("="*60)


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
                print(f"使用最新的输出目录: {output_dir}")
            else:
                print("未找到推理输出目录")
                sys.exit(1)
        else:
            print("未找到inference_output目录")
            sys.exit(1)
    
    verify_actions_from_file(output_dir)

