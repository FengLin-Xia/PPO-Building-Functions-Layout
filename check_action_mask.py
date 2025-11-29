"""
检查动作池经过mask后的情况
分析在不同状态下，哪些动作是合法的，哪些是非法的
"""
from city_building_rl.envs.building_env_1117 import BuildingEnv1117
from city_building_rl.envs.action_mask_wrapper import ActionMaskWrapper
from city_building_rl.config.loader import load_config
import numpy as np

def analyze_action_mask():
    """分析动作掩码在不同状态下的情况"""
    print("=" * 80)
    print("动作掩码分析")
    print("=" * 80)
    
    # 创建环境
    env = BuildingEnv1117(mode="training", seed=42)
    env = ActionMaskWrapper(env)
    
    obs, info = env.reset()
    
    # 获取配置
    cfg = load_config()
    
    # 定义功能ID到名称的映射
    func_id_to_name = {}
    # 主功能ID (0-11)
    for main_type, main_cfg in cfg.main_types.items():
        for func_id in main_cfg.ids:
            func_id_to_name[func_id] = f"{main_type}_{func_id}"
    
    # 层功能ID (13-17)
    layer_func_names = {
        13: "RETAIL",
        14: "PUBLIC",
        15: "OFFICE",
        16: "GREEN",
        17: "STATION"
    }
    for func_id, name in layer_func_names.items():
        func_id_to_name[func_id] = name
    
    print("\n功能ID映射：")
    print("-" * 80)
    for func_id in sorted(func_id_to_name.keys()):
        print(f"  {func_id:2d}: {func_id_to_name[func_id]}")
    
    print("\n" + "=" * 80)
    print("分析不同状态下的动作掩码")
    print("=" * 80)
    
    step_count = 0
    done = False
    
    # 统计信息
    mask_stats = {
        'total_steps': 0,
        'mask_changes': 0,
        'valid_action_counts': [],
        'invalid_action_counts': [],
        'slot_types': {},
    }
    
    last_mask = None
    
    while not done and step_count < 100:  # 只分析前100步
        # 获取动作掩码
        action_mask = env.get_action_mask()
        
        if action_mask is None:
            print(f"\nStep {step_count}: 无动作掩码")
            break
        
        # 统计合法和非法动作
        valid_actions = np.where(action_mask)[0]
        invalid_actions = np.where(~action_mask)[0]
        valid_count = len(valid_actions)
        invalid_count = len(invalid_actions)
        
        mask_stats['total_steps'] += 1
        mask_stats['valid_action_counts'].append(valid_count)
        mask_stats['invalid_action_counts'].append(invalid_count)
        
        # 检查掩码是否变化
        if last_mask is not None:
            if not np.array_equal(action_mask, last_mask):
                mask_stats['mask_changes'] += 1
        
        # 获取当前slot信息
        current_slot_id = env.unwrapped.current_selected_slot_id
        slot_info = ""
        if current_slot_id is not None:
            slot = env.unwrapped.slot_pool.get_slot_by_id(current_slot_id)
            if slot:
                slot_info = f"Slot {current_slot_id} (类型={slot.main_type.value}, 高度={slot.height}/{slot.max_height})"
                if slot.main_type.value not in mask_stats['slot_types']:
                    mask_stats['slot_types'][slot.main_type.value] = {
                        'count': 0,
                        'valid_actions': [],
                        'invalid_actions': []
                    }
                mask_stats['slot_types'][slot.main_type.value]['count'] += 1
                mask_stats['slot_types'][slot.main_type.value]['valid_actions'].append(valid_count)
        
        # 每10步或掩码变化时打印详细信息
        if step_count % 10 == 0 or (last_mask is not None and not np.array_equal(action_mask, last_mask)):
            print(f"\nStep {step_count}: {slot_info}")
            print(f"  合法动作数: {valid_count}/{len(action_mask)}")
            print(f"  非法动作数: {invalid_count}/{len(action_mask)}")
            
            if valid_count > 0:
                print(f"  合法动作ID: {valid_actions.tolist()}")
                print(f"  合法动作名称: {[func_id_to_name.get(aid, f'Unknown_{aid}') for aid in valid_actions]}")
            
            if invalid_count > 0 and invalid_count <= 10:  # 只显示少量非法动作
                print(f"  非法动作ID: {invalid_actions.tolist()[:10]}")
                print(f"  非法动作名称: {[func_id_to_name.get(aid, f'Unknown_{aid}') for aid in invalid_actions[:10]]}")
        
        last_mask = action_mask.copy()
        
        # 执行一个随机动作
        action = env.action_space.sample()
        obs, reward, terminated, truncated, info = env.step(action)
        done = terminated or truncated
        step_count += 1
    
    # 打印统计信息
    print("\n" + "=" * 80)
    print("动作掩码统计")
    print("=" * 80)
    print(f"总步数: {mask_stats['total_steps']}")
    print(f"掩码变化次数: {mask_stats['mask_changes']}")
    
    if mask_stats['valid_action_counts']:
        print(f"\n合法动作数统计:")
        print(f"  平均: {np.mean(mask_stats['valid_action_counts']):.2f}")
        print(f"  最小: {np.min(mask_stats['valid_action_counts'])}")
        print(f"  最大: {np.max(mask_stats['valid_action_counts'])}")
        print(f"  中位数: {np.median(mask_stats['valid_action_counts']):.2f}")
    
    if mask_stats['invalid_action_counts']:
        print(f"\n非法动作数统计:")
        print(f"  平均: {np.mean(mask_stats['invalid_action_counts']):.2f}")
        print(f"  最小: {np.min(mask_stats['invalid_action_counts'])}")
        print(f"  最大: {np.max(mask_stats['invalid_action_counts'])}")
    
    print(f"\n不同slot类型的掩码情况:")
    for slot_type, stats in mask_stats['slot_types'].items():
        if stats['valid_actions']:
            print(f"  {slot_type}:")
            print(f"    出现次数: {stats['count']}")
            print(f"    平均合法动作数: {np.mean(stats['valid_actions']):.2f}")
            print(f"    合法动作数范围: {np.min(stats['valid_actions'])} - {np.max(stats['valid_actions'])}")
    
    # 分析动作掩码的生成逻辑
    print("\n" + "=" * 80)
    print("动作掩码生成逻辑分析")
    print("=" * 80)
    
    # 检查环境的_get_action_mask方法
    if hasattr(env.unwrapped, '_get_action_mask'):
        print("环境支持_get_action_mask方法")
        
        # 获取一个示例掩码
        example_mask = env.unwrapped._get_action_mask()
        if example_mask is not None:
            print(f"示例掩码形状: {example_mask.shape}")
            print(f"示例掩码: {example_mask}")
            
            # 分析哪些动作总是合法/非法
            # 需要运行多个step来统计
            print("\n分析哪些动作总是合法/非法（需要更多数据）...")
    else:
        print("环境不支持_get_action_mask方法")
    
    # 分析不同slot类型对应的合法动作
    print("\n" + "=" * 80)
    print("不同slot类型对应的合法动作")
    print("=" * 80)
    
    for main_type, main_cfg in cfg.main_types.items():
        print(f"\n{main_type}类型slot的合法动作:")
        print(f"  主功能ID: {main_cfg.ids}")
        print(f"  主功能名称: {[func_id_to_name.get(fid, f'Unknown_{fid}') for fid in main_cfg.ids]}")
        
        # 获取合法的层功能ID
        available_layer_ids = [lf.id for lf in cfg.layer_functions if lf.enabled]
        print(f"  层功能ID: {available_layer_ids}")
        print(f"  层功能名称: {[func_id_to_name.get(fid, f'Unknown_{fid}') for fid in available_layer_ids]}")
        
        total_valid = len(main_cfg.ids) + len(available_layer_ids)
        print(f"  总合法动作数: {total_valid}")
        print(f"  总动作空间大小: {env.action_space.n}")
        print(f"  非法动作数: {env.action_space.n - total_valid}")

if __name__ == "__main__":
    analyze_action_mask()

