# 完整实现清单

## 📋 需要实现的所有改动

### ✅ 1. Slot添加月份信息

**文件**：`city_building_rl/core/slot.py`

**改动**：
```python
@dataclass
class Slot:
    id: int
    main_type: MainFunctionType
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    height: int = 0
    layers: Dict[int, int] = field(default_factory=dict)
    b: float = 0.0
    month: int = 0  # 新增：该slot属于哪个月份
```

---

### ✅ 2. SlotPool添加月份相关方法

**文件**：`city_building_rl/core/slot_pool.py`

**改动**：
1. **在`add_slots_this_month()`中记录月份**：
```python
def add_slots_this_month(self, month: int, ...):
    # 优先从文件加载
    if self.data_dir and self.loader:
        month_num = month if month is not None else self.current_month + 1
        file_path = self.data_dir / f"export_month_{month_num:02d}.txt"
        
        if file_path.exists():
            # 从文件加载
            loaded_slots = self.loader.load_slots_from_month_file(
                file_path, 
                start_slot_id=self.next_slot_id
            )
            # 关键：为每个slot设置月份
            for slot in loaded_slots:
                slot.month = month_num  # 新增：记录月份
            
            self.slots.extend(loaded_slots)
            new_slots.extend(loaded_slots)
            self.next_slot_id += len(loaded_slots)
            self.current_month = month_num
            return new_slots
    
    # 如果没有文件，随机生成（也需要设置月份）
    # ...
    for slot in new_slots:
        slot.month = month if month is not None else self.current_month + 1
    # ...
```

2. **添加新方法`get_available_slots_for_month()`**：
```python
def get_available_slots_for_month(self, current_month: int) -> List[Slot]:
    """获取当前月份及之前月份的所有slot"""
    return [
        slot for slot in self.slots 
        if slot.month <= current_month
    ]
```

---

### ✅ 3. 环境自动选择slot逻辑

**文件**：`city_building_rl/envs/building_env_1117.py`

**改动**：
1. **添加`_select_next_slot()`方法**：
```python
def _select_next_slot(self) -> Optional[Slot]:
    """环境自动选择下一个slot（优先未建满的slot）"""
    # 获取当前月份及之前的所有slot
    available_slots = self.slot_pool.get_available_slots_for_month(self.current_month)
    
    if not available_slots:
        return None
    
    # 优先选择未建满的slot
    unbuilt_slots = [s for s in available_slots if s.height < 5]
    
    if unbuilt_slots:
        # 在未建满的slot中，优先选择新加入的slot（本月新增的）
        new_slots = [s for s in unbuilt_slots if s.month == self.current_month]
        if new_slots:
            return new_slots[0]
        else:
            return unbuilt_slots[0]
    else:
        # 所有slot都已建满
        return available_slots[0] if available_slots else None
```

---

### ✅ 4. 动作空间修改

**文件**：`city_building_rl/envs/building_env_1117.py`

**改动**：
```python
# 在__init__中
# 改动前：self.action_space = spaces.MultiDiscrete([max_slots, max_func_choice + 1])
# 改动后：
self.action_space = spaces.Discrete(18)  # 只选择功能ID (0-17)
```

---

### ✅ 5. Step方法修改

**文件**：`city_building_rl/envs/building_env_1117.py`

**改动**：
```python
def step(self, action: int):  # 改动：action从tuple改为int
    """
    执行一步动作
    
    Args:
        action: 功能ID (0-17)，只选择功能，slot由环境自动选择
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
    
    # 后续逻辑保持不变...
```

---

### ✅ 6. Reset方法修改（Slot池逐渐增加）

**文件**：`city_building_rl/envs/building_env_1117.py`

**改动**：
```python
def reset(self, ...):
    # 改动前：一次性加载所有月份的slot
    # for month in range(1, self.env_1117.episode_months + 1):
    #     self.slot_pool.add_slots_this_month(month=month)
    
    # 改动后：只加载第1个月的slot
    self.slot_pool.add_slots_this_month(month=1)
    
    # 动作空间固定为Discrete(18)
    self.action_space = spaces.Discrete(18)
    
    # ...
```

