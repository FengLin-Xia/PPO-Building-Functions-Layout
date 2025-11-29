# test_slot_loader.py
"""测试Slot数据加载器"""
import sys
import os
from pathlib import Path

# 添加项目根目录到路径
current_file = Path(__file__).resolve()
project_root = current_file.parent.parent
sys.path.insert(0, str(project_root))

from city_building_rl.config.loader import load_config
from city_building_rl.core.slot_loader import SlotDataLoader


def test_parse_line():
    """测试解析单行数据"""
    print("="*60)
    print("测试解析单行数据")
    print("="*60)
    
    config = load_config()
    loader = SlotDataLoader(config)
    
    # 测试数据
    test_line = "5(120.5,75.8,0)106.4, 4(126.5,77.5,0)106.4, 5(119.1,80.9,0)106.4"
    
    slots = loader.parse_slot_line(test_line)
    
    print(f"\n输入: {test_line}")
    print(f"\n解析结果 ({len(slots)} 个slot):")
    for i, (main_func_id, x, y, z) in enumerate(slots):
        print(f"  Slot {i}: 主功能ID={main_func_id}, 坐标=({x}, {y}, {z})")
    
    # 创建Slot对象
    print(f"\n创建Slot对象:")
    for i, (main_func_id, x, y, z) in enumerate(slots):
        slot = loader.create_slot_from_data(i, main_func_id, x, y, z)
        print(f"  Slot {slot.id}: {slot.main_type.value}, 坐标=({slot.x}, {slot.y}, {slot.z})")


def test_load_file():
    """测试加载文件"""
    print("\n" + "="*60)
    print("测试加载文件")
    print("="*60)
    
    config = load_config()
    loader = SlotDataLoader(config)
    
    # 测试文件路径
    test_file = project_root / "city_building_rl" / "data" / "export_month_01.txt"
    
    if test_file.exists():
        slots = loader.load_slots_from_month_file(test_file)
        print(f"\n从文件加载了 {len(slots)} 个slot:")
        for slot in slots:
            print(f"  Slot {slot.id}: {slot.main_type.value}, 坐标=({slot.x}, {slot.y}, {slot.z})")
    else:
        print(f"\n测试文件不存在: {test_file}")


if __name__ == "__main__":
    test_parse_line()
    test_load_file()
    print("\n" + "="*60)
    print("测试完成")
    print("="*60)

