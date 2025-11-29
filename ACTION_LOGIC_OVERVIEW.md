# Action Selection and Execution Pipeline Overview

This document collects all code related to the action selection and execution pipeline in the RL environment.

---

## Table of Contents

1. [Action Space Definition](#action-space-definition)
2. [Environment Class - BuildingEnv1117](#environment-class---buildingenv1117)
3. [Action Executor](#action-executor)
4. [Slot Building Logic](#slot-building-logic)

---

## Action Space Definition

### File: envs/building_env_1117.py - Action Space

```python
# 定义动作空间和观测空间
# 动作空间：Discrete(18) - 只选择功能ID (0-17)，slot由环境自动选择
self.action_space = spaces.Discrete(18)
```

**Note**: The action space is `Discrete(18)`, meaning the model only chooses a function ID (0-17). The slot selection is handled automatically by the environment.

---

## Environment Class - BuildingEnv1117

### File: envs/building_env_1117.py - BuildingEnv1117.__init__

```python
def __init__(self, config_path: Optional[str] = None, seed: Optional[int] = None, data_dir: Optional[str | Path] = None, mode: str = "training"):
    """
    初始化环境
    
    Args:
        config_path: 配置文件路径
        seed: 随机种子
        data_dir: 数据目录
        mode: 运行模式，"training" 或 "inference"
            - "training": 训练模式，不输出动作文件
            - "inference": 推理模式，输出动作文件
    """
    super().__init__()
    self.config: GlobalConfig = load_config(config_path)
    
    if self.config.env_1117 is None:
        raise ValueError("env_1117 config is required")
    
    # 如果提供了data_dir参数，优先使用参数值（覆盖配置文件中的值）
    # 否则使用配置文件中的data_dir
    actual_data_dir = data_dir if data_dir is not None else self.config.env_1117.data_dir
    
    self.env_1117 = self.config.env_1117
    self.slot_pool = SlotPool(self.config, seed=seed, data_dir=actual_data_dir)
    self.action_executor = ActionExecutor(self.slot_pool, self.config)
    
    # 保存可用的功能ID列表（用于合法动作生成）
    self._available_func_ids = [
        lf.id for lf in self.config.layer_functions if lf.enabled
    ]
    
    # 运行模式：training 或 inference
    if mode not in ["training", "inference"]:
        raise ValueError(f"Invalid mode: {mode}, must be 'training' or 'inference'")
    self.mode = mode
    
    # 创建奖励引擎
    self.reward_engine = RewardEngine(
        rules=[
            RetailPublicRule(self.config),
            OfficeRule(self.config),
            GreenRule(self.config),
            StationRule(self.config),
            MainFunctionRatioRule(self.config),
        ]
    )
    
    # Episode状态
    self.current_month = 0
    self.monthly_action_count = 0
    self.total_reward = 0.0
    self.episode_actions = []
    
    # 月度动作记录：{month: [(slot_id, function_choice, z, x, y), ...]}
    self.monthly_actions: Dict[int, List[Dict[str, Any]]] = {}
    self.output_dir: Optional[Path] = None  # 在reset时设置默认值
    
    # 定义动作空间和观测空间
    # 动作空间：Discrete(18) - 只选择功能ID (0-17)，slot由环境自动选择
    self.action_space = spaces.Discrete(18)
```

### File: envs/building_env_1117.py - BuildingEnv1117.reset

```python
def reset(self, seed: Optional[int] = None, options: Optional[Dict[str, Any]] = None) -> Tuple[np.ndarray, Dict[str, Any]]:
    """
    重置环境（gym接口）
    
    Args:
        seed: 随机种子
        options: 可选参数，可包含 "output_dir"
    
    Returns:
        (observation, info)
    """
    super().reset(seed=seed)
    
    # 从options中获取output_dir
    output_dir = None
    if options and "output_dir" in options:
        output_dir = options["output_dir"]
    
    if seed is not None:
        actual_data_dir = output_dir if output_dir is None else self.config.env_1117.data_dir
        self.slot_pool = SlotPool(self.config, seed=seed, data_dir=actual_data_dir)
        self.action_executor = ActionExecutor(self.slot_pool, self.config)
    
    self.monthly_action_count = 0
    self.total_reward = 0.0
    self.episode_actions = []
    self.monthly_actions = {}
    
    # 设置输出目录（仅在推理模式下）
    if self.mode == "inference":
        if output_dir:
            self.output_dir = Path(output_dir)
        else:
            # 默认输出到 inference_output 目录
            self.output_dir = Path("inference_output")
        
        # 创建输出目录（如果不存在）
        self.output_dir.mkdir(parents=True, exist_ok=True)
    else:
        # 训练模式下不设置输出目录
        self.output_dir = None
    
    # 只加载第1个月的slot（slot池逐渐增加）
    # 注意：月份从1开始，所以current_month初始化为1
    self.current_month = 1
    self.slot_pool.add_slots_this_month(month=1)
    
    # 动作空间固定为Discrete(18)（只选择功能，slot由环境自动选择）
    self.action_space = spaces.Discrete(18)
    
    # 获取初始观测
    obs = self._get_observation()
    info = {}
    
    return obs, info
```

### File: envs/building_env_1117.py - BuildingEnv1117.step

```python
def step(self, action: int | np.ndarray) -> Tuple[np.ndarray, float, bool, bool, Dict[str, Any]]:
    """
    执行一步动作（gym接口）
    
    Args:
        action: 功能ID (0-17)，只选择功能，slot由环境自动选择
    
    Returns:
        (observation, reward, terminated, truncated, info)
    """
    # 处理动作格式（可能是numpy array或int）
    if isinstance(action, np.ndarray):
        function_choice = int(action.item() if action.size == 1 else action[0])
    else:
        function_choice = int(action)
    
    # 检查是否需要进入新月份（在执行动作之前检查，这样可以在进入新月份前输出当前月份的动作）
    # 只有当当前月份还未达到最大月份数时才进入新月份
    if self.monthly_action_count >= self.env_1117.monthly_action_budget:
        if self.current_month < self.env_1117.episode_months:
            self._start_new_month()
        # 如果已经达到最大月份数，不进入新月份（动作会在done检查后输出）
    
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
    
    # 获取当前状态
    current_state = self.get_state()
    
    # 执行动作
    success, error_msg, z = self.action_executor.execute_action(slot_id, function_choice)
    
    if not success:
        # 动作失败，返回惩罚
        reward = -10.0
        info = {"error": error_msg, "success": False, "month": self.current_month}
    else:
        # 计算奖励
        reward = self.reward_engine.compute_step_reward(
            city_state=current_state,
            building_id=slot_id,
            floor_index=z - 1,  # 转换为0-based
            action_func_id=function_choice,
        )
        
        self.total_reward += reward
        self.episode_actions.append((slot_id, function_choice, z))
        
        # 记录月度动作
        slot = self.slot_pool.get_slot_by_id(slot_id)
        if slot:
            action_record = {
                "a": function_choice,  # 动作类型（功能ID）
                "x": slot.x,           # x坐标
                "y": slot.y,           # y坐标
                "z": z,                # 高度
                "b": slot.b            # b值（保持格式一致性）
            }
            if self.current_month not in self.monthly_actions:
                self.monthly_actions[self.current_month] = []
            self.monthly_actions[self.current_month].append(action_record)
        
        info = {"success": True, "z": z, "month": self.current_month}
    
    self.monthly_action_count += 1
    
    # 检查episode是否结束
    # 如果当前月份已达到最大月份数，且本月动作数已达到预算，则结束
    if self.current_month >= self.env_1117.episode_months and self.monthly_action_count >= self.env_1117.monthly_action_budget:
        # 输出最后一个月份的动作（仅在推理模式下）
        if self.mode == "inference" and self.current_month in self.monthly_actions:
            output_file = self.output_dir / f"actions_month_{self.current_month:02d}.txt"
            if not output_file.exists():
                self._output_monthly_actions(self.current_month)
        
        terminated = True
        truncated = False
    else:
        terminated = False
        truncated = False
    
    # 获取新观测
    obs = self._get_observation()
    
    return obs, reward, terminated, truncated, info
```

### File: envs/building_env_1117.py - BuildingEnv1117._select_next_slot

```python
def _select_next_slot(self) -> Optional[Slot]:
    """
    环境自动选择下一个slot（优先未建满的slot）
    
    规则：
    1. 优先选择未建满的slot（height < 5）
    2. 在未建满的slot中，优先选择新加入的slot（本月新增的）
    3. 如果所有slot都已建满，返回第一个slot（或None表示episode结束）
    
    Returns:
        选中的Slot对象，如果没有可用slot则返回None
    """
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
        # 所有slot都已建满，返回第一个slot（或None表示episode结束）
        return available_slots[0] if available_slots else None
```

### File: envs/building_env_1117.py - BuildingEnv1117._get_observation

```python
def _get_observation(self) -> np.ndarray:
    """
    获取当前观测（从SlotCityState提取特征）
    
    包含：
    1. 基础特征（4维）
    2. 环境选中的slot特征（8维）- 选项A
    3. 最近建的slot特征（8维）- 选项C
    4. 全局统计（3维）
    
    Returns:
        观测向量（23维）
    """
    # 获取当前月份的所有slot
    available_slots = self.slot_pool.get_available_slots_for_month(self.current_month)
    all_slots = self.slot_pool.get_all_slots()
    
    # ========== 1. 基础特征（4维） ==========
    month_norm = self.current_month / max(1, self.env_1117.episode_months)
    action_count_norm = self.monthly_action_count / max(1, self.env_1117.monthly_action_budget)
    available_slots_norm = len(available_slots) / max(1, self.env_1117.episode_months * self.env_1117.slots_per_month)
    total_slots_norm = len(all_slots) / max(1, self.env_1117.episode_months * self.env_1117.slots_per_month)
    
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
        max_slot_id = max([s.id for s in available_slots], default=1) if available_slots else 1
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
        # 没有最近建的slot，返回零向量
        recent_slot_features = np.zeros(8, dtype=np.float32)
    else:
        slot = recent_slot['slot']
        func_id = recent_slot['func_id']
        
        # Slot ID归一化
        max_slot_id = max([s.id for s in available_slots], default=1) if available_slots else 1
        slot_id_norm = slot.id / max(1, max_slot_id)
        
        # 坐标归一化
        x_norm = slot.x / 100.0
        y_norm = slot.y / 100.0
        
        # 高度归一化
        height_norm = slot.height / 5.0
        
        # 最近建的功能ID归一化（0-17归一化到0-1）
        recent_func_norm = func_id / 17.0
        
        # 主功能类型one-hot（3维，总共8维）
        main_type_onehot = np.zeros(3, dtype=np.float32)
        main_type_map = {"EDU": 0, "IND": 1, "RES": 2, "RND": 3}
        if slot.main_type.value in main_type_map:
            idx = main_type_map[slot.main_type.value]
            if idx < 3:  # 只取前3维
                main_type_onehot[idx] = 1.0
        
        recent_slot_features = np.concatenate([
            np.array([slot_id_norm, x_norm, y_norm, height_norm, recent_func_norm], dtype=np.float32),
            main_type_onehot
        ])
    
    # ========== 4. 全局统计（3维） ==========
    if all_slots:
        avg_height = sum(s.height for s in all_slots) / len(all_slots)
        built_slots = sum(1 for s in all_slots if s.height > 0)
        built_ratio = built_slots / len(all_slots)
        total_floors = sum(s.height for s in all_slots)
    else:
        avg_height = 0.0
        built_ratio = 0.0
        total_floors = 0.0
    
    global_stats = np.array([
        avg_height / 5.0,  # 归一化
        built_ratio,
        total_floors / (len(all_slots) * 5.0) if all_slots else 0.0  # 归一化
    ], dtype=np.float32)
    
    # 拼接所有特征
    obs = np.concatenate([
        base_features,           # 4维
        selected_slot_features,  # 8维
        recent_slot_features,    # 8维
        global_stats             # 3维
    ])  # 总共23维
    
    return obs
```

### File: envs/building_env_1117.py - BuildingEnv1117._get_recent_built_slot

```python
def _get_recent_built_slot(self) -> Optional[Dict[str, Any]]:
    """
    获取最近建的slot信息（选项C）
    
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

### File: envs/building_env_1117.py - BuildingEnv1117.get_state

```python
def get_state(self) -> SlotCityState:
    """获取当前状态"""
    return SlotCityState(slots=self.slot_pool.get_all_slots())
```

---

## Action Executor

### File: core/action_executor.py - ActionExecutor.__init__

```python
def __init__(self, slot_pool: SlotPool, config: GlobalConfig):
    self.slot_pool = slot_pool
    self.config = config
    self._available_func_ids = [
        lf.id for lf in config.layer_functions if lf.enabled
    ]
```

### File: core/action_executor.py - ActionExecutor.is_action_valid

```python
def is_action_valid(self, slot_id: int, function_choice: int) -> Tuple[bool, Optional[str]]:
    """
    检查动作是否合法
    
    Args:
        slot_id: slot ID
        function_choice: 功能ID (0-17)，可以是主功能ID或层功能ID
    
    Returns:
        (是否合法, 错误信息)
    """
    from .types import is_valid_function_id, is_main_function_id, is_layer_function_id
    
    # 检查slot是否存在
    slot = self.slot_pool.get_slot_by_id(slot_id)
    if slot is None:
        return False, f"Slot {slot_id} not found"
    
    # 检查是否可以继续建造
    if not slot.can_build():
        return False, f"Slot {slot_id} has reached max height"
    
    # 检查功能ID是否有效 (0-17)
    if not is_valid_function_id(function_choice):
        return False, f"Invalid function ID {function_choice}, must be 0-17"
    
    # 如果是层功能ID，检查是否启用
    if is_layer_function_id(function_choice):
        if function_choice not in self._available_func_ids:
            return False, f"Layer function {function_choice} is not enabled"
    
    # 如果是主功能ID，检查是否是该slot的主功能类型
    if is_main_function_id(function_choice):
        # 检查function_choice是否属于该slot的主功能类型
        main_type_ids = self.config.main_types[slot.main_type.value].ids
        if function_choice not in main_type_ids:
            return False, f"Function {function_choice} does not match slot's main type {slot.main_type.value}"
    
    return True, None
```

### File: core/action_executor.py - ActionExecutor.execute_action

```python
def execute_action(self, slot_id: int, function_choice: int) -> Tuple[bool, Optional[str], int]:
    """
    执行动作
    
    Args:
        slot_id: slot ID
        function_choice: 功能ID (0-17)，可以是主功能ID或层功能ID（平级选择）
    
    Returns:
        (是否成功, 错误信息, 实际建造的z值)
    """
    # 验证动作
    is_valid, error_msg = self.is_action_valid(slot_id, function_choice)
    if not is_valid:
        return False, error_msg, -1
    
    slot = self.slot_pool.get_slot_by_id(slot_id)
    
    # 自动计算z
    z = slot.get_next_floor_z()
    
    # 执行建造（直接存储功能ID，主功能ID和层功能ID平级）
    success = slot.build_floor(function_choice)
    if not success:
        return False, f"Failed to build floor at z={z}", -1
    
    return True, None, z
```

### File: core/action_executor.py - ActionExecutor.get_legal_actions

```python
def get_legal_actions(self) -> List[Tuple[int, int]]:
    """
    获取所有合法动作
    
    Returns:
        [(slot_id, function_choice), ...] 列表
        function_choice可以是主功能ID (0-11) 或层功能ID (13-17)
    """
    from .types import is_main_function_id
    
    legal_actions = []
    available_slots = self.slot_pool.get_available_slots()
    
    for slot in available_slots:
        # 添加层功能ID (13-17)
        for func_id in self._available_func_ids:
            is_valid, _ = self.is_action_valid(slot.id, func_id)
            if is_valid:
                legal_actions.append((slot.id, func_id))
        
        # 添加主功能ID (0-11) - 必须是该slot的主功能类型
        main_type_ids = self.config.main_types[slot.main_type.value].ids
        for main_id in main_type_ids:
            is_valid, _ = self.is_action_valid(slot.id, main_id)
            if is_valid:
                legal_actions.append((slot.id, main_id))
    
    return legal_actions
```

---

## Slot Building Logic

### File: core/slot.py - Slot.can_build

```python
def can_build(self) -> bool:
    """检查是否可以继续建造（未达到最大高度）"""
    return self.height < self.MAX_HEIGHT
```

### File: core/slot.py - Slot.get_next_floor_z

```python
def get_next_floor_z(self) -> int:
    """获取下一个要建的楼层z值（自动计算）"""
    return self.height + 1
```

### File: core/slot.py - Slot.build_floor

```python
def build_floor(self, func_id: int) -> bool:
    """
    建造下一层
    自动计算z = height + 1
    func_id: 功能ID (0-17)，可以是主功能ID或层功能ID
    
    返回是否成功
    """
    if not self.can_build():
        return False
    
    z = self.get_next_floor_z()
    
    # 安全检查：确保z值连续，不能跳过楼层
    if z != self.height + 1:
        raise ValueError(f"Slot {self.id}: 尝试建造z={z}，但当前height={self.height}，应该建造z={self.height+1}")
    
    # 检查是否已经有该z值的楼层（防止重复建造）
    if z in self.layers:
        raise ValueError(f"Slot {self.id}: z={z}已经存在，不能重复建造")
    
    self.layers[z] = func_id
    self.height += 1
    return True
```

---

## Summary

### Action Flow

1. **Model Output**: Model outputs a function ID (0-17) as an integer action
2. **Slot Selection**: Environment automatically selects a slot using `_select_next_slot()` (prioritizes unbuilt slots, then new slots)
3. **Action Validation**: `ActionExecutor.is_action_valid()` checks:
   - Slot exists and can build
   - Function ID is valid (0-17)
   - If layer function (13-17): must be enabled
   - If main function (0-11): must match slot's main type
4. **Action Execution**: `ActionExecutor.execute_action()`:
   - Validates the action
   - Calculates z = slot.height + 1
   - Calls `slot.build_floor(func_id)` to build the floor
5. **Reward Calculation**: `RewardEngine.compute_step_reward()` calculates reward based on various rules
6. **State Update**: Episode actions and monthly actions are recorded

### Key Constraints

- **Action Space**: `Discrete(18)` - model only chooses function ID
- **Slot Selection**: Automatic by environment (not learned by model)
- **Main Function Matching**: Main function IDs (0-11) must match the slot's main type (EDU/IND/RES/RND)
- **Layer Functions**: Layer function IDs (13-17) are valid for all slots (if enabled)
- **Z-value Continuity**: Floors must be built sequentially (z = 1, 2, 3, 4, 5)
- **Max Height**: Each slot can have at most 5 floors

