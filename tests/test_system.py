"""系统测试脚本"""
import sys
import os
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

def test_imports():
    """测试所有模块导入"""
    print("测试模块导入...")
    try:
        from city_building_rl.config.loader import ConfigManager
        print("✓ ConfigManager 导入成功")
        
        from city_building_rl.core.types import MainFunctionType, FloorFunctionType
        print("✓ Types 导入成功")
        
        from city_building_rl.core.building_state import BuildingState, CityState
        print("✓ BuildingState 导入成功")
        
        from city_building_rl.reward.base import RewardRule
        print("✓ RewardRule 导入成功")
        
        from city_building_rl.reward.engine import RewardEngine
        print("✓ RewardEngine 导入成功")
        
        from city_building_rl.envs.building_env import BuildingEnv
        print("✓ BuildingEnv 导入成功")
        
        return True
    except Exception as e:
        print(f"✗ 导入失败: {e}")
        return False

def test_config():
    """测试配置加载"""
    print("\n测试配置加载...")
    try:
        from city_building_rl.config.loader import get_config_manager
        config = get_config_manager()
        
        enabled_funcs = config.get_enabled_floor_functions()
        print(f"✓ 启用的功能: {enabled_funcs}")
        
        main_funcs = config.get_main_function_ranges()
        print(f"✓ 主功能映射: {main_funcs}")
        
        return True
    except Exception as e:
        print(f"✗ 配置加载失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_env():
    """测试环境创建"""
    print("\n测试环境创建...")
    try:
        from city_building_rl.envs.building_env import BuildingEnv
        
        # 使用固定配置测试
        building_configs = [(0, 5), (6, 4)]
        env = BuildingEnv(building_configs=building_configs, seed=42)
        print(f"✓ 环境创建成功")
        print(f"  - 动作空间: {env.action_space}")
        print(f"  - 状态空间: {env.observation_space}")
        print(f"  - 启用的动作: {env.get_action_meanings()}")
        
        # 测试reset
        obs = env.reset()
        print(f"✓ Reset成功，状态形状: {obs.shape}")
        
        # 测试step
        action = 0
        obs, reward, done, info = env.step(action)
        print(f"✓ Step成功，奖励: {reward:.2f}")
        
        return True
    except Exception as e:
        print(f"✗ 环境测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("="*60)
    print("建筑功能分层强化学习系统 - 系统测试")
    print("="*60)
    
    results = []
    results.append(("模块导入", test_imports()))
    results.append(("配置加载", test_config()))
    results.append(("环境测试", test_env()))
    
    print("\n" + "="*60)
    print("测试结果汇总:")
    print("="*60)
    for name, result in results:
        status = "✓ 通过" if result else "✗ 失败"
        print(f"{name}: {status}")
    
    all_passed = all(r for _, r in results)
    if all_passed:
        print("\n🎉 所有测试通过！系统配置完成。")
    else:
        print("\n⚠️  部分测试失败，请检查错误信息。")
    
    sys.exit(0 if all_passed else 1)

