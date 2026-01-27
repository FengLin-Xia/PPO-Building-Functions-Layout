# envs/building_env_1117.py
"""
1117版本的环境 - 支持强化学习训练
支持月度批次处理、文件数据加载、动作输出
"""
from __future__ import annotations
from typing import Tuple, Dict, Any, Optional, List
import numpy as np
from pathlib import Path
try:
    import gymnasium as gym
    from gymnasium import spaces
except ImportError:
    import gym
    from gym import spaces

from ..core.slot_pool import SlotPool
from ..core.action_executor import ActionExecutor
from ..core.slot import SlotCityState, Slot
from ..config.loader import load_config, GlobalConfig
from ..reward.engine import RewardEngine
from ..reward.rules import (
    RetailPublicRule,
    OfficeRule,
    GreenRule,
    StationRule,
    MainFunctionRatioRule,
    ConsecutivePenaltyRule,
)


class BuildingEnv1117(gym.Env):
    """
    1117版本的环境 - 支持强化学习训练
    月度批次处理，动作模型为(slot_id, function_choice)
    实现gym.Env接口，可用于stable_baselines3训练
    """
    
    metadata = {"render.modes": ["human"]}
    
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
        
        # 保存data_dir为实例变量，供reset()使用
        self._data_dir = actual_data_dir
        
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
        rules = [
            RetailPublicRule(self.config),
            OfficeRule(self.config),
            GreenRule(self.config),
            StationRule(self.config),
            MainFunctionRatioRule(self.config),
        ]
        
        # 如果连续段惩罚启用，添加该规则
        if self.config.reward_consecutive_penalty.enabled:
            rules.append(ConsecutivePenaltyRule(self.config))
        
        self.reward_engine = RewardEngine(rules=rules)
        
        # Episode状态
        self.current_month = 0
        self.monthly_action_count = 0
        self.total_reward = 0.0
        self.episode_actions = []
        
        # 月度动作记录：{month: [(slot_id, function_choice, z, x, y), ...]}
        self.monthly_actions: Dict[int, List[Dict[str, Any]]] = {}
        self.output_dir: Optional[Path] = None  # 在reset时设置默认值
        
        # 月度奖励明细记录：{month: [{action_info, reward_details}, ...]}
        # 仅在推理模式下记录
        self.monthly_reward_details: Dict[int, List[Dict[str, Any]]] = {}
        
        # 月度建造计数：{slot_id: 本月建造次数}，用于限制每月每个slot最多建2层
        self.monthly_build_count: Dict[int, int] = {}
        self.episode_end_reward_details: Optional[Dict[str, float]] = None  # episode结束奖励明细
        
        # 当前选中的slot ID（确保观测和动作使用同一个slot）
        self.current_selected_slot_id: Optional[int] = None
        
        # 定义动作空间和观测空间
        # 动作空间：Discrete(18) - 只选择功能ID (0-17)，slot由环境自动选择
        self.action_space = spaces.Discrete(18)
        
        # 观测空间：动态特征向量
        # 包括：当前月份、当前动作计数、可用slots数量、当前slot特征等
        obs_dim = self._get_observation_dim()
        self.observation_space = spaces.Box(
            low=-np.inf,
            high=np.inf,
            shape=(obs_dim,),
            dtype=np.float32
        )
    
    def _estimate_max_slots(self) -> int:
        """估算最大slot数量（用于定义动作空间）"""
        # 估算：episode_months * slots_per_month
        if self.env_1117.episode_months and self.env_1117.slots_per_month:
            return self.env_1117.episode_months * self.env_1117.slots_per_month
        # 默认值
        return 200
    
    def _get_observation_dim(self) -> int:
        """获取观测空间维度"""
        # 基础特征：月份、动作计数、可用slots数量、总slots数量
        base_dim = 4
        # 环境选中的slot特征（选项A）：slot_id, x, y, height, max_height_norm, is_high_building, is_top_floor(7) + main_type_onehot(4)
        selected_slot_dim = 11  # 从8维增加到11维（添加3个高度相关特征）
        # 最近建的slot特征（选项C）：slot_id, x, y, height, recent_func, max_height_norm, is_high_building, is_top_floor(8) + main_type_onehot(3)
        recent_slot_dim = 11  # 从8维增加到11维（添加3个高度相关特征）
        # 全局统计：平均高度、已建slot比例等
        global_stat_dim = 3
        return base_dim + selected_slot_dim + recent_slot_dim + global_stat_dim  # 从23维增加到29维
    
    def reset(self, *, seed: Optional[int] = None, options: Optional[Dict[str, Any]] = None) -> Tuple[np.ndarray, Dict[str, Any]]:
        """
        重置环境（gym接口）
        
        Args:
            seed: 随机种子
            options: 可选参数，可包含 output_dir
        
        Returns:
            (observation, info)
        """
        super().reset(seed=seed)
        
        # 从options中获取output_dir（仅用于推理模式的输出目录）
        output_dir = None
        if options and "output_dir" in options:
            output_dir = options["output_dir"]
        
        # 无论seed是否为None，都要重置slot_pool（防止跨episode累积）
        # 使用__init__时保存的data_dir，确保每个episode使用相同的slot数据源
        actual_data_dir = self._data_dir
        # 如果seed为None，使用一个固定值（确保每次reset都重新创建）
        reset_seed = seed if seed is not None else 0
        self.slot_pool = SlotPool(self.config, seed=reset_seed, data_dir=actual_data_dir)
        self.action_executor = ActionExecutor(self.slot_pool, self.config)
        
        self.monthly_action_count = 0
        self.total_reward = 0.0
        self.episode_actions = []
        self.monthly_actions = {}
        self.monthly_build_count = {}  # 重置月度建造计数
        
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
        
        # 初始化当前选中的slot（确保观测和动作使用同一个slot）
        self.current_selected_slot_id = None
        self._update_current_selected_slot()
        
        # 获取初始观测
        obs = self._get_observation()
        # 在reset时也返回动作掩码
        action_mask = self._get_action_mask()
        info = {"action_mask": action_mask}
        
        return obs, info
    
    def get_state(self) -> SlotCityState:
        """获取当前状态"""
        return SlotCityState(slots=self.slot_pool.get_all_slots())
    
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
        available_slots_norm = len(available_slots) / max(1, self._estimate_max_slots())
        total_slots_norm = len(available_slots) / max(1, self._estimate_max_slots())
        
        base_features = np.array([
            month_norm, 
            action_count_norm, 
            available_slots_norm, 
            total_slots_norm
        ], dtype=np.float32)
        
        # ========== 2. 环境选中的slot特征（8维）- 选项A ==========
        # 使用当前选中的slot ID（确保与step()中使用的slot一致）
        slot_id = self.current_selected_slot_id
        
        if slot_id is None:
            # 没有可用slot，返回零向量
            selected_slot_features = np.zeros(11, dtype=np.float32)  # 从8维改为11维
        else:
            # 根据slot_id查找slot对象
            selected_slot = self.slot_pool.get_slot_by_id(slot_id)
            if selected_slot is None:
                # slot不存在，返回零向量
                selected_slot_features = np.zeros(11, dtype=np.float32)  # 从8维改为11维
            else:
                # Slot ID归一化
                max_slot_id = max([s.id for s in available_slots], default=1) if available_slots else 1
                slot_id_norm = selected_slot.id / max(1, max_slot_id)
                
                # 坐标归一化
                x_norm = selected_slot.x / 100.0
                y_norm = selected_slot.y / 100.0
                
                # 高度归一化（使用该slot的最大高度）
                height_norm = selected_slot.height / max(1.0, float(selected_slot.max_height))
                
                # 新增：建筑高度相关特征（3维）
                max_height_norm = selected_slot.max_height / 14.0  # 最大高度归一化（实际最大14层，14层时归一化为1.0）
                is_high_building = 1.0 if selected_slot.max_height > 4 else 0.0  # 是否高建筑（>4层）
                is_top_floor = 1.0 if (selected_slot.height == selected_slot.max_height - 1) else 0.0  # 当前层是否是顶层（修复：之前表示"下一层是否是顶层"）
                
                # 主功能类型one-hot（4维）
                main_type_onehot = np.zeros(4, dtype=np.float32)
                main_type_map = {"EDU": 0, "IND": 1, "RES": 2, "RND": 3}
                if selected_slot.main_type.value in main_type_map:
                    main_type_onehot[main_type_map[selected_slot.main_type.value]] = 1.0
                
                selected_slot_features = np.concatenate([
                    np.array([slot_id_norm, x_norm, y_norm, height_norm, 
                              max_height_norm, is_high_building, is_top_floor], dtype=np.float32),
                    main_type_onehot
                ])
        
        # ========== 3. 最近建的slot特征（8维）- 选项C ==========
        recent_slot = self._get_recent_built_slot()
        
        if recent_slot is None:
            # 没有最近建的slot（第一步），返回零向量
            recent_slot_features = np.zeros(11, dtype=np.float32)  # 从8维改为11维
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
            height_norm = slot.height / max(1.0, float(slot.max_height))
            
            # 最近建的功能ID归一化（0-17归一化到0-1）
            recent_func_norm = func_id / 17.0
            
            # 新增：建筑高度相关特征（3维）
            max_height_norm = slot.max_height / 14.0  # 最大高度归一化（实际最大14层，14层时归一化为1.0）
            is_high_building = 1.0 if slot.max_height > 4 else 0.0  # 是否高建筑（>4层）
            is_top_floor = 1.0 if (slot.height == slot.max_height - 1) else 0.0  # 当前层是否是顶层（修复：之前表示"下一层是否是顶层"）
            
            # 主功能类型one-hot（3维，总共11维）
            main_type_onehot = np.zeros(3, dtype=np.float32)
            main_type_map = {"EDU": 0, "IND": 1, "RES": 2, "RND": 3}
            if slot.main_type.value in main_type_map:
                idx = main_type_map[slot.main_type.value]
                if idx < 3:  # 只取前3维
                    main_type_onehot[idx] = 1.0
            
            recent_slot_features = np.concatenate([
                np.array([slot_id_norm, x_norm, y_norm, height_norm, recent_func_norm,
                          max_height_norm, is_high_building, is_top_floor], dtype=np.float32),
                main_type_onehot
            ])
        
        # ========== 4. 全局统计（3维） ==========
        if available_slots:
            # 计算平均高度归一化（基于每个slot的最大高度）
            avg_height = np.mean([s.height / max(1.0, float(s.max_height)) for s in available_slots])
            built_slots_ratio = sum(1 for s in available_slots if s.height > 0) / max(1, len(available_slots))
            total_max_floors = sum(s.max_height for s in available_slots)
            total_floors = sum(s.height for s in available_slots) / max(1, total_max_floors)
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
    
    def _select_next_slot(self) -> Optional[Slot]:
        """
        计算下一个应该选中的slot（纯计算函数，不修改状态）
        
        规则：
        1. 优先选择未建满的slot（height < max_height）
        2. 在未建满的slot中，优先选择新加入的slot（本月新增的）
        3. 如果所有slot都已建满，返回None（但不一定表示episode结束，可能还有新月份会加入新slot）
        
        Returns:
            选中的Slot对象，如果没有可用slot或所有slot都已建满则返回None
            注意：返回None不意味着episode结束，需要结合月份数判断
        """
        # 获取当前月份及之前的所有slot
        available_slots = self.slot_pool.get_available_slots_for_month(self.current_month)
        
        if not available_slots:
            return None  # 没有可用slot，episode结束
        
        # 优先选择未建满的slot（使用每个slot的max_height）
        unbuilt_slots = [s for s in available_slots if s.height < s.max_height]
        
        if unbuilt_slots:
            # 新增规则：排除本月已建2层的slot（每月每个slot最多建2层）
            unbuilt_slots = [s for s in unbuilt_slots if self.monthly_build_count.get(s.id, 0) < 2]
            
            if unbuilt_slots:
                # 在未建满的slot中，优先选择新加入的slot（本月新增的）
                new_slots = [s for s in unbuilt_slots if s.month == self.current_month]
                if new_slots:
                    return new_slots[0]  # 优先选择本月新增的slot
                else:
                    return unbuilt_slots[0]  # 选择第一个未建满的slot
            else:
                # 所有未建满的slot本月都已建2层，返回None等待下个月
                return None
        else:
            # 所有slot都已建满，返回None表示episode结束
            return None
    
    def _update_current_selected_slot(self) -> None:
        """
        更新当前选中的slot ID（单一数据源，确保观测和动作使用同一个slot）
        
        这个方法封装了slot选择逻辑，确保整个环境中只有一个地方决定当前选中的slot。
        """
        selected_slot = self._select_next_slot()
        if selected_slot is None:
            self.current_selected_slot_id = None
        else:
            self.current_selected_slot_id = selected_slot.id
    
    def _get_action_mask(self) -> np.ndarray:
        """
        根据当前选中的slot，生成动作掩码
        
        规则：
        1. 主功能ID（0-11）：只允许slot自带的具体主功能ID
           - 如果slot有main_func_id，只允许该ID
           - 如果没有main_func_id（向后兼容），允许该类型的所有主功能ID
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
        
        # 1. 添加合法的主功能ID
        if slot.main_func_id is not None:
            # 只允许slot自带的具体主功能ID
            mask[slot.main_func_id] = True
        else:
            # 向后兼容：如果没有main_func_id，允许该类型的所有主功能ID
            main_type_ids = self.config.main_types[slot.main_type.value].ids
            for func_id in main_type_ids:
                mask[func_id] = True
        
        # 2. 添加合法的层功能ID（对所有slot都合法，如果启用）
        for func_id in self._available_func_ids:
            mask[func_id] = True
        
        return mask
    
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
        
        # 使用当前选中的slot ID（确保与观测中的slot一致）
        slot_id = self.current_selected_slot_id
        
        # 如果没有可用slot，检查是否可以进入新月份或结束episode
        # 基于可用槽位判断：如果没有可用slot且没有新月份可加载，则结束episode
        if slot_id is None:
            # 检查是否还有新月份可加载
            has_more_months = self.current_month < self.env_1117.episode_months
            
            # 如果还有新月份且动作预算已满，尝试进入新月份
            if has_more_months and self.monthly_action_count >= self.env_1117.monthly_action_budget:
                # 进入新月份，可能会获得新的slot
                self._start_new_month()
                self._update_current_selected_slot()
                slot_id = self.current_selected_slot_id
            
            # 如果仍然没有可用slot，且没有新月份可加载，则结束episode
            if slot_id is None and not has_more_months:
                terminated = True
                truncated = False
                reward = 0.0
                # 计算episode结束奖励
                final_state = self.get_state()
                episode_end_reward = self.reward_engine.compute_episode_reward(final_state)
                reward += episode_end_reward
                self.total_reward += episode_end_reward
                action_mask = self._get_action_mask()
                info = {"message": "No available slots and no more months to load", "action_mask": action_mask}
                obs = self._get_observation()
                return obs, reward, terminated, truncated, info
            elif slot_id is None:
                # 没有可用slot，但还有新月份可加载
                # 允许继续执行动作（即使会失败），让动作预算继续增加，直到满了进入新月份
                # 返回一个小的惩罚，表示当前没有可用动作，但继续正常流程
                reward = -0.1
                action_mask = self._get_action_mask()
                info = {
                    "message": "No available slots, waiting for new month",
                    "action_mask": action_mask,
                    "waiting_for_new_month": True,
                    "success": False
                }
                # 继续正常流程：增加动作计数，检查月份转换等
                # 不提前返回，让代码继续执行到后面的月份转换逻辑
                # 跳过动作执行部分，直接到增加计数和检查月份转换
                # 注意：这里reward和info已经设置好了
                pass
        else:
            # 有可用slot，正常执行动作
            # 获取当前状态
            current_state = self.get_state()
            
            # 双重验证：在执行动作前再次验证动作是否合法（确保slot状态没有变化）
            is_valid, validation_error = self.action_executor.is_action_valid(slot_id, function_choice)
            if not is_valid:
                # 动作不合法，返回错误（即使通过了掩码检查，这里也会拒绝）
                reward = -10.0
                action_mask = self._get_action_mask()
                info = {
                    "error": validation_error,
                    "success": False,
                    "month": self.current_month,
                    "action_mask": action_mask,
                    "validation_failed": True  # 标记这是验证失败
                }
                obs = self._get_observation()
                # 仍然更新slot选择（为下一个timestep准备）
                self._update_current_selected_slot()
                return obs, reward, False, False, info
            
            # 执行动作
            success, error_msg, z = self.action_executor.execute_action(slot_id, function_choice)
            
            # 生成动作掩码（用于MaskablePPO）
            action_mask = self._get_action_mask()
            
            if not success:
                # 动作失败，返回惩罚
                reward = -10.0
                info = {"error": error_msg, "success": False, "month": self.current_month, "action_mask": action_mask}
                
                # 记录失败动作的奖励明细（推理模式下）
                if self.mode == "inference":
                    slot = self.slot_pool.get_slot_by_id(slot_id)
                    if slot:
                        # 获取功能名称
                        from ..core.types import is_main_function_id, LayerFunction, get_main_function_type_from_id
                        if is_main_function_id(function_choice):
                            # 主功能：获取类型名称
                            main_type = get_main_function_type_from_id(function_choice, self.config)
                            function_name = f"MainFunction({main_type.value})" if main_type else f"MainFunction(ID:{function_choice})"
                        else:
                            # 层功能：获取层功能名称
                            layer_func = LayerFunction.from_id(function_choice)
                            function_name = layer_func.value if layer_func else f"Unknown(ID:{function_choice})"
                        
                        reward_detail = {
                            "building_id": slot_id,
                            "floor_index": z - 1 if z is not None else None,
                            "function_id": function_choice,
                            "function_name": function_name,  # 功能名称
                            "main_type": slot.main_type.value,  # 主功能类型 (EDU/IND/RES/RND)
                            "main_func_id": slot.main_func_id,  # 主功能ID
                            "success": False,
                            "error": error_msg,
                            "rewards": {
                                "total": reward,
                                "main_function": 0.0,
                                "retail_public": 0.0,
                                "office": 0.0,
                                "green": 0.0,
                                "station": 0.0,
                            }
                        }
                        if self.current_month not in self.monthly_reward_details:
                            self.monthly_reward_details[self.current_month] = []
                        self.monthly_reward_details[self.current_month].append(reward_detail)
            else:
                # 计算奖励（优化：推理模式下只计算一次详细奖励，避免重复计算）
                slot = self.slot_pool.get_slot_by_id(slot_id)
                
                reward_details = None  # 初始化变量
                if self.mode == "inference":
                    # 推理模式：只计算一次详细奖励，从中提取总奖励（避免重复计算）
                    reward_details = self.reward_engine.compute_step_reward_detailed(
                        city_state=current_state,
                        building_id=slot_id,
                        floor_index=z - 1,  # 转换为0-based
                        action_func_id=function_choice,
                    )
                    reward = reward_details["total"]
                else:
                    # 训练模式：只计算总奖励（性能优化）
                    reward = self.reward_engine.compute_step_reward(
                        city_state=current_state,
                        building_id=slot_id,
                        floor_index=z - 1,  # 转换为0-based
                        action_func_id=function_choice,
                    )
                
                self.total_reward += reward
                self.episode_actions.append((slot_id, function_choice, z))
                
                # 更新月度建造计数（每月每个slot最多建2层）
                if slot_id is not None:
                    self.monthly_build_count[slot_id] = self.monthly_build_count.get(slot_id, 0) + 1
                
                # 记录月度动作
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
                    
                    # 记录奖励明细（推理模式下，reward_details已在上面计算）
                    if self.mode == "inference" and reward_details is not None and slot:
                        # reward_details已在上面计算完成，这里直接使用
                        
                        # 获取功能名称
                        from ..core.types import is_main_function_id, LayerFunction, get_main_function_type_from_id
                        if is_main_function_id(function_choice):
                            # 主功能：获取类型名称
                            main_type = get_main_function_type_from_id(function_choice, self.config)
                            function_name = f"MainFunction({main_type.value})" if main_type else f"MainFunction(ID:{function_choice})"
                        else:
                            # 层功能：获取层功能名称
                            layer_func = LayerFunction.from_id(function_choice)
                            function_name = layer_func.value if layer_func else f"Unknown(ID:{function_choice})"
                        
                        reward_detail = {
                            "building_id": slot_id,
                            "floor_index": z - 1,
                            "function_id": function_choice,
                            "function_name": function_name,  # 功能名称
                            "main_type": slot.main_type.value,  # 主功能类型 (EDU/IND/RES/RND)
                            "main_func_id": slot.main_func_id,  # 主功能ID
                            "x": slot.x,
                            "y": slot.y,
                            "z": z,
                            "success": True,
                            "rewards": reward_details
                        }
                        if self.current_month not in self.monthly_reward_details:
                            self.monthly_reward_details[self.current_month] = []
                        self.monthly_reward_details[self.current_month].append(reward_detail)
                
                info = {"success": True, "z": z, "month": self.current_month, "action_mask": action_mask}
        
        # 增加动作计数（无论是否有可用slot）
        self.monthly_action_count += 1
        
        # 检查是否需要进入新月份（在动作执行后检查）
        # 只有当当前月份还未达到最大月份数时才进入新月份
        if self.monthly_action_count >= self.env_1117.monthly_action_budget:
            if self.current_month < self.env_1117.episode_months:
                self._start_new_month()
                # 月份转换后，更新当前选中的slot（新月份的slot可能被选中）
                self._update_current_selected_slot()
        
        # 检查episode是否结束
        # 基于可用槽位判断：如果没有可用slot且没有新月份可加载，则结束episode
        # 不再基于固定的月份数限制，而是基于实际可用槽位
        has_more_months = self.current_month < self.env_1117.episode_months
        available_slots = self.slot_pool.get_available_slots()
        
        if not available_slots and not has_more_months:
            # 没有可用slot且没有新月份可加载，结束episode
            # 输出最后一个月份的动作（仅在推理模式下）
            if self.mode == "inference" and self.current_month in self.monthly_actions:
                output_file = self.output_dir / f"actions_month_{self.current_month:02d}.txt"
                if not output_file.exists():
                    self._output_monthly_actions(self.current_month)
            
            # 计算episode结束奖励
            final_state = self.get_state()
            episode_end_reward = self.reward_engine.compute_episode_reward(final_state)
            
            # 记录episode结束奖励明细（推理模式下）
            if self.mode == "inference":
                self.episode_end_reward_details = self.reward_engine.compute_episode_reward_detailed(final_state)
            
            reward += episode_end_reward
            # 注意：不需要单独累加episode_end_reward到self.total_reward
            # 因为reward已经包含了episode_end_reward，会在返回后被累加
            # 但这里需要累加，因为self.total_reward已经在第544行累加了step奖励
            # 所以只需要累加episode结束奖励的增量部分
            # 实际上，由于reward += episode_end_reward，而self.total_reward已经包含了step奖励
            # 所以需要累加episode结束奖励
            self.total_reward += episode_end_reward
            
            terminated = True
            truncated = False
        else:
            terminated = False
            truncated = False
        
        # 更新当前选中的slot（为下一个timestep准备）
        # 注意：在月份转换后已经更新过，这里再次更新以确保状态一致
        self._update_current_selected_slot()
        
        # 检查是否所有slot都已建满且没有新月份可以进入
        # 如果所有slot都已建满，且当前月份已达到最大月份数，则结束episode
        if self.current_selected_slot_id is None:
            # 没有可用的未建满slot
            if self.current_month >= self.env_1117.episode_months:
                # 已达到最大月份数，且所有slot都已建满，结束episode
                if not terminated:  # 如果还没有设置terminated，现在设置
                    # 计算episode结束奖励（如果还没有计算过）
                    final_state = self.get_state()
                    episode_end_reward = self.reward_engine.compute_episode_reward(final_state)
                    
                    # 记录episode结束奖励明细（推理模式下）
                    if self.mode == "inference" and self.episode_end_reward_details is None:
                        self.episode_end_reward_details = self.reward_engine.compute_episode_reward_detailed(final_state)
                    
                    reward += episode_end_reward
                    self.total_reward += episode_end_reward
                    terminated = True
                    truncated = False
                    
                    # 输出最后一个月份的动作（仅在推理模式下）
                    if self.mode == "inference" and self.current_month in self.monthly_actions:
                        output_file = self.output_dir / f"actions_month_{self.current_month:02d}.txt"
                        if not output_file.exists():
                            self._output_monthly_actions(self.current_month)
        
        # 获取下一个观测（基于更新后的current_selected_slot_id）
        obs = self._get_observation()
        
        return obs, reward, terminated, truncated, info
    
    def _start_new_month(self):
        """开始新月份"""
        # 输出当前月份的动作（仅在推理模式下，在进入新月份之前）
        if self.mode == "inference" and self.current_month > 0 and self.current_month in self.monthly_actions:
            self._output_monthly_actions(self.current_month)
        
        self.current_month += 1
        self.monthly_action_count = 0
        
        # 重置月度建造计数（新月份开始，所有slot的建造计数清零）
        self.monthly_build_count = {}
        
        # 添加新月份的slot到池子（slot池逐渐增加）
        self.slot_pool.add_slots_this_month(month=self.current_month)
        
        # 动作空间固定为Discrete(18)，不需要更新
    
    def get_legal_actions(self) -> List[Tuple[int, int]]:
        """获取所有合法动作"""
        return self.action_executor.get_legal_actions()
    
    def render(self, mode: str = "human"):
        """渲染当前状态"""
        if mode == "human":
            state = self.get_state()
            print(f"\n=== Month {self.current_month}, Action {self.monthly_action_count}/{self.env_1117.monthly_action_budget} ===")
            print(f"Total slots: {len(state.slots)}")
            print(f"Available slots: {len(self.slot_pool.get_available_slots())}")
            print(f"Total reward: {self.total_reward:.2f}")
            
            # 显示每个slot的状态
            for slot in state.slots[:10]:  # 只显示前10个
                layers_str = ", ".join([f"z{z}:{func.value}" for z, func in sorted(slot.layers.items())])
                print(f"  Slot {slot.id} ({slot.main_type.value}): height={slot.height}, layers=[{layers_str}]")
            
            if len(state.slots) > 10:
                print(f"  ... and {len(state.slots) - 10} more slots")
    
    def _output_monthly_actions(self, month: int, silent: bool = False):
        """
        输出指定月份的动作，格式为 a(x,y,z)b, a(x,y,z)b, ...
        仅在推理模式下调用
        
        Args:
            month: 月份编号
            silent: 如果为True，不输出到控制台（用于批量输出）
        """
        # 安全检查：只在推理模式下输出
        if self.mode != "inference" or self.output_dir is None:
            return
        
        if month not in self.monthly_actions:
            return
        
        actions = self.monthly_actions[month]
        
        # 格式化为 a(x,y,z)b, a(x,y,z)b, ... 格式
        action_strings = []
        for action in actions:
            a = action["a"]
            x = action["x"]
            y = action["y"]
            # z值转换：从1,2,3...转换为0,0.5,1...（从0开始，步长0.5）
            z_original = action["z"]
            z = (z_original - 1) * 0.5
            b = action["b"]
            action_strings.append(f"{a}({x},{y},{z}){b}")
        
        output_line = ", ".join(action_strings)
        
        # 输出到控制台（除非silent模式）
        if not silent:
            print(f"\n=== Month {month} Actions ===")
            print(output_line)
        
        # 保存到文件（文本格式，与输入格式一致）
        # 文件名使用 actions_month_XX.txt 以区别于输入的 export_month_XX.txt
        output_file = self.output_dir / f"actions_month_{month:02d}.txt"
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(output_line + "\n")
        if not silent:
            print(f"Actions saved to: {output_file}")
    
    def output_all_monthly_actions(self) -> Dict[str, Any]:
        """
        输出所有月份的动作（仅在推理模式下）
        确保从第1个月到episode_months的所有月份都有文件输出，即使没有动作也输出空文件
        
        Returns:
            包含所有月份动作的字典
        """
        # 只在推理模式下输出
        if self.mode != "inference":
            return {}
        
        # 输出当前月份的动作（如果还有未输出的）
        if self.current_month in self.monthly_actions:
            self._output_monthly_actions(self.current_month)
        
        # 确保所有月份都有文件输出（从1到episode_months）
        episode_months = self.env_1117.episode_months
        for month in range(1, episode_months + 1):
            if month in self.monthly_actions:
                # 有动作的月份，确保已输出（使用silent模式避免重复输出）
                if self.output_dir:
                    output_file = self.output_dir / f"actions_month_{month:02d}.txt"
                    if not output_file.exists():
                        self._output_monthly_actions(month, silent=True)
            else:
                # 没有动作的月份，输出空文件
                if self.output_dir:
                    output_file = self.output_dir / f"actions_month_{month:02d}.txt"
                    if not output_file.exists():
                        with open(output_file, 'w', encoding='utf-8') as f:
                            f.write("")  # 空文件
        
        # 返回所有月份的动作数据（用于程序内部使用）
        all_data = {}
        for month in sorted(self.monthly_actions.keys()):
            all_data[f"month_{month:02d}"] = {
                "month": month,
                "actions": self.monthly_actions[month]
            }
        
        return all_data
    
    def get_monthly_actions_string(self, month: int) -> str:
        """
        获取指定月份的动作字符串（a(x,y,z)b格式）
        
        Args:
            month: 月份编号
        
        Returns:
            动作字符串，格式为 a(x,y,z)b, a(x,y,z)b, ...
        """
        if month not in self.monthly_actions:
            return ""
        
        actions = self.monthly_actions[month]
        action_strings = []
        for action in actions:
            a = action["a"]
            x = action["x"]
            y = action["y"]
            # z值转换：从1,2,3...转换为0,0.5,1...（从0开始，步长0.5）
            z_original = action["z"]
            z = (z_original - 1) * 0.5
            b = action["b"]
            action_strings.append(f"{a}({x},{y},{z}){b}")
        
        return ", ".join(action_strings)

    def _output_monthly_reward_details(self, month: int, silent: bool = False):
        """
        输出指定月份的奖励明细（仅在推理模式下）
        
        Args:
            month: 月份编号
            silent: 如果为True，不输出到控制台
        """
        # 安全检查：只在推理模式下输出
        if self.mode != "inference" or self.output_dir is None:
            return
        
        if month not in self.monthly_reward_details:
            return
        
        reward_details = self.monthly_reward_details[month]
        
        # 构建输出内容
        lines = []
        lines.append(f"=== Month {month} Reward Details ===")
        lines.append(f"Total Actions: {len(reward_details)}")
        lines.append("")
        
        for idx, detail in enumerate(reward_details, 1):
            # 构建动作描述
            function_name = detail.get('function_name', f"Function({detail['function_id']})")
            action_desc = f"Action {idx}: Building={detail['building_id']}, Floor={detail['floor_index']}, {function_name}"
            lines.append(action_desc)
            
            # 添加主功能信息
            main_type = detail.get('main_type')
            main_func_id = detail.get('main_func_id')
            if main_type:
                main_info = f"MainType={main_type}"
                if main_func_id is not None:
                    main_info += f", MainFuncID={main_func_id}"
                lines.append(f"  {main_info}")
            
            if not detail.get('success', True):
                lines.append(f"  Status: FAILED - {detail.get('error', 'Unknown error')}")
                lines.append(f"  Total Reward: {detail['rewards']['total']:.2f}")
            else:
                lines.append(f"  Position: ({detail.get('x', 'N/A')}, {detail.get('y', 'N/A')}, {detail.get('z', 'N/A')})")
                lines.append(f"  Reward Breakdown:")
                rewards = detail['rewards']
                # 按规则名称排序输出
                rule_names = ['main_function', 'retail_public', 'office', 'green', 'station']
                for rule_name in rule_names:
                    if rule_name in rewards:
                        value = rewards[rule_name]
                        sign = "+" if value >= 0 else ""
                        
                        # 为主功能奖励添加说明
                        if rule_name == 'main_function' and main_type:
                            rule_desc = f"{rule_name} ({main_type})"
                        else:
                            rule_desc = rule_name
                        
                        lines.append(f"    {rule_desc:25s}: {sign}{value:7.2f}")
                lines.append(f"    {'total':25s}: {rewards['total']:7.2f}")
            lines.append("")
        
        output_text = "\n".join(lines)
        
        # 输出到控制台（除非silent模式）
        if not silent:
            print(output_text)
        
        # 保存到文件
        output_file = self.output_dir / f"rewards_month_{month:02d}.txt"
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(output_text)
        if not silent:
            print(f"Reward details saved to: {output_file}")
    
    def output_all_reward_details(self):
        """
        输出所有月份的奖励明细和episode结束奖励明细（仅在推理模式下）
        """
        # 只在推理模式下输出
        if self.mode != "inference" or self.output_dir is None:
            return
        
        # 输出所有月份的奖励明细
        for month in sorted(self.monthly_reward_details.keys()):
            self._output_monthly_reward_details(month, silent=True)
        
        # 输出episode结束奖励明细
        if self.episode_end_reward_details is not None:
            lines = []
            lines.append("=== Episode End Reward Details ===")
            lines.append("")
            
            rewards = self.episode_end_reward_details
            rule_names = ['main_function', 'retail_public', 'office_continuous', 'green', 'station_alignment']
            
            for rule_name in rule_names:
                if rule_name in rewards:
                    value = rewards[rule_name]
                    sign = "+" if value >= 0 else ""
                    
                    # 添加说明
                    description = ""
                    if rule_name == "office_continuous":
                        description = " (连续段奖励)"
                    elif rule_name == "station_alignment":
                        description = " (车站对齐奖励)"
                    
                    lines.append(f"  {rule_name:25s}: {sign}{value:8.2f}{description}")
            
            lines.append(f"  {'total':25s}: {rewards['total']:8.2f}")
            lines.append("")
            
            output_text = "\n".join(lines)
            
            # 保存到文件
            output_file = self.output_dir / "rewards_episode_end.txt"
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(output_text)
            
            print(f"\nEpisode end reward details saved to: {output_file}")
            print(output_text)

