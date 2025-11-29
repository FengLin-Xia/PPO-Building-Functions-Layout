# 组合观测空间设计 - 选项A + 选项C

## 🎯 需求

观测空间包含：
1. **选项A**：环境自动选中的slot（接下来要建的slot）
2. **选项C**：最近建的slot（历史信息）

## 📊 观测空间设计

### 维度分配

**总维度**：约 23-25 维

1. **基础特征（4维）**：
   - 当前月份归一化
   - 当前月份动作计数归一化
   - 可用slots数量归一化
   - 总slots数量归一化

2. **环境选中的slot特征（8维）** - 选项A：
   - slot ID归一化
   - x坐标归一化
   - y坐标归一化
   - 高度归一化
   - 主功能类型one-hot（4维）

3. **最近建的slot特征（8维）** - 选项C：
   - slot ID归一化
   - x坐标归一化
   - y坐标归一化
   - 高度归一化
   - 最近建的功能ID归一化（或one-hot）
   - 主功能类型one-hot（4维）

4. **全局统计（3维）**：
   - 平均高度归一化
   - 已建slot比例
   - 总楼层数归一化

### 详细设计

```python
def _get_observation(self) -> np.ndarray:
    """
    获取当前观测
    
    包含：
    1. 基础特征（4维）
    2. 环境选中的slot特征（8维）- 选项A
    3. 最近建的slot特征（8维）- 选项C
    4. 全局统计（3维）
    """
    # ========== 1. 基础特征（4维） ==========
    month_norm = self.current_month / max(1, self.env_1117.episode_months)
    action_count_norm = self.monthly_action_count / max(1, self.env_1117.monthly_action_budget)
    
    # 获取当前月份的所有slot
    available_slots = self.slot_pool.get_available_slots_for_month(self.current_month)
    available_slots_norm = len(available_slots) / max(1, self._estimate_max_slots())
    total_slots_norm = len(available_slots) / max(1, self._estimate_max_slots())
    
    base_features = np.array([
        month_norm, 
        action_count_norm, 
        available_slots_norm, 
        total_slots_norm
    ], dtype=np.float32)
    
    # ========== 2. 环境选中的slot特征（8维）- 选项A ==========
    selected_slot = self._select_next_slot()
    
    if selected_slot is None:
        # 没有可用slot，返回零向量
        selected_slot_features = np.zeros(8, dtype=np.float32)
    else:
        # Slot ID归一化
        max_slot_id = max([s.id for s in available_slots], default=1)
        slot_id_norm = selected_slot.id / max(1, max_slot_id)
        
        # 坐标归一化
        x_norm = selected_slot.x / 100.0
        y_norm = selected_slot.y / 100.0
        
        # 高度归一化
        height_norm = selected_slot.height / 5.0
        
        # 主功能类型one-hot（4维）
        main_type_onehot = np.zeros(4, dtype=np.float32)
        main_type_map = {"EDU": 0, "IND": 1, "RES": 2, "RND": 3}
        if selected_slot.main_type.value in main_type_map:
            main_type_onehot[main_type_map[selected_slot.main_type.value]] = 1.0
        
        selected_slot_features = np.concatenate([
            np.array([slot_id_norm, x_norm, y_norm, height_norm], dtype=np.float32),
            main_type_onehot
        ])
    
    # ========== 3. 最近建的slot特征（8维）- 选项C ==========
    recent_slot = self._get_recent_built_slot()
    
    if recent_slot is None:
        # 没有最近建的slot（第一步），返回零向量
        recent_slot_features = np.zeros(8, dtype=np.float32)
    else:
        # Slot ID归一化
        max_slot_id = max([s.id for s in available_slots], default=1)
        slot_id_norm = recent_slot['slot'].id / max(1, max_slot_id)
        
        # 坐标归一化
        x_norm = recent_slot['slot'].x / 100.0
        y_norm = recent_slot['slot'].y / 100.0
        
        # 高度归一化
        height_norm = recent_slot['slot'].height / 5.0
        
        # 最近建的功能ID归一化（0-17归一化到0-1）
        recent_func_norm = recent_slot['func_id'] / 17.0
        
        # 主功能类型one-hot（4维）
        main_type_onehot = np.zeros(4, dtype=np.float32)
        main_type_map = {"EDU": 0, "IND": 1, "RES": 2, "RND": 3}
        if recent_slot['slot'].main_type.value in main_type_map:
            main_type_onehot[main_type_map[recent_slot['slot'].main_type.value]] = 1.0
        
        recent_slot_features = np.concatenate([
            np.array([slot_id_norm, x_norm, y_norm, height_norm, recent_func_norm], dtype=np.float32),
            main_type_onehot[:3]  # 只取前3维，总共8维
        ])
    
    # ========== 4. 全局统计（3维） ==========
    if available_slots:
        avg_height = np.mean([s.height for s in available_slots]) / 5.0
        built_slots_ratio = sum(1 for s in available_slots if s.height > 0) / max(1, len(available_slots))
        total_floors = sum(s.height for s in available_slots) / max(1, len(available_slots) * 5)
    else:
        avg_height = 0.0
        built_slots_ratio = 0.0
        total_floors = 0.0
    
    global_stats = np.array([
        avg_height, 
        built_slots_ratio, 
        total_floors
    ], dtype=np.float32)
    
    # ========== 组合观测向量 ==========
    obs = np.concatenate([
        base_features,           # 4维
        selected_slot_features,  # 8维
        recent_slot_features,    # 8维
        global_stats             # 3维
    ])
    
    return obs
```

