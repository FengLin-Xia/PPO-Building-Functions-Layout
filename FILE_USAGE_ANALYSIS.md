# 文件使用情况分析

**日期**: 2025-11-20  
**目的**: 分析 `city_building_rl/` 目录下哪些文件基本没用上

---

## 📊 当前使用情况

### ✅ 正在使用的文件

#### 核心模块（core/）
- ✅ **`slot.py`** - Slot和SlotCityState，1117环境的核心
- ✅ **`slot_pool.py`** - SlotPool，管理slot候选池
- ✅ **`slot_loader.py`** - 从文件加载slot数据
- ✅ **`action_executor.py`** - 动作执行引擎
- ✅ **`types.py`** - 核心数据类型（MainFunctionType, LayerFunction等）
- ✅ **`slot_distance.py`** - 距离计算工具（新添加）

#### 环境模块（envs/）
- ✅ **`building_env_1117.py`** - 主要使用的环境（支持数据加载、动作输出）
- ⚠️ **`building_env.py`** - 旧环境，功能简单（随机数据），**基本不用**

#### 奖励模块（reward/）
- ✅ **`engine.py`** - RewardEngine，奖励计算引擎
- ✅ **`rules.py`** - 各种奖励规则
- ✅ **`base.py`** - RewardRule基类

#### 配置模块（config/）
- ✅ **`config.yaml`** - 配置文件
- ✅ **`loader.py`** - 配置加载器（使用`load_config()`函数）
- ⚠️ **`ConfigManager`类** - 旧接口，**基本不用**（仅用于向后兼容）

#### 数据文件（data/）
- ✅ **`export_month_*.txt`** - 62个月的数据文件，正在使用

---

### ❌ 基本不用的文件

#### 1. **`building_state.py`** ⚠️ **可能废弃**
- **位置**: `city_building_rl/core/building_state.py`
- **包含**: `BuildingState`, `CityState`, `FloorState`
- **使用情况**: 
  - ✅ 在 `BuildingEnv` 中使用（旧环境）
  - ❌ 在 `BuildingEnv1117` 中**不使用**（使用`Slot`和`SlotCityState`代替）
- **结论**: 如果不再使用`BuildingEnv`，这个文件可以删除

#### 2. **`building_env.py`** ⚠️ **基本不用**
- **位置**: `city_building_rl/envs/building_env.py`
- **使用情况**:
  - ✅ 在 `main_example.py` 中使用（示例脚本）
  - ✅ 在 `train_ppo.py` 中作为备选（但默认使用`BuildingEnv1117`）
  - ❌ 功能简单，不支持数据加载和动作输出
- **结论**: 可以保留作为简单示例，但实际训练都用`BuildingEnv1117`

#### 3. **`main_example.py`** ⚠️ **示例脚本**
- **位置**: `city_building_rl/main_example.py`
- **使用情况**: 使用`BuildingEnv`（旧环境），仅作为示例
- **结论**: 可以更新为使用`BuildingEnv1117`，或删除

#### 4. **`ConfigManager`类** ⚠️ **旧接口**
- **位置**: `city_building_rl/config/loader.py`
- **使用情况**:
  - ✅ 在`__init__.py`中导出
  - ✅ 在`test_system.py`中使用（测试脚本）
  - ❌ 实际代码中使用`load_config()`函数
- **结论**: 保留用于向后兼容，但新代码应该用`load_config()`

#### 5. **`greedy/`模块** ⚠️ **独立工具**
- **位置**: `city_building_rl/greedy/greedy_baseline.py`
- **使用情况**:
  - ✅ 在`main_greedy_1117.py`中使用
  - ❌ 与强化学习训练流程**独立**（不用于训练）
- **结论**: 保留作为基线算法，但不在RL训练流程中

#### 6. **文档文件** 📚 **参考用**
- `ACTION_RULES.md` - 动作规则文档
- `DATA_LOADING.md` - 数据加载文档
- `ENV_SETUP.md` - 环境设置文档
- `MAIN_FUNCTION_MAPPING.md` - 主功能映射文档
- `REWARD_SYSTEM.md` - 奖励系统文档
- `README.md` - 项目说明（可能过时）

