# config/loader.py
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional
import yaml
import os


@dataclass
class MainFunctionConfig:
    ids: List[int]


@dataclass
class LayerFunctionConfig:
    id: int
    name: str
    enabled: bool


@dataclass
class RewardMainFunctionConfig:
    min_ratio: float
    penalty: float
    step_bonus: float = 0.8  # 主功能ID在step时的基础奖励
    height_weight: float = 0.5  # 高度奖励权重（可选，类似RETAIL）
    height_alpha: float = 0.1  # 高度衰减系数（可选）
    ratio_penalty_scale: float = 10.0  # 线性惩罚的scale参数
    ratio_penalty_min_floors: int = 1  # 前N层不惩罚（1=前1层不惩罚）
    ind_ground_weight: float = 2.0  # IND底层奖励权重（类似retail/public）
    ind_ground_alpha: float = 0.15  # IND底层奖励衰减系数（类似retail/public）
    ind_non_ground_penalty: float = 5.0  # IND底层外惩罚（floor_index > 0时给惩罚）


@dataclass
class RewardStackConfig:
    max_bonus_length: int
    bonus_per_layer: float


@dataclass
class RewardRetailPublicConfig:
    height_alpha: float
    height_weight: float
    station_beta: float
    station_weight: float
    non_ground_penalty: float = 5.0  # 底层外惩罚（floor_index > 0时给惩罚）


@dataclass
class RewardOfficeConfig:
    non_ground_bonus: float
    ground_penalty: float
    adjacency_bonus: float


@dataclass
class RewardGreenConfig:
    rooftop_bonus: float
    station_adjacency_bonus: float


@dataclass
class RewardStationConfig:
    forbid_ground: bool
    ground_penalty: float
    alignment_weight: float


@dataclass
class EnvConfig:
    max_floors_default: int
    num_buildings: int
    use_global_reward: bool


@dataclass
class Env1117Config:
    max_slot_height: int
    monthly_action_budget: int
    data_dir: Optional[str] = None  # 数据目录，可选
    episode_months: Optional[int] = None  # episode持续月数，None表示自动检测
    slots_per_month: Optional[int] = None  # 每月新增slot数量，None表示自动检测


@dataclass
class PPOTrainingConfig:
    """PPO算法超参数配置"""
    policy: str = "MlpPolicy"
    n_steps: int = 2048
    batch_size: int = 64
    learning_rate: float = 3e-4
    gamma: float = 0.99
    gae_lambda: float = 0.95
    clip_range: float = 0.2
    ent_coef: float = 0.0
    vf_coef: float = 0.5
    max_grad_norm: float = 0.5
    verbose: int = 1


@dataclass
class CheckpointConfig:
    """Checkpoint保存配置"""
    enabled: bool = True
    save_freq: int = 50000
    save_path: str = "./checkpoints/"
    name_prefix: str = "ppo_building"


@dataclass
class TrainingOutputConfig:
    """训练输出配置"""
    model_path: str = "ppo_building_final"
    progress_bar: bool = True


@dataclass
class TrainingConfig:
    """训练配置"""
    mode: str = "episode"  # "episode" 或 "timestep"
    target_episodes: int = 10
    max_timesteps: int = 10000
    total_timesteps: Optional[int] = None  # 仅当 mode == "timestep" 时使用
    n_envs: int = 1
    env_config_path: Optional[str] = None
    env_type: str = "building_env_1117"  # 环境类型: "building_env" 或 "building_env_1117"
    ppo: PPOTrainingConfig = field(default_factory=PPOTrainingConfig)
    checkpoint: CheckpointConfig = field(default_factory=CheckpointConfig)
    output: TrainingOutputConfig = field(default_factory=TrainingOutputConfig)


@dataclass
class GlobalConfig:
    main_types: Dict[str, MainFunctionConfig]
    layer_functions: List[LayerFunctionConfig]
    reward_main: RewardMainFunctionConfig
    reward_stack: RewardStackConfig
    reward_retail_public: RewardRetailPublicConfig
    reward_office: RewardOfficeConfig
    reward_green: RewardGreenConfig
    reward_station: RewardStationConfig
    env: EnvConfig
    env_1117: Optional[Env1117Config] = None
    training: Optional[TrainingConfig] = None


