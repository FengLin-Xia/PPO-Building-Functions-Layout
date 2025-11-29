# 🎁 奖励系统说明文档

## 目录
- [1. 奖励系统架构](#1-奖励系统架构)
- [2. 奖励规则总览](#2-奖励规则总览)
- [3. 详细奖励规则](#3-详细奖励规则)
- [4. 配置参数](#4-配置参数)
- [5. 奖励计算流程](#5-奖励计算流程)
- [6. 使用示例](#6-使用示例)
- [7. 测试和验证](#7-测试和验证)

---

## 1. 奖励系统架构

### 1.1 核心组件

```
RewardEngine (奖励引擎)
    ├── RewardRule (奖励规则接口)
    │   ├── on_step()      # 步骤奖励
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

### 1.3 奖励计算时机

```
Episode开始
    ↓
每月循环:
    每月新增slot
    ↓
    执行K个动作:
        动作1 → compute_step_reward() → 即时奖励
        动作2 → compute_step_reward() → 即时奖励
        ...
    ↓
Episode结束 → compute_episode_reward() → 全局奖励
```

---

## 2. 奖励规则总览

| 规则 | 步骤奖励 | Episode结束奖励 | 适用功能 |
|------|---------|----------------|---------|
| **RetailPublicRule** | ✅ 高度奖励 + 车站靠近奖励 | ❌ | RETAIL (13), PUBLIC (14) |
| **OfficeRule** | ✅ 非底层奖励 | ✅ 连续段奖励 | OFFICE (15) |
| **GreenRule** | ✅ 顶层奖励 + 车站相邻奖励 | ❌ | GREEN (16) |
| **StationRule** | ✅ 底层惩罚 | ✅ 水平对齐奖励 | STATION (17) |
| **MainFunctionRatioRule** | ❌ | ✅ 主功能占比惩罚 | 主功能ID (0-11) |

---

## 3. 详细奖励规则

### 3.1 RetailPublicRule（零售/公共空间规则）

#### 适用功能
- **RETAIL** (ID: 13)
- **PUBLIC** (ID: 14)

#### 步骤奖励

**1. 楼层高度奖励**
```
height_reward = max(0.0, 1.0 - height_alpha * floor_index)
reward += height_weight * height_reward
```

**说明**：
- 越靠近地面（floor_index越小），奖励越高
- `height_alpha`: 高度衰减系数（默认0.15）
- `height_weight`: 高度奖励权重（默认1.0）

**示例**：
- floor_index=0（底层）: `1.0 - 0.15 * 0 = 1.0` → 奖励 = 1.0
- floor_index=3（第4层）: `1.0 - 0.15 * 3 = 0.55` → 奖励 = 0.55
- floor_index=5（第6层）: `max(0.0, 1.0 - 0.15 * 5) = 0.25` → 奖励 = 0.25

**2. 车站靠近奖励**
```
nearest_station = min(station_indices, key=lambda z: abs(z - floor_index))
station_prox = max(0.0, 1.0 - station_beta * abs(floor_index - nearest_station))
reward += station_weight * station_prox
```

**说明**：
- 如果该建筑有车站层，计算当前楼层到最近车站层的距离
- 距离越近，奖励越高
- `station_beta`: 距离衰减系数（默认0.2）
- `station_weight`: 车站奖励权重（默认0.5）

**示例**：
- 车站在floor_index=2，当前在floor_index=1: 
  - `abs(1-2) = 1` → `1.0 - 0.2 * 1 = 0.8` → 奖励 = 0.5 * 0.8 = 0.4
- 车站在floor_index=2，当前在floor_index=3:
  - `abs(3-2) = 1` → `1.0 - 0.2 * 1 = 0.8` → 奖励 = 0.5 * 0.8 = 0.4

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
    reward += non_ground_bonus  # 默认0.5
else:
    reward -= ground_penalty    # 默认0.0（无惩罚）
```

**说明**：
- 办公功能鼓励放在非底层
- 底层不惩罚（ground_penalty=0.0），但也没有奖励
- 非底层有固定奖励（non_ground_bonus=0.5）

**示例**：
- floor_index=0（底层）: 奖励 = 0.0
- floor_index=1（第2层）: 奖励 = 0.5
- floor_index=4（第5层）: 奖励 = 0.5

#### Episode结束奖励

**连续段奖励**
```
for each office_segment in building:
    capped_length = min(segment_length, max_bonus_length)  # 默认4
    reward += capped_length * bonus_per_layer  # 默认1.0
```

**说明**：
- 统计每个建筑中连续的办公层段
- 每个连续段按长度给奖励
- 最大奖励长度限制（max_bonus_length=4）
- 超过4层的段，只按4层计算

**示例**：
- 连续3层办公: `3 * 1.0 = 3.0`
- 连续5层办公: `min(5, 4) * 1.0 = 4.0`（超过4层按4层计算）
- 2段办公（3层+1层）: `3 * 1.0 + 1 * 1.0 = 4.0`

---

### 3.3 GreenRule（绿地规则）

#### 适用功能
- **GREEN** (ID: 16)

#### 步骤奖励

**1. 顶层奖励**
```
if floor_index == MAX_HEIGHT - 1:  # Slot: 4, BuildingState: max_floors-1
    reward += rooftop_bonus  # 默认3.0
```

**说明**：
- 绿地放在顶层有额外奖励
- 顶层奖励较大（rooftop_bonus=3.0），鼓励屋顶绿化

**示例**：
- Slot结构（MAX_HEIGHT=5）:
  - floor_index=4（顶层）: 奖励 = 3.0
  - floor_index=3（非顶层）: 奖励 = 0.0

**2. 车站相邻奖励**
```
if abs(floor_index - station_floor_index) == 1:
    reward += station_adjacency_bonus  # 默认1.0
```

**说明**：
- 如果绿地与车站层相邻（上下层），有额外奖励
- 鼓励在车站附近设置绿地

**示例**：
- 车站在floor_index=2:
  - 绿地在floor_index=1或3: 奖励 = 1.0
  - 绿地在floor_index=0或4: 奖励 = 0.0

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
    reward -= ground_penalty  # 默认-50.0
```

**说明**：
- 车站禁止放在底层（forbid_ground=true）
- 如果放在底层，有较大惩罚（ground_penalty=50.0）

**示例**：
- floor_index=0（底层）: 奖励 = -50.0
- floor_index=1（第2层）: 奖励 = 0.0

#### Episode结束奖励

**水平对齐奖励**
```
for each layer z with station_count > 1:
    reward += alignment_weight * (station_count - 1)  # 默认2.0
```

**说明**：
- 统计每一层（z值）上有多少个建筑设置了车站
- 如果同一层有多个车站，有对齐奖励
- 对齐奖励 = `2.0 * (车站数量 - 1)`
- 1个车站不算对齐，2个及以上才算

**示例**：
- 第2层有2个车站: `2.0 * (2-1) = 2.0`
- 第3层有3个车站: `2.0 * (3-1) = 4.0`
- 第4层有1个车站: `2.0 * (1-1) = 0.0`（不算对齐）

---

### 3.5 MainFunctionRatioRule（主功能占比规则）

#### 适用功能
- **主功能ID** (0-11)

#### 步骤奖励
- 无（返回0.0）
- 主功能占比在Episode结束时统一计算

#### Episode结束奖励

**主功能占比惩罚**
```
for each building:
    main_ratio = main_function_floors / total_floors
    if main_ratio < min_ratio:  # 默认0.5
        penalty -= penalty_value  # 默认-100.0
```

**说明**：
- 统计每个建筑中主功能ID的楼层数占比
- 如果占比小于阈值（min_ratio=0.5），有惩罚
- 惩罚值较大（penalty=100.0），强制满足主功能占比要求

**计算逻辑**：
1. 获取该slot的主功能类型（EDU/IND/RES/RND）
2. 统计该slot中属于该主功能类型的楼层数（主功能ID在对应范围内）
3. 计算占比：`主功能楼层数 / 总楼层数`
4. 如果占比 < 0.5，惩罚 -100.0

**示例**：
- Slot: main_type=EDU, 5层，其中3层是主功能ID (0-2):
  - 占比 = 3/5 = 0.6 > 0.5 → 无惩罚
- Slot: main_type=EDU, 5层，其中2层是主功能ID (0-2):
  - 占比 = 2/5 = 0.4 < 0.5 → 惩罚 -100.0
- Slot: main_type=EDU, 5层，全部是层功能ID (13-17):
  - 占比 = 0/5 = 0.0 < 0.5 → 惩罚 -100.0

---

## 4. 配置参数

### 4.1 配置文件位置
`city_building_rl/config/config.yaml`

### 4.2 参数说明

```yaml
reward:
  # 主功能占比规则
  main_function:
    min_ratio: 0.5      # 最小主功能占比（0.0-1.0）
    penalty: 100.0      # 占比不足时的惩罚值

  # 连续段奖励（办公）
  stack:
    max_bonus_length: 4    # 最大奖励长度（超过此长度按此长度计算）
    bonus_per_layer: 1.0   # 每层奖励值

  # 零售/公共空间规则
  retail_public:
    height_alpha: 0.15     # 高度衰减系数
    height_weight: 1.0     # 高度奖励权重
    station_beta: 0.2      # 车站距离衰减系数
    station_weight: 0.5    # 车站奖励权重

  # 办公规则
  office:
    non_ground_bonus: 0.5  # 非底层奖励
    ground_penalty: 0.0    # 底层惩罚（0表示无惩罚）
    adjacency_bonus: 0.2   # 相邻奖励（当前未使用）

  # 绿地规则
  green:
    rooftop_bonus: 3.0              # 顶层奖励
    station_adjacency_bonus: 1.0    # 车站相邻奖励

  # 车站规则
  station:
    forbid_ground: true     # 是否禁止底层
    ground_penalty: 50.0    # 底层惩罚
    alignment_weight: 2.0   # 水平对齐奖励权重
```

### 4.3 参数调整建议

| 参数 | 当前值 | 调整建议 |
|------|--------|---------|
| `main_function.penalty` | 100.0 | 如果惩罚太大，可以降低到50.0 |
| `retail_public.height_alpha` | 0.15 | 增大→高度衰减更快，鼓励更靠近地面 |
| `green.rooftop_bonus` | 3.0 | 增大→更鼓励屋顶绿化 |
| `station.ground_penalty` | 50.0 | 增大→更严格禁止底层车站 |

---

## 5. 奖励计算流程

### 5.1 步骤奖励计算

```python
def compute_step_reward(city_state, building_id, floor_index, action_func_id):
    total_reward = 0.0
    
    # 遍历所有规则
    for rule in rules:
        reward = rule.on_step(city_state, building_id, floor_index, action_func_id)
        total_reward += reward
    
    return total_reward
```

**执行顺序**：
1. RetailPublicRule.on_step()
2. OfficeRule.on_step()
3. GreenRule.on_step()
4. StationRule.on_step()
5. MainFunctionRatioRule.on_step()（返回0.0）

**注意**：每个规则只处理对应的功能ID，其他功能返回0.0

### 5.2 Episode结束奖励计算

```python
def compute_episode_reward(city_state):
    total_reward = 0.0
    
    # 遍历所有规则
    for rule in rules:
        reward = rule.on_episode_end(city_state)
        total_reward += reward
    
    return total_reward
```

**执行顺序**：
1. RetailPublicRule.on_episode_end()（返回0.0）
2. OfficeRule.on_episode_end()（连续段奖励）
3. GreenRule.on_episode_end()（返回0.0）
4. StationRule.on_episode_end()（水平对齐奖励）
5. MainFunctionRatioRule.on_episode_end()（主功能占比惩罚）

### 5.3 总奖励计算

```
总奖励 = Σ(所有步骤奖励) + Episode结束奖励
```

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
print(f"步骤奖励: {step_reward}")

# 计算Episode结束奖励
episode_reward = reward_engine.compute_episode_reward(city_state)
print(f"Episode奖励: {episode_reward}")
```

### 6.2 奖励计算示例

**场景1：底层零售**
- 动作：在slot 0的底层（floor_index=0）放置RETAIL (13)
- 计算：
  - RetailPublicRule: `1.0 * (1.0 - 0.15 * 0) = 1.0`
  - 其他规则: 0.0
  - **总奖励: 1.0**

**场景2：顶层绿地（有车站相邻）**
- 动作：在slot 0的顶层（floor_index=4）放置GREEN (16)
- 状态：slot 0在第3层有车站
- 计算：
  - GreenRule: `3.0 (顶层) + 1.0 (车站相邻) = 4.0`
  - 其他规则: 0.0
  - **总奖励: 4.0**

**场景3：底层车站**
- 动作：在slot 0的底层（floor_index=0）放置STATION (17)
- 计算：
  - StationRule: `-50.0 (底层惩罚)`
  - 其他规则: 0.0
  - **总奖励: -50.0**

**场景4：Episode结束（主功能占比不足）**
- 状态：24个slot，每个slot的5层都是RETAIL，没有主功能ID
- 计算：
  - MainFunctionRatioRule: `24 * (-100.0) = -2400.0`
  - OfficeRule: 0.0（没有连续办公段）
  - StationRule: 0.0（没有水平对齐）
  - **总奖励: -2400.0**

---

## 7. 测试和验证

### 7.1 运行测试脚本

```bash
python city_building_rl/test_rewards.py
```

### 7.2 测试用例

测试脚本包含以下测试：

1. **步骤奖励测试**
   - 底层零售（应该有高度奖励）
   - 高层零售（奖励应该降低）
   - 顶层绿地（应该有顶层奖励）
   - 底层车站（应该有惩罚）
   - 非底层办公（应该有奖励）

2. **Episode结束奖励测试**
   - 主功能占比不足（应该惩罚）
   - 主功能占比足够（无惩罚）
   - 连续办公段奖励

### 7.3 验证方法

1. **检查奖励值范围**
   - 步骤奖励：通常在 -50.0 到 5.0 之间
   - Episode结束奖励：可能很大（如 -2400.0）

2. **检查奖励逻辑**
   - 底层零售应该有正奖励
   - 顶层绿地应该有较大正奖励
   - 底层车站应该有负奖励
   - 主功能占比不足应该有较大负奖励

3. **检查配置参数**
   - 确保所有参数都在合理范围内
   - 根据实际效果调整参数

---

## 8. 常见问题

### Q1: 为什么总奖励是负数？

**A**: 通常是因为主功能占比不足。如果所有slot都没有使用主功能ID，每个slot会惩罚-100.0，导致总奖励为负数。

**解决方案**：
- 在动作选择时考虑使用主功能ID
- 调整主功能占比阈值（min_ratio）
- 降低惩罚值（penalty）

### Q2: 如何调整奖励权重？

**A**: 修改 `config/config.yaml` 中的参数，然后重新加载配置。

### Q3: 为什么某些功能的奖励是0？

**A**: 每个规则只处理对应的功能ID：
- RetailPublicRule: 只处理RETAIL (13)和PUBLIC (14)
- OfficeRule: 只处理OFFICE (15)
- GreenRule: 只处理GREEN (16)
- StationRule: 只处理STATION (17)
- MainFunctionRatioRule: 只在Episode结束时计算

### Q4: 如何添加新的奖励规则？

**A**: 
1. 创建新的规则类，实现 `RewardRule` 协议
2. 实现 `on_step()` 和 `on_episode_end()` 方法
3. 在创建 `RewardEngine` 时添加新规则

---

## 9. 奖励规则设计原则

1. **即时反馈**：步骤奖励提供即时反馈，鼓励/惩罚特定行为
2. **全局约束**：Episode结束奖励确保满足全局约束（如主功能占比）
3. **功能特定**：每个规则只处理对应的功能，避免冲突
4. **可配置**：所有参数都可在配置文件中调整
5. **可扩展**：易于添加新的奖励规则

---

## 10. 未来扩展

### 可能的改进方向

1. **空间相关奖励**
   - 基于slot坐标的距离奖励
   - 区域功能分布奖励

2. **时间相关奖励**
   - 月度奖励变化
   - 长期规划奖励

3. **组合奖励**
   - 功能组合奖励（如办公+零售）
   - 建筑类型组合奖励

4. **动态奖励**
   - 根据城市状态动态调整奖励
   - 自适应奖励权重

---

**文档版本**: 1.0  
**最后更新**: 2025-11-16  
**相关文件**: 
- `city_building_rl/reward/rules.py`
- `city_building_rl/reward/engine.py`
- `city_building_rl/config/config.yaml`
- `city_building_rl/test_rewards.py`




