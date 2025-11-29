# 🎯 动作规则设计文档

> **更新说明**（2025-11-16）：主功能ID (0-11) 和层功能ID (13-17) 现在在动作选择时是**平级的**，都是有效的function_choice。

## 目录
- [1. 动作定义](#1-动作定义)
- [2. 物理约束规则](#2-物理约束规则)
- [3. 动作验证规则](#3-动作验证规则)
- [4. 功能选择规则](#4-功能选择规则)
- [5. 执行流程](#5-执行流程)
- [6. 月度动作预算](#6-月度动作预算)
- [7. 代码实现位置](#7-代码实现位置)

---

## 1. 动作定义

### 1.1 动作结构

```
action = (slot_id, function_choice)
```

- **slot_id**: 整数，指定要建造的slot（建筑位置）
- **function_choice**: 整数，选择的功能ID

### 1.2 动作空间

```python
# 动作空间维度
action_space = {
    slot_id: Discrete(#available_slots),  # 可用slot数量
    function_choice: Discrete(#enabled_functions)  # 启用的功能数量
}
```

**示例**：
- 如果有10个可用slot，5个启用功能
- 动作空间大小 = 10 × 5 = 50个合法动作

---

## 2. 物理约束规则

### 2.1 核心约束：禁止空中楼阁（No Hanging Floors）

**规则**：
```
只能建造 (当前高度 + 1) 的楼层
```

**具体说明**：
- 如果 slot 当前 `height = 2`，只能建 `z = 3` 的楼层
- 不能跳过楼层（不能从 z=2 直接建 z=4）
- 不能重复建造已存在的楼层
- **z值自动计算**：`z = slot.height + 1`

### 2.2 最大高度限制

```python
MAX_HEIGHT = 5  # 固定最大高度
```

**规则**：
- 每个slot最多只能建5层（z = 1, 2, 3, 4, 5）
- 当 `slot.height >= 5` 时，该slot不能再建造
- 系统会拒绝超过最大高度的动作

### 2.3 自动z值计算

**实现**：
```python
def get_next_floor_z(self) -> int:
    """获取下一个要建的楼层z值（自动计算）"""
    return self.height + 1
```

**好处**：
- 简化动作空间（不需要选择z值）
- 避免无效动作
- 符合物理约束

---

## 3. 动作验证规则

### 3.1 验证步骤

动作执行前会进行以下验证（按顺序）：

#### 步骤1：Slot存在性检查
```python
if slot is None:
    return False, "Slot {slot_id} not found"
```

#### 步骤2：高度限制检查
```python
if not slot.can_build():  # height >= MAX_HEIGHT
    return False, "Slot {slot_id} has reached max height"
```

#### 步骤3：功能启用检查
```python
if function_choice not in enabled_functions:
    return False, "Function {function_choice} is not enabled"
```

#### 步骤4：功能ID有效性检查
```python
# 检查是否为有效的LayerFunction ID (13-17)
# 或主功能ID (0-11) - 当前版本暂不支持主功能ID作为function_choice
```

### 3.2 验证失败处理

- **返回错误信息**：明确指出失败原因
- **不执行动作**：状态保持不变
- **返回惩罚**：在环境中可能返回负奖励

---

## 4. 功能选择规则

### 4.1 主功能ID（0-11）- 平级选择

| ID范围 | 类型 | 说明 |
|--------|------|------|
| 0-2 | EDU | 教育（主功能） |
| 3-5 | IND | 工业（主功能） |
| 6-8 | RES | 居住（主功能） |
| 9-11 | RND | 研发（主功能） |

**约束**：
- 主功能ID只能用于**对应主功能类型的slot**
- 例如：EDU类型的slot只能使用0-2的主功能ID
- 这是唯一限制，其他方面与层功能ID完全平级

### 4.2 可选层功能ID（13-17）- 平级选择

| ID | 名称 | 状态 | 说明 |
|----|------|------|------|
| 13 | RETAIL | ✅ 启用 | 零售 |
| 14 | PUBLIC | ✅ 启用 | 公共空间 |
| 15 | OFFICE | ✅ 启用 | 办公 |
| 16 | GREEN | ✅ 启用 | 绿地 |
| 17 | STATION | ✅ 启用 | 车站 |
| 12 | RES_LAYER | ❌ 禁用 | 层级居住（本期禁用） |

**约束**：
- 层功能ID可以在**任何slot**中使用
- 只要在配置中启用即可

### 4.3 功能选择示例

```python
# Slot 0: main_type=EDU (主功能类型为教育)
# 合法动作：
(0, 0)   # ✅ 主功能ID 0 (属于EDU范围)
(0, 1)   # ✅ 主功能ID 1 (属于EDU范围)
(0, 2)   # ✅ 主功能ID 2 (属于EDU范围)
(0, 13)  # ✅ 层功能ID 13 (RETAIL，任何slot都可以)
(0, 15)  # ✅ 层功能ID 15 (OFFICE，任何slot都可以)
(0, 6)   # ❌ 主功能ID 6 (属于RES范围，不匹配EDU)

# Slot 1: main_type=RES (主功能类型为居住)
# 合法动作：
(1, 6)   # ✅ 主功能ID 6 (属于RES范围)
(1, 7)   # ✅ 主功能ID 7 (属于RES范围)
(1, 8)   # ✅ 主功能ID 8 (属于RES范围)
(1, 13)  # ✅ 层功能ID 13 (RETAIL，任何slot都可以)
(1, 0)   # ❌ 主功能ID 0 (属于EDU范围，不匹配RES)
```

### 4.3 功能启用/禁用

通过配置文件 `config.yaml` 控制：

```yaml
layer_functions:
  - id: 13
    name: "retail"
    enabled: true  # 可以设置为false来禁用
```

---

## 5. 执行流程

### 5.1 动作执行步骤

```
1. 接收动作: (slot_id, function_choice)
   ↓
2. 验证动作合法性
   ├─ Slot存在？
   ├─ 可以继续建造？
   ├─ 功能已启用？
   └─ 功能ID有效？
   ↓
3. 自动计算z值: z = slot.height + 1
   ↓
4. 转换功能ID到LayerFunction枚举
   ↓
5. 执行建造: slot.build_floor(func_enum)
   ├─ 更新 layers[z] = func
   └─ 更新 height += 1
   ↓
6. 返回结果: (success, error_msg, z)
```

### 5.2 代码实现

**关键方法**：
```python
# ActionExecutor.execute_action()
def execute_action(self, slot_id: int, function_choice: int):
    # 1. 验证
    is_valid, error_msg = self.is_action_valid(slot_id, function_choice)
    
    # 2. 获取slot
    slot = self.slot_pool.get_slot_by_id(slot_id)
    
    # 3. 转换功能ID
    func_enum = LayerFunction.from_id(function_choice)
    
    # 4. 自动计算z
    z = slot.get_next_floor_z()  # height + 1
    
    # 5. 执行建造
    success = slot.build_floor(func_enum)
    
    return success, error_msg, z
```

---

## 6. 月度动作预算

### 6.1 预算机制

```yaml
env_1117:
  monthly_action_budget: 3  # 每月K个动作
```

**规则**：
- 每个月有固定的动作预算 `K`
- 默认值：`K = 3`（可在配置中修改）
- 每月必须用完所有预算（或直到没有合法动作）

### 6.2 月度流程

```
每月开始:
  1. 新增slot到候选池（数量由配置决定）
  2. 执行K个动作
     - 枚举所有合法动作
     - 选择动作（贪婪/RL策略）
     - 执行动作
     - 更新状态
  3. 计算月度奖励
  4. 进入下一个月
```

### 6.3 合法动作枚举

```python
def get_legal_actions(self) -> List[Tuple[int, int]]:
    """获取所有合法动作"""
    legal_actions = []
    available_slots = self.slot_pool.get_available_slots()  # height < 5
    
    for slot in available_slots:
        for func_id in self._available_func_ids:  # 启用的功能
            if self.is_action_valid(slot.id, func_id):
                legal_actions.append((slot.id, func_id))
    
    return legal_actions
```

---

## 7. 代码实现位置

### 7.1 核心文件

| 文件 | 职责 |
|------|------|
| `core/slot.py` | Slot类定义，物理约束实现 |
| `core/action_executor.py` | 动作验证和执行逻辑 |
| `core/slot_pool.py` | Slot候选池管理 |
| `config/config.yaml` | 功能启用/禁用配置 |

### 7.2 关键类和方法

#### Slot类
```python
class Slot:
    MAX_HEIGHT = 5  # 最大高度
    
    def can_build(self) -> bool:
        """检查是否可以继续建造"""
        return self.height < self.MAX_HEIGHT
    
    def get_next_floor_z(self) -> int:
        """自动计算下一个z值"""
        return self.height + 1
    
    def build_floor(self, func: LayerFunction) -> bool:
        """执行建造"""
        z = self.get_next_floor_z()
        self.layers[z] = func
        self.height += 1
```

#### ActionExecutor类
```python
class ActionExecutor:
    def is_action_valid(self, slot_id, function_choice) -> Tuple[bool, str]:
        """验证动作合法性"""
        # 1. Slot存在检查
        # 2. 高度限制检查
        # 3. 功能启用检查
        # 4. 功能ID有效性检查
    
    def execute_action(self, slot_id, function_choice) -> Tuple[bool, str, int]:
        """执行动作"""
        # 验证 -> 计算z -> 执行建造
    
    def get_legal_actions(self) -> List[Tuple[int, int]]:
        """枚举所有合法动作"""
```

---

## 8. 设计特点总结

### 8.1 简化设计

✅ **优点**：
- 动作空间简单：只需选择slot和功能
- z值自动计算，避免无效动作
- 物理约束内置，符合现实

### 8.2 可扩展性

🔧 **未来可扩展**：
- ✅ 主功能ID作为function_choice（已实现）
- 允许z值由智能体选择（支持空中楼阁、跳层等）
- 每个slot不同的最大高度
- 更复杂的约束规则（如功能兼容性）
- 主功能ID可以用于任何slot（移除类型匹配约束）

### 8.3 当前限制

⚠️ **当前版本限制**：
- 固定最大高度5层
- 不支持跳层建造
- 主功能ID必须匹配slot的主功能类型（这是唯一约束）

---

## 9. 示例

### 9.1 合法动作示例

```python
# 场景：有3个slot，当前状态
slot_0: height=2, layers={1: RETAIL, 2: OFFICE}
slot_1: height=0, layers={}
slot_2: height=5, layers={1: RETAIL, 2: OFFICE, 3: OFFICE, 4: GREEN, 5: STATION}

# 合法动作：
(0, 13)  # slot_0建第3层，功能RETAIL，z=3
(0, 15)  # slot_0建第3层，功能OFFICE，z=3
(1, 13)  # slot_1建第1层，功能RETAIL，z=1
(1, 14)  # slot_1建第1层，功能PUBLIC，z=1
# ... 等等

# 非法动作：
(0, 13)  # 如果slot_0已经height=5（已满）
(2, 13)  # slot_2已经达到最大高度
(0, 12)  # 功能12未启用
(999, 13)  # slot不存在
```

### 9.2 执行流程示例

```python
# 执行动作 (0, 13)
action = (slot_id=0, function_choice=13)

# 1. 验证
slot = get_slot(0)  # height=2
is_valid = True  # 通过所有检查

# 2. 计算z
z = slot.height + 1 = 2 + 1 = 3

# 3. 转换功能
func = LayerFunction.from_id(13) = LayerFunction.RETAIL

# 4. 执行建造
slot.layers[3] = RETAIL
slot.height = 3

# 5. 返回
return (True, None, 3)
```

---

**最后更新**：2025-11-16