def _load_env_1117_config(env_1117_raw: dict, config_file_path: str | None = None) -> Optional[Env1117Config]:
    """
    加载env_1117配置，支持自动检测
    
    Args:
        env_1117_raw: 原始配置字典
    
    Returns:
        Env1117Config对象或None
    """
    if not env_1117_raw:
        return None
    
    max_slot_height = env_1117_raw.get("max_slot_height", 5)
    monthly_action_budget = env_1117_raw.get("monthly_action_budget", 3)
    data_dir = env_1117_raw.get("data_dir")
    episode_months = env_1117_raw.get("episode_months")
    slots_per_month = env_1117_raw.get("slots_per_month")
    
    # 如果提供了data_dir且需要自动检测，执行检测
    if data_dir:
        from ..core.slot_loader import SlotDataLoader
        from pathlib import Path
        
        # 处理相对路径：如果路径不是绝对路径，相对于配置文件所在目录
        data_dir_path = Path(data_dir)
        if not data_dir_path.is_absolute():
            # 获取配置文件所在目录
            if config_file_path:
                config_file_dir = Path(config_file_path).parent
            else:
                config_file_dir = Path(__file__).parent
            # 配置文件在config目录，data目录在项目根目录
            data_dir_path = config_file_dir.parent.parent / data_dir_path
        
        detected = SlotDataLoader.detect_config_from_files(data_dir_path)
        
        # 如果episode_months为null且检测到值，使用检测值
        if episode_months is None and detected['episode_months'] > 0:
            episode_months = detected['episode_months']
            print(f"[配置] 从文件自动检测 episode_months: {episode_months}")
        elif episode_months is None:
            # 如果检测失败，使用默认值
            episode_months = 12
            print(f"[配置] 无法从文件检测 episode_months，使用默认值: {episode_months}")
        
        # 如果slots_per_month为null且检测到值，使用检测值
        if slots_per_month is None and detected['slots_per_month'] > 0:
            slots_per_month = detected['slots_per_month']
            print(f"[配置] 从文件自动检测 slots_per_month: {slots_per_month}")
        elif slots_per_month is None:
            # 如果检测失败，使用默认值
            slots_per_month = 2
            print(f"[配置] 无法从文件检测 slots_per_month，使用默认值: {slots_per_month}")
    else:
        # 如果没有提供data_dir，使用默认值
        if episode_months is None:
            episode_months = 12
        if slots_per_month is None:
            slots_per_month = 2
    
    return Env1117Config(
        max_slot_height=max_slot_height,
        monthly_action_budget=monthly_action_budget,
        data_dir=data_dir,
        episode_months=episode_months,
        slots_per_month=slots_per_month,
    )


def _load_training_config(training_raw: dict) -> Optional[TrainingConfig]:
    """
    加载训练配置
    
    Args:
        training_raw: 原始训练配置字典
    
    Returns:
        TrainingConfig对象或None
    """
    if not training_raw:
        return None
    
    mode = training_raw.get("mode", "episode")
    target_episodes = training_raw.get("target_episodes", 10)
    max_timesteps = training_raw.get("max_timesteps", 10000)
    total_timesteps = training_raw.get("total_timesteps")
    n_envs = training_raw.get("n_envs", 1)
    env_config_path = training_raw.get("env_config_path")
    env_type = training_raw.get("env_type", "building_env_1117")
    
    # PPO 配置
    ppo_raw = training_raw.get("ppo", {})
    
    # 处理learning_rate：可能是字符串（如"3e-4"）或数字
    learning_rate = ppo_raw.get("learning_rate", 3e-4)
    if isinstance(learning_rate, str):
        learning_rate = float(learning_rate)
    
    ppo_config = PPOTrainingConfig(
        policy=ppo_raw.get("policy", "MlpPolicy"),
        n_steps=ppo_raw.get("n_steps", 2048),
        batch_size=ppo_raw.get("batch_size", 64),
        learning_rate=learning_rate,
        gamma=ppo_raw.get("gamma", 0.99),
        gae_lambda=ppo_raw.get("gae_lambda", 0.95),
        clip_range=ppo_raw.get("clip_range", 0.2),
        ent_coef=ppo_raw.get("ent_coef", 0.0),
        vf_coef=ppo_raw.get("vf_coef", 0.5),
        max_grad_norm=ppo_raw.get("max_grad_norm", 0.5),
        verbose=ppo_raw.get("verbose", 1),
    )
    
    # Checkpoint 配置
    checkpoint_raw = training_raw.get("checkpoint", {})
    checkpoint_config = CheckpointConfig(
        enabled=checkpoint_raw.get("enabled", True),
        save_freq=checkpoint_raw.get("save_freq", 50000),
        save_path=checkpoint_raw.get("save_path", "./checkpoints/"),
        name_prefix=checkpoint_raw.get("name_prefix", "ppo_building"),
    )
    
    # 输出配置
    output_raw = training_raw.get("output", {})
    output_config = TrainingOutputConfig(
        model_path=output_raw.get("model_path", "ppo_building_final"),
        progress_bar=output_raw.get("progress_bar", True),
    )
    
    return TrainingConfig(
        mode=mode,
        target_episodes=target_episodes,
        max_timesteps=max_timesteps,
        total_timesteps=total_timesteps,
        n_envs=n_envs,
        env_config_path=env_config_path,
        env_type=env_type,
        ppo=ppo_config,
        checkpoint=checkpoint_config,
        output=output_config,
    )


