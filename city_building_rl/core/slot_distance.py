# core/slot_distance.py
"""
槽位距离计算和空间查询工具类
提供距离计算、邻居查找、功能查询等功能
"""
from __future__ import annotations
from typing import List, Callable, Optional, Dict
import math
from .slot import Slot


class SlotDistanceCalculator:
    """
    槽位距离计算和空间查询工具类
    
    提供：
    - 多种距离度量（欧氏距离、曼哈顿距离等）
    - 空间查询（查找邻居、查找包含指定功能的slot等）
    - 可扩展性（未来可添加空间索引、缓存等优化）
    """
    
    @staticmethod
    def euclidean_distance(slot1: Slot, slot2: Slot) -> float:
        """
        计算两个slot之间的欧氏距离（基于x,y坐标）
        
        Args:
            slot1: 第一个slot
            slot2: 第二个slot
        
        Returns:
            欧氏距离: sqrt((x1-x2)^2 + (y1-y2)^2)
        """
        dx = slot1.x - slot2.x
        dy = slot1.y - slot2.y
        return math.sqrt(dx * dx + dy * dy)
    
    @staticmethod
    def manhattan_distance(slot1: Slot, slot2: Slot) -> float:
        """
        计算两个slot之间的曼哈顿距离（基于x,y坐标）
        
        Args:
            slot1: 第一个slot
            slot2: 第二个slot
        
        Returns:
            曼哈顿距离: |x1-x2| + |y1-y2|
        """
        return abs(slot1.x - slot2.x) + abs(slot1.y - slot2.y)
    
    @staticmethod
    def distance_to_point(slot: Slot, x: float, y: float) -> float:
        """
        计算slot到指定点的欧氏距离
        
        Args:
            slot: slot对象
            x: 目标点x坐标
            y: 目标点y坐标
        
        Returns:
            欧氏距离
        """
        dx = slot.x - x
        dy = slot.y - y
        return math.sqrt(dx * dx + dy * dy)
    
    @staticmethod
    def find_neighbors(
        slots: List[Slot],
        center: Slot,
        radius: float,
        distance_func: Callable[[Slot, Slot], float] = euclidean_distance,
        exclude_self: bool = True
    ) -> List[Slot]:
        """
        查找指定slot附近的所有邻居（在radius范围内）
        
        Args:
            slots: 所有slot列表
            center: 中心slot
            radius: 搜索半径
            distance_func: 距离计算函数，默认为欧氏距离
            exclude_self: 是否排除自身，默认为True
        
        Returns:
            邻居slot列表（按距离排序）
        """
        neighbors = []
        for slot in slots:
            if exclude_self and slot.id == center.id:
                continue
            
            distance = distance_func(center, slot)
            if distance <= radius:
                neighbors.append((slot, distance))
        
        # 按距离排序
        neighbors.sort(key=lambda x: x[1])
        return [slot for slot, _ in neighbors]
    
    @staticmethod
    def find_slots_with_function(
        slots: List[Slot],
        func_id: int,
        floor_z: Optional[int] = None
    ) -> List[Slot]:
        """
        查找所有包含指定功能的slot
        
        Args:
            slots: 所有slot列表
            func_id: 功能ID (0-17)
            floor_z: 可选，指定楼层z值（如果提供，只查找该楼层有该功能的slot）
        
        Returns:
            包含指定功能的slot列表
        """
        result = []
        for slot in slots:
            if floor_z is not None:
                # 检查指定楼层是否有该功能
                if slot.get_floor_function_id(floor_z) == func_id:
                    result.append(slot)
            else:
                # 检查任意楼层是否有该功能
                if func_id in slot.layers.values():
                    result.append(slot)
        
        return result
    
    @staticmethod
    def find_nearby_slots_with_function(
        slots: List[Slot],
        center: Slot,
        func_id: int,
        radius: float,
        distance_func: Callable[[Slot, Slot], float] = euclidean_distance,
        floor_z: Optional[int] = None,
        exclude_self: bool = True
    ) -> List[Slot]:
        """
        查找指定slot附近包含指定功能的所有slot
        
        Args:
            slots: 所有slot列表
            center: 中心slot
            func_id: 功能ID (0-17)
            radius: 搜索半径
            distance_func: 距离计算函数，默认为欧氏距离
            floor_z: 可选，指定楼层z值
            exclude_self: 是否排除自身，默认为True
        
        Returns:
            附近包含指定功能的slot列表（按距离排序）
        """
        # 先查找包含指定功能的slot
        slots_with_func = SlotDistanceCalculator.find_slots_with_function(
            slots, func_id, floor_z
        )
        
        # 再查找附近的
        neighbors = SlotDistanceCalculator.find_neighbors(
            slots_with_func,
            center,
            radius,
            distance_func,
            exclude_self
        )
        
        return neighbors
    
    @staticmethod
    def find_nearest_slot(
        slots: List[Slot],
        center: Slot,
        distance_func: Callable[[Slot, Slot], float] = euclidean_distance,
        exclude_self: bool = True
    ) -> Optional[Slot]:
        """
        查找最近的slot
        
        Args:
            slots: 所有slot列表
            center: 中心slot
            distance_func: 距离计算函数，默认为欧氏距离
            exclude_self: 是否排除自身，默认为True
        
        Returns:
            最近的slot，如果没有则返回None
        """
        if not slots:
            return None
        
        min_distance = float('inf')
        nearest = None
        
        for slot in slots:
            if exclude_self and slot.id == center.id:
                continue
            
            distance = distance_func(center, slot)
            if distance < min_distance:
                min_distance = distance
                nearest = slot
        
        return nearest
    
    @staticmethod
    def count_nearby_slots_with_function(
        slots: List[Slot],
        center: Slot,
        func_id: int,
        radius: float,
        distance_func: Callable[[Slot, Slot], float] = euclidean_distance,
        floor_z: Optional[int] = None
    ) -> int:
        """
        统计指定slot附近包含指定功能的slot数量
        
        Args:
            slots: 所有slot列表
            center: 中心slot
            func_id: 功能ID (0-17)
            radius: 搜索半径
            distance_func: 距离计算函数，默认为欧氏距离
            floor_z: 可选，指定楼层z值
        
        Returns:
            附近包含指定功能的slot数量
        """
        nearby = SlotDistanceCalculator.find_nearby_slots_with_function(
            slots, center, func_id, radius, distance_func, floor_z
        )
        return len(nearby)
    
    @staticmethod
    def get_distance_matrix(
        slots: List[Slot],
        distance_func: Callable[[Slot, Slot], float] = euclidean_distance
    ) -> Dict[tuple[int, int], float]:
        """
        计算所有slot之间的距离矩阵（缓存用）
        
        Args:
            slots: 所有slot列表
            distance_func: 距离计算函数，默认为欧氏距离
        
        Returns:
            距离字典: {(slot_id1, slot_id2): distance}
        """
        matrix = {}
        n = len(slots)
        
        for i in range(n):
            for j in range(i + 1, n):
                slot1 = slots[i]
                slot2 = slots[j]
                distance = distance_func(slot1, slot2)
                matrix[(slot1.id, slot2.id)] = distance
                matrix[(slot2.id, slot1.id)] = distance  # 对称矩阵
        
        return matrix