---

## 🔍 详细分析

### BuildingEnv vs BuildingEnv1117

| 特性 | BuildingEnv | BuildingEnv1117 |
|------|-------------|-----------------|
| 数据来源 | 随机生成 | 从文件加载 |
| 状态表示 | BuildingState/CityState | Slot/SlotCityState |
| 动作输出 | ❌ 不支持 | ✅ 支持 |
| 月度批次 | ❌ 不支持 | ✅ 支持 |
| 实际使用 | ⚠️ 仅示例 | ✅ 主要使用 |

**结论**: `BuildingEnv`基本不用，可以删除或仅保留作为简单示例。

### BuildingState vs Slot

| 特性 | BuildingState | Slot |
|------|---------------|------|
| 用途 | 旧环境的状态表示 | 新环境的状态表示 |
| 数据结构 | 建筑级别（building-level） | 槽位级别（slot-level） |
| 使用环境 | BuildingEnv | BuildingEnv1117 |
| 实际使用 | ❌ 基本不用 | ✅ 主要使用 |

**结论**: `BuildingState`相关代码可以删除（如果不再使用`BuildingEnv`）。

### ConfigManager vs load_config()

| 特性 | ConfigManager | load_config() |
|------|---------------|---------------|
| 类型 | 类（单例模式） | 函数 |
| 使用情况 | ⚠️ 旧代码/测试 | ✅ 新代码 |
| 实际使用 | ❌ 基本不用 | ✅ 主要使用 |

**结论**: `ConfigManager`保留用于向后兼容，但新代码应该用`load_config()`。

---

## 📋 建议

### 可以删除的文件

1. **`core/building_state.py`** - 如果不再使用`BuildingEnv`
2. **`envs/building_env.py`** - 如果不再需要简单示例
3. **`main_example.py`** - 如果不再需要示例脚本

### 可以更新的文件

1. **`__init__.py`** - 更新导出，移除`ConfigManager`
2. **`README.md`** - 更新为使用`BuildingEnv1117`的示例
3. **`main_example.py`** - 更新为使用`BuildingEnv1117`

### 应该保留的文件

1. **`greedy/`模块** - 作为基线算法保留
2. **`ConfigManager`** - 保留用于向后兼容
3. **所有文档文件** - 作为参考保留

---

## 🎯 简化建议

### 方案A：最小化清理（推荐）

**删除**:
- `core/building_state.py`（如果确认不再使用`BuildingEnv`）

**更新**:
- `__init__.py` - 移除`ConfigManager`导出
- `README.md` - 更新示例为`BuildingEnv1117`

**保留**:
- `BuildingEnv` - 作为简单示例保留
- `main_example.py` - 更新为使用`BuildingEnv1117`
- `greedy/` - 保留作为基线

### 方案B：彻底清理

**删除**:
- `core/building_state.py`
- `envs/building_env.py`
- `main_example.py`
- `ConfigManager`类（从loader.py中移除）

**更新**:
- `__init__.py` - 只导出`BuildingEnv1117`和`load_config`
- `README.md` - 完全重写

**保留**:
- `greedy/` - 保留作为基线

---

## 📝 总结

**当前主要使用的模块**:
1. ✅ `core/slot*.py` - Slot相关（核心）
2. ✅ `core/action_executor.py` - 动作执行
3. ✅ `core/types.py` - 类型定义
4. ✅ `envs/building_env_1117.py` - 主要环境
5. ✅ `reward/*.py` - 奖励系统
6. ✅ `config/loader.py` - 配置加载（使用`load_config()`函数）

**基本不用的模块**:
1. ❌ `core/building_state.py` - 旧状态表示
2. ❌ `envs/building_env.py` - 旧环境（功能简单）
3. ❌ `ConfigManager`类 - 旧接口
4. ⚠️ `greedy/` - 独立工具，不在RL流程中

**建议**: 采用**方案A（最小化清理）**，删除`building_state.py`，更新文档和示例。

