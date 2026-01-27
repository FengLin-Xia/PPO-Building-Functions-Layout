# is_top_floor特征验证

## 一、关键概念

### 1.1 变量定义

- **`slot.height`**：当前已建高度（0-based，已建了多少层）
  - 例如：`height=0`表示还没建，`height=1`表示已建1层，`height=max_height-1`表示已建max_height-1层
- **`z`**：楼层z值（1-based，从1开始）
  - `z = slot.height + 1`（下一个要建的楼层z值）
- **`floor_index`**：楼层索引（0-based，用于奖励计算）
  - `floor_index = z - 1 = slot.height`（当前要建的楼层索引）
- **`max_height`**：最大高度（1-based，总层数）
  - 例如：`max_height=5`表示总共5层

### 1.2 顶层判断

**顶层条件**：
- 当`floor_index == max_height - 1`时，表示当前要建的是顶层
- 因为`floor_index = slot.height`，所以当`slot.height == max_height - 1`时，要建的是顶层

**示例**：
- `max_height=5`，`height=4`：要建第5层（顶层），`floor_index=4`，`4 == 5-1` ✓
- `max_height=5`，`height=3`：要建第4层（非顶层），`floor_index=3`，`3 != 5-1` ✗

## 二、观测空间中的is_top_floor

### 2.1 当前实现

**代码**（第307行）：
```python
is_top_floor = 1.0 if (selected_slot.height == selected_slot.max_height - 1) else 0.0
```

**逻辑**：
- 当`selected_slot.height == selected_slot.max_height - 1`时，`is_top_floor = 1.0`
- 这表示"当前要建的楼层是否是顶层"

**验证**：
- ✓ 正确：当`height == max_height - 1`时，要建的是顶层

### 2.2 问题分析

**关键问题**：观测空间是在**动作执行前**计算的，还是**动作执行后**计算的？

让我检查`_get_observation`的调用时机：
- 在`step`方法中，`_get_observation`是在动作执行**之后**调用的
- 所以`selected_slot.height`是**动作执行后**的高度

**这意味着**：
- 如果动作执行后`height == max_height - 1`，表示**刚建了顶层**
- 但观测空间应该表示"**下一个动作**要建的楼层是否是顶层"

**问题**：
- 观测空间应该表示"**当前要建的楼层**是否是顶层"
- 但代码中使用的是"**当前已建高度**"，这是动作执行后的状态

## 三、奖励计算中的顶层判断

### 3.1 当前实现

**代码**（第152行）：
```python
is_top_floor = floor_index == max_height - 1
```

**逻辑**：
- `floor_index = z - 1`（动作执行时的楼层索引）
- 当`floor_index == max_height - 1`时，表示当前要建的是顶层

**验证**：
- ✓ 正确：`floor_index`是动作执行时的楼层索引

## 四、问题诊断

### 4.1 时序问题

**观测空间的时序**：
- `_get_observation`在动作执行**之后**调用
- `selected_slot.height`是动作执行**后**的高度
- 所以`is_top_floor`表示的是"**刚建的楼层**是否是顶层"，而不是"**下一个要建的楼层**是否是顶层"

**奖励计算的时序**：
- 奖励计算在动作执行**时**进行
- `floor_index`是动作执行**时**的楼层索引
- 所以奖励计算是正确的

### 4.2 影响

**问题**：
- 观测空间中的`is_top_floor`表示"刚建的楼层是否是顶层"
- 但模型需要知道"**下一个要建的楼层**是否是顶层"才能做出正确决策

**示例**：
- 当前`height=3`，`max_height=5`：下一个要建第4层（非顶层）
  - 观测空间：`is_top_floor = 0.0`（因为`3 != 5-1`）✓ 正确
- 当前`height=4`，`max_height=5`：下一个要建第5层（顶层）
  - 观测空间：`is_top_floor = 1.0`（因为`4 == 5-1`）✓ 正确

**等等，这样看来逻辑是对的！**

让我重新理解：
- 观测空间在动作执行**之后**计算
- 但观测空间是给**下一个动作**使用的
- 所以`is_top_floor`应该表示"**下一个要建的楼层**是否是顶层"
- 当`height == max_height - 1`时，下一个要建的是顶层（因为`height+1 == max_height`，但`height`已经等于`max_height-1`，所以不能再建了）

**等等，这里有问题！**

如果`height == max_height - 1`，那么：
- `z = height + 1 = max_height`（下一个要建的楼层z值）
- `floor_index = z - 1 = max_height - 1`（顶层）
- 但如果`height == max_height`，就不能再建了

所以：
- 当`height == max_height - 1`时，下一个要建的是顶层 ✓
- 当`height == max_height`时，不能再建了

**所以观测空间的逻辑是正确的！**

## 五、可能的问题

### 5.1 特征可能没有被正确学习

**可能原因**：
1. **特征权重不够**：模型可能没有学会使用这个特征
2. **特征与其他特征冲突**：可能被其他更强的信号覆盖
3. **奖励信号不够强**：即使模型识别了顶层，奖励可能还不够

### 5.2 验证方法

**建议**：
1. **检查特征值**：在推理时打印`is_top_floor`的值，确认是否正确
2. **检查奖励**：确认顶层green的奖励是否正确计算
3. **检查动作分布**：确认模型在顶层时是否更倾向于选择green

## 六、结论

**观测空间的`is_top_floor`逻辑是正确的**：
- 当`height == max_height - 1`时，下一个要建的是顶层
- 特征值应该正确

**可能的问题**：
1. **特征没有被正确学习**：模型可能没有学会使用这个特征
2. **奖励信号不够强**：即使模型识别了顶层，奖励可能还不够（被主功能占比惩罚抵消）
3. **样本不足**：顶层green的样本可能太少，模型没有足够的经验学习

**建议**：
1. **验证特征值**：在推理时打印`is_top_floor`的值
2. **检查奖励计算**：确认顶层green的奖励是否正确
3. **降低主功能占比惩罚**：让顶层green的净收益更高
4. **提高green顶层奖励**：确保净收益足够高


