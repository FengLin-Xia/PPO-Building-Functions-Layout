# 环境自动选择Slot + 模型只学习功能选择 - 设计方案

## 🎯 需求确认

1. **环境自动选择slot**：环境负责选择slot，模型不需要学习
2. **优先选择未建满的slot**：优先选择 `height < 5` 的slot
3. **模型只学习功能选择**：动作空间改为 `Discrete(18)`，只选择功能
4. **Slot池逐渐增加**：每月新增slot到池子
5. **观测空间**：需要讨论设计

---

## 📋 设计方案

### 1. Slot选择逻辑

**规则**：
1. 优先选择**未建满的slot**（`height < 5`）
2. 在未建满的slot中，优先选择**新加入的slot**（本月新增的）
3. 如果所有slot都已建满，选择第一个slot（或返回episode结束）

**实现**：
```python
def _select_next_slot(self) -> Optional[Slot]:
    """环境自动选择下一个slot（优先未建满的slot）"""
    # 获取当前月份及之前的所有slot
    available_slots = self.slot_pool.get_available_slots_for_month(self.current_month)
    
    if not available_slots:
        return None  # 没有可用slot，episode结束
    
    # 优先选择未建满的slot
    unbuilt_slots = [s for s in available_slots if s.height < 5]
    
    if unbuilt_slots:
        # 在未建满的slot中，优先选择新加入的slot（本月新增的）
        new_slots = [s for s in unbuilt_slots if s.month == self.current_month]
        if new_slots:
            return new_slots[0]  # 优先选择本月新增的slot
        else:
            return unbuilt_slots[0]  # 选择第一个未建满的slot
    else:
        # 所有slot都已建满，选择第一个slot（或返回None表示episode结束）
        return available_slots[0] if available_slots else None
```

### 2. 动作空间修改

**当前**：`MultiDiscrete([186, 18])` - 选择slot和功能

**修改后**：`Discrete(18)` - 只选择功能

```python
# 在__init__中
self.action_space = spaces.Discrete(18)  # 只选择功能ID (0-17)
```

### 3. Step方法修改

**当前**：
```python
def step(self, action):
    slot_id, function_choice = action[0], action[1]
    # 执行动作
```

**修改后**：
```python
def step(self, action: int):
    """
    执行一步动作
    
    Args:
        action: 功能ID (0-17)，只选择功能，slot由环境自动选择
    
    Returns:
        (observation, reward, terminated, truncated, info)
    """
    # 环境自动选择slot
    selected_slot = self._select_next_slot()
    
    if selected_slot is None:
        # 没有可用slot，episode结束
        terminated = True
        truncated = False
        reward = 0.0
        info = {"message": "No available slots"}
        obs = self._get_observation()
        return obs, reward, terminated, truncated, info
    
    slot_id = selected_slot.id
    function_choice = action  # action就是function_choice
    
    # 执行动作
    success, error_msg, z = self.action_executor.execute_action(slot_id, function_choice)
    # ... 后续逻辑
```

### 4. Slot池逐渐增加

**Reset时**：
```python
def reset(self, ...):
    # 只加载第1个月的slot
    self.slot_pool.add_slots_this_month(month=1)
    
    # 动作空间固定为Discrete(18)（功能选择）
    self.action_space = spaces.Discrete(18)
    
    # ...
```

**每月开始时**：
```python
def _start_new_month(self):
    # 添加新月份的slot到池子
    self.slot_pool.add_slots_this_month(month=self.current_month)
    
    # 动作空间不需要更新（仍然是Discrete(18)）
    # ...
```

### 5. SlotPool添加方法

```python
def get_available_slots_for_month(self, current_month: int) -> List[Slot]:
    """获取当前月份及之前月份的所有slot"""
    return [
        slot for slot in self.slots 
        if slot.month <= current_month
    ]
```

---

## 🔍 观测空间设计讨论

### 当前观测空间（15维）

1. **基础特征（4维）**：
   - 当前月份归一化
   - 当前月份动作计数归一化
   - 可用slots数量归一化
   - 总slots数量归一化

2. **当前slot特征（8维）**：
   - slot ID归一化
   - x坐标归一化
   - y坐标归一化
   - 高度归一化
   - 主功能类型one-hot（4维）

3. **全局统计（3维）**：
   - 平均高度归一化
   - 已建slot比例
   - 总楼层数归一化

### 问题讨论

#### 问题1：当前slot特征应该是什么？

**选项A：环境选中的slot**
- 观测中包含环境自动选中的slot信息
- 模型看到"当前要建的slot"的信息
- 模型基于这个slot的信息选择功能

**选项B：所有可用slot的统计**
- 不指定具体slot，而是统计所有可用slot的信息
- 例如：平均坐标、平均高度、主功能类型分布等
- 模型基于整体情况选择功能

**选项C：最近建的slot**
- 观测中包含最近建的slot信息
- 模型可以学习连续性（例如：在附近建相关功能）

#### 问题2：是否需要slot池信息？

