# Green奖励为0问题诊断

## 问题描述
导出数据显示green奖励为0，即使已经设置了`rooftop_bonus: 20.0`。

## 可能原因分析

### 1. Green规则未触发
- **条件**：`action_func_id == 16` 且 `LayerFunction.from_id(16) == LayerFunction.GREEN`
- **检查**：确认模型是否选择了green功能（ID=16）

### 2. 顶层奖励条件不满足
- **条件1**：`max_height > min_height_for_rooftop`（即 `max_height > 5`）
- **条件2**：`floor_index == max_height - 1`（当前层是顶层）
- **问题**：如果建筑高度<=5层，或不在顶层，则没有顶层奖励

### 3. 数量控制惩罚抵消奖励
- **规则**：如果green数量超过限制，会给予惩罚
  - 低建筑（<=4层）：最多1个green
  - 高建筑（>4层）：最多2个green
- **问题**：如果已经超过限制，惩罚可能抵消奖励

### 4. 连续段惩罚抵消奖励
- **规则**：如果连续green超过2层，每超过1层扣10.0分
- **问题**：如果连续段太长，惩罚可能很大

### 5. 奖励计算时机问题
- **检查**：确认`reward_details["green"]`是否正确记录
- **检查**：确认是在`inference`模式下导出数据

## 调试建议

### 1. 检查导出数据中的function_id
```python
# 查看是否有function_id == 16的记录
# 如果有，但green奖励为0，说明是条件不满足
```

### 2. 检查建筑高度和楼层
```python
# 检查max_height和floor_index的关系
# 确认是否满足顶层条件
```

### 3. 添加调试日志
在`GreenRule.on_step`中添加日志：
```python
print(f"Green reward calculation:")
print(f"  action_func_id: {action_func_id}")
print(f"  max_height: {max_height}")
print(f"  floor_index: {floor_index}")
print(f"  is_high_building: {max_height > green_cfg.min_height_for_rooftop}")
print(f"  is_top_floor: {floor_index == max_height - 1}")
print(f"  green_count: {green_count}")
print(f"  max_allowed: {max_allowed}")
print(f"  reward: {reward}")
```

## 快速修复建议

### 方案1：临时降低min_height_for_rooftop
```yaml
green:
  min_height_for_rooftop: 2  # 从5降低到2，让更多建筑有顶层奖励
```

### 方案2：检查并修复数量控制逻辑
确认`green_count`的计算是否正确，是否在建造前就统计了当前层。

### 方案3：检查连续段惩罚逻辑
确认`prev_z`的计算是否正确（应该是`floor_index`，因为layers的key是1-based的z）。


