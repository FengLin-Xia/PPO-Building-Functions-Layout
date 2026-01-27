# 单层建筑选择Green的问题分析

## 一、问题描述

如果只有1层，选了green，按照当前设计：
- `ratio_penalty_min_floors: 1`（前1层不惩罚）
- 如果排除green的主功能占比惩罚，1层选green不会被惩罚
- 这会导致1层建筑完全没有主功能，违反设计理念

## 二、当前代码逻辑

### 2.1 主功能占比惩罚

```python
# MainFunctionRatioRule.on_step (第368-369行)
if total_floors <= mf_cfg.ratio_penalty_min_floors:  # total_floors <= 1
    return 0.0  # 前1层不惩罚
```

**当前行为**：
- 如果只有1层，选了green，不会给主功能占比惩罚
- 这是为了避免早期抖动，但可能导致1层建筑没有主功能

### 2.2 Green数量控制

```python
# GreenRule.on_step (第193-196行)
if max_height > green_cfg.min_height_for_rooftop:  # max_height > 4
    max_allowed = 2  # 高建筑最多2个
else:  # max_height <= 4
    max_allowed = 1  # 低建筑最多1个
```

**当前行为**：
- 1层建筑（max_height = 1）允许最多1个green
- 如果选了green，不会因为数量控制而惩罚（因为只有1个）

## 三、问题分析

### 3.1 场景1：1层建筑选green

**情况**：
- 建筑只有1层（max_height = 1）
- 选了green（action_func_id = 16）

**当前惩罚**：
- 主功能占比惩罚：0（因为`ratio_penalty_min_floors: 1`）
- Green数量控制：0（因为只有1个green，不超过限制）
- Green连续段惩罚：0（因为只有1层，无法形成连续段）
- Green顶层奖励：0（因为`max_height <= 4`，没有顶层奖励）

**结果**：
- ✅ 没有惩罚
- ❌ 但建筑完全没有主功能，违反设计理念

### 3.2 场景2：如果排除green的主功能占比惩罚

**情况**：
- 建筑只有1层
- 选了green
- 排除green的主功能占比惩罚

**按照方案A（green不计入total_floors）**：
```python
total_floors = building.height - green_count  # 1 - 1 = 0
ratio = main_count / total_floors  # 0 / 0 = 无法计算
```

**问题**：
- 除以0，无法计算占比
- 需要特殊处理

**按照方案B（green计入total_floors但不惩罚）**：
```python
total_floors = building.height  # 1
main_count = 0  # 没有主功能
ratio = 0 / 1 = 0 < 0.5  # 应该给惩罚
```

**但**：
- 因为`ratio_penalty_min_floors: 1`，所以不惩罚
- 结果：1层选green仍然不会被惩罚

## 四、解决方案

### 方案1：禁止1层建筑使用green（推荐）

**思路**：1层建筑必须使用主功能，不允许使用green

**实现**：
```python
# 在GreenRule.on_step中
if max_height == 1:  # 只有1层
    return -100.0  # 严重惩罚，禁止使用
```

**优点**：
- 简单直接
- 符合设计理念（1层建筑必须有主功能）
- 不需要修改主功能占比计算

**缺点**：
- 完全禁止1层使用green，可能过于严格

### 方案2：1层建筑使用green时给特殊惩罚

**思路**：1层建筑可以使用green，但给严重惩罚

**实现**：
```python
# 在GreenRule.on_step中
if max_height == 1:  # 只有1层
    reward -= 50.0  # 严重惩罚，但不完全禁止
```

**优点**：
- 允许1层使用green（如果确实需要）
- 但严重惩罚，鼓励使用主功能

**缺点**：
- 惩罚值需要调优
- 可能仍然会有1层选green的情况

### 方案3：修改主功能占比计算，特殊处理1层

**思路**：1层建筑如果选green，强制给惩罚

**实现**：
```python
# 在MainFunctionRatioRule.on_step中
if action_func_id == 16:  # GREEN
    # 特殊处理：1层建筑选green，强制给惩罚
    if building.height == 1:
        return -50.0  # 严重惩罚
    # 其他情况，排除green的主功能占比惩罚
    return 0.0
```

**优点**：
- 只在1层时给惩罚
- 其他情况排除green的主功能占比惩罚

**缺点**：
- 逻辑稍微复杂
- 需要确保1层建筑仍然受约束

### 方案4：修改ratio_penalty_min_floors逻辑

**思路**：如果1层选了非主功能（如green），仍然给惩罚

**实现**：
```python
# 在MainFunctionRatioRule.on_step中
if total_floors <= mf_cfg.ratio_penalty_min_floors:
    # 特殊处理：如果1层选了非主功能，仍然给惩罚
    if total_floors == 1 and not is_main_function_id(action_func_id):
        # 1层必须使用主功能
        return -50.0
    return 0.0
```

**优点**：
- 保持现有逻辑，只增加特殊情况
- 1层必须使用主功能

**缺点**：
- 逻辑稍微复杂

## 五、推荐方案：组合方案

**组合**：
1. **方案1**：在GreenRule中禁止1层使用green（简单直接）
2. **方案3**：在MainFunctionRatioRule中特殊处理1层（双重保险）

**实现**：
```python
# GreenRule.on_step
if max_height == 1:  # 只有1层
    return -100.0  # 严重惩罚，禁止使用

# MainFunctionRatioRule.on_step
if action_func_id == 16:  # GREEN
    # 特殊处理：1层建筑选green，强制给惩罚（双重保险）
    if building.height == 1:
        return -50.0
    # 其他情况，排除green的主功能占比惩罚
    # 计算主功能占比时，排除green
    green_count = sum(1 for func_id in building.layers.values() if func_id == 16)
    total_floors = building.height - green_count
    # ... 继续计算占比
    return 0.0  # 不惩罚green
```

**优点**：
- 双重保险，确保1层不会选green
- 其他情况排除green的主功能占比惩罚
- 逻辑清晰

## 六、边界情况处理

### 6.1 1层建筑

- ✅ 禁止使用green（方案1）
- ✅ 必须使用主功能

### 6.2 2层建筑

- ✅ 允许使用green（在数量控制范围内）
- ✅ 如果选了green，排除主功能占比惩罚
- ✅ 但必须保证主功能占比 ≥ 0.5（排除green后）

### 6.3 高建筑（>4层）

- ✅ 允许使用green（最多2个）
- ✅ 顶层使用green有奖励（+7.0）
- ✅ 排除主功能占比惩罚

## 七、实施建议

### 7.1 立即实施

1. **在GreenRule中禁止1层使用green**：
   ```python
   if max_height == 1:
       return -100.0
   ```

2. **在MainFunctionRatioRule中排除green的主功能占比惩罚**：
   ```python
   if action_func_id == 16:  # GREEN
       if building.height == 1:
           return -50.0  # 双重保险
       # 计算占比时排除green
       green_count = sum(...)
       total_floors = building.height - green_count
       return 0.0  # 不惩罚green
   ```

### 7.2 验证

实施后需要验证：
1. 1层建筑是否还会选green（应该不会）
2. 2层及以上建筑是否可以在顶层使用green（应该可以）
3. 主功能占比计算是否正确（排除green后）

---

**分析日期**：2025-01-05  
**分析人员**：AI Assistant


