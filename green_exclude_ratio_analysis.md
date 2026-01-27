# 排除Green主功能占比惩罚的影响分析

## 一、主功能占比约束的目的

### 1.1 设计目标

**主功能占比约束**（`min_ratio: 0.5`）的目的是：
- 确保建筑中**主功能楼层占比 ≥ 50%**
- 防止非主功能（retail、office、green、public）过度使用
- 保证建筑的主要功能特征

### 1.2 当前实现

```python
# MainFunctionRatioRule.on_step (第397行)
ratio = main_count / total_floors  # 主功能楼层数 / 总楼层数
if ratio < min_ratio:  # 如果占比 < 0.5
    penalty = -30.0 * (0.5 - ratio)  # 线性惩罚
```

**计算方式**：
- `main_count`: 主功能楼层数（如RES主功能ID 6、7、8的楼层数）
- `total_floors`: 总楼层数（包括所有功能）
- `ratio`: 主功能占比

## 二、排除Green的影响分析

### 2.1 排除Green的含义

**排除Green的主功能占比惩罚**意味着：
- Green放置时，**不计算主功能占比惩罚**
- Green仍然**占用楼层**（计入total_floors）
- 但Green**不降低主功能占比**（因为不惩罚，所以不影响ratio计算）

**关键问题**：Green是否应该计入total_floors？

### 2.2 两种实现方式

#### 方式A：Green不计入total_floors（推荐）

```python
# 计算主功能占比时，排除green
if action_func_id == 16:  # GREEN
    return 0.0  # 不惩罚

# 计算ratio时
main_count = sum(...)  # 主功能楼层数
total_floors = building.height - green_count  # 总楼层数 - green数量
ratio = main_count / total_floors
```

**含义**：
- Green不参与主功能占比计算
- Green被视为"装饰性"功能，不影响建筑的主要功能特征
- 主功能占比 = 主功能楼层数 / (总楼层数 - green数量)

**优点**：
- Green可以自由使用（在数量控制范围内）
- 不会因为green而降低主功能占比
- 符合"green是装饰性功能"的设计理念

**缺点**：
- 如果green过多，可能导致主功能占比计算不准确
- 需要确保数量控制足够严格

#### 方式B：Green计入total_floors但不惩罚

```python
# 计算主功能占比时，排除green的惩罚
if action_func_id == 16:  # GREEN
    return 0.0  # 不惩罚

# 计算ratio时（不变）
main_count = sum(...)  # 主功能楼层数
total_floors = building.height  # 总楼层数（包括green）
ratio = main_count / total_floors
```

**含义**：
- Green仍然计入total_floors
- 但放置green时不给惩罚
- 主功能占比 = 主功能楼层数 / 总楼层数（包括green）

**优点**：
- 实现简单
- Green仍然影响主功能占比计算

**缺点**：
- **Green会降低主功能占比，但不给惩罚**
- 可能导致主功能占比 < 0.5，但系统不惩罚
- **这会导致主功能占比约束失效！**

### 2.3 推荐方案：方式A（Green不计入total_floors）

**理由**：
1. Green是"装饰性"功能，不应该影响建筑的主要功能特征
2. 有数量控制机制，可以限制green的使用
3. 主功能占比约束仍然有效（只针对非green楼层）

## 三、现有Green控制机制

### 3.1 数量控制（已实现）

```python
# GreenRule.on_step (第186-202行)
if max_height > 4:  # 高建筑
    max_allowed = 2  # 最多2个green
else:  # 低建筑
    max_allowed = 1  # 最多1个green

if green_count > max_allowed:
    penalty = -5.0 * excess  # 每超过1个惩罚-5.0
```

**效果**：
- 低建筑（≤4层）：最多1个green
- 高建筑（>4层）：最多2个green
- 超过数量会惩罚：-5.0/个

### 3.2 连续段惩罚（已实现）

```python
# GreenRule.on_step (第163-184行)
if consecutive_length > 2:  # 超过2层连续
    penalty = -10.0 * excess  # 每超过1层惩罚-10.0
```

**效果**：
- 超过2层连续的green会惩罚
- 惩罚强度：-10.0/层

### 3.3 顶层奖励（已实现）

```python
# GreenRule.on_step (第146-152行)
if max_height > 4 and floor_index == max_height - 1:  # 高建筑顶层
    reward += 7.0  # 顶层奖励
```

**效果**：
- 只有高建筑（>4层）的顶层才有奖励
- 奖励强度：+7.0

## 四、排除Green后的影响评估

### 4.1 正面影响

✅ **解决顶层奖励被抵消的问题**
- 顶层奖励+7.0不会被主功能占比惩罚抵消
- 模型可以学习到"顶层+green = 高奖励"

✅ **Green使用更灵活**
- 可以在主功能占比接近0.5时使用green
- 不会因为green而触发主功能占比惩罚

