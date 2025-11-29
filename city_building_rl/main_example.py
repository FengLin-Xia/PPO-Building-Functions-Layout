# main_example.py
from city_building_rl.envs.building_env_1117 import BuildingEnv1117


def main():
    # 使用BuildingEnv1117（支持数据加载和动作输出）
    env = BuildingEnv1117(mode="training")
    obs, info = env.reset(seed=42)
    terminated = False
    truncated = False
    total_reward = 0.0

    while not (terminated or truncated):
        # 随机动作，测试环境逻辑
        action = env.action_space.sample()
        obs, reward, terminated, truncated, info = env.step(action)
        total_reward += reward

    print("Episode finished, total reward:", total_reward)


if __name__ == "__main__":
    main()
