# core/slot.py
"""
Slot系统 - 1117版本的核心数据结构
支持动态最大高度（从输入数据读取）
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, Optional, List
from .types import LayerFunction, MainFunctionType


@dataclass
class Slot:
    """
    Slot定义 - 代表一个可建建筑的位置
    每个slot有自己独立的最大高度（从输入数据读取）
    """
    id: int
    main_type: MainFunctionType  # 主功能类型
    main_func_id: Optional[int] = None  # 主功能ID (0-11)，从输入数据读取，用于动作掩码
    x: float = 0.0  # x坐标
    y: float = 0.0  # y坐标
    z: float = 0.0  # z坐标（原始位置，不是楼层高度）
    height: int = 0  # 当前已建楼层数 (0到max_height)
    layers: Dict[int, int] = field(default_factory=dict)  # {z: function_id} z从1开始，存储功能ID (0-17)
    b: float = 0.0  # b值，用于保持输入输出格式一致性（a(x,y,z)b格式）
    month: int = 0  # 该slot属于哪个月份（用于每月新增slot语义）
    max_height: int = 5  # 该slot的最大高度（从输入数据读取，默认5用于向后兼容）
    
    def can_build(self) -> bool:
        """检查是否可以继续建造（未达到最大高度）"""
        return self.height < self.max_height
    
    def get_next_floor_z(self) -> int:
        """获取下一个要建的楼层z值（自动计算）"""
        return self.height + 1
    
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
    
    def get_floor_function_id(self, z: int) -> Optional[int]:
        """获取指定z层的功能ID（z从1开始）"""
        return self.layers.get(z)
    
    def get_floor_function(self, z: int) -> Optional[LayerFunction]:
        """获取指定z层的LayerFunction（如果是层功能ID）"""
        func_id = self.layers.get(z)
        if func_id is None:
            return None
        return LayerFunction.from_id(func_id)
    
    def get_station_floors(self) -> List[int]:
        """获取所有车站层的z值（功能ID=17）"""
        return [z for z, func_id in self.layers.items() if func_id == 17]
    
    def get_function_segments(self) -> Dict[int, List[int]]:
        """
        返回：每种功能ID对应的一组连续段长度列表
        例如：{ 15: [2, 3], 13: [1] }  # 15=OFFICE, 13=RETAIL
        """
        segments: Dict[int, List[int]] = {}
        current_func_id: Optional[int] = None
        current_len = 0
        
        # 按z值排序遍历
        sorted_zs = sorted(self.layers.keys())
        
        for z in sorted_zs:
            func_id = self.layers[z]
            
            if func_id == current_func_id:
                current_len += 1
            else:
                if current_func_id is not None and current_len > 0:
                    segments.setdefault(current_func_id, []).append(current_len)
                current_func_id = func_id
                current_len = 1
        
        if current_func_id is not None and current_len > 0:
            segments.setdefault(current_func_id, []).append(current_len)
        
        return segments
    
    def get_main_function_ratio(self, config) -> float:
        """
        计算主功能占比
        统计主功能ID (0-11) 在该slot中的占比
        """
        from .types import is_main_function_id
        
        if self.height == 0:
            return 0.0
        
        # 获取该slot的主功能ID范围
        main_type_ids = config.main_types[self.main_type.value].ids
        
        # 统计主功能ID的楼层数
        main_count = sum(
            1
            for func_id in self.layers.values()
            if is_main_function_id(func_id) and func_id in main_type_ids
        )
        
        return main_count / self.height


@dataclass
class SlotCityState:
    """
    Slot版本的城市状态
    设计为与CityState接口兼容，以便复用奖励规则
    """
    slots: List[Slot]
    
    def get_slot_by_id(self, slot_id: int) -> Slot:
        """根据slot_id获取slot"""
        for slot in self.slots:
            if slot.id == slot_id:
                return slot
        raise ValueError(f"Slot {slot_id} not found")
    
    def get_station_layer_counts(self) -> Dict[int, int]:
        """
        统计每一层（z值）上有多少slot设置了车站
        返回: {z: count}
        """
        counts: Dict[int, int] = {}
        for slot in self.slots:
            for z in slot.get_station_floors():
                counts[z] = counts.get(z, 0) + 1
        return counts
    
    # 为了兼容现有奖励规则，提供类似BuildingState的接口
    def get_building_by_id(self, building_id: int) -> Slot:
        """
        兼容接口：将slot当作building
        这样现有的奖励规则可以复用
        """
        return self.get_slot_by_id(building_id)
    
    @property
    def buildings(self) -> List[Slot]:
        """
        兼容接口：将slots当作buildings
        """
        return self.slots
    
    # ========== 距离查询方法（使用SlotDistanceCalculator） ==========
    
    def get_nearby_slots(
        self,
        slot_id: int,
        radius: float,
        exclude_self: bool = True
    ) -> List[Slot]:
        """
        获取指定slot附近的所有slot（在radius范围内）
        
        Args:
            slot_id: 中心slot的ID
            radius: 搜索半径
            exclude_self: 是否排除自身，默认为True
        
        Returns:
            邻居slot列表（按距离排序）
        """
        from .slot_distance import SlotDistanceCalculator
        
        center = self.get_slot_by_id(slot_id)
        return SlotDistanceCalculator.find_neighbors(
            self.slots, center, radius, exclude_self=exclude_self
        )
    
    def get_slots_with_function(
        self,
        func_id: int,
        floor_z: Optional[int] = None
    ) -> List[Slot]:
        """
        获取所有包含指定功能的slot
        
        Args:
            func_id: 功能ID (0-17)
            floor_z: 可选，指定楼层z值
        
        Returns:
            包含指定功能的slot列表
        """
        from .slot_distance import SlotDistanceCalculator
        
        return SlotDistanceCalculator.find_slots_with_function(
            self.slots, func_id, floor_z
        )
    
    def get_nearby_slots_with_function(
        self,
        slot_id: int,
        func_id: int,
        radius: float,
        floor_z: Optional[int] = None,
        exclude_self: bool = True
    ) -> List[Slot]:
        """
        获取指定slot附近包含指定功能的所有slot
        
        Args:
            slot_id: 中心slot的ID
            func_id: 功能ID (0-17)
            radius: 搜索半径
            floor_z: 可选，指定楼层z值
            exclude_self: 是否排除自身，默认为True
        
        Returns:
            附近包含指定功能的slot列表（按距离排序）
        """
        from .slot_distance import SlotDistanceCalculator
        
        center = self.get_slot_by_id(slot_id)
        return SlotDistanceCalculator.find_nearby_slots_with_function(
            self.slots, center, func_id, radius, floor_z=floor_z, exclude_self=exclude_self
        )
    
    def count_nearby_slots_with_function(
        self,
        slot_id: int,
        func_id: int,
        radius: float,
        floor_z: Optional[int] = None
    ) -> int:
        """
        统计指定slot附近包含指定功能的slot数量
        
        Args:
            slot_id: 中心slot的ID
            func_id: 功能ID (0-17)
            radius: 搜索半径
            floor_z: 可选，指定楼层z值
        
        Returns:
            附近包含指定功能的slot数量
        """
        from .slot_distance import SlotDistanceCalculator
        
        center = self.get_slot_by_id(slot_id)
        return SlotDistanceCalculator.count_nearby_slots_with_function(
            self.slots, center, func_id, radius, floor_z=floor_z
        )
    
    def get_distance(self, slot_id1: int, slot_id2: int) -> float:
        """
        计算两个slot之间的距离（欧氏距离）
        
        Args:
            slot_id1: 第一个slot的ID
            slot_id2: 第二个slot的ID
        
        Returns:
            欧氏距离
        """
        from .slot_distance import SlotDistanceCalculator
        
        slot1 = self.get_slot_by_id(slot_id1)
        slot2 = self.get_slot_by_id(slot_id2)
        return SlotDistanceCalculator.euclidean_distance(slot1, slot2)