✅ **符合设计理念**
- Green是"装饰性"功能，不应该影响建筑的主要功能特征
- 有专门的数量控制和连续段惩罚机制

### 4.2 潜在风险

⚠️ **风险1：Green过度使用**

**场景**：
- 如果排除green的主功能占比惩罚，且green不计入total_floors
- 模型可能会在非顶层也放置green（因为没有惩罚）

**缓解措施**：
- ✅ 数量控制：低建筑最多1个，高建筑最多2个
- ✅ 连续段惩罚：超过2层连续会惩罚-10.0/层
- ✅ 顶层奖励：只有顶层才有+7.0奖励（鼓励顶层使用）
- ⚠️ 但非顶层使用green没有惩罚（只有数量控制）

**评估**：
- 如果数量控制足够严格，应该可以防止过度使用
- 但如果模型学会了"在非顶层也使用green"，可能需要额外的惩罚

⚠️ **风险2：主功能占比计算不准确**

**场景**：
- 如果green不计入total_floors
- 一栋10层建筑：5层主功能 + 3层office + 2层green
- 主功能占比 = 5 / (10 - 2) = 5 / 8 = 0.625（满足约束）
- 但如果green计入total_floors：5 / 10 = 0.5（刚好满足）

**评估**：
- 如果green不计入total_floors，主功能占比计算更宽松
- 但这是合理的，因为green是"装饰性"功能
- 只要数量控制足够严格，应该没问题

⚠️ **风险3：其他非主功能也要求排除**

**场景**：
- 如果green排除主功能占比惩罚，其他非主功能（office、retail、public）也可能要求排除
- 这会导致主功能占比约束失效

**评估**：
- Green是特殊的"装饰性"功能，不应该与其他功能同等对待
- Office、retail、public是"功能性"功能，应该受主功能占比约束
- 只要明确green的特殊性，应该不会有问题

### 4.3 综合评估

**排除Green的主功能占比惩罚是安全的**，因为：

1. ✅ **有足够的控制机制**：
   - 数量控制（低建筑1个，高建筑2个）
   - 连续段惩罚（超过2层连续-10.0/层）
   - 顶层奖励（只有顶层+7.0）

2. ✅ **符合设计理念**：
   - Green是"装饰性"功能，不应该影响建筑的主要功能特征
   - 有专门的控制机制，不需要主功能占比约束

3. ✅ **解决核心问题**：
   - 顶层奖励不会被抵消
   - 模型可以学习到顶层green的奖励

4. ⚠️ **需要注意**：
   - 实现方式A（green不计入total_floors）更合理
   - 需要确保数量控制足够严格
   - 如果发现green过度使用，可以增加非顶层惩罚

## 五、实施建议

### 5.1 推荐实现（方式A）

```python
# MainFunctionRatioRule.on_step
# 在计算主功能占比惩罚时，排除green

# 1. 如果是green，不惩罚
if action_func_id == 16:  # GREEN
    return 0.0

# 2. 计算主功能占比时，排除green
green_count = sum(1 for func_id in building.layers.values() if func_id == 16)
total_floors = building.height - green_count  # 排除green
main_count = sum(...)  # 主功能楼层数
ratio = main_count / total_floors if total_floors > 0 else 0.0

# 3. 计算惩罚（只针对非green功能）
if ratio < min_ratio:
    penalty = -30.0 * (0.5 - ratio)
    return penalty
```

### 5.2 监控指标

实施后需要监控：
1. **Green使用频率**：是否在非顶层也使用green
2. **Green数量**：是否超过允许数量
3. **主功能占比**：是否仍然满足约束（排除green后）
4. **顶层green使用**：是否在顶层使用green

### 5.3 如果发现问题

如果发现green过度使用，可以：
1. **增加非顶层惩罚**：
   ```python
   # 在GreenRule中
   if floor_index != max_height - 1:  # 非顶层
       reward -= 2.0  # 非顶层惩罚
   ```

2. **加强数量控制**：
   - 降低允许数量（如高建筑从2个降到1个）
   - 增加超过数量的惩罚（如从-5.0增加到-10.0）

3. **加强连续段惩罚**：
   - 降低阈值（如从2层降到1层）
   - 增加惩罚强度（如从-10.0增加到-15.0）

## 六、结论

**排除Green的主功能占比惩罚是安全的**，因为：

1. ✅ 有足够的控制机制（数量控制、连续段惩罚、顶层奖励）
2. ✅ 符合设计理念（green是装饰性功能）
3. ✅ 解决核心问题（顶层奖励被抵消）
4. ⚠️ 需要正确实现（green不计入total_floors）
5. ⚠️ 需要监控green使用情况

**建议**：实施方式A（green不计入total_floors），并密切监控green使用情况。

---

**分析日期**：2025-01-05  
**分析人员**：AI Assistant


