"""分析LLM和PPO的动作选择差异"""
import re
import os
from pathlib import Path
from collections import Counter, defaultdict

def parse_action_file(file_path):
    """解析动作文件，提取功能ID"""
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read().strip()
    
    if not content:
        return []
    
    # 解析格式: 13(10.5,20.3,1)0.0, 15(10.5,20.3,2)0.0
    actions = []
    pattern = r'(\d+)\([^)]+\)'
    matches = re.findall(pattern, content)
    
    for match in matches:
        func_id = int(match)
        actions.append(func_id)
    
    return actions

def parse_rewards_file(file_path):
    """解析奖励文件，提取功能类型信息"""
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    actions_info = []
    
    # 匹配每个Action块
    action_pattern = r'Action \d+: Building=(\d+), Floor=(\d+), ([^\n]+)'
    matches = re.finditer(action_pattern, content)
    
    for match in matches:
        building = int(match.group(1))
        floor = int(match.group(2))
        action_desc = match.group(3).strip()
        
        # 提取功能类型
        if 'MainFunction' in action_desc:
            func_type = 'MainFunction'
        elif 'retail' in action_desc.lower():
            func_type = 'retail'
        elif 'public' in action_desc.lower():
            func_type = 'public_space'
        elif 'office' in action_desc.lower():
            func_type = 'office'
        elif 'green' in action_desc.lower():
            func_type = 'green'
        elif 'station' in action_desc.lower():
            func_type = 'station'
        else:
            func_type = 'unknown'
        
        actions_info.append({
            'building': building,
            'floor': floor,
            'func_type': func_type,
            'desc': action_desc
        })
    
    return actions_info

def analyze_directory(dir_path, name):
    """分析一个目录的所有动作"""
    dir_path = Path(dir_path)
    
    # 统计功能ID分布
    func_id_counter = Counter()
    func_type_counter = Counter()
    monthly_action_counts = []
    total_actions = 0
    
    # 解析所有动作文件
    action_files = sorted([f for f in dir_path.glob('actions_month_*.txt')], 
                         key=lambda x: int(re.search(r'(\d+)', x.name).group(1)))
    
    for action_file in action_files:
        actions = parse_action_file(action_file)
        func_id_counter.update(actions)
        monthly_action_counts.append(len(actions))
        total_actions += len(actions)
    
    # 解析所有奖励文件，获取功能类型
    reward_files = sorted([f for f in dir_path.glob('rewards_month_*.txt')],
                         key=lambda x: int(re.search(r'(\d+)', x.name).group(1)))
    
    for reward_file in reward_files:
        actions_info = parse_rewards_file(reward_file)
        for info in actions_info:
            func_type_counter[info['func_type']] += 1
    
    return {
        'name': name,
        'func_id_counter': func_id_counter,
        'func_type_counter': func_type_counter,
        'monthly_action_counts': monthly_action_counts,
        'total_actions': total_actions,
        'total_months': len(action_files)
    }

