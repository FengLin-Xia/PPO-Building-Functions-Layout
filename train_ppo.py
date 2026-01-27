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
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any
import shutil

from city_building_rl.envs.building_env_1117 import BuildingEnv1117
from city_building_rl.envs.action_mask_wrapper import ActionMaskWrapper
from city_building_rl.config.loader import load_config


class EpisodeSamplingCallback(BaseCallback):
    """
    在训练过程中选择6个不同时间的episode，保存其数据用于展示学习过程。
    
    功能：
    - 根据训练数量选择6个不同时间的episode
    - 为每个选中的episode运行一次推理，保存与推理输出相同格式的数据
    - 每个episode一个文件夹，里面包含训练参数文件
    - 6个小文件夹放在一个大文件夹里，大文件夹用时间戳命名
    - 大文件夹放在 actions_output 目录下
    """
    
    def __init__(
        self,
        model: PPO,
        env_config_path: Optional[str],
        total_episodes: int,
        training_cfg: Any = None,
        seed: Optional[int] = None,
        verbose: int = 1
    ):
        """
        Args:
            model: PPO模型实例
            env_config_path: 环境配置文件路径
            total_episodes: 总episode数量（用于计算采样点）
            training_cfg: 训练配置对象（用于保存训练参数）
            seed: 随机种子（用于推理时保持一致）
            verbose: 详细程度
        """
        super().__init__(verbose)
        self.model = model
        self.env_config_path = env_config_path
        self.total_episodes = total_episodes
        self.training_cfg = training_cfg
        self.seed = seed
        self.episode_count = 0
        self.last_dones = None
        self.step_count = 0
        
        # 计算6个采样点（均匀分布）
        if total_episodes <= 6:
            # 如果总episode数少于等于6，每个都采样
            self.sample_episodes = list(range(1, total_episodes + 1))
        else:
            # 均匀分布：包括第1个、中间4个、最后一个
            indices = np.linspace(1, total_episodes, 6, dtype=int)
            self.sample_episodes = sorted(set(indices))  # 去重并排序
        
        # 创建输出目录
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.base_output_dir = Path("actions_output") / f"training_samples_{timestamp}"
        self.base_output_dir.mkdir(parents=True, exist_ok=True)
        
        # 记录已保存的episode
        self.saved_episodes = set()
        
        if self.verbose > 0:
            print(f"\n[EpisodeSamplingCallback] 将采样以下episode: {self.sample_episodes}")
            print(f"[EpisodeSamplingCallback] 输出目录: {self.base_output_dir}")
    
    def _on_step(self) -> bool:
        self.step_count += 1
        
        # 检查是否有 episode 结束
        infos = self.locals.get("infos", [])
        if isinstance(infos, list):
            for info in infos:
                if isinstance(info, dict) and "episode" in info:
                    self.episode_count += 1
                    episode_info = info["episode"]
                    episode_length = episode_info.get("l", 0)
                    episode_reward = episode_info.get("r", 0.0)
                    
                    if self.verbose > 0:
                        print(f"\n[Episode {self.episode_count}/{self.total_episodes}] Length: {episode_length}, Reward: {episode_reward:.2f}")
                    
                    # 检查是否需要采样这个episode
                    if self.episode_count in self.sample_episodes and self.episode_count not in self.saved_episodes:
                        self._save_episode_data(self.episode_count, episode_reward, episode_length)
                        self.saved_episodes.add(self.episode_count)
        
        # 方法2：如果 Monitor 没有记录，使用 done 信号（备用方案）
        dones = self.locals.get("dones", [])
        if dones is not None and len(dones) > 0:
            if self.last_dones is None:
                self.last_dones = np.array(dones) if isinstance(dones, (list, np.ndarray)) else dones
            else:
                if isinstance(dones, (list, np.ndarray)) and isinstance(self.last_dones, (list, np.ndarray)):
                    dones_arr = np.array(dones)
                    last_dones_arr = np.array(self.last_dones)
                    for i in range(len(dones_arr)):
                        if not last_dones_arr[i] and dones_arr[i]:
                            # 新的 episode 结束（通过done信号检测）
                            self.episode_count += 1
                            
                            if self.verbose > 0:
                                print(f"\n[Episode {self.episode_count}/{self.total_episodes}] completed (via done signal)")
                            
                            # 检查是否需要采样这个episode
                            if self.episode_count in self.sample_episodes and self.episode_count not in self.saved_episodes:
                                # 注意：通过done信号检测时，无法直接获取reward，使用0作为占位符
                                self._save_episode_data(self.episode_count, 0.0, 0)
                                self.saved_episodes.add(self.episode_count)
                    
                    self.last_dones = dones_arr.copy()
        
        return True  # 继续训练
    
    def _save_episode_data(self, episode_num: int, episode_reward: float, episode_length: int):
        """
        保存指定episode的数据
        
        Args:
            episode_num: episode编号
            episode_reward: episode奖励
            episode_length: episode长度
        """
        if self.verbose > 0:
            print(f"\n[保存Episode {episode_num}数据] 开始运行推理...")
        
        # 创建episode专用文件夹
        episode_dir = self.base_output_dir / f"episode_{episode_num:04d}"
        episode_dir.mkdir(parents=True, exist_ok=True)
        
        # 创建推理环境
        env = BuildingEnv1117(
            config_path=self.env_config_path,
            seed=self.seed,
            mode="inference"  # 推理模式，会输出动作文件
        )
        env = ActionMaskWrapper(env)
        
        # 设置输出目录
        obs, info = env.reset(options={"output_dir": str(episode_dir)})
        
        # 运行推理（使用当前模型）
        total_reward = 0.0
        step_count = 0
        done = False
        
        while not done:
            action_mask = env.get_action_mask()
            action, _ = self.model.predict(obs, deterministic=True)
            obs, reward, terminated, truncated, info = env.step(action)
            total_reward += reward
            step_count += 1
            done = terminated or truncated
        
        # 确保所有月份的动作都已输出
        env.output_all_monthly_actions()
        
        # 输出所有奖励明细
        env.output_all_reward_details()
        
        # 获取环境内部的total_reward（包含episode结束奖励）
        env_total_reward = env.unwrapped.total_reward
        
        # 保存推理摘要
        summary_file = episode_dir / "inference_summary.txt"
        with open(summary_file, 'w', encoding='utf-8') as f:
            f.write("Inference Summary\n")
            f.write("="*60 + "\n")
            f.write(f"Episode Number: {episode_num}\n")
            f.write(f"Config: {self.env_config_path or 'default'}\n")
            f.write(f"Seed: {self.seed or 'None'}\n")
            f.write(f"Deterministic: True\n")
            f.write(f"Total steps: {step_count}\n")
            f.write(f"Total reward (manual): {total_reward:.2f}\n")
            f.write(f"Total reward (from env): {env_total_reward:.2f}\n")
            f.write(f"Final month: {env.unwrapped.current_month}\n")
        
        # 保存训练参数
        self._save_training_params(episode_dir, episode_num, episode_reward, episode_length)
        
        if self.verbose > 0:
            print(f"[保存Episode {episode_num}数据] 完成！数据保存在: {episode_dir}")
    
    def _save_training_params(self, episode_dir: Path, episode_num: int, episode_reward: float, episode_length: int):
        """
        保存训练参数到文件
        
        Args:
            episode_dir: episode文件夹路径
            episode_num: episode编号
            episode_reward: episode奖励（从训练中获取）
            episode_length: episode长度（从训练中获取）
        """
        params_file = episode_dir / "training_params.txt"
        
        with open(params_file, 'w', encoding='utf-8') as f:
            f.write("Training Parameters\n")
            f.write("="*60 + "\n")
            f.write(f"Episode Number: {episode_num}\n")
            f.write(f"Total Episodes: {self.total_episodes}\n")
            f.write(f"Episode Reward (from training): {episode_reward:.2f}\n")
            f.write(f"Episode Length (from training): {episode_length}\n")
            f.write(f"Training Step Count: {self.step_count}\n")
            f.write(f"\n")
            
            # PPO模型参数
            f.write("PPO Model Parameters:\n")
            f.write("-"*60 + "\n")
            if self.training_cfg and hasattr(self.training_cfg, 'ppo'):
                ppo_cfg = self.training_cfg.ppo
                f.write(f"Policy: {ppo_cfg.policy}\n")
                f.write(f"Learning Rate: {ppo_cfg.learning_rate}\n")
                f.write(f"Gamma: {ppo_cfg.gamma}\n")
                f.write(f"GAE Lambda: {ppo_cfg.gae_lambda}\n")
                f.write(f"Clip Range: {ppo_cfg.clip_range}\n")
                f.write(f"Ent Coef: {ppo_cfg.ent_coef}\n")
                f.write(f"VF Coef: {ppo_cfg.vf_coef}\n")
                f.write(f"Max Grad Norm: {ppo_cfg.max_grad_norm}\n")
                f.write(f"N Steps: {ppo_cfg.n_steps}\n")
                f.write(f"Batch Size: {ppo_cfg.batch_size}\n")
            else:
                # 如果无法获取配置，尝试从模型对象获取
                f.write(f"Policy: {str(type(self.model.policy))}\n")
                f.write(f"Learning Rate: {getattr(self.model, 'learning_rate', 'N/A')}\n")
                f.write(f"Gamma: {getattr(self.model, 'gamma', 'N/A')}\n")
                f.write(f"GAE Lambda: {getattr(self.model, 'gae_lambda', 'N/A')}\n")
                f.write(f"Clip Range: {getattr(self.model, 'clip_range', 'N/A')}\n")
                f.write(f"Ent Coef: {getattr(self.model, 'ent_coef', 'N/A')}\n")
                f.write(f"VF Coef: {getattr(self.model, 'vf_coef', 'N/A')}\n")
                f.write(f"Max Grad Norm: {getattr(self.model, 'max_grad_norm', 'N/A')}\n")
            f.write(f"\n")
            
            # 环境配置
            f.write("Environment Config:\n")
            f.write("-"*60 + "\n")
            f.write(f"Config Path: {self.env_config_path or 'default'}\n")
            f.write(f"Seed: {self.seed or 'None'}\n")
            f.write(f"\n")
            
            # 采样信息
            f.write("Sampling Info:\n")
            f.write("-"*60 + "\n")
            f.write(f"Sample Episodes: {self.sample_episodes}\n")
            f.write(f"Current Episode: {episode_num}\n")
            f.write(f"Saved Episodes: {sorted(self.saved_episodes)}\n")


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
        
        # Episode 采样 callback（用于保存学习过程展示数据）
        episode_sampling_callback = EpisodeSamplingCallback(
            model=model,
            env_config_path=env_config_path,
            total_episodes=training_cfg.target_episodes,
            training_cfg=training_cfg,
            seed=getattr(cfg.env_1117, 'seed', None) if cfg.env_1117 else None,
            verbose=1
        )
        callbacks.append(episode_sampling_callback)
    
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
