# train_ppo.py
"""
PPO training script for the building_rl environment.

使用 BuildingEnv1117 环境进行训练。
"""

from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import CheckpointCallback, BaseCallback, CallbackList
from stable_baselines3.common.monitor import Monitor
from stable_baselines3.common.env_util import make_vec_env
import os
import argparse
import numpy as np

from city_building_rl.envs.building_env_1117 import BuildingEnv1117
from city_building_rl.envs.action_mask_wrapper import ActionMaskWrapper
from city_building_rl.config.loader import load_config


class EpisodeStopCallback(BaseCallback):
    """当达到指定 episode 数量时停止训练"""
    def __init__(self, target_episodes: int, verbose=0):
        super().__init__(verbose)
        self.target_episodes = target_episodes
        self.episode_count = 0
        self.last_dones = None
        self.step_count = 0
        self.debug_printed = False
    
    def _on_step(self) -> bool:
        self.step_count += 1
        
        # 调试：打印前几次step的信息结构（仅一次）
        if not self.debug_printed and self.step_count <= 3:
            infos = self.locals.get("infos", [])
            dones = self.locals.get("dones", [])
            if self.verbose > 0:
                print(f"\n[Debug Step {self.step_count}] infos type: {type(infos)}, len: {len(infos) if isinstance(infos, list) else 'N/A'}")
                if isinstance(infos, list) and len(infos) > 0:
                    print(f"  First info keys: {list(infos[0].keys()) if isinstance(infos[0], dict) else 'N/A'}")
                print(f"  dones type: {type(dones)}, value: {dones}")
            if self.step_count == 3:
                self.debug_printed = True
        
        # 检查是否有 episode 结束
        # 方法1：检查 Monitor 的 episode 信息（最可靠）
        infos = self.locals.get("infos", [])
        if isinstance(infos, list):
            for info in infos:
                if isinstance(info, dict) and "episode" in info:
                    self.episode_count += 1
                    episode_info = info["episode"]
                    episode_length = episode_info.get("l", 0)
                    episode_reward = episode_info.get("r", 0.0)
                    if self.verbose > 0:
                        print(f"\n[Episode {self.episode_count}/{self.target_episodes}] Length: {episode_length}, Reward: {episode_reward:.2f}")
                    
                    if self.episode_count >= self.target_episodes:
                        if self.verbose > 0:
                            print(f"\n[OK] Reached target of {self.target_episodes} episodes. Stopping training.")
                        return False  # 停止训练
        
        # 方法2：如果 Monitor 没有记录，使用 done 信号（备用方案）
        # 检查是否有新的 episode 结束（done 从 False 变为 True）
        dones = self.locals.get("dones", [])
        if dones is not None and len(dones) > 0:
            # 初始化 last_dones（第一次）
            if self.last_dones is None:
                self.last_dones = np.array(dones) if isinstance(dones, (list, np.ndarray)) else dones
            else:
                # 检查是否有新的 episode 结束
                if isinstance(dones, (list, np.ndarray)) and isinstance(self.last_dones, (list, np.ndarray)):
                    dones_arr = np.array(dones)
                    last_dones_arr = np.array(self.last_dones)
                    for i in range(len(dones_arr)):
                        if not last_dones_arr[i] and dones_arr[i]:
                            # 新的 episode 结束（通过done信号检测）
                            self.episode_count += 1
                            if self.verbose > 0:
                                print(f"\n[Episode {self.episode_count}/{self.target_episodes}] completed (via done signal)")
                            
                            if self.episode_count >= self.target_episodes:
                                if self.verbose > 0:
                                    print(f"\n[OK] Reached target of {self.target_episodes} episodes. Stopping training.")
                                return False  # 停止训练
                    self.last_dones = dones_arr.copy()
        
        return True  # 继续训练