def load_config(path: str | None = None) -> GlobalConfig:
    """Load YAML config and parse into dataclasses."""
    if path is None:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        path = os.path.join(base_dir, "config.yaml")

    with open(path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)

    main_types = {
        name: MainFunctionConfig(ids=cfg["ids"])
        for name, cfg in raw["functions"]["main_types"].items()
    }

    layer_functions = [
        LayerFunctionConfig(
            id=item["id"],
            name=item["name"],
            enabled=item.get("enabled", True),
        )
        for item in raw["functions"]["layer_functions"]
    ]

    reward_cfg = raw["reward"]
    env_cfg = raw["env"]

    return GlobalConfig(
        main_types=main_types,
        layer_functions=layer_functions,
        reward_main=RewardMainFunctionConfig(
            min_ratio=reward_cfg["main_function"]["min_ratio"],
            penalty=reward_cfg["main_function"]["penalty"],
            step_bonus=reward_cfg["main_function"].get("step_bonus", 0.8),
            height_weight=reward_cfg["main_function"].get("height_weight", 0.5),
            height_alpha=reward_cfg["main_function"].get("height_alpha", 0.1),
            ratio_penalty_scale=reward_cfg["main_function"].get("ratio_penalty_scale", 10.0),
            ratio_penalty_min_floors=reward_cfg["main_function"].get("ratio_penalty_min_floors", 1),
            ind_ground_weight=reward_cfg["main_function"].get("ind_ground_weight", 2.0),
            ind_ground_alpha=reward_cfg["main_function"].get("ind_ground_alpha", 0.15),
            ind_non_ground_penalty=reward_cfg["main_function"].get("ind_non_ground_penalty", 5.0),
        ),
        reward_stack=RewardStackConfig(
            max_bonus_length=reward_cfg["stack"]["max_bonus_length"],
            bonus_per_layer=reward_cfg["stack"]["bonus_per_layer"],
        ),
        reward_retail_public=RewardRetailPublicConfig(
            height_alpha=reward_cfg["retail_public"]["height_alpha"],
            height_weight=reward_cfg["retail_public"]["height_weight"],
            station_beta=reward_cfg["retail_public"]["station_beta"],
            station_weight=reward_cfg["retail_public"]["station_weight"],
            non_ground_penalty=reward_cfg["retail_public"].get("non_ground_penalty", 5.0),
        ),
        reward_office=RewardOfficeConfig(
            non_ground_bonus=reward_cfg["office"]["non_ground_bonus"],
            ground_penalty=reward_cfg["office"]["ground_penalty"],
            adjacency_bonus=reward_cfg["office"]["adjacency_bonus"],
        ),
        reward_green=RewardGreenConfig(
            rooftop_bonus=reward_cfg["green"]["rooftop_bonus"],
            station_adjacency_bonus=reward_cfg["green"]["station_adjacency_bonus"],
        ),
        reward_station=RewardStationConfig(
            forbid_ground=reward_cfg["station"]["forbid_ground"],
            ground_penalty=reward_cfg["station"]["ground_penalty"],
            alignment_weight=reward_cfg["station"]["alignment_weight"],
        ),
        env=EnvConfig(
            max_floors_default=env_cfg["max_floors_default"],
            num_buildings=env_cfg["num_buildings"],
            use_global_reward=env_cfg["use_global_reward"],
        ),
        env_1117=_load_env_1117_config(raw.get("env_1117", {}), config_file_path=path),
        training=_load_training_config(raw.get("training", {})),
    )


# 为了向后兼容，保留旧的ConfigManager接口
class ConfigManager:
    """向后兼容的配置管理器"""
    
    def __init__(self, config_path: str | None = None):
        self._config = load_config(config_path)
    
    def get(self, key_path: str, default=None):
        """向后兼容的get方法"""
        keys = key_path.split('.')
        value = self._config
        
        for key in keys:
            if hasattr(value, key):
                value = getattr(value, key)
            else:
                return default
        return value
    
    def get_enabled_floor_functions(self) -> List[int]:
        return [lf.id for lf in self._config.layer_functions if lf.enabled]
    
    def get_main_function_ranges(self) -> Dict[str, List[int]]:
        return {name: cfg.ids for name, cfg in self._config.main_types.items()}
    
    def is_floor_function_enabled(self, func_id: int) -> bool:
        for lf in self._config.layer_functions:
            if lf.id == func_id:
                return lf.enabled
        return False
    
    def get_floor_function_name(self, func_id: int) -> str:
        for lf in self._config.layer_functions:
            if lf.id == func_id:
                return lf.name
        return f"未知功能{func_id}"


_config_manager: ConfigManager | None = None


def get_config_manager(config_path: str | None = None) -> ConfigManager:
    """获取全局配置管理器实例（单例模式）"""
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigManager(config_path)
    return _config_manager
