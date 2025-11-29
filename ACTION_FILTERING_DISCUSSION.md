# 动作过滤方案讨论

## 🎯 目标

根据slot的主类型，在环境层面过滤掉不匹配的主功能ID，让模型只从合法动作中选择。

**核心思路**：动作合法性约束不应该由强化学习模型学习，而应该在环境层面直接处理。

## 📊 当前问题

### 当前实现
- 动作空间：`Discrete(18)`，包含所有功能ID（0-17）
- 模型可以选择任何功能ID
- 如果选择非法动作 → 获得-10惩罚
- 模型需要通过试错学习哪些动作合法

### 问题
- 模型需要学习4种不同的约束规则（EDU/IND/RES/RND）
- 55.6%的动作组合是非法的
- 学习效率低，需要大量试错

## 💡 方案对比

### 方案1：动作掩码（Action Masking）⭐ **推荐**

#### 核心思路
- 保持动作空间为 `Discrete(18)`
- 在 `step()` 中，根据当前slot类型生成动作掩码
- 动作掩码是一个18维的布尔数组，标记哪些动作合法
- 模型只从合法动作中选择（使用 `MaskablePPO` 或类似方法）

#### 实现方式

**1. 在环境中生成动作掩码**

```python
def _get_action_mask(self) -> np.ndarray:
    """
    根据当前选中的slot类型，生成动作掩码
    
    Returns:
        18维布尔数组，True表示动作合法，False表示非法
    """
    mask = np.zeros(18, dtype=bool)
    
    if self.current_selected_slot_id is None:
        return mask  # 没有可用slot，所有动作都非法
    
    slot = self.slot_pool.get_slot_by_id(self.current_selected_slot_id)
    if slot is None:
        return mask
    
    # 1. 添加合法的主功能ID（根据slot的主类型）
    main_type_ids = self.config.main_types[slot.main_type.value].ids
    for func_id in main_type_ids:
        mask[func_id] = True
    
    # 2. 添加合法的层功能ID（对所有slot都合法）
    for func_id in self._available_func_ids:
        mask[func_id] = True
    
    return mask
```

**2. 在 `step()` 中返回动作掩码**

```python
def step(self, action: int | np.ndarray) -> Tuple[np.ndarray, float, bool, bool, Dict[str, Any]]:
    # ... 现有逻辑 ...
    
    # 生成动作掩码
    action_mask = self._get_action_mask()
    
    # 在info中返回动作掩码
    info = {
        "action_mask": action_mask,
        # ... 其他info ...
    }
    
    return obs, reward, terminated, truncated, info
```

**3. 使用 MaskablePPO 训练**

```python
from stable_baselines3.common.maskable.policies import MaskableActorCriticPolicy
from stable_baselines3.common.maskable.callbacks import MaskableEvalCallback
from stable_baselines3.common.maskable.utils import get_action_masks

# 创建环境
env = BuildingEnv1117()

# 创建MaskablePPO模型
model = MaskablePPO(
    MaskableActorCriticPolicy,
    env,
    verbose=1
)

# 训练时，需要提供动作掩码
def train_callback(locals, globals):
    # 获取当前动作掩码
    action_masks = get_action_masks(env)
    # ... 训练逻辑 ...
```

#### 优点
- ✅ **完全避免非法动作**：模型物理上无法选择非法动作
- ✅ **学习效率高**：模型不需要探索非法动作
- ✅ **推理可靠**：推理时不会产生无效动作
- ✅ **符合RL最佳实践**：动作掩码是处理约束的标准方法
- ✅ **保持动作空间固定**：不需要修改动作空间定义

#### 缺点
- ⚠️ **需要修改训练代码**：需要使用 `MaskablePPO` 而不是普通 `PPO`
- ⚠️ **需要修改环境接口**：在 `info` 中返回动作掩码
- ⚠️ **依赖库支持**：需要 stable_baselines3 支持动作掩码（已支持）

#### 实现难度
- **中等**：需要修改环境和训练脚本，但逻辑清晰

---

### 方案2：环境内部自动映射

#### 核心思路
- 保持动作空间为 `Discrete(18)`
- 在 `step()` 中，如果模型选择了非法动作，自动映射到合法动作
- 映射策略：选择最接近的合法动作，或随机选择合法动作

#### 实现方式

