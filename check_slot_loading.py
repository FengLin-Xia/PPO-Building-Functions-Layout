# check_slot_loading.py
"""检查slot加载逻辑"""

from pathlib import Path
from city_building_rl.envs.building_env_1117 import BuildingEnv1117
from city_building_rl.config.loader import load_config

def main():
    # 检查数据文件
    data_dir = Path('city_building_rl/data')
    files = sorted(data_dir.glob('export_month_*.txt'))
    print(f"总文件数: {len(files)}")
    
    # 统计每个文件的slot数量
    total_slots = 0
    for f in files[:10]:  # 前10个月
        content = f.read_text(encoding='utf-8')
        slots = len([l for l in content.strip().split(',') if l.strip()])
        print(f"{f.name}: {slots} slots")
        total_slots += slots
    print(f"前10个月总slot数: {total_slots}")
    
    # 检查环境初始化时的slot加载
    print("\n" + "="*60)
    print("检查环境初始化时的slot加载:")
    print("="*60)
    
    env = BuildingEnv1117(config_path=None, seed=42, mode="inference")
    obs, info = env.reset(seed=42)
    
    print(f"Reset后，已加载的slot数量: {len(env.slot_pool.get_all_slots())}")
    print(f"Reset后，可用slot数量: {len(env.slot_pool.get_available_slots())}")
    print(f"Reset后，动作空间: {env.action_space}")
    print(f"所有slot的ID: {[s.id for s in env.slot_pool.get_all_slots()]}")
    
    # 模拟加载所有月份
    print("\n" + "="*60)
    print("模拟加载所有月份:")
    print("="*60)
    
    cfg = load_config()
    episode_months = cfg.env_1117.episode_months
    print(f"Episode months: {episode_months}")
    
    # 重新创建环境
    env2 = BuildingEnv1117(config_path=None, seed=42, mode="inference")
    obs2, info2 = env2.reset(seed=42)
    
    # 加载所有月份的slot
    for month in range(1, episode_months + 1):
        env2.slot_pool.add_slots_this_month(month=month)
    
    print(f"加载所有月份后，已加载的slot数量: {len(env2.slot_pool.get_all_slots())}")
    print(f"加载所有月份后，可用slot数量: {len(env2.slot_pool.get_available_slots())}")
    print(f"最大slot ID: {max([s.id for s in env2.slot_pool.get_all_slots()], default=0)}")
    env2._update_action_space()
    print(f"加载所有月份后，动作空间: {env2.action_space}")

if __name__ == "__main__":
    main()

