# 🎁 奖励系统说明文档

## 目录
- [1. 奖励系统架构](#1-奖励系统架构)
- [2. 奖励规则总览](#2-奖励规则总览)
- [3. 详细奖励规则与数值](#3-详细奖励规则与数值)
- [4. 配置参数](#4-配置参数)
- [5. 奖励计算示例](#5-奖励计算示例)
- [6. 使用示例](#6-使用示例)

---

## 1. 奖励系统架构

### 1.1 核心组件

```
RewardEngine (奖励引擎)
    ├── RewardRule (奖励规则接口)
    │   ├── on_step()      # 步骤奖励（每步计算）
    │   └── on_episode_end() # Episode结束奖励
    │
    └── 具体规则实现
        ├── RetailPublicRule      # 零售/公共空间规则
        ├── OfficeRule            # 办公规则
        ├── GreenRule             # 绿地规则
        ├── StationRule           # 车站规则
        └── MainFunctionRatioRule # 主功能占比规则
```

### 1.2 奖励类型

奖励系统分为两类：

1. **步骤奖励（Step Reward）**
   - 在每次动作执行时计算
   - 基于当前动作和局部状态
   - 立即反馈

2. **Episode结束奖励（Episode End Reward）**
   - 在Episode结束时计算
   - 基于全局状态
   - 全局约束和优化目标

---

## 2. 奖励规则总览

| 规则 | 步骤奖励 | Episode结束奖励 | 适用功能 |
|------|---------|----------------|---------|
| **RetailPublicRule** | ✅ 高度奖励 + 车站靠近奖励 - 底层外惩罚 | ❌ | RETAIL (13), PUBLIC (14) |
| **OfficeRule** | ✅ 非底层奖励 | ✅ 连续段奖励 | OFFICE (15) |
| **GreenRule** | ✅ 顶层奖励 + 车站相邻奖励 | ❌ | GREEN (16) |
| **StationRule** | ✅ 底层惩罚 | ✅ 水平对齐奖励 | STATION (17) |
| **MainFunctionRatioRule** | ✅ 主功能奖励 / 非主功能惩罚 | ❌ | 主功能ID (0-11) |

---

## 3. 详细奖励规则与数值

### 3.1 RetailPublicRule（零售/公共空间规则）

#### 适用功能
- **RETAIL** (ID: 13)
- **PUBLIC** (ID: 14)

#### 步骤奖励计算

**1. 楼层高度奖励**
```
height_reward = max(0.0, 1.0 - 0.15 * floor_index)
reward += 2.0 * height_reward
```

**具体数值**：
- floor_index=0（底层第1层）: `2.0 * (1.0 - 0.15 * 0) = 2.0 * 1.0 = **+2.00**`
- floor_index=1（底层第2层）: `2.0 * (1.0 - 0.15 * 1) = 2.0 * 0.85 = **+1.70**`
- floor_index=2（第3层）: `2.0 * (1.0 - 0.15 * 2) = 2.0 * 0.70 = **+1.40**`
- floor_index=3（第4层）: `2.0 * (1.0 - 0.15 * 3) = 2.0 * 0.55 = **+1.10**`
- floor_index=4（第5层）: `2.0 * (1.0 - 0.15 * 4) = 2.0 * 0.40 = **+0.80**`

**2. 底层外惩罚**（新增）
```
if floor_index >= 2:
    reward -= 5.0
```

**说明**：底层定义为最下面两层（floor_index=0和1），禁止出现在底层外。

**具体数值**：
- floor_index=0, 1: **无惩罚**
- floor_index=2, 3, 4, ...: **-5.00**

**3. 车站靠近奖励**
```
nearest_station = min(station_indices, key=lambda z: abs(z - floor_index))
station_prox = max(0.0, 1.0 - 0.2 * abs(floor_index - nearest_station))
reward += 0.5 * station_prox
```

**具体数值**（假设车站在floor_index=2）：
- floor_index=2（同一层）: `0.5 * (1.0 - 0.2 * 0) = **+0.50**`
- floor_index=1或3（相邻1层）: `0.5 * (1.0 - 0.2 * 1) = **+0.40**`
- floor_index=0或4（相邻2层）: `0.5 * (1.0 - 0.2 * 2) = **+0.30**`
- floor_index=5（相邻3层）: `0.5 * max(0.0, 1.0 - 0.2 * 3) = **+0.20**`

**总奖励示例**：
- 底层第1层，无车站: **+2.00**
- 底层第2层，无车站: **+1.70**
- 第3层，无车站: `+1.40 - 5.00 = **-3.60**`
- 底层第1层，车站在第2层: `+2.00 + 0.40 = **+2.40**`

#### Episode结束奖励
- 无（返回0.0）

---

### 3.2 OfficeRule（办公规则）

#### 适用功能
- **OFFICE** (ID: 15)

#### 步骤奖励

**非底层奖励/惩罚**
```
if floor_index > 0:
    reward += 0.5
else:
    reward -= 0.0  # 无惩罚
```

**具体数值**：
- floor_index=0（底层）: **0.00**
- floor_index=1, 2, 3, ...: **+0.50**

#### Episode结束奖励

**连续段奖励**
```
for each office_segment in building:
    capped_length = min(segment_length, 4)
    reward += capped_length * 1.0
```

**具体数值**：
- 连续1层办公: `1 * 1.0 = **+1.0**`
- 连续2层办公: `2 * 1.0 = **+2.0**`
- 连续3层办公: `3 * 1.0 = **+3.0**`
- 连续4层办公: `4 * 1.0 = **+4.0**`
- 连续5层办公: `min(5, 4) * 1.0 = **+4.0**`（超过4层按4层计算）
- 2段办公（3层+1层）: `3 * 1.0 + 1 * 1.0 = **+4.0**`

---

### 3.3 GreenRule（绿地规则）

#### 适用功能
- **GREEN** (ID: 16)

#### 步骤奖励

**1. 顶层奖励**
```
if floor_index == max_height - 1:  # Slot: 4 (max_height=5)
    reward += 6.0
```

**具体数值**（假设max_height=5）：
- floor_index=4（顶层）: **+6.00**
- floor_index=0, 1, 2, 3: **0.00**

**2. 车站相邻奖励**
```
if abs(floor_index - station_floor_index) == 1:
    reward += 1.0
```

**具体数值**（假设车站在floor_index=2）：
- floor_index=1或3（相邻1层）: **+1.00**
- floor_index=0, 2, 4: **0.00**

**总奖励示例**：
- 顶层，无车站相邻: **+6.00**
- 顶层，车站在第3层: `+6.00 + 1.00 = **+7.00**`
- 第3层，车站在第2层: **+1.00**

#### Episode结束奖励
- 无（返回0.0）

---

### 3.4 StationRule（车站规则）

#### 适用功能
- **STATION** (ID: 17)

#### 步骤奖励

**底层惩罚**
```
if forbid_ground and floor_index == 0:
    reward -= 5.0
```

**具体数值**：
- floor_index=0（底层）: **-5.00**
- floor_index=1, 2, 3, ...: **0.00**

#### Episode结束奖励

**水平对齐奖励**
```
for each layer z with station_count > 1:
    reward += 2.0 * (station_count - 1)
```

**具体数值**：
- 第2层有1个车站: `2.0 * (1-1) = **0.0**`（不算对齐）
- 第2层有2个车站: `2.0 * (2-1) = **+2.0**`
- 第3层有3个车站: `2.0 * (3-1) = **+4.0**`
- 第4层有4个车站: `2.0 * (4-1) = **+6.0**`

---

### 3.5 MainFunctionRatioRule（主功能占比规则）

#### 适用功能
- **主功能ID** (0-11): EDU (0-2), IND (3-5), RES (6-8), RND (9-11)

#### 步骤奖励（主功能action）

**1. 基础奖励**
```
reward += 5.0
```

**2. 高度奖励**

**IND主功能（工厂）特殊处理**：
```
height_reward = max(0.0, 1.0 - 0.15 * floor_index)
reward += 2.0 * height_reward

if floor_index >= 2:
    reward -= 5.0  # 底层外惩罚
```

**IND主功能具体数值**：
- floor_index=0（底层第1层）: `5.0 + 2.0 * 1.0 = **+7.00**`
- floor_index=1（底层第2层）: `5.0 + 2.0 * 0.85 = **+6.70**`
- floor_index=2（第3层）: `5.0 + 2.0 * 0.70 - 5.0 = **+1.40**`
- floor_index=3（第4层）: `5.0 + 2.0 * 0.55 - 5.0 = **+1.10**`

**其他主功能（EDU/RES/RND）**：
```
height_reward = max(0.0, 1.0 - 0.1 * floor_index)
reward += 1.0 * height_reward
```

**其他主功能具体数值**：
- floor_index=0: `5.0 + 1.0 * 1.0 = **+6.00**`
- floor_index=1: `5.0 + 1.0 * 0.9 = **+5.90**`
- floor_index=2: `5.0 + 1.0 * 0.8 = **+5.80**`
- floor_index=3: `5.0 + 1.0 * 0.7 = **+5.70**`
- floor_index=4: `5.0 + 1.0 * 0.6 = **+5.60**`

#### 步骤奖励（非主功能action）

**主功能占比惩罚**（每步实时计算）
```
if total_floors > 1:  # 前1层不惩罚
    ratio = main_count / total_floors
    if ratio < 0.5:
        penalty = -30.0 * (0.5 - ratio)
```

**具体数值**：
- 占比0.5（刚好达标）: **0.00**（无惩罚）
- 占比0.4: `-30.0 * (0.5 - 0.4) = **-3.00**`
- 占比0.3: `-30.0 * (0.5 - 0.3) = **-6.00**`
- 占比0.2: `-30.0 * (0.5 - 0.2) = **-9.00**`
- 占比0.1: `-30.0 * (0.5 - 0.1) = **-12.00**`
- 占比0.0（无主功能）: `-30.0 * (0.5 - 0.0) = **-15.00**`

**说明**：
- 前1层不惩罚（`ratio_penalty_min_floors=1`），避免早期抖动
- 从第2层开始，如果主功能占比 < 0.5，给线性惩罚
- 惩罚强度：`ratio_penalty_scale=30.0`

#### Episode结束奖励
- 无（已改为step实时惩罚）

---

## 4. 配置参数

### 4.1 配置文件位置
`city_building_rl/config/config.yaml`

### 4.2 当前参数值

```yaml
reward:
  # 主功能占比规则
  main_function:
    min_ratio: 0.5                    # 最小主功能占比
    step_bonus: 5.0                   # 主功能基础奖励
    height_weight: 1.0                 # 其他主功能高度奖励权重
    height_alpha: 0.1                  # 其他主功能高度衰减系数
    ratio_penalty_scale: 30.0         # 非主功能惩罚系数
    ratio_penalty_min_floors: 1       # 前N层不惩罚
    # IND（工厂）特殊配置
    ind_ground_weight: 2.0            # IND底层奖励权重
    ind_ground_alpha: 0.15            # IND底层奖励衰减系数
    ind_non_ground_penalty: 5.0       # IND底层外惩罚

  # 连续段奖励（办公）
  stack:
    max_bonus_length: 4               # 最大奖励长度
    bonus_per_layer: 1.0               # 每层奖励值

  # 零售/公共空间规则
  retail_public:
    height_alpha: 0.15                 # 高度衰减系数
    height_weight: 2.0                  # 高度奖励权重
    station_beta: 0.2                  # 车站距离衰减系数
    station_weight: 0.5                 # 车站奖励权重
    non_ground_penalty: 5.0            # 底层外惩罚

  # 办公规则
  office:
    non_ground_bonus: 0.5              # 非底层奖励
    ground_penalty: 0.0                # 底层惩罚（0表示无惩罚）
    adjacency_bonus: 0.2               # 相邻奖励（当前未使用）

  # 绿地规则
  green:
    rooftop_bonus: 6.0                 # 顶层奖励
    station_adjacency_bonus: 1.0       # 车站相邻奖励

  # 车站规则
  station:
    forbid_ground: true                # 是否禁止底层
    ground_penalty: 5.0                # 底层惩罚
    alignment_weight: 2.0              # 水平对齐奖励权重
```

---

## 5. 奖励计算示例

### 示例1：底层零售（RETAIL）
- **功能**: RETAIL (13)
- **楼层**: floor_index=0（底层第1层）
- **无车站**
- **计算**:
  - 高度奖励: `2.0 * (1.0 - 0.15 * 0) = +2.00`
  - 底层外惩罚: 无（floor_index < 2）
  - 车站奖励: 无
  - **总奖励: +2.00**

### 示例2：第3层零售（违反底层限制）
- **功能**: RETAIL (13)
- **楼层**: floor_index=2（第3层）
- **无车站**
- **计算**:
  - 高度奖励: `2.0 * (1.0 - 0.15 * 2) = +1.40`
  - 底层外惩罚: `-5.00`
  - 车站奖励: 无
  - **总奖励: -3.60**

### 示例3：IND主功能（工厂）底层第1层
- **功能**: IND主功能 (3-5)
- **楼层**: floor_index=0（底层第1层）
- **计算**:
  - 基础奖励: `+5.00`
  - 高度奖励: `2.0 * (1.0 - 0.15 * 0) = +2.00`
  - 底层外惩罚: 无
  - **总奖励: +7.00**

### 示例4：IND主功能（工厂）第3层（违反底层限制）
- **功能**: IND主功能 (3-5)
- **楼层**: floor_index=2（第3层）
- **计算**:
  - 基础奖励: `+5.00`
  - 高度奖励: `2.0 * (1.0 - 0.15 * 2) = +1.40`
  - 底层外惩罚: `-5.00`
  - **总奖励: +1.40**

### 示例5：非主功能，主功能占比不足
- **功能**: OFFICE (15)
- **楼层**: floor_index=2（第3层）
- **状态**: 该slot已建3层，其中0层是主功能（占比=0.0）
- **计算**:
  - Office奖励: `+0.50`（非底层）
  - 主功能占比惩罚: `-30.0 * (0.5 - 0.0) = -15.00`
  - **总奖励: -14.50**

### 示例6：顶层绿地（有车站相邻）
- **功能**: GREEN (16)
- **楼层**: floor_index=4（顶层）
- **状态**: 车站在floor_index=3
- **计算**:
  - 顶层奖励: `+6.00`
  - 车站相邻奖励: `+1.00`（|4-3|=1）
  - **总奖励: +7.00**

### 示例7：底层车站（违反规则）
- **功能**: STATION (17)
- **楼层**: floor_index=0（底层）
- **计算**:
  - 底层惩罚: `-5.00`
  - **总奖励: -5.00**

### 示例8：Episode结束 - 水平对齐奖励
- **状态**: 第2层有3个车站，第3层有2个车站
- **计算**:
  - 第2层对齐奖励: `2.0 * (3-1) = +4.0`
  - 第3层对齐奖励: `2.0 * (2-1) = +2.0`
  - **总奖励: +6.0**

### 示例9：Episode结束 - 连续办公段奖励
- **状态**: 某建筑有连续5层办公
- **计算**:
  - 连续段奖励: `min(5, 4) * 1.0 = +4.0`
  - **总奖励: +4.0**

---

## 6. 使用示例

### 6.1 基本使用

```python
from city_building_rl.config.loader import load_config
from city_building_rl.reward.engine import RewardEngine
from city_building_rl.reward.rules import (
    RetailPublicRule,
    OfficeRule,
    GreenRule,
    StationRule,
    MainFunctionRatioRule,
)

# 加载配置
config = load_config()

# 创建奖励引擎
reward_engine = RewardEngine(
    rules=[
        RetailPublicRule(config),
        OfficeRule(config),
        GreenRule(config),
        StationRule(config),
        MainFunctionRatioRule(config),
    ]
)

# 计算步骤奖励
step_reward = reward_engine.compute_step_reward(
    city_state=city_state,
    building_id=0,
    floor_index=0,  # 底层
    action_func_id=13  # RETAIL
)
print(f"步骤奖励: {step_reward}")  # 输出: 步骤奖励: 2.0

# 计算Episode结束奖励
episode_reward = reward_engine.compute_episode_reward(city_state)
print(f"Episode奖励: {episode_reward}")
```

---

## 7. 奖励规则设计原则

1. **即时反馈**：步骤奖励提供即时反馈，鼓励/惩罚特定行为
2. **全局约束**：主功能占比惩罚确保满足全局约束
3. **功能特定**：每个规则只处理对应的功能，避免冲突
4. **可配置**：所有参数都可在配置文件中调整
5. **可扩展**：易于添加新的奖励规则

---

## 8. 重要说明

### 8.1 底层定义
- **底层**：最下面两层（floor_index=0和1）
- **底层外**：floor_index >= 2
- Retail、Public、工厂（IND）禁止出现在底层外

### 8.2 主功能约束
- 每个slot只能使用其自带的具体主功能ID（通过动作掩码强制）
- 主功能占比要求：>= 50%
- 惩罚在每步实时计算，从第2层开始生效

### 8.3 奖励优先级
- 步骤奖励：立即生效，影响每一步决策
- Episode结束奖励：全局优化，影响整体策略

---

**文档版本**: 2.0  
**最后更新**: 2024-11-30  
**相关文件**: 
- `city_building_rl/reward/rules.py`
- `city_building_rl/reward/engine.py`
- `city_building_rl/config/config.yaml`
