# 当前Bug问题总结

## 🐛 Bug 1: ActionMaskWrapper包装器问题（已修复 ✅）

**错误信息**：
```
AttributeError: 'ActionMaskWrapper' object has no attribute 'current_selected_slot_id'
```

**原因**：
- `StateTranslator.translate()` 需要访问 `BuildingEnv1117` 的属性
- 但传入的 `env` 被 `ActionMaskWrapper` 包装了
- 包装器不直接暴露底层环境的属性

**修复状态**：✅ 已修复（添加了 `_unwrap_env()` 方法）

---

## 🐛 Bug 2: Slot数据结构访问错误（待修复 ⚠️）

### 错误信息
```
AttributeError: 'Slot' object has no attribute 'floors'
```

### 错误位置
- `llm_actor_reflection/state_translator.py:90` - `_get_built_floors()` 方法
- `llm_actor_reflection/state_translator.py:111` - `_get_station_floors()` 方法

### 问题原因

**错误理解**：
- 代码中使用了 `slot.floors`（不存在）
- 代码假设 `slot.floors` 是一个列表，每个元素有 `func_id` 和 `z` 属性

**正确理解**：
- Slot对象使用 `slot.layers: Dict[int, int]` 存储楼层信息
- 格式：`{z: function_id}`，z从1开始（1-based）
- 例如：`{1: 13, 2: 15, 3: 15}` 表示：
  - 第1层（z=1）是功能13
  - 第2层（z=2）是功能15
  - 第3层（z=3）是功能15

### 需要修复的代码

#### 1. `_get_built_floors()` 方法

**当前错误代码**：
```python
def _get_built_floors(self, slot) -> str:
    if not slot.floors or len(slot.floors) == 0:  # ❌ 错误
        return "[]"
    func_ids = [floor.func_id for floor in slot.floors]  # ❌ 错误
    return f"[{','.join(map(str, func_ids))}]"
```

**正确代码**：
```python
def _get_built_floors(self, slot) -> str:
    if not slot.layers or len(slot.layers) == 0:  # ✅ 使用 layers
        return "[]"
    # 按z值排序，提取功能ID列表
    sorted_zs = sorted(slot.layers.keys())
    func_ids = [slot.layers[z] for z in sorted_zs]  # ✅ 从字典中提取
    return f"[{','.join(map(str, func_ids))}]"
```

#### 2. `_get_station_floors()` 方法

**当前错误代码**：
```python
def _get_station_floors(self, env: BuildingEnv1117) -> List[int]:
    station_floors = []
    all_slots = env.slot_pool.get_all_slots()
    for slot in all_slots:
        if slot.floors:  # ❌ 错误
            for floor in slot.floors:  # ❌ 错误
                if floor.func_id == 17:  # 17是车站功能ID
                    station_floors.append(floor.z)
    return sorted(list(set(station_floors)))
```

**正确代码**：
```python
def _get_station_floors(self, env: BuildingEnv1117) -> List[int]:
    station_floors = []
    all_slots = env.slot_pool.get_all_slots()
    for slot in all_slots:
        if slot.layers:  # ✅ 使用 layers
            for z, func_id in slot.layers.items():  # ✅ 遍历字典
                if func_id == 17:  # 17是车站功能ID
                    station_floors.append(z)  # z已经是楼层编号
    return sorted(list(set(station_floors)))
```

---

## 📋 修复检查清单

- [ ] 修复 `_get_built_floors()` 方法（使用 `slot.layers`）
- [ ] 修复 `_get_station_floors()` 方法（使用 `slot.layers`）
- [ ] 测试修复后的代码
- [ ] 验证状态描述输出正确

---

## 🎯 总结

**核心问题**：对Slot数据结构理解错误
- ❌ 错误：认为有 `slot.floors` 列表
- ✅ 正确：使用 `slot.layers` 字典 `{z: function_id}`

**修复方法**：将 `slot.floors` 改为 `slot.layers`，并调整数据访问方式