def main():
    llm_dir = 'llm_output/llm_actor_20260106_140916'
    ppo_dir = 'inference_output/ppo_building_final_20260105_131226'
    
    print("="*80)
    print("LLM vs PPO 动作选择详细对比分析")
    print("="*80)
    
    llm_stats = analyze_directory(llm_dir, 'LLM')
    ppo_stats = analyze_directory(ppo_dir, 'PPO')
    
    # 1. 总动作数对比
    print("\n[1] 总动作数对比")
    print(f"  LLM: {llm_stats['total_actions']} 个动作")
    print(f"  PPO: {ppo_stats['total_actions']} 个动作")
    print(f"  差异: {ppo_stats['total_actions'] - llm_stats['total_actions']} 个动作")
    
    # 2. 功能ID分布对比
    print("\n[2] 功能ID分布对比")
    print("\n  LLM功能ID分布:")
    for func_id, count in llm_stats['func_id_counter'].most_common():
        func_name = {6: 'RES', 10: 'RND', 11: 'RND', 13: 'Retail', 14: 'Public', 15: 'Office', 16: 'Green', 17: 'Station'}.get(func_id, f'ID{func_id}')
        percentage = count / llm_stats['total_actions'] * 100
        print(f"    {func_id:2d} ({func_name:8s}): {count:4d} 次 ({percentage:5.1f}%)")
    
    print("\n  PPO功能ID分布:")
    for func_id, count in ppo_stats['func_id_counter'].most_common():
        func_name = {6: 'RES', 10: 'RND', 11: 'RND', 13: 'Retail', 14: 'Public', 15: 'Office', 16: 'Green', 17: 'Station'}.get(func_id, f'ID{func_id}')
        percentage = count / ppo_stats['total_actions'] * 100
        print(f"    {func_id:2d} ({func_name:8s}): {count:4d} 次 ({percentage:5.1f}%)")
    
    # 3. 功能类型分布对比
    print("\n[3] 功能类型分布对比")
    print("\n  LLM功能类型分布:")
    for func_type, count in llm_stats['func_type_counter'].most_common():
        percentage = count / sum(llm_stats['func_type_counter'].values()) * 100
        print(f"    {func_type:15s}: {count:4d} 次 ({percentage:5.1f}%)")
    
    print("\n  PPO功能类型分布:")
    for func_type, count in ppo_stats['func_type_counter'].most_common():
        percentage = count / sum(ppo_stats['func_type_counter'].values()) * 100
        print(f"    {func_type:15s}: {count:4d} 次 ({percentage:5.1f}%)")
    
    # 4. 每月动作数对比
    print("\n[4] 每月动作数统计")
    llm_avg = sum(llm_stats['monthly_action_counts']) / len(llm_stats['monthly_action_counts'])
    ppo_avg = sum(ppo_stats['monthly_action_counts']) / len(ppo_stats['monthly_action_counts'])
    llm_max = max(llm_stats['monthly_action_counts'])
    ppo_max = max(ppo_stats['monthly_action_counts'])
    llm_min = min(llm_stats['monthly_action_counts'])
    ppo_min = min(ppo_stats['monthly_action_counts'])
    
    print(f"  LLM: 平均 {llm_avg:.1f} 个/月, 最多 {llm_max} 个, 最少 {llm_min} 个")
    print(f"  PPO: 平均 {ppo_avg:.1f} 个/月, 最多 {ppo_max} 个, 最少 {ppo_min} 个")
    
    # 5. 动作选择差异分析
    print("\n[5] 动作选择差异分析")
    all_func_ids = set(llm_stats['func_id_counter'].keys()) | set(ppo_stats['func_id_counter'].keys())
    
    print("\n  功能ID使用差异:")
    for func_id in sorted(all_func_ids):
        llm_count = llm_stats['func_id_counter'].get(func_id, 0)
        ppo_count = ppo_stats['func_id_counter'].get(func_id, 0)
        diff = ppo_count - llm_count
        func_name = {6: 'RES', 10: 'RND', 11: 'RND', 13: 'Retail', 14: 'Public', 15: 'Office', 16: 'Green', 17: 'Station'}.get(func_id, f'ID{func_id}')
        
        if diff != 0:
            print(f"    {func_id:2d} ({func_name:8s}): LLM={llm_count:4d}, PPO={ppo_count:4d}, 差异={diff:+4d}")
    
    # 6. 动作序列相似度（前几个月）
    print("\n[6] 动作序列相似度（前5个月）")
    for month in range(1, 6):
        llm_file = Path(llm_dir) / f'actions_month_{month:02d}.txt'
        ppo_file = Path(ppo_dir) / f'actions_month_{month:02d}.txt'
        
        if llm_file.exists() and ppo_file.exists():
            llm_actions = parse_action_file(llm_file)
            ppo_actions = parse_action_file(ppo_file)
            
            # 计算相似度（相同位置相同动作的比例）
            min_len = min(len(llm_actions), len(ppo_actions))
            if min_len > 0:
                matches = sum(1 for i in range(min_len) if llm_actions[i] == ppo_actions[i])
                similarity = matches / min_len * 100
                print(f"  Month {month:02d}: {matches}/{min_len} 相同 ({similarity:.1f}%)")
    
    print("\n" + "="*80)

if __name__ == "__main__":
    main()

