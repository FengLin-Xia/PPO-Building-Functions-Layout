"""
测试槽位距离计算功能
"""
import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from city_building_rl.core.slot import Slot, SlotCityState
from city_building_rl.core.slot_distance import SlotDistanceCalculator
from city_building_rl.core.types import MainFunctionType

def main():
    print("="*60)
    print("测试槽位距离计算功能")
    print("="*60)
    
    # 创建测试slot
    slots = [
        Slot(id=0, main_type=MainFunctionType.EDU, x=100.0, y=100.0, z=0.0, height=2, layers={1: 13, 2: 15}, b=100.0),
        Slot(id=1, main_type=MainFunctionType.EDU, x=110.0, y=100.0, z=0.0, height=1, layers={1: 13}, b=100.0),
        Slot(id=2, main_type=MainFunctionType.IND, x=120.0, y=100.0, z=0.0, height=3, layers={1: 15, 2: 15, 3: 17}, b=200.0),
        Slot(id=3, main_type=MainFunctionType.RES, x=100.0, y=110.0, z=0.0, height=1, layers={1: 13}, b=150.0),
        Slot(id=4, main_type=MainFunctionType.RND, x=150.0, y=150.0, z=0.0, height=0, layers={}, b=300.0),
    ]
    
    city_state = SlotCityState(slots=slots)
    
    print(f"\n测试数据:")
    print(f"  共 {len(slots)} 个slot")
    for slot in slots:
        print(f"  Slot {slot.id}: ({slot.x}, {slot.y}), height={slot.height}, layers={slot.layers}")
    
    # 测试1: 欧氏距离
    print(f"\n1. 测试欧氏距离:")
    dist_01 = SlotDistanceCalculator.euclidean_distance(slots[0], slots[1])
    dist_04 = SlotDistanceCalculator.euclidean_distance(slots[0], slots[4])
    print(f"  Slot 0 到 Slot 1: {dist_01:.2f} (应该是10.0)")
    print(f"  Slot 0 到 Slot 4: {dist_04:.2f} (应该是70.71)")
    
    # 测试2: 曼哈顿距离
    print(f"\n2. 测试曼哈顿距离:")
    manhattan_01 = SlotDistanceCalculator.manhattan_distance(slots[0], slots[1])
    print(f"  Slot 0 到 Slot 1: {manhattan_01:.2f} (应该是10.0)")
    
    # 测试3: 查找邻居
    print(f"\n3. 测试查找邻居:")
    neighbors_15 = city_state.get_nearby_slots(0, radius=15.0)
    print(f"  Slot 0 附近15.0范围内的邻居: {[s.id for s in neighbors_15]}")
    neighbors_20 = city_state.get_nearby_slots(0, radius=20.0)
    print(f"  Slot 0 附近20.0范围内的邻居: {[s.id for s in neighbors_20]}")
    
    # 测试4: 查找包含指定功能的slot
    print(f"\n4. 测试查找包含指定功能的slot:")
    retail_slots = city_state.get_slots_with_function(13)  # RETAIL
    print(f"  包含RETAIL (13)的slot: {[s.id for s in retail_slots]}")
    office_slots = city_state.get_slots_with_function(15)  # OFFICE
    print(f"  包含OFFICE (15)的slot: {[s.id for s in office_slots]}")
    
    # 测试5: 查找附近包含指定功能的slot
    print(f"\n5. 测试查找附近包含指定功能的slot:")
    nearby_retail = city_state.get_nearby_slots_with_function(0, func_id=13, radius=15.0)
    print(f"  Slot 0 附近15.0范围内包含RETAIL的slot: {[s.id for s in nearby_retail]}")
    nearby_office = city_state.get_nearby_slots_with_function(0, func_id=15, radius=25.0)
    print(f"  Slot 0 附近25.0范围内包含OFFICE的slot: {[s.id for s in nearby_office]}")
    
    # 测试6: 统计附近包含指定功能的slot数量
    print(f"\n6. 测试统计附近包含指定功能的slot数量:")
    count_retail = city_state.count_nearby_slots_with_function(0, func_id=13, radius=15.0)
    print(f"  Slot 0 附近15.0范围内包含RETAIL的slot数量: {count_retail}")
    
    # 测试7: 计算两个slot之间的距离
    print(f"\n7. 测试计算两个slot之间的距离:")
    dist = city_state.get_distance(0, 1)
    print(f"  Slot 0 到 Slot 1 的距离: {dist:.2f}")
    
    # 测试8: 查找最近的slot
    print(f"\n8. 测试查找最近的slot:")
    nearest = SlotDistanceCalculator.find_nearest_slot(slots, slots[0])
    if nearest:
        print(f"  Slot 0 最近的slot: Slot {nearest.id}")
    
    print(f"\n测试完成!")

if __name__ == "__main__":
    main()

