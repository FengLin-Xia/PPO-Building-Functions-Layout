"""
示例：如何在奖励规则中使用距离检测功能
"""
import sys
from pathlib import Path

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from city_building_rl.envs.building_env_1117 import BuildingEnv1117

def main():
    print("="*60)
    print("示例：在奖励规则中使用距离检测")
    print("="*60)
    
    # 创建环境
    env = BuildingEnv1117(seed=42)
    state = env.reset()
    env._start_new_month()
    
    print(f"\n环境信息:")
    print(f"  当前月份: {env.current_month}")
    print(f"  当前slot数: {len(env.slot_pool.get_all_slots())}")
    
    # 获取当前城市状态
    city_state = env.get_state()
    
    # 示例1: 查找附近的slot
    if len(city_state.slots) > 0:
        slot0 = city_state.slots[0]
        print(f"\n示例1: 查找Slot {slot0.id}附近的slot")
        nearby = city_state.get_nearby_slots(slot0.id, radius=20.0)
        print(f"  Slot {slot0.id} 附近20.0范围内的slot: {[s.id for s in nearby]}")
        for slot in nearby:
            distance = city_state.get_distance(slot0.id, slot.id)
            print(f"    - Slot {slot.id}: 距离 {distance:.2f}")
    
    # 示例2: 查找包含RETAIL的slot
    print(f"\n示例2: 查找包含RETAIL (13)的slot")
    retail_slots = city_state.get_slots_with_function(13)
    print(f"  包含RETAIL的slot: {[s.id for s in retail_slots]}")
    
    # 示例3: 查找附近包含RETAIL的slot
    if len(city_state.slots) > 0:
        slot0 = city_state.slots[0]
        print(f"\n示例3: 查找Slot {slot0.id}附近包含RETAIL的slot")
        nearby_retail = city_state.get_nearby_slots_with_function(
            slot0.id, func_id=13, radius=30.0
        )
        print(f"  Slot {slot0.id} 附近30.0范围内包含RETAIL的slot: {[s.id for s in nearby_retail]}")
        for slot in nearby_retail:
            distance = city_state.get_distance(slot0.id, slot.id)
            print(f"    - Slot {slot.id}: 距离 {distance:.2f}")
    
    # 示例4: 统计附近包含RETAIL的slot数量
    if len(city_state.slots) > 0:
        slot0 = city_state.slots[0]
        print(f"\n示例4: 统计Slot {slot0.id}附近包含RETAIL的slot数量")
        count = city_state.count_nearby_slots_with_function(
            slot0.id, func_id=13, radius=30.0
        )
        print(f"  Slot {slot0.id} 附近30.0范围内包含RETAIL的slot数量: {count}")
    
    # 示例5: 在奖励规则中使用（伪代码）
    print(f"\n示例5: 在奖励规则中使用距离检测（伪代码）")
    print("""
    # 在 RetailPublicRule.on_step() 中：
    def on_step(self, city_state, building_id, floor_index, action_func_id):
        # ... 现有逻辑 ...
        
        # 新增：附近RETAIL聚集奖励
        nearby_retails = city_state.get_nearby_slots_with_function(
            building_id, func_id=13, radius=50.0
        )
        if nearby_retails:
            # 给予聚集奖励
            cluster_bonus = len(nearby_retails) * 0.1
            reward += cluster_bonus
        
        return reward
    """)
    
    print(f"\n示例完成!")

if __name__ == "__main__":
    main()

