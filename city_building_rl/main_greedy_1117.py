# main_greedy_1117.py
"""
1117版本贪婪基线主程序
"""
import sys
import os
from pathlib import Path

# 添加项目根目录到路径
# 获取当前文件所在目录的父目录（项目根目录）
if __file__:
    current_file = Path(__file__).resolve()
    project_root = current_file.parent.parent
    sys.path.insert(0, str(project_root))
else:
    # 如果__file__不可用，使用当前工作目录
    project_root = Path.cwd()
    sys.path.insert(0, str(project_root))

from city_building_rl.config.loader import load_config
from city_building_rl.greedy.greedy_baseline import GreedyBaseline


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Building Layered Function Placement - Greedy Baseline (1117)')
    parser.add_argument('--data-dir', type=str, default=None, 
                       help='数据文件目录（如果提供，将从文件加载slot数据）')
    args = parser.parse_args()
    
    print("="*60)
    print("Building Layered Function Placement - Greedy Baseline (1117)")
    print("="*60)
    
    # 加载配置
    config = load_config()
    
    if config.env_1117 is None:
        print("错误: 需要env_1117配置")
        return
    
    print(f"\n配置:")
    print(f"  每月动作预算: {config.env_1117.monthly_action_budget}")
    print(f"  Episode月数: {config.env_1117.episode_months}")
    print(f"  每月新增slot: {config.env_1117.slots_per_month}")
    print(f"  最大slot高度: {config.env_1117.max_slot_height}")
    
    if args.data_dir:
        print(f"  数据目录: {args.data_dir} (从文件加载)")
    else:
        print(f"  数据目录: 无 (随机生成)")
    
    # 创建贪婪基线
    greedy = GreedyBaseline(config, seed=42, data_dir=args.data_dir)
    
    print("\n开始运行贪婪基线算法...\n")
    
    # 运行episode
    total_reward, monthly_actions = greedy.run_episode()
    
    print("\n" + "="*60)
    print("Episode完成!")
    print("="*60)
    print(f"总奖励: {total_reward:.2f}")
    print(f"总月数: {len(monthly_actions)}")
    
    # 显示每月动作
    print("\n每月动作统计:")
    for month, actions in monthly_actions:
        print(f"  月份 {month}: {len(actions)} 个动作")
        if actions:
            # 显示前3个动作
            for i, (slot_id, func_id, z) in enumerate(actions[:3]):
                print(f"    - Slot {slot_id}, Function {func_id}, z={z}")
            if len(actions) > 3:
                print(f"    ... 还有 {len(actions) - 3} 个动作")
    
    # 显示最终城市状态
    final_state = greedy.get_city_state()
    print(f"\n最终状态:")
    print(f"  总slot数: {len(final_state.slots)}")
    print(f"  可继续建造的slot: {len([s for s in final_state.slots if s.can_build()])}")
    
    # 统计各功能分布
    from city_building_rl.core.types import LayerFunction, is_main_function_id, is_layer_function_id
    
    func_counts = {}
    for slot in final_state.slots:
        for func_id in slot.layers.values():
            if is_layer_function_id(func_id):
                # 层功能ID，转换为名称
                func = LayerFunction.from_id(func_id)
                if func:
                    func_name = func.value
                else:
                    func_name = f"Unknown({func_id})"
            elif is_main_function_id(func_id):
                # 主功能ID，使用主功能类型名称
                func_name = f"Main({func_id})"
            else:
                func_name = f"Unknown({func_id})"
            
            func_counts[func_name] = func_counts.get(func_name, 0) + 1
    
    print(f"\n功能分布:")
    for func_name, count in sorted(func_counts.items(), key=lambda x: x[1], reverse=True):
        print(f"  {func_name}: {count} 层")


if __name__ == "__main__":
    main()

