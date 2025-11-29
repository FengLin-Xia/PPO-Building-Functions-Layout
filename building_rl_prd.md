# 📄 建筑功能分层强化学习系统 PRD（含项目架构与代码骨架）
**Version 0.1 – 2025/11/16**

---

# 目录（Table of Contents）

- [0. 项目目标](#0-项目目标)
- [1. 功能范围](#1-功能范围)
- [2. 核心数据结构](#2-核心数据结构)
- [3. 强化学习问题定义](#3-强化学习问题定义)
- [4. 奖励设计](#4-奖励设计)
- [5. 架构设计（配置-契约-模块）](#5-架构设计配置-契约-模块)
- [6. 项目目录结构](#6-项目目录结构)
- [7. 完整代码骨架（可直接丢给 Cursor ）](#7-完整代码骨架可直接丢给-cursor-)
- [8. 验收标准](#8-验收标准)
- [9. 扩展规划](#9-扩展规划)

---

# 0. 项目目标

我们希望构建一个支持城市建筑**垂直功能布局（楼层功能叠加）**的强化学习环境，实现：

- 在多栋建筑中为每层选择合理功能  
- 遵循真实城市规则（底层商服、上层办公/住宅、车站连接等）  
- 满足主功能占比约束（>0.5）  
- 允许通过 YAML 配置修改规则  
- 代码结构模块化、可扩展  

最终环境将用于后续城市生成 AI 系统中的一个重要决策模块。

---

# 1. 功能范围

## ✔ 本期包含

- 多建筑楼层功能决策  
- 主功能约束  
- 底-中-顶层功能偏好奖励  
- 局部连续性奖励（≤4 层）  
- 车站层水平对齐奖励  
- 完整配置驱动  
- gym-like 环境

## ❌ 本期不包含

- 建筑形体变化  
- 精确体积计算  
- 全局城市规划指标（密度/交通流量等）  
- 多智能体协作  

---

# 2. 核心数据结构

## 2.1 主功能类型（建筑级别）

| 编码 | 主功能     |
|------|------------|
| 0–2  | EDU（教育） |
| 3–5  | IND（工业） |
| 6–8  | RES（居住） |
| 9–11 | RND（研发） |

## 2.2 分层功能类型（楼层级）

| ID | 名称       | 状态 | 逻辑                             |
|----|------------|------|----------------------------------|
| 12 | 层级居住   | ❌   | 本期禁用                         |
| 13 | 零售       | ✔   | 靠地面加分，靠车站加分           |
| 14 | 公共空间   | ✔   | 同上                             |
| 15 | 办公       | ✔   | 非底层加分、连续 ≤4 层加分       |
| 16 | 绿地       | ✔   | 顶层奖励、邻车站层奖励           |
| 17 | 车站       | ✔   | 非底层、水平对齐奖励             |

---

# 3. 强化学习问题定义

## 3.1 状态空间（State）

示例观测设计（可调整）：

- `building_id_normalized`（当前建筑索引归一化）  
- `floor_index_normalized`（当前楼层索引归一化）  
- 主功能 one-hot（4 维，对应 EDU/IND/RES/RND）  

未来可扩展：

- 上下楼层功能  
- 全场车站分布信息等  

## 3.2 动作空间（Action）

对当前楼层选择一个分层功能（限定为已启用功能）：

```text
action ∈ {13, 14, 15, 16, 17}
在代码里用的是：
action 是可用分层功能 ID 列表 _available_func_ids 的索引。

3.3 Episode 结束
所有建筑的所有楼层都完成决策

在 episode_end 时计算：

主功能占比约束罚则

连续功能段奖励（例如 office 连续 ≤4 层）

车站对齐全局奖励等

4. 奖励设计
奖励分为：

层级奖励（per-step）

建筑级奖励（episode_end per-building）

全局级奖励（episode_end per-city，预留）

4.1 层级奖励
4.1.1 零售（13） & 公共空间（14）
规则：

越靠近地面奖励越高

越靠近车站所在层奖励越高

可采用：

text
复制代码
height_reward = max(0, 1 - α * floor_index)
station_prox_reward = max(0, 1 - β * |floor_index - z_station|)
总奖励为两者线性组合，权重由配置控制。

4.1.2 办公（15）
规则：

非底层奖励

连续层奖励在 episode_end 中统一处理（≤4 层有正向叠加）

4.1.3 绿地（16）
规则：

顶层额外奖励

与车站所在层相邻（|z_green - z_station| = 1）有加分

4.1.4 车站（17）
规则：

禁止放在 0 层（底层），如发生则惩罚

对齐奖励：同一楼层上有多栋建筑设置车站，则按 count-1 给予奖励，鼓励形成水平交通层

4.2 建筑级奖励
主功能占比约束
若一栋建筑中，“主功能相关的层功能占比” < 0.5，则给予较大惩罚：

text
复制代码
if ratio < min_ratio:
    reward -= penalty
目前用“楼层数比例”近似体积比例，后续可替换为真实体量计算。

连续功能段奖励
例如办公（OFFICE）：

对每栋建筑，统计同一功能的连续段长度列表

对每个长度 k，若 k ≤ 4，则奖励 k * bonus_per_layer，超过 4 不再增加奖励（封顶）

4.3 全局级奖励（预留）
本期不启用，但架构可以轻松增加：

公共空间、绿地在整个场地的分布均衡性

车站网络的整体连通度等

5. 架构设计（配置-契约-模块）
5.1 配置层（YAML）
使用 config/config.yaml 控制：

主功能编码映射

分层功能是否启用及命名

各类奖励参数（权重、阈值、惩罚等）

环境整体参数（建筑数量、默认层数等）

5.2 契约层（接口）
RewardRule 接口
python
复制代码
class RewardRule(Protocol):
    def on_step(self, city_state: CityState, building_id: int,
                floor_index: int, action_func_id: int) -> float:
        ...

    def on_episode_end(self, city_state: CityState) -> float:
        ...
所有奖励逻辑都通过实现 RewardRule 来注入，便于扩展与调试。

Env 接口
环境遵循 gym 风格：

python
复制代码
reset() -> obs, info
step(action) -> obs, reward, terminated, truncated, info
5.3 模块层
ConfigManager（本质是 loader.py 中的逻辑）

RewardEngine：统一管理多条 RewardRule

CityState / BuildingState / FloorState：环境状态管理

BuildingEnv：具体的 gym 环境类

6. 项目目录结构
text
复制代码
city_building_rl/
  config/
    config.yaml
    loader.py

  core/
    types.py
    building_state.py

  reward/
    base.py
    rules.py
    engine.py

  envs/
    building_env.py

  main_example.py
7. 完整代码骨架（可直接丢给 Cursor ）
7.1 config/config.yaml
yaml
复制代码
functions:
  main_types:
    EDU:
      ids: [0, 1, 2]
    IND:
      ids: [3, 4, 5]
    RES:
      ids: [6, 7, 8]
    RND:
      ids: [9, 10, 11]

  layer_functions:
    - id: 12
      name: "residential_layer"
      enabled: false
    - id: 13
      name: "retail"
      enabled: true
    - id: 14
      name: "public_space"
      enabled: true
    - id: 15
      name: "office"
      enabled: true
    - id: 16
      name: "green"
      enabled: true
    - id: 17
      name: "station"
      enabled: true

reward:
  main_function:
    min_ratio: 0.5
    penalty: 100.0

  stack:
    max_bonus_length: 4
    bonus_per_layer: 1.0

  retail_public:
    height_alpha: 0.15
    height_weight: 1.0
    station_beta: 0.2
    station_weight: 0.5

  office:
    non_ground_bonus: 0.5
    ground_penalty: 0.0
    adjacency_bonus: 0.2

  green:
    rooftop_bonus: 3.0
    station_adjacency_bonus: 1.0

  station:
    forbid_ground: true
    ground_penalty: 50.0
    alignment_weight: 2.0

env:
  max_floors_default: 20
  num_buildings: 10
  use_global_reward: false
7.2 config/loader.py
python
复制代码
# config/loader.py
from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List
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
    )
7.3 core/types.py
python
复制代码
# core/types.py
from __future__ import annotations
from enum import Enum
from typing import Optional


class MainFunctionType(str, Enum):
    EDU = "EDU"
    IND = "IND"
    RES = "RES"
    RND = "RND"


class LayerFunction(str, Enum):
    RES_LAYER = "residential_layer"
    RETAIL = "retail"
    PUBLIC = "public_space"
    OFFICE = "office"
    GREEN = "green"
    STATION = "station"

    @staticmethod
    def from_id(func_id: int) -> Optional["LayerFunction"]:
        mapping = {
            12: LayerFunction.RES_LAYER,
            13: LayerFunction.RETAIL,
            14: LayerFunction.PUBLIC,
            15: LayerFunction.OFFICE,
            16: LayerFunction.GREEN,
            17: LayerFunction.STATION,
        }
        return mapping.get(func_id)
7.4 core/building_state.py
python
复制代码
# core/building_state.py
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional, Dict
from .types import MainFunctionType, LayerFunction


@dataclass
class FloorState:
    index: int  # 0-based
    function: Optional[LayerFunction] = None


@dataclass
class BuildingState:
    id: int
    x: float
    y: float
    orientation_b: float
    main_type: MainFunctionType
    max_floors: int
    floors: List[FloorState] = field(default_factory=list)

    def __post_init__(self):
        if not self.floors:
            self.floors = [FloorState(index=i) for i in range(self.max_floors)]

    def set_floor_function(self, floor_index: int, func: LayerFunction) -> None:
        self.floors[floor_index].function = func

    def get_floor_function(self, floor_index: int) -> Optional[LayerFunction]:
        return self.floors[floor_index].function

    def get_station_floors(self) -> List[int]:
        return [f.index for f in self.floors if f.function == LayerFunction.STATION]

    def get_function_segments(self) -> Dict[LayerFunction, List[int]]:
        """
        返回：每种功能对应的一组连续段长度列表，例如：
        { OFFICE: [2, 3], RETAIL: [1] }
        """
        segments: Dict[LayerFunction, List[int]] = {}
        current_func: Optional[LayerFunction] = None
        current_len = 0

        for floor in self.floors:
            if floor.function is None:
                if current_func is not None and current_len > 0:
                    segments.setdefault(current_func, []).append(current_len)
                current_func = None
                current_len = 0
                continue

            if floor.function == current_func:
                current_len += 1
            else:
                if current_func is not None and current_len > 0:
                    segments.setdefault(current_func, []).append(current_len)
                current_func = floor.function
                current_len = 1

        if current_func is not None and current_len > 0:
            segments.setdefault(current_func, []).append(current_len)

        return segments


@dataclass
class CityState:
    buildings: List[BuildingState]

    def get_building_by_id(self, bid: int) -> BuildingState:
        return next(b for b in self.buildings if b.id == bid)

    def get_station_layer_counts(self) -> Dict[int, int]:
        """
        统计每一层上有多少建筑设置了车站。
        返回: {floor_index: count}
        """
        counts: Dict[int, int] = {}
        for b in self.buildings:
            for z in b.get_station_floors():
                counts[z] = counts.get(z, 0) + 1
        return counts
7.5 reward/base.py
python
复制代码
# reward/base.py
from __future__ import annotations
from typing import Protocol
from core.building_state import CityState


class RewardRule(Protocol):
    def on_step(
        self,
        city_state: CityState,
        building_id: int,
        floor_index: int,
        action_func_id: int,
    ) -> float:
        """
        在每一步（单层决策）被调用，返回局部奖励。
        """
        ...

    def on_episode_end(self, city_state: CityState) -> float:
        """
        episode 结束时被调用，计算建筑级/全局级奖励。
        """
        ...
7.6 reward/engine.py
python
复制代码
# reward/engine.py
from __future__ import annotations
from typing import List
from .base import RewardRule
from core.building_state import CityState


class RewardEngine:
    def __init__(self, rules: List[RewardRule]):
        self.rules = rules

    def compute_step_reward(
        self,
        city_state: CityState,
        building_id: int,
        floor_index: int,
        action_func_id: int,
    ) -> float:
        return sum(
            rule.on_step(city_state, building_id, floor_index, action_func_id)
            for rule in self.rules
        )

    def compute_episode_reward(self, city_state: CityState) -> float:
        return sum(rule.on_episode_end(city_state) for rule in self.rules)
7.7 reward/rules.py
python
复制代码
# reward/rules.py
from __future__ import annotations
from dataclasses import dataclass
from typing import List
from .base import RewardRule
from config.loader import GlobalConfig
from core.building_state import CityState
from core.types import LayerFunction, MainFunctionType


@dataclass
class RetailPublicRule(RewardRule):
    cfg: GlobalConfig

    def on_step(
        self,
        city_state: CityState,
        building_id: int,
        floor_index: int,
        action_func_id: int,
    ) -> float:
        func = LayerFunction.from_id(action_func_id)
        if func not in (LayerFunction.RETAIL, LayerFunction.PUBLIC):
            return 0.0

        reward = 0.0
        rp_cfg = self.cfg.reward_retail_public

        # 1) 楼层高度奖励（越靠近地面越高）
        height_reward = max(0.0, 1.0 - rp_cfg.height_alpha * floor_index)
        reward += rp_cfg.height_weight * height_reward

        # 2) 车站靠近奖励（基于当前城市状态）
        building = city_state.get_building_by_id(building_id)
        station_floors = building.get_station_floors()
        if station_floors:
            nearest_station = min(station_floors, key=lambda z: abs(z - floor_index))
            station_prox = max(
                0.0,
                1.0 - rp_cfg.station_beta * abs(floor_index - nearest_station),
            )
            reward += rp_cfg.station_weight * station_prox

        return reward

    def on_episode_end(self, city_state: CityState) -> float:
        return 0.0


@dataclass
class OfficeRule(RewardRule):
    cfg: GlobalConfig

    def on_step(
        self,
        city_state: CityState,
        building_id: int,
        floor_index: int,
        action_func_id: int,
    ) -> float:
        func = LayerFunction.from_id(action_func_id)
        if func != LayerFunction.OFFICE:
            return 0.0

        office_cfg = self.cfg.reward_office
        reward = 0.0

        # 非底层奖励 / 惩罚
        if floor_index > 0:
            reward += office_cfg.non_ground_bonus
        else:
            reward -= office_cfg.ground_penalty

        return reward

    def on_episode_end(self, city_state: CityState) -> float:
        # 处理连续 <=4 层的 stack 奖励
        stack_cfg = self.cfg.reward_stack
        total = 0.0

        for b in city_state.buildings:
            segments = b.get_function_segments()
            office_segments = segments.get(LayerFunction.OFFICE, [])
            for k in office_segments:
                capped_k = min(k, stack_cfg.max_bonus_length)
                total += capped_k * stack_cfg.bonus_per_layer

        return total


@dataclass
class GreenRule(RewardRule):
    cfg: GlobalConfig

    def on_step(
        self,
        city_state: CityState,
        building_id: int,
        floor_index: int,
        action_func_id: int,
    ) -> float:
        func = LayerFunction.from_id(action_func_id)
        if func != LayerFunction.GREEN:
            return 0.0

        green_cfg = self.cfg.reward_green
        building = city_state.get_building_by_id(building_id)
        reward = 0.0

        # 顶层奖励
        if floor_index == building.max_floors - 1:
            reward += green_cfg.rooftop_bonus

        # 与车站层相邻奖励
        station_floors = building.get_station_floors()
        for z in station_floors:
            if abs(z - floor_index) == 1:
                reward += green_cfg.station_adjacency_bonus
                break

        return reward

    def on_episode_end(self, city_state: CityState) -> float:
        return 0.0


@dataclass
class StationRule(RewardRule):
    cfg: GlobalConfig

    def on_step(
        self,
        city_state: CityState,
        building_id: int,
        floor_index: int,
        action_func_id: int,
    ) -> float:
        func = LayerFunction.from_id(action_func_id)
        if func != LayerFunction.STATION:
            return 0.0

        st_cfg = self.cfg.reward_station
        reward = 0.0

        # 禁止底层
        if st_cfg.forbid_ground and floor_index == 0:
            reward -= st_cfg.ground_penalty

        return reward

    def on_episode_end(self, city_state: CityState) -> float:
        st_cfg = self.cfg.reward_station
        total = 0.0
        station_layer_counts = city_state.get_station_layer_counts()

        for z, count in station_layer_counts.items():
            # count-1 表示对齐效果，1 个站点本身不算对齐
            if count > 1:
                total += st_cfg.alignment_weight * (count - 1)

        return total


@dataclass
class MainFunctionRatioRule(RewardRule):
    cfg: GlobalConfig

    def on_step(
        self,
        city_state: CityState,
        building_id: int,
        floor_index: int,
        action_func_id: int,
    ) -> float:
        # 主功能比例在 episode_end 统一计算
        return 0.0

    def on_episode_end(self, city_state: CityState) -> float:
        """
        episode 结束时，对每栋建筑检查：
        - 若主功能对应功能体积/层数比例 < min_ratio，则给予 penalty。
        """
        mf_cfg = self.cfg.reward_main
        penalty_total = 0.0

        # 简化：先按“楼层数比例”近似，真实体积之后可替换
        for b in city_state.buildings:
            # TODO: 根据 b.main_type 映射到一组 LayerFunction
            # 比如 EDU 主功能 -> PUBLIC / OFFICE 等等，这里先示例 RES
            main_related_functions: List[LayerFunction] = []
            if b.main_type == MainFunctionType.RES:
                main_related_functions = [LayerFunction.RES_LAYER]
            # 其他类型的映射可在后续扩展中补全

            if not main_related_functions:
                continue

            total_floors = len(b.floors)
            if total_floors == 0:
                continue

            main_count = sum(
                1
                for f in b.floors
                if f.function in main_related_functions
            )
            ratio = main_count / total_floors

            if ratio < mf_cfg.min_ratio:
                penalty_total -= mf_cfg.penalty

        return penalty_total
7.8 envs/building_env.py
python
复制代码
# envs/building_env.py
from __future__ import annotations
import gym
from gym import spaces
import numpy as np
from typing import Tuple, Dict, Any, List

from config.loader import load_config, GlobalConfig
from core.building_state import CityState, BuildingState
from core.types import MainFunctionType, LayerFunction
from reward.engine import RewardEngine
from reward.rules import (
    RetailPublicRule,
    OfficeRule,
    GreenRule,
    StationRule,
    MainFunctionRatioRule,
)


class BuildingEnv(gym.Env):
    """
    单 agent、逐层决策的建筑功能分层环境。
    每一步：选择当前 (building_id, floor_index) 的层功能。
    """

    metadata = {"render.modes": ["human"]}

    def __init__(self, config_path: str | None = None):
        super().__init__()
        self.cfg: GlobalConfig = load_config(config_path)

        # 允许的 layer function id 列表（过滤掉 disabled 的）
        self._available_func_ids: List[int] = [
            lf.id for lf in self.cfg.layer_functions if lf.enabled
        ]

        # 动作空间：离散，对应功能 id 的索引
        self.action_space = spaces.Discrete(len(self._available_func_ids))

        # 观测空间：示例为 [building_id_norm, floor_index_norm, main_type_onehot(4)]
        obs_dim = 2 + 4
        self.observation_space = spaces.Box(
            low=0.0,
            high=1.0,
            shape=(obs_dim,),
            dtype=np.float32,
        )

        self.city_state: CityState = self._init_city_state()
        self.reward_engine = RewardEngine(
            rules=[
                RetailPublicRule(self.cfg),
                OfficeRule(self.cfg),
                GreenRule(self.cfg),
                StationRule(self.cfg),
                MainFunctionRatioRule(self.cfg),
            ]
        )

        self._current_building_idx: int = 0
        self._current_floor_idx: int = 0

    def _init_city_state(self) -> CityState:
        # 简单随机生成一批建筑，真实项目里你可以从外部数据导入
        buildings: List[BuildingState] = []
        main_types_cycle = list(self.cfg.main_types.keys())

        for i in range(self.cfg.env.num_buildings):
            main_type_name = main_types_cycle[i % len(main_types_cycle)]
            main_type = MainFunctionType(main_type_name)

            b = BuildingState(
                id=i,
                x=float(i),     # 占位
                y=float(i),     # 占位
                orientation_b=0.0,
                main_type=main_type,
                max_floors=self.cfg.env.max_floors_default,
            )
            buildings.append(b)

        return CityState(buildings=buildings)

    # === Gym 标准接口 ===

    def reset(self, *, seed: int | None = None, options: Dict[str, Any] | None = None):
        super().reset(seed=seed)
        self.city_state = self._init_city_state()
        self._current_building_idx = 0
        self._current_floor_idx = 0
        obs = self._get_observation()
        return obs, {}

    def step(self, action: int) -> Tuple[np.ndarray, float, bool, bool, Dict[str, Any]]:
        """
        action 是对 _available_func_ids 的索引。
        """
        func_id = self._available_func_ids[action]
        building = self.city_state.buildings[self._current_building_idx]

        # 设置当前楼层的功能
        func_enum = LayerFunction.from_id(func_id)
        if func_enum is None:
            raise ValueError(f"Invalid layer function id: {func_id}")
        building.set_floor_function(self._current_floor_idx, func_enum)

        # 基于规则计算 step reward
        step_reward = self.reward_engine.compute_step_reward(
            self.city_state,
            building_id=building.id,
            floor_index=self._current_floor_idx,
            action_func_id=func_id,
        )

        # 移动到下一个 (building, floor)
        truncated, terminated = self._advance_pointer()

        # 若 episode 结束，叠加 episode_end 奖励
        if terminated:
            step_reward += self.reward_engine.compute_episode_reward(self.city_state)

        obs = self._get_observation()
        info: Dict[str, Any] = {}

        return obs, step_reward, terminated, truncated, info

    def _advance_pointer(self) -> Tuple[bool, bool]:
        """
        更新当前 decision pointer。
        返回：
        - truncated (bool)
        - terminated (bool)
        """
        self._current_floor_idx += 1
        building = self.city_state.buildings[self._current_building_idx]

        if self._current_floor_idx >= building.max_floors:
            self._current_floor_idx = 0
            self._current_building_idx += 1

        if self._current_building_idx >= len(self.city_state.buildings):
            # 所有建筑所有楼层都决策完 → episode 结束
            terminated = True
            truncated = False
        else:
            terminated = False
            truncated = False

        return truncated, terminated

    def _get_observation(self) -> np.ndarray:
        if self._current_building_idx >= len(self.city_state.buildings):
            # episode 已结束时返回一个零向量（可按需改）
            return np.zeros(self.observation_space.shape, dtype=np.float32)

        b = self.city_state.buildings[self._current_building_idx]
        max_b = max(len(self.city_state.buildings) - 1, 1)
        building_id_norm = self._current_building_idx / max_b
        floor_idx_norm = self._current_floor_idx / max(1, b.max_floors - 1)

        main_type_onehot = np.zeros(4, dtype=np.float32)
        idx_map = {
            MainFunctionType.EDU: 0,
            MainFunctionType.IND: 1,
            MainFunctionType.RES: 2,
            MainFunctionType.RND: 3,
        }
        main_idx = idx_map[b.main_type]
        main_type_onehot[main_idx] = 1.0

        obs = np.concatenate(
            [
                np.array([building_id_norm, floor_idx_norm], dtype=np.float32),
                main_type_onehot,
            ]
        )
        return obs

    def render(self, mode: str = "human"):
        print(
            f"Current building: {self._current_building_idx}, floor: {self._current_floor_idx}"
        )
7.9 main_example.py
python
复制代码
# main_example.py
from envs.building_env import BuildingEnv


def main():
    env = BuildingEnv()
    obs, info = env.reset()
    done = False
    truncated = False
    total_reward = 0.0

    while not (done or truncated):
        # 随机动作，测试环境逻辑
        action = env.action_space.sample()
        obs, reward, done, truncated, info = env.step(action)
        total_reward += reward

    print("Episode finished, total reward:", total_reward)


if __name__ == "__main__":
    main()
8. 验收标准
8.1 功能正确性
当某建筑主功能对应的层功能占比 < 0.5 时，episode 总 reward 中出现明显惩罚。

顶层设置绿地比非顶层有更高的平均奖励。

底层设置车站会触发惩罚。

高层零售 / 公共空间的 reward 显著低于低层。

8.2 配置驱动性
调整 config.yaml 中的 reward 权重可改变策略倾向，无需改动 Python 代码。

通过修改 enabled 字段即可启用 / 禁用某层功能类型。

8.3 结构清晰
所有奖励逻辑均通过 RewardRule 子类实现，不允许在 Env 中硬编码魔法数。

Env 中功能类型的处理依赖 LayerFunction / MainFunctionType，而非直接写死 ID。

9. 扩展规划
启用 12（分层居住）并为其设计高层优先、与主功能 RES 关联的奖励结构。

按建筑设置不同的 max_floors，模拟真实城市中高低差。

增加“模式奖励”，例如“下商上居”“下公中办上住”等典型开发模式。

用建筑几何体积或面积替代简单楼层计数，实现更精确的主功能占比。

增加多智能体版本（每栋楼一个 agent），升级为 MARL 场景。