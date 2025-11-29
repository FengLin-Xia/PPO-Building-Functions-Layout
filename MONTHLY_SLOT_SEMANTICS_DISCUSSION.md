# 每月新增Slot语义 - 方案讨论

## 🎯 需求

**目标**：保持"每月新增"的语义
- 每个月开始时，只有该月及之前月份的slot可用
- 模型应该根据当前月份可用的slot来做动作
- 例如：
  - 第1个月：只有第1个月的slot可用（slot 0-2）
  - 第2个月：第1-2个月的slot可用（slot 0-5）
  - 第3个月：第1-3个月的slot可用（slot 0-8）
  - ...

**问题**：如何实现这个语义，同时解决动作空间动态变化的问题？

---

## 💡 方案A：固定动作空间 + 动作掩码（推荐）⭐⭐⭐

### 核心思路

1. **动作空间固定**：`MultiDiscrete([186, 18])`（所有可能的slot）
2. **Slot记录月份信息**：每个slot知道它属于哪个月份
3. **动作掩码**：在每一步，只允许模型选择当前月份及之前的slot
4. **环境验证**：如果模型选择了不可用的slot，返回失败

### 实现细节

#### 1. Slot添加月份信息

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

#### 2. SlotPool记录月份信息

```python
def add_slots_this_month(self, month: int, ...):
    # 加载slot时，记录月份
    for slot in loaded_slots:
        slot.month = month
    # ...
```

#### 3. 获取当前月份可用的slot

```python
def get_available_slots_for_month(self, current_month: int) -> List[Slot]:
    """获取当前月份及之前月份的所有可用slot"""
    return [
        slot for slot in self.slots 
        if slot.month <= current_month and slot.can_build()
    ]
```

#### 4. 动作掩码（在step中）

```python
def step(self, action):
    slot_id, function_choice = action[0], action[1]
    
    # 检查slot是否在当前月份可用
    slot = self.slot_pool.get_slot_by_id(slot_id)
    if slot is None or slot.month > self.current_month:
        # 动作失败：选择了不可用的slot
        reward = -10.0
        info = {"error": f"Slot {slot_id} not available in month {self.current_month}"}
        return obs, reward, terminated, truncated, info
    
    # 继续执行动作...
```

#### 5. 观测空间增强（可选）

```python
def _get_observation(self):
    # 添加"当前月份可用slot"的指示
    available_slots_this_month = self.slot_pool.get_available_slots_for_month(self.current_month)
    available_slot_ids = [s.id for s in available_slots_this_month]
    
    # 在观测中添加一个186维的向量，表示哪些slot可用
    slot_availability = np.zeros(186, dtype=np.float32)
    for slot_id in available_slot_ids:
        slot_availability[slot_id] = 1.0
    
    # 组合到观测中
    obs = np.concatenate([..., slot_availability])
```

### 优点

- ✅ 动作空间固定，模型可以稳定学习
- ✅ 保持"每月新增"的语义
- ✅ 模型可以选择不可用的slot，但会被拒绝（探索失败）
- ✅ 可以通过观测空间告诉模型哪些slot可用

### 缺点

- ⚠️ 模型可能浪费探索在不可用的slot上
- ⚠️ 需要实现动作掩码逻辑（但stable_baselines3支持）

---

## 💡 方案B：固定动作空间 + 观测空间增强（简单）⭐⭐

### 核心思路

1. **动作空间固定**：`MultiDiscrete([186, 18])`
2. **Slot记录月份信息**：同方案A
3. **观测空间增强**：在观测中明确指示哪些slot可用
4. **环境验证**：如果选择了不可用的slot，返回失败

### 实现细节

与方案A类似，但**不实现动作掩码**，只依赖：
- 观测空间告诉模型哪些slot可用
- 环境验证拒绝不可用的动作
- 模型通过失败学习哪些slot不可用

### 优点

- ✅ 实现简单
- ✅ 动作空间固定
- ✅ 保持"每月新增"的语义

### 缺点

- ⚠️ 模型可能浪费很多探索在不可用的slot上
- ⚠️ 学习效率较低

---

## 💡 方案C：动态动作空间 + 动作掩码（复杂）⭐

### 核心思路

1. **动作空间动态变化**：每个月更新动作空间大小
2. **使用stable_baselines3的ActionMasker**：强制模型只选择合法动作
3. **Slot记录月份信息**：同方案A

### 实现细节

```python
from stable_baselines3.common.vec_env import DummyVecEnv
from stable_baselines3.common.maskable.policies import MaskableActorCriticPolicy
from stable_baselines3.common.maskable.callbacks import MaskableEvalCallback

# 使用MaskablePPO
model = MaskablePPO(MaskableActorCriticPolicy, env)
```

### 优点

- ✅ 动作空间大小匹配可用slot数量
- ✅ 模型不会选择不可用的slot

### 缺点

- ⚠️ 实现复杂（需要修改训练代码）
- ⚠️ 动作空间仍然动态变化（虽然通过掩码解决）
- ⚠️ 需要stable_baselines3的maskable版本

---

## 🎯 推荐方案：方案A（固定动作空间 + 动作掩码）

### 为什么推荐？

1. **平衡了语义和实现复杂度**
   - 保持"每月新增"的语义
   - 动作空间固定，模型稳定
   - 实现相对简单

2. **灵活性**
   - 可以通过观测空间告诉模型哪些slot可用
   - 可以通过动作掩码限制选择
   - 模型可以通过失败学习

3. **可扩展**
   - 未来可以轻松添加其他约束（例如：某些slot有特殊限制）

### 实现步骤

1. **在Slot中添加月份字段**
2. **在SlotPool中记录月份信息**
3. **实现`get_available_slots_for_month()`方法**
4. **在step()中验证slot是否可用**
5. **（可选）在观测中添加slot可用性指示**

---

## 📊 对比总结

| 方案 | 动作空间 | 语义保持 | 实现复杂度 | 学习效率 | 推荐度 |
|------|---------|---------|-----------|---------|--------|
| A: 固定+掩码 | 固定 | ✅ | 中等 | 高 | ⭐⭐⭐ |
| B: 固定+观测 | 固定 | ✅ | 简单 | 中 | ⭐⭐ |
| C: 动态+掩码 | 动态 | ✅ | 复杂 | 高 | ⭐ |

---

## ❓ 需要确认的问题

1. **Slot是否需要记录月份信息？**
   - 是：需要在Slot中添加`month`字段
   - 否：可以通过slot_id范围推断（例如：slot 0-2是第1个月）

2. **是否需要动作掩码？**
   - 是：使用stable_baselines3的ActionMasker
   - 否：只依赖环境验证和观测空间

3. **观测空间是否需要增强？**
   - 是：添加186维的slot可用性向量
   - 否：只依赖当前slot特征

4. **失败惩罚是否需要调整？**
   - 当前：-10.0
   - 是否需要区分"slot不可用"和"动作不合法"的惩罚？

---

## 🎯 我的建议

**采用方案A**：
1. 在Slot中添加`month`字段
2. 在reset时加载所有slot，但记录月份信息
3. 在`_start_new_month()`中恢复添加新slot的逻辑（但slot已经加载）
4. 在step()中验证slot是否在当前月份可用
5. 在观测中添加slot可用性指示（186维向量）
6. （可选）实现动作掩码，使用stable_baselines3的ActionMasker

这样既保持了"每月新增"的语义，又解决了动作空间动态变化的问题。