```python
def step(self, action: int | np.ndarray) -> Tuple[np.ndarray, float, bool, bool, Dict[str, Any]]:
    # ... 处理动作格式 ...
    
    # 获取当前slot
    slot = self.slot_pool.get_slot_by_id(self.current_selected_slot_id)
    
    # 检查动作是否合法
    is_valid, error_msg = self.action_executor.is_action_valid(
        self.current_selected_slot_id, 
        function_choice
    )
    
    if not is_valid:
        # 自动映射到合法动作
        function_choice = self._map_to_valid_action(slot, function_choice)
    
    # 执行动作
    success, error_msg, z = self.action_executor.execute_action(
        self.current_selected_slot_id, 
        function_choice
    )
    # ... 后续逻辑 ...
```

```python
def _map_to_valid_action(self, slot: Slot, invalid_action: int) -> int:
    """
    将非法动作映射到合法动作
    
    策略：
    1. 如果是主功能ID但不匹配，映射到该slot类型的主功能ID（随机选择）
    2. 如果是层功能ID但禁用，映射到启用的层功能ID（随机选择）
    """
    from .types import is_main_function_id, is_layer_function_id
    
    # 获取合法动作列表
    valid_actions = self._get_valid_actions_for_slot(slot)
    
    if is_main_function_id(invalid_action):
        # 主功能ID不匹配，映射到该slot类型的主功能ID
        main_type_ids = self.config.main_types[slot.main_type.value].ids
        return self.np_random.choice(main_type_ids)
    elif is_layer_function_id(invalid_action):
        # 层功能ID禁用，映射到启用的层功能ID
        return self.np_random.choice(self._available_func_ids)
    else:
        # 其他情况，随机选择合法动作
        return self.np_random.choice(valid_actions)
```

#### 优点
- ✅ **不需要修改训练代码**：可以使用普通PPO
- ✅ **完全避免非法动作**：环境自动处理
- ✅ **实现简单**：只需要修改环境

#### 缺点
- ⚠️ **改变模型意图**：模型想选A，但环境执行了B
- ⚠️ **可能影响学习**：模型可能学习到错误的策略
- ⚠️ **映射策略不明确**：如何映射到"最接近"的合法动作？

#### 实现难度
- **简单**：只需要修改环境，但可能影响学习效果

---

### 方案3：动态动作空间

#### 核心思路
- 根据当前slot类型，动态改变 `action_space`
- 例如：EDU类型slot → `Discrete(8)`（3个主功能 + 5个层功能）
- 动作索引映射到实际功能ID

#### 实现方式

```python
def _update_action_space(self):
    """根据当前slot类型更新动作空间"""
    if self.current_selected_slot_id is None:
        self.action_space = spaces.Discrete(1)  # 只有一个"无效"动作
        return
    
    slot = self.slot_pool.get_slot_by_id(self.current_selected_slot_id)
    if slot is None:
        self.action_space = spaces.Discrete(1)
        return
    
    # 计算合法动作数量
    main_type_ids = self.config.main_types[slot.main_type.value].ids
    valid_count = len(main_type_ids) + len(self._available_func_ids)
    
    self.action_space = spaces.Discrete(valid_count)
    
    # 保存动作索引到功能ID的映射
    self._action_to_func_id = list(main_type_ids) + self._available_func_ids

def step(self, action: int | np.ndarray) -> Tuple[np.ndarray, float, bool, bool, Dict[str, Any]]:
    # 将动作索引映射到功能ID
    function_choice = self._action_to_func_id[action]
    # ... 后续逻辑 ...
```

#### 优点
- ✅ **完全避免非法动作**：动作空间只包含合法动作
- ✅ **不需要动作掩码**：动作空间本身就是过滤后的

#### 缺点
- ⚠️ **动作空间不固定**：PPO等算法通常需要固定的动作空间
- ⚠️ **需要重新训练**：改变动作空间需要重新训练模型
- ⚠️ **实现复杂**：需要维护动作索引到功能ID的映射

#### 实现难度
- **困难**：需要修改动作空间定义，可能不兼容现有训练代码

---

### 方案4：观测中提供动作掩码

#### 核心思路
- 在观测空间中添加18维的动作掩码
- 模型可以看到哪些动作合法
- 但仍然可能选择非法动作（需要配合其他方案）

#### 实现方式