## 🔧 需要实现的方法

### 1. `_get_recent_built_slot()`

```python
def _get_recent_built_slot(self) -> Optional[Dict[str, Any]]:
    """
    获取最近建的slot信息
    
    Returns:
        {
            'slot': Slot对象,
            'func_id': 最近建的功能ID,
            'z': 建的楼层z值
        } 或 None（如果没有最近建的slot）
    """
    if not self.episode_actions:
        return None
    
    # 获取最后一个动作
    last_action = self.episode_actions[-1]
    slot_id, func_id, z = last_action
    
    # 获取slot对象
    slot = self.slot_pool.get_slot_by_id(slot_id)
    if slot is None:
        return None
    
    return {
        'slot': slot,
        'func_id': func_id,
        'z': z
    }
```

### 2. 更新观测空间维度

```python
def _get_observation_dim(self) -> int:
    """获取观测空间维度"""
    base_dim = 4           # 基础特征
    selected_slot_dim = 8  # 环境选中的slot特征
    recent_slot_dim = 8    # 最近建的slot特征
    global_stat_dim = 3    # 全局统计
    
    return base_dim + selected_slot_dim + recent_slot_dim + global_stat_dim
```

## 📊 观测空间结构

```
观测向量（23维）：
[
    # 基础特征（4维）
    月份, 动作计数, 可用slot数, 总slot数,
    
    # 环境选中的slot（8维）- 选项A
    slot_id, x, y, 高度, 主功能类型(4维),
    
    # 最近建的slot（8维）- 选项C
    slot_id, x, y, 高度, 最近建的功能, 主功能类型(3维),
    
    # 全局统计（3维）
    平均高度, 已建比例, 总楼层数
]
```

## ✅ 优点

1. **信息完整**：
   - 模型知道接下来要建哪个slot（选项A）
   - 模型知道最近建了什么（选项C）

2. **支持连续性学习**：
   - 模型可以基于最近建的功能，选择相关功能
   - 例如：最近建了零售店，现在选择办公，形成商业区

3. **维度合理**：
   - 23维，不会太大
   - 信息密度高

## 🎯 使用示例

```
第1步：
- 环境选中slot 5（选项A）
- 没有最近建的slot（选项C：零向量）
- 模型选择功能13（零售店）
- 环境在slot 5建零售店

第2步：
- 环境选中slot 3（选项A）
- 最近在slot 5建了零售店（选项C）
- 模型看到：当前要建slot 3，最近在slot 5建了零售店
- 模型选择功能15（办公），可能想形成商业区
- 环境在slot 3建办公
```

## 📝 实现步骤

1. 添加 `_get_recent_built_slot()` 方法
2. 修改 `_get_observation_dim()` 方法（改为23维）
3. 修改 `_get_observation()` 方法（包含选项A和选项C）
4. 更新观测空间定义