def make_env(env_config_path=None, env_type="building_env_1117"):
    """
    创建单个环境实例，并包一层 Monitor 和 ActionMaskWrapper。
    
    Args:
        env_config_path: 环境配置文件路径
        env_type: 环境类型（目前只支持 "building_env_1117"）
    
    Returns:
        包装了Monitor和ActionMaskWrapper的环境实例
    """
    if env_type != "building_env_1117":
        raise ValueError(f"Unsupported env_type: {env_type}. Only 'building_env_1117' is supported.")
    
    # 训练模式：不输出动作文件
    env = BuildingEnv1117(config_path=env_config_path, mode="training")
    # 添加动作掩码包装器（自动过滤非法动作）
    env = ActionMaskWrapper(env)
    # 添加Monitor（记录episode信息）
    env = Monitor(env)
    return env


def main(config_path=None):
    """
    主训练函数
    
    Args:
        config_path: 配置文件路径，如果为None则使用默认配置
    """
    # ========= 0. 加载配置 =========
    cfg = load_config(config_path)
    
    # 如果没有训练配置，使用默认值
    if cfg.training is None:
        from city_building_rl.config.loader import TrainingConfig
        training_cfg = TrainingConfig()
        print("[警告] 未找到训练配置，使用默认值")
    else:
        training_cfg = cfg.training
    
    # ========= 1. 创建向量环境 =========
    env_config_path = training_cfg.env_config_path
    # 从配置读取环境类型，默认为 building_env_1117
    env_type = getattr(training_cfg, 'env_type', 'building_env_1117')
    vec_env = make_vec_env(
        lambda: make_env(env_config_path=env_config_path, env_type=env_type),
        n_envs=training_cfg.n_envs
    )

    # ========= 2. 创建 PPO 模型 =========
    ppo_cfg = training_cfg.ppo
    print("[信息] 使用PPO训练，动作掩码由ActionMaskWrapper自动处理")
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

    # ========= 3. Callback：定期存 checkpoint 和 episode 停止 =========
    callbacks = []
    
    # Checkpoint callback
    if training_cfg.checkpoint.enabled:
        checkpoint_path = training_cfg.checkpoint.save_path
        os.makedirs(checkpoint_path, exist_ok=True)
        checkpoint_callback = CheckpointCallback(
            save_freq=training_cfg.checkpoint.save_freq,
            save_path=checkpoint_path,
            name_prefix=training_cfg.checkpoint.name_prefix,
        )
        callbacks.append(checkpoint_callback)
    
    # Episode 停止 callback（仅在 episode 模式下使用）
    if training_cfg.mode == "episode":
        episode_stop_callback = EpisodeStopCallback(
            target_episodes=training_cfg.target_episodes,
            verbose=1
        )
        callbacks.append(episode_stop_callback)
    
    # 组合多个 callbacks
    if len(callbacks) > 1:
        callback_list = CallbackList(callbacks)
    elif len(callbacks) == 1:
        callback_list = callbacks[0]
    else:
        callback_list = None

    # ========= 4. 开始训练 =========
    if training_cfg.mode == "episode":
        # Episode 模式：使用 max_timesteps 作为上限，实际由 callback 控制停止
        total_timesteps = training_cfg.max_timesteps
        print(f"Starting training in episode mode: {training_cfg.target_episodes} episodes (max {total_timesteps} steps)...")
    else:
        # Timestep 模式：使用 total_timesteps
        if training_cfg.total_timesteps is None:
            raise ValueError("timestep 模式下必须设置 total_timesteps")
        total_timesteps = training_cfg.total_timesteps
        print(f"Starting training in timestep mode: {total_timesteps} steps...")
    
    model.learn(
        total_timesteps=total_timesteps,
        callback=callback_list,
        progress_bar=training_cfg.output.progress_bar
    )

    # ========= 5. 保存最终模型 =========
    model.save(training_cfg.output.model_path)
    print(f"Training finished. Model saved to {training_cfg.output.model_path}.zip")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train PPO agent on BuildingEnv")
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="Path to config file (default: use default config.yaml)"
    )
    args = parser.parse_args()
    
    main(config_path=args.config)


