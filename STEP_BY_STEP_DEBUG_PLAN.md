# 逐步排查：ValueError: No valid actions available

## 🔍 错误分析

**错误信息**：`ValueError: No valid actions available`

**错误位置**：`llm_actor_reflection/action_validator.py:89`

**错误原因**：当 action_mask 中所有动作都是 False 时，`get_first_valid_action()` 抛出异常

---

## 📋 排查步骤

### Step 1: 确认错误发生的时机

错误可能发生在两种情况下：

**情况A**：Actor生成失败，使用fallback时
```python
if actor_action is None:
    action_mask = env.get_action_mask()
    final_action = action_validator.get_first_valid_action(action_mask)  # 可能在这里
```

**情况B**：Actor生成的action不合法，validate时fallback失败
```python
final_action = action_validator.validate(
    llm_action_output=str(final_action),
    action_mask=action_mask,
    fallback_to_first_valid=True  # fallback时可能失败
)
```

### Step 2: 添加调试信息

**在 inference_llm.py 中添加**：
- 打印 action_mask 的内容
- 打印当前 slot 状态（height, max_height）
- 打印有效动作数量

### Step 3: 检查可能的原因

**原因1**：当前slot已经达到最大高度
- `slot.height >= slot.max_height`
- 不能再建楼层，所有动作都被禁用

**原因2**：当前没有可用的slot
- `current_selected_slot_id is None`
- 但仍然尝试获取action_mask

**原因3**：边界情况
- Episode快结束时，所有slot都建完了
- 应该结束episode，而不是继续执行

### Step 4: 修复方案

**方案1**：优雅处理无合法动作的情况
- 检查 action_mask 是否有合法动作
- 如果没有，结束episode（break循环）
- 不要抛出异常

**方案2**：修改 `get_first_valid_action()` 返回 None
- 当没有合法动作时，返回 None
- 让调用方决定如何处理

---

## 🛠️ 具体修复

### 修复1: 在 inference_llm.py 中添加检查

在调用 `get_first_valid_action()` 之前，先检查是否有合法动作：
```python
action_mask = env.get_action_mask()
valid_actions = np.where(action_mask)[0]
if len(valid_actions) == 0:
    print(f"[Step {step_count}] No valid actions, ending episode")
    break
```

### 修复2: 修改 get_first_valid_action() 返回类型

允许返回 None，而不是抛出异常：
```python
def get_first_valid_action(self, action_mask: np.ndarray) -> Optional[int]:
    valid_actions = np.where(action_mask)[0]
    if len(valid_actions) > 0:
        return int(valid_actions[0])
    return None  # 返回None而不是抛出异常
```

### 修复3: 在 validate() 中也添加检查

当fallback时，如果返回None，也要处理：
```python
if fallback_to_first_valid:
    fallback_action = self.get_first_valid_action(action_mask)
    if fallback_action is None:
        raise ValueError("No valid actions available")
    return fallback_action
```

---

## ✅ 修复检查清单

- [ ] 添加调试信息（打印action_mask和slot状态）
- [ ] 修改 `get_first_valid_action()` 允许返回None
- [ ] 在 `inference_llm.py` 中检查合法动作数量
- [ ] 优雅处理无合法动作的情况（结束episode）
- [ ] 测试修复后的代码