---

### ✅ 7. _start_new_month方法修改

**文件**：`city_building_rl/envs/building_env_1117.py`

**改动**：
```python
def _start_new_month(self):
    """开始新月份"""
    # 输出当前月份的动作（仅在推理模式下）
    if self.mode == "inference" and self.current_month > 0 and self.current_month in self.monthly_actions:
        self._output_monthly_actions(self.current_month)
    
    self.current_month += 1
    self.monthly_action_count = 0
    
    # 改动：恢复添加新slot的逻辑（每月新增slot到池子）
    self.slot_pool.add_slots_this_month(month=self.current_month)
    
    # 动作空间不需要更新（仍然是Discrete(18)）
```

---

### ✅ 8. 观测空间修改（选项A + 选项C）

**文件**：`city_building_rl/envs/building_env_1117.py`

**改动**：
1. **修改`_get_observation_dim()`**：
```python
def _get_observation_dim(self) -> int:
    base_dim = 4           # 基础特征
    selected_slot_dim = 8  # 环境选中的slot特征（选项A）
    recent_slot_dim = 8    # 最近建的slot特征（选项C）
    global_stat_dim = 3    # 全局统计
    return base_dim + selected_slot_dim + recent_slot_dim + global_stat_dim  # 23维
```

2. **添加`_get_recent_built_slot()`方法**：
```python
def _get_recent_built_slot(self) -> Optional[Dict[str, Any]]:
    """获取最近建的slot信息"""
    if not self.episode_actions:
        return None
    
    last_action = self.episode_actions[-1]
    slot_id, func_id, z = last_action
    
    slot = self.slot_pool.get_slot_by_id(slot_id)
    if slot is None:
        return None
    
    return {
        'slot': slot,
        'func_id': func_id,
        'z': z
    }
```

3. **修改`_get_observation()`方法**：
   - 包含环境选中的slot特征（选项A）
   - 包含最近建的slot特征（选项C）
   - 详见 `COMBINED_OBSERVATION_SPACE_DESIGN.md`

---

### ✅ 9. 移除_update_action_space调用

**文件**：`city_building_rl/envs/building_env_1117.py`

**改动**：
```python
# 在step()方法中，移除：
# self._update_action_space()  # 已移除：动作空间现在是固定的
```

---

### ✅ 10. 更新相关文档

**文件**：
- `1120-1.md` - 记录所有改动
- `MODEL_ACTION_EXECUTION_EXPLAINED.md` - 更新动作执行流程说明

---

## 📊 改动总结

### 核心改动

1. ✅ **Slot添加月份字段** - 记录slot属于哪个月份
2. ✅ **SlotPool添加月份方法** - 支持按月份获取slot
3. ✅ **环境自动选择slot** - 优先未建满的slot
4. ✅ **动作空间简化** - 从`MultiDiscrete([186, 18])`改为`Discrete(18)`
5. ✅ **Slot池逐渐增加** - 每月新增slot，而不是一次性加载
6. ✅ **观测空间增强** - 包含环境选中的slot + 最近建的slot

### 文件修改清单

1. `city_building_rl/core/slot.py` - 添加month字段
2. `city_building_rl/core/slot_pool.py` - 添加月份相关方法
3. `city_building_rl/envs/building_env_1117.py` - 主要改动
4. `1120-1.md` - 记录改动
5. `MODEL_ACTION_EXECUTION_EXPLAINED.md` - 更新说明

---

## 🎯 实现顺序建议

1. **第一步**：Slot和SlotPool的改动（基础）
   - Slot添加month字段
   - SlotPool添加月份相关方法

2. **第二步**：环境核心逻辑改动
   - 环境自动选择slot逻辑
   - 动作空间修改
   - Step方法修改
   - Reset和_start_new_month修改

3. **第三步**：观测空间改动
   - 观测空间维度修改
   - 添加获取最近slot的方法
   - 修改观测生成逻辑

4. **第四步**：测试和文档
   - 测试新功能
   - 更新文档

---

## ❓ 确认

所有改动都列在上面了。需要我开始实现吗？

