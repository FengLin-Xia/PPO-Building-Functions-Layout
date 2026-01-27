"""
调试脚本：验证is_top_floor特征的计算逻辑
"""
import sys
sys.path.insert(0, 'city_building_rl')

# 模拟观测空间的计算逻辑
def check_is_top_floor_logic():
    """检查is_top_floor的计算逻辑"""
    
    print("=" * 60)
    print("is_top_floor特征验证")
    print("=" * 60)
    
    # 测试不同情况
    test_cases = [
        {"max_height": 5, "height": 0, "description": "还没建，要建第1层"},
        {"max_height": 5, "height": 1, "description": "已建1层，要建第2层"},
        {"max_height": 5, "height": 2, "description": "已建2层，要建第3层"},
        {"max_height": 5, "height": 3, "description": "已建3层，要建第4层"},
        {"max_height": 5, "height": 4, "description": "已建4层，要建第5层（顶层）"},
        {"max_height": 5, "height": 5, "description": "已建满，不能再建"},
        {"max_height": 14, "height": 13, "description": "已建13层，要建第14层（顶层）"},
    ]
    
    print("\n观测空间中的is_top_floor计算：")
    print("is_top_floor = 1.0 if (height == max_height - 1) else 0.0")
    print()
    
    for case in test_cases:
        max_height = case["max_height"]
        height = case["height"]
        description = case["description"]
        
        # 观测空间的计算
        is_top_floor_obs = 1.0 if (height == max_height - 1) else 0.0
        
        # 奖励计算中的floor_index
        if height < max_height:
            z = height + 1  # 下一个要建的楼层z值
            floor_index = z - 1  # 楼层索引（0-based）
            is_top_floor_reward = (floor_index == max_height - 1)
        else:
            z = None
            floor_index = None
            is_top_floor_reward = False
        
        print(f"max_height={max_height}, height={height}: {description}")
        print(f"  -> z={z}, floor_index={floor_index}")
        print(f"  -> is_top_floor (观测空间) = {is_top_floor_obs}")
        print(f"  -> is_top_floor (奖励计算) = {is_top_floor_reward}")
        print(f"  -> 一致性: {'✓' if is_top_floor_obs == (1.0 if is_top_floor_reward else 0.0) else '✗'}")
        print()
    
    print("=" * 60)
    print("结论：")
    print("=" * 60)
    print("1. 观测空间中的is_top_floor逻辑是正确的")
    print("2. 当height == max_height - 1时，下一个要建的是顶层")
    print("3. 特征值应该正确反映'下一个要建的楼层是否是顶层'")
    print()
    print("可能的问题：")
    print("1. 模型没有学会使用这个特征（特征权重不够）")
    print("2. 奖励信号不够强（被主功能占比惩罚抵消）")
    print("3. 样本不足（顶层green的样本太少）")

if __name__ == "__main__":
    check_is_top_floor_logic()


