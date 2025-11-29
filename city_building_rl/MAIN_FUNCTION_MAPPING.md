# 主功能ID作为function_choice的设计说明

## 问题分析

### PRD要求 vs 当前实现

**PRD要求**（1117_prd.md 第98行）：
```
function_choice ∈ { main_type_of_slot, 13, 14, 15, 16, 17 }
```

**当前实现**：
- ❌ 不支持主功能ID (0-11) 作为function_choice
- ✅ 只支持可选层功能 (13-17)

### 为什么当前不支持？

**技术原因**：
1. **类型系统不匹配**：
   - 主功能ID (0-11) 是 `MainFunctionType` 的编码范围
   - 层功能ID (13-17) 是 `LayerFunction` 的编码范围
   - `LayerFunction.from_id()` 只映射13-17，无法处理0-11

2. **缺少映射关系**：
   - 主功能ID需要映射到具体的LayerFunction
   - 例如：EDU主功能应该映射到什么LayerFunction？
   - 这个映射关系尚未定义

3. **实现简化**：
   - 代码注释："简化处理：暂时不支持主功能ID直接作为功能选择"
   - 这是为了快速实现1117版本而做的简化

### 设计上的问题

**概念混淆**：
- **主功能类型**（MainFunctionType）：建筑级别的属性，表示整个建筑的主要用途
  - EDU (0-2): 教育建筑
  - IND (3-5): 工业建筑
  - RES (6-8): 居住建筑
  - RND (9-11): 研发建筑

- **层功能**（LayerFunction）：楼层级别的功能，可以在任何建筑中使用
  - RETAIL (13): 零售
  - PUBLIC (14): 公共空间
  - OFFICE (15): 办公
  - GREEN (16): 绿地
  - STATION (17): 车站

**问题**：主功能ID作为function_choice时，应该表示什么？

---

## 可能的解决方案

### 方案1：主功能ID映射到特定LayerFunction

**思路**：每个主功能类型映射到一个默认的LayerFunction

```python
MAIN_TO_LAYER_MAPPING = {
    MainFunctionType.EDU: LayerFunction.PUBLIC,  # 教育 -> 公共空间
    MainFunctionType.IND: LayerFunction.OFFICE,  # 工业 -> 办公
    MainFunctionType.RES: LayerFunction.RES_LAYER,  # 居住 -> 层级居住
    MainFunctionType.RND: LayerFunction.OFFICE,  # 研发 -> 办公
}
```

**优点**：
- 简单直接
- 符合"主功能占比"的概念

**缺点**：
- 映射关系可能不合理
- 限制了灵活性

### 方案2：主功能ID表示"使用主功能相关的层功能"

**思路**：主功能ID表示选择与该主功能相关的层功能

```python
# 例如：EDU主功能的slot，选择主功能ID时
# 可以选择：PUBLIC, OFFICE等与教育相关的功能
MAIN_RELATED_FUNCTIONS = {
    MainFunctionType.EDU: [LayerFunction.PUBLIC, LayerFunction.OFFICE],
    MainFunctionType.IND: [LayerFunction.OFFICE],
    MainFunctionType.RES: [LayerFunction.RES_LAYER],
    MainFunctionType.RND: [LayerFunction.OFFICE, LayerFunction.PUBLIC],
}
```

**优点**：
- 更灵活
- 符合主功能占比的计算逻辑

**缺点**：
- 需要智能体选择具体功能，增加了复杂度

### 方案3：主功能ID作为"通用层功能"的占位符

**思路**：主功能ID表示"使用该slot的主功能类型对应的层功能"

```python
# 如果slot的主功能是EDU，选择主功能ID时
# 自动使用EDU对应的默认层功能
def get_main_function_layer(slot: Slot) -> LayerFunction:
    if slot.main_type == MainFunctionType.EDU:
        return LayerFunction.PUBLIC
    elif slot.main_type == MainFunctionType.RES:
        return LayerFunction.RES_LAYER
    # ...
```

**优点**：
- 语义清晰
- 符合"主功能占比"的概念

**缺点**：
- 需要为每个主功能定义默认层功能

---

## 推荐实现方案

### 方案3（推荐）

**实现步骤**：

1. **定义主功能到层功能的映射**：
```python
# 在types.py或config中定义
MAIN_FUNCTION_DEFAULT_LAYER = {
    MainFunctionType.EDU: LayerFunction.PUBLIC,
    MainFunctionType.IND: LayerFunction.OFFICE,
    MainFunctionType.RES: LayerFunction.RES_LAYER,  # 需要启用12
    MainFunctionType.RND: LayerFunction.OFFICE,
}
```

2. **修改ActionExecutor**：
```python
def execute_action(self, slot_id: int, function_choice: int):
    # 如果是主功能ID (0-11)
    if 0 <= function_choice <= 11:
        slot = self.slot_pool.get_slot_by_id(slot_id)
        # 获取slot的主功能类型
        main_type = slot.main_type
        # 映射到对应的LayerFunction
        func_enum = MAIN_FUNCTION_DEFAULT_LAYER.get(main_type)
        if func_enum is None:
            return False, "No default layer for main function", -1
    else:
        # 可选层功能 (13-17)
        func_enum = LayerFunction.from_id(function_choice)
    
    # 继续执行...
```

3. **更新动作空间**：
```python
def get_legal_actions(self):
    legal_actions = []
    for slot in available_slots:
        # 可选层功能
        for func_id in self._available_func_ids:
            legal_actions.append((slot.id, func_id))
        
        # 主功能ID（如果slot的主功能ID在范围内）
        main_type_ids = self.config.main_types[slot.main_type.value].ids
        for main_id in main_type_ids:
            legal_actions.append((slot.id, main_id))
    
    return legal_actions
```

---

## 当前状态

**✅ 已实现支持**（2025-11-16更新）：
1. ✅ **主功能ID和层功能ID平级**：都是有效的function_choice
2. ✅ **直接存储功能ID**：Slot.layers存储int (0-17)，不区分主功能和层功能
3. ✅ **验证规则**：主功能ID必须匹配slot的主功能类型
4. ✅ **主功能占比计算**：统计主功能ID的楼层数

**设计理念**：
- 主功能ID (0-11) 和层功能ID (13-17) 在动作选择时完全平级
- 唯一的约束：主功能ID必须属于该slot的主功能类型范围
- 存储时直接使用功能ID，无需映射

---

## 建议

### 短期（当前版本）
- 保持现状，只支持可选层功能(13-17)
- 主功能占比计算暂时简化处理

### 中期（下一版本）
- 实现方案3：主功能ID映射到默认LayerFunction
- 更新动作空间和验证逻辑
- 完善主功能占比计算

### 长期（扩展版本）
- 支持更灵活的主功能映射
- 允许配置主功能到层功能的映射关系
- 支持一个主功能对应多个层功能的选择

---

**总结**：当前不支持主功能ID是**实现上的简化**，而不是设计上的限制。PRD要求支持，但需要明确主功能ID到LayerFunction的映射关系。