**选项A：包含slot池信息**
- 在观测中添加：当前月份有多少个slot、slot的分布等
- 让模型知道slot池的变化

**选项B：不包含slot池信息**
- 只关注当前选中的slot
- 简化观测空间

#### 问题3：是否需要历史信息？

**选项A：包含历史信息**
- 最近建的几个slot的信息
- 让模型学习连续性

**选项B：不包含历史信息**
- 只关注当前状态
- 简化观测空间

### 我的建议

**推荐方案：环境选中的slot + 全局统计**

**观测空间设计（15-20维）**：

1. **基础特征（4维）**：保持不变
   - 当前月份归一化
   - 当前月份动作计数归一化
   - 可用slots数量归一化
   - 总slots数量归一化

2. **当前选中slot特征（8维）**：
   - 环境自动选中的slot信息
   - slot ID归一化
   - x坐标归一化
   - y坐标归一化
   - 高度归一化
   - 主功能类型one-hot（4维）

3. **全局统计（3维）**：保持不变
   - 平均高度归一化
   - 已建slot比例
   - 总楼层数归一化

4. **（可选）Slot池信息（3-5维）**：
   - 当前月份新增slot数量
   - 未建满slot数量
   - 新slot的平均坐标
   - 新slot的主功能类型分布

**优点**：
- ✅ 模型知道当前要建的slot信息
- ✅ 模型知道全局状态
- ✅ 观测空间相对简单（15-20维）

**实现**：
```python
def _get_observation(self):
    # 环境自动选择slot
    selected_slot = self._select_next_slot()
    
    if selected_slot is None:
        return np.zeros(self.observation_space.shape, dtype=np.float32)
    
    # 基础特征
    month_norm = self.current_month / max(1, self.env_1117.episode_months)
    action_count_norm = self.monthly_action_count / max(1, self.env_1117.monthly_action_budget)
    
    # 获取当前月份的所有slot
    available_slots = self.slot_pool.get_available_slots_for_month(self.current_month)
    available_slots_norm = len(available_slots) / max(1, self._estimate_max_slots())
    total_slots_norm = len(available_slots) / max(1, self._estimate_max_slots())
    
    # 当前选中slot特征
    slot_id_norm = selected_slot.id / max(1, max([s.id for s in available_slots], default=1))
    x_norm = selected_slot.x / 100.0
    y_norm = selected_slot.y / 100.0
    height_norm = selected_slot.height / 5.0
    
    # 主功能类型one-hot
    main_type_onehot = np.zeros(4, dtype=np.float32)
    # ... 设置one-hot
    
    # 全局统计
    avg_height = np.mean([s.height for s in available_slots]) / 5.0 if available_slots else 0.0
    built_slots_ratio = sum(1 for s in available_slots if s.height > 0) / max(1, len(available_slots))
    total_floors = sum(s.height for s in available_slots) / max(1, len(available_slots) * 5)
    
    # 组合观测向量
    obs = np.concatenate([
        np.array([month_norm, action_count_norm, available_slots_norm, total_slots_norm], dtype=np.float32),
        np.array([slot_id_norm, x_norm, y_norm, height_norm], dtype=np.float32),
        main_type_onehot,
        np.array([avg_height, built_slots_ratio, total_floors], dtype=np.float32),
    ])
    
    return obs
```

---

## 📊 完整流程示例

### 第1个月

1. **Reset**：
   - 加载第1个月的slot（slot 0-2）
   - 动作空间：`Discrete(18)`

2. **Step 1**：
   - 环境选择slot 0（未建满，优先新slot）
   - 观测：包含slot 0的信息
   - 模型选择功能13（零售）
   - 执行：在slot 0的第1层建零售

3. **Step 2**：
   - 环境选择slot 1（未建满，优先新slot）
   - 观测：包含slot 1的信息
   - 模型选择功能15（办公）
   - 执行：在slot 1的第1层建办公

### 第2个月

1. **新月份开始**：
   - 添加第2个月的slot（slot 3-5）到池子
   - 动作空间不变：`Discrete(18)`

2. **Step 1**：
   - 环境选择slot 3（未建满，优先新slot - 本月新增的）
   - 观测：包含slot 3的信息
   - 模型选择功能13（零售）
   - 执行：在slot 3的第1层建零售

---

## ✅ 优点总结

1. **动作空间简单**：`Discrete(18)`，模型只需要学习18个选择
2. **Slot选择确定性**：环境自动选择，优先未建满的slot
3. **Slot池逐渐增加**：每月新增slot，保持语义
4. **观测空间清晰**：包含当前选中slot的信息，模型知道要建什么

---

## ❓ 需要确认

1. **观测空间设计**：
   - 是否使用"环境选中的slot"作为当前slot特征？
   - 是否需要添加slot池信息？
   - 是否需要历史信息？

2. **Slot选择规则细节**：
   - 在未建满的slot中，优先选择新slot还是按ID顺序？
   - 如果所有slot都已建满，如何处理？

3. **动作空间**：
   - 确认改为 `Discrete(18)`？