```python
def _get_observation_dim(self) -> int:
    # 原有维度 + 18维动作掩码
    return 23 + 18  # 41维

def _get_observation(self) -> np.ndarray:
    # ... 原有观测 ...
    
    # 添加动作掩码
    action_mask = self._get_action_mask()
    
    obs = np.concatenate([
        base_features,
        selected_slot_features,
        recent_slot_features,
        global_stats,
        action_mask.astype(np.float32)  # 18维动作掩码
    ])
    
    return obs
```

#### 优点
- ✅ **信息明确**：模型可以直接看到哪些动作合法
- ✅ **不需要修改训练代码**：可以使用普通PPO

#### 缺点
- ⚠️ **模型仍可能选择非法动作**：只是"知道"哪些合法，但不强制
- ⚠️ **观测空间增大**：从23维增加到41维
- ⚠️ **需要配合其他方案**：单独使用效果有限

#### 实现难度
- **简单**：只需要修改观测空间，但效果有限

---

## 🎯 推荐方案

### 首选：方案1（动作掩码）

**理由**：
1. **最符合RL最佳实践**：动作掩码是处理约束的标准方法
2. **完全避免非法动作**：模型物理上无法选择非法动作
3. **学习效率高**：模型不需要探索非法动作
4. **推理可靠**：推理时不会产生无效动作
5. **保持动作空间固定**：不需要修改动作空间定义

**实现步骤**：
1. 在环境中添加 `_get_action_mask()` 方法
2. 在 `step()` 的 `info` 中返回动作掩码
3. 修改训练脚本，使用 `MaskablePPO` 而不是普通 `PPO`
4. 在训练和推理时，提供动作掩码给模型

### 备选：方案2（环境内部映射）

**适用场景**：
- 如果不想修改训练代码
- 如果映射策略明确（例如：总是映射到"最接近"的合法动作）

**注意**：
- 可能影响学习效果
- 需要仔细设计映射策略

---

## 🔧 实现细节

### 动作掩码生成逻辑

```python
def _get_action_mask(self) -> np.ndarray:
    """
    根据当前选中的slot类型，生成动作掩码
    
    规则：
    1. 主功能ID（0-11）：只有匹配slot主类型的才合法
       - EDU类型slot：0, 1, 2合法
       - IND类型slot：3, 4, 5合法
       - RES类型slot：6, 7, 8合法
       - RND类型slot：9, 10, 11合法
    2. 层功能ID（13-17）：对所有slot都合法（如果启用）
    3. 功能12（RES_LAYER）：禁用，永远不合法
    
    Returns:
        18维布尔数组，True表示动作合法，False表示非法
    """
    mask = np.zeros(18, dtype=bool)
    
    if self.current_selected_slot_id is None:
        return mask  # 没有可用slot，所有动作都非法
    
    slot = self.slot_pool.get_slot_by_id(self.current_selected_slot_id)
    if slot is None:
        return mask
    
    # 1. 添加合法的主功能ID（根据slot的主类型）
    main_type_ids = self.config.main_types[slot.main_type.value].ids
    for func_id in main_type_ids:
        mask[func_id] = True
    
    # 2. 添加合法的层功能ID（对所有slot都合法，如果启用）
    for func_id in self._available_func_ids:
        mask[func_id] = True
    
    return mask
```

### 动作掩码验证

```python
def step(self, action: int | np.ndarray) -> Tuple[np.ndarray, float, bool, bool, Dict[str, Any]]:
    # ... 处理动作格式 ...
    
    # 生成动作掩码
    action_mask = self._get_action_mask()
    
    # 验证动作是否合法（可选，用于调试）
    if not action_mask[function_choice]:
        # 如果模型选择了非法动作（不应该发生，如果正确使用动作掩码）
        print(f"Warning: Invalid action {function_choice} selected, action_mask: {action_mask}")
        # 可以选择：拒绝动作、映射到合法动作、或直接执行（如果使用环境内部映射）
    
    # ... 后续逻辑 ...
```

---

## 📝 总结

**用户的想法**：根据slot主类型，在环境层面过滤掉不匹配的主功能ID。

**最佳实现**：使用动作掩码（Action Masking）
- 在环境中生成动作掩码（根据slot类型）
- 在 `step()` 中返回动作掩码（在 `info` 中）
- 使用 `MaskablePPO` 训练，模型只从合法动作中选择

**优势**：
- 完全避免非法动作
- 学习效率高
- 推理可靠
- 符合RL最佳实践

**下一步**：实现动作掩码功能，修改环境和训练脚本。

