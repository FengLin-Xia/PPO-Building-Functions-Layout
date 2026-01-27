# Green数量限制分析

## 当前配置

```yaml
green:
  rooftop_bonus: 20.0
  min_height_for_rooftop: 5  # 只有高度>5层的建筑才有顶层奖励
  max_count_low_building: 1  # 低建筑（高度<=4层）最多1个green
  max_count_high_building: 2  # 高建筑（高度>4层）最多2个green
  count_exceed_penalty: 5.0  # 每超过1个green扣5.0分
```

## 问题分析

### 1. 低建筑（<=4层）的问题
- **限制**：最多1个green
- **问题**：
  - 没有顶层奖励（因为`min_height_for_rooftop=5`）
  - 如果模型在非顶层放置green，可能被数量限制惩罚抵消
  - 如果模型在顶层放置green，但没有奖励，只有惩罚风险

### 2. 高建筑（>4层）的问题
- **限制**：最多2个green
- **问题**：
  - 只有顶层才有奖励（+20.0）
  - 如果模型在非顶层放置green，可能被数量限制惩罚抵消
  - 如果模型在顶层放置green，但已经超过2个，会被惩罚（-5.0 per excess）

### 3. 奖励计算示例

**场景1：高建筑（14层），在顶层放置green（第1个）**
- 顶层奖励：+20.0
- 数量控制：green_count=1 <= 2，无惩罚
- 连续段惩罚：无（第1个）
- **总奖励：+20.0** ✅

**场景2：高建筑（14层），在顶层放置green（第3个）**
- 顶层奖励：+20.0
- 数量控制：green_count=3 > 2，惩罚 = -5.0
- 连续段惩罚：可能还有
- **总奖励：+15.0 或更少** ⚠️

**场景3：高建筑（14层），在非顶层放置green（第1个）**
- 顶层奖励：+0.0（不在顶层）
- 数量控制：green_count=1 <= 2，无惩罚
- 连续段惩罚：可能
- **总奖励：+0.0 或负值** ❌

**场景4：低建筑（4层），在顶层放置green（第1个）**
- 顶层奖励：+0.0（高度<=4层，没有顶层奖励）
- 数量控制：green_count=1 <= 1，无惩罚
- 连续段惩罚：无（第1个）
- **总奖励：+0.0** ❌

## 建议调整

### 方案1：放宽数量限制
```yaml
green:
  max_count_low_building: 2  # 从1增加到2
  max_count_high_building: 3  # 从2增加到3
```

### 方案2：降低惩罚强度
```yaml
green:
  count_exceed_penalty: 2.0  # 从5.0降低到2.0
```

### 方案3：降低min_height_for_rooftop
```yaml
green:
  min_height_for_rooftop: 3  # 从5降低到3，让更多建筑有顶层奖励
```

### 方案4：组合调整（推荐）
```yaml
green:
  min_height_for_rooftop: 3  # 从5降低到3
  max_count_low_building: 2  # 从1增加到2
  max_count_high_building: 3  # 从2增加到3
  count_exceed_penalty: 3.0  # 从5.0降低到3.0
```

## 预期效果

- **更多建筑有顶层奖励**：降低`min_height_for_rooftop`到3
- **更宽松的数量限制**：允许更多green，减少惩罚
- **更合理的惩罚强度**：降低惩罚，让模型更容易学习


