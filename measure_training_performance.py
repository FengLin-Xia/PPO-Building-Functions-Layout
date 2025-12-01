# measure_training_performance.py
"""
按照外援建议，测量collect时间和train时间，定位性能瓶颈
"""
import time
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.monitor import Monitor
from stable_baselines3.common.env_util import make_vec_env
from city_building_rl.envs.building_env_1117 import BuildingEnv1117
from city_building_rl.envs.action_mask_wrapper import ActionMaskWrapper
from city_building_rl.config.loader import load_config


class PerformanceCallback(BaseCallback):
    """测量每个episode的collect时间和train时间"""
    def __init__(self, verbose=0):
        super().__init__(verbose)
        self.episode_count = 0
        self.collect_start_time = None
        self.collect_end_time = None
        self.train_start_time = None
        self.train_end_time = None
        self.last_dones = None
        
    def _on_step(self) -> bool:
        # 检测episode开始（从done=True变为False，或第一次step）
        dones = self.locals.get("dones", [])
        if dones is not None and len(dones) > 0:
            if self.last_dones is None:
                self.last_dones = [False] * len(dones)
            
            # 检查是否有新的episode开始（done从True变为False）
            for i in range(len(dones)):
                if self.last_dones[i] and not dones[i]:
                    # 新episode开始，记录collect开始时间
                    self.collect_start_time = time.time()
                    if self.verbose > 0:
                        print(f"\n[Episode {self.episode_count + 1}] Starting collection...")
            
            # 检查是否有episode结束（done从False变为True）
            for i in range(len(dones)):
                if not self.last_dones[i] and dones[i]:
                    # Episode结束，记录collect结束时间
                    self.collect_end_time = time.time()
                    collect_time = self.collect_end_time - (self.collect_start_time or time.time())
                    
                    # 检查Monitor的episode信息
                    infos = self.locals.get("infos", [])
                    episode_length = None
                    episode_reward = None
                    if isinstance(infos, list) and len(infos) > 0:
                        for info in infos:
                            if isinstance(info, dict) and "episode" in info:
                                episode_info = info["episode"]
                                episode_length = episode_info.get("l", 0)
                                episode_reward = episode_info.get("r", 0.0)
                                break
                    
                    self.episode_count += 1
                    if self.verbose > 0:
                        print(f"[Episode {self.episode_count}] Collection finished: {collect_time:.3f}s")
                        if episode_length is not None:
                            print(f"  Length: {episode_length}, Reward: {episode_reward:.2f}")
            
            self.last_dones = dones.copy() if isinstance(dones, (list, tuple)) else dones
        
        return True
    
    def _on_rollout_end(self) -> None:
        """每次rollout结束（收集完n_steps后）会调用，此时开始训练"""
        if self.train_start_time is None:
            # 第一次rollout结束，开始计时
            self.train_start_time = time.time()
            if self.verbose > 0:
                print(f"[Train] Starting first update (timesteps: {self.num_timesteps})...")
        else:
            # 记录上一次train的结束时间
            self.train_end_time = time.time()
            if self.train_start_time is not None:
                train_time = self.train_end_time - self.train_start_time
                if self.verbose > 0:
                    print(f"[Train] Update finished: {train_time:.3f}s")
            # 开始新的train计时
            self.train_start_time = time.time()
            if self.verbose > 0:
                print(f"[Train] Starting next update (timesteps: {self.num_timesteps})...")
    
    def _on_training_end(self) -> None:
        """训练结束"""
        if self.train_start_time is not None:
            self.train_end_time = time.time()
            train_time = self.train_end_time - self.train_start_time
            if self.verbose > 0:
                print(f"[Train] Final update finished: {train_time:.3f}s")
        
        # 打印总结
        if self.verbose > 0:
            print("\n" + "=" * 60)
            print("Performance Summary")
            print("=" * 60)
            print(f"Total episodes: {self.episode_count}")
            print("=" * 60)


def make_env(env_config_path=None):
    """创建单个环境实例"""
    env = BuildingEnv1117(config_path=env_config_path, mode="training")
    env = ActionMaskWrapper(env)
    env = Monitor(env)
    return env


def main():
    # 加载配置
    cfg = load_config()
    training_cfg = cfg.training
    
    # 创建向量环境
    env_config_path = training_cfg.env_config_path
    vec_env = make_vec_env(
        lambda: make_env(env_config_path=env_config_path),
        n_envs=training_cfg.n_envs
    )
    
    # 创建PPO模型
    ppo_cfg = training_cfg.ppo
    model = PPO(
        policy=ppo_cfg.policy,
        env=vec_env,
        verbose=ppo_cfg.verbose,
        n_steps=ppo_cfg.n_steps,
        batch_size=ppo_cfg.batch_size,
        learning_rate=ppo_cfg.learning_rate,
        gamma=ppo_cfg.gamma,
        gae_lambda=ppo_cfg.gae_lambda,
        clip_range=ppo_cfg.clip_range,
        ent_coef=ppo_cfg.ent_coef,
        vf_coef=ppo_cfg.vf_coef,
        max_grad_norm=ppo_cfg.max_grad_norm,
    )
    
    # 创建性能测量callback
    perf_callback = PerformanceCallback(verbose=1)
    
    # 开始训练（只训练少量episode用于测试）
    print("=" * 60)
    print("Performance Measurement Test")
    print("=" * 60)
    print(f"Target episodes: {training_cfg.target_episodes}")
    print(f"n_steps: {ppo_cfg.n_steps}, batch_size: {ppo_cfg.batch_size}")
    print("=" * 60)
    
    # 限制测试episode数量，快速查看结果
    test_episodes = min(10, training_cfg.target_episodes)  # 最多测试10个episode
    # 估算需要的timesteps（每个episode约975步）
    total_timesteps = test_episodes * 1000  # 稍微多给一些，确保能跑完
    print(f"Testing with {test_episodes} episodes (estimated {total_timesteps} timesteps)")
    print("=" * 60)
    model.learn(
        total_timesteps=total_timesteps,
        callback=perf_callback,
        progress_bar=training_cfg.output.progress_bar
    )
    
    print("\n" + "=" * 60)
    print("Performance Measurement Complete")
    print("=" * 60)


if __name__ == "__main__":
    main()

