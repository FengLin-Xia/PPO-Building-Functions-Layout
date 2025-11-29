# core/slot_pool.py
"""
Slot候选池管理 - 月度新增slot机制
支持从文件加载或随机生成
"""
from __future__ import annotations
from typing import List, Optional
import random
from pathlib import Path
from .slot import Slot
from .slot_loader import SlotDataLoader
from .types import MainFunctionType
from ..config.loader import GlobalConfig


class SlotPool:
    """
    管理slot候选池
    每月新增slot，候选池累积式增长
    支持从文件加载或随机生成
    """
    
    def __init__(self, config: GlobalConfig, seed: Optional[int] = None, data_dir: Optional[str | Path] = None):
        self.config = config
        self.slots: List[Slot] = []
        self.next_slot_id = 0
        self.data_dir = Path(data_dir) if data_dir else None
        self.loader = SlotDataLoader(config) if data_dir else None
        self.current_month = 0
        
        if seed is not None:
            random.seed(seed)
    
    def add_slots_this_month(self, num_slots: Optional[int] = None, month: Optional[int] = None) -> List[Slot]:
        """
        本月新增slot到候选池
        
        Args:
            num_slots: 新增slot数量（如果从文件加载则忽略）
            month: 月份（用于加载文件，如果为None则使用当前月份）
        
        Returns:
            新增的slot列表
        """
        new_slots = []
        
        # 优先从文件加载
        if self.data_dir and self.loader:
            month_num = month if month is not None else self.current_month + 1
            file_path = self.data_dir / f"export_month_{month_num:02d}.txt"
            
            if file_path.exists():
                # 从文件加载
                loaded_slots = self.loader.load_slots_from_month_file(
                    file_path, 
                    start_slot_id=self.next_slot_id
                )
                # 为每个slot设置月份信息
                for slot in loaded_slots:
                    slot.month = month_num
                
                self.slots.extend(loaded_slots)
                new_slots.extend(loaded_slots)
                self.next_slot_id += len(loaded_slots)
                self.current_month = month_num
                return new_slots
        
        # 如果没有文件，随机生成
        if num_slots is None:
            num_slots = self.config.env_1117.slots_per_month if self.config.env_1117 else 2
        
        main_types = list(self.config.main_types.keys())
        
        # 获取默认最大高度（从配置读取，如果没有则使用5）
        default_max_height = 5
        if self.config.env_1117 and hasattr(self.config.env_1117, 'max_slot_height'):
            default_max_height = self.config.env_1117.max_slot_height
        
        for _ in range(num_slots):
            # 随机选择主功能类型
            main_type_name = random.choice(main_types)
            main_type = MainFunctionType(main_type_name)
            
            slot = Slot(
                id=self.next_slot_id,
                main_type=main_type,
                x=float(self.next_slot_id),  # 占位坐标
                y=float(self.next_slot_id),
                z=0.0,
                height=0,
                layers={},
                b=0.0,  # 默认b值
                month=month if month is not None else (self.current_month + 1),  # 设置月份
                max_height=default_max_height  # 使用配置的默认最大高度
            )
            
            self.slots.append(slot)
            new_slots.append(slot)
            self.next_slot_id += 1
        
        if month is not None:
            self.current_month = month
        else:
            self.current_month += 1
        
        return new_slots
    
    def get_available_slots(self) -> List[Slot]:
        """获取所有可以继续建造的slot（height < max_height）"""
        return [slot for slot in self.slots if slot.can_build()]
    
    def get_all_slots(self) -> List[Slot]:
        """获取所有slot（包括已建满的）"""
        return self.slots
    
    def get_slot_by_id(self, slot_id: int) -> Optional[Slot]:
        """根据ID获取slot"""
        for slot in self.slots:
            if slot.id == slot_id:
                return slot
        return None
    
    def get_available_slots_for_month(self, current_month: int) -> List[Slot]:
        """
        获取当前月份及之前月份的所有slot
        
        Args:
            current_month: 当前月份
            
        Returns:
            当前月份及之前月份的所有slot列表
        """
        return [
            slot for slot in self.slots 
            if slot.month <= current_month
        ]

