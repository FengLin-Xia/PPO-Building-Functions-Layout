# core/slot_loader.py
"""
Slot数据加载器 - 从外部文件加载slot数据
支持格式: a(x,y,z)b
"""
from __future__ import annotations
import re
from typing import List, Tuple, Optional, Dict, Any
from pathlib import Path
from .slot import Slot
from .types import MainFunctionType, get_main_function_type_from_id
from ..config.loader import GlobalConfig


class SlotDataLoader:
    """从文件加载slot数据"""
    
    def __init__(self, config: GlobalConfig):
        self.config = config
    
    @staticmethod
    def detect_monthly_files(data_dir: str | Path) -> Dict[int, int]:
        """
        检测data_dir目录下的所有月份文件，返回每月slot数量
        
        Args:
            data_dir: 数据目录路径
        
        Returns:
            {月份编号: slot数量} 字典，例如 {1: 3, 2: 5, ...}
        """
        from pathlib import Path
        import re
        
        data_dir = Path(data_dir)
        if not data_dir.exists():
            return {}
        
        monthly_slots: Dict[int, int] = {}
        pattern = re.compile(r'export_month_(\d+)\.txt')
        
        # 扫描所有月份文件
        for file_path in sorted(data_dir.glob("export_month_*.txt")):
            match = pattern.match(file_path.name)
            if match:
                month = int(match.group(1))
                # 统计该文件中的slot数量
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        slot_count = 0
                        for line in f:
                            line = line.strip()
                            if not line or line.startswith('#'):
                                continue
                            # 统计一行中的slot数量（通过匹配 a(x,y,z)b 模式）
                            slot_pattern = r'\d+\([\d.]+,[\d.]+,[\d.]+\)[\d.]+'
                            matches = re.findall(slot_pattern, line)
                            slot_count += len(matches)
                        if slot_count > 0:
                            monthly_slots[month] = slot_count
                except Exception as e:
                    print(f"Warning: 无法读取文件 {file_path}: {e}")
        
        return monthly_slots
    
    @staticmethod
    def detect_config_from_files(data_dir: str | Path) -> Dict[str, Any]:
        """
        从文件检测配置信息
        
        Args:
            data_dir: 数据目录路径
        
        Returns:
            包含检测到的配置信息的字典：
            {
                'episode_months': int,  # 总月份数
                'slots_per_month': int,  # 每月slot数量（如果所有月份相同）
                'monthly_slots': Dict[int, int]  # 每月slot数量详情
            }
        """
        monthly_slots = SlotDataLoader.detect_monthly_files(data_dir)
        
        if not monthly_slots:
            return {
                'episode_months': 0,
                'slots_per_month': 0,
                'monthly_slots': {}
            }
        
        # 总月份数
        episode_months = max(monthly_slots.keys())
        
        # 检查是否所有月份的slot数量相同
        slot_counts = list(monthly_slots.values())
        if len(set(slot_counts)) == 1:
            slots_per_month = slot_counts[0]
        else:
            # 如果不同，使用平均值或第一个月的值
            slots_per_month = slot_counts[0] if slot_counts else 0
        
        return {
            'episode_months': episode_months,
            'slots_per_month': slots_per_month,
            'monthly_slots': monthly_slots
        }
    
    def parse_slot_line(self, line: str) -> List[Tuple[int, float, float, float, float]]:
        """
        解析一行slot数据
        
        格式: a(x,y,z)b, a(x,y,z)b, ...
        其中:
        - a: 主功能ID (0-11)
        - (x, y, z): 坐标
        - b: b值（保持格式一致性）
        
        Returns:
            [(main_func_id, x, y, z, b), ...] 列表
        """
        # 匹配模式: 数字(数字,数字,数字)数字
        pattern = r'(\d+)\(([\d.]+),([\d.]+),([\d.]+)\)([\d.]+)'
        matches = re.findall(pattern, line)
        
        slots = []
        for match in matches:
            main_func_id = int(match[0])
            x = float(match[1])
            y = float(match[2])
            z = float(match[3])
            b = float(match[4])
            slots.append((main_func_id, x, y, z, b))
        
        return slots
    
    def load_month_file(self, file_path: str | Path) -> List[Tuple[int, float, float, float, float]]:
        """
        加载月度slot文件
        
        Args:
            file_path: 文件路径，如 "export_month_01.txt"
        
        Returns:
            [(main_func_id, x, y, z, b), ...] 列表
        """
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        slots = []
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                
                parsed = self.parse_slot_line(line)
                slots.extend(parsed)
        
        return slots
    
    def create_slot_from_data(
        self, 
        slot_id: int, 
        main_func_id: int, 
        x: float, 
        y: float, 
        z: float,
        b: float = 0.0
    ) -> Slot:
        """
        从数据创建Slot对象
        
        Args:
            slot_id: slot ID
            main_func_id: 主功能ID (0-11)
            x, y: 坐标
            z: 该slot的最大高度（从输入数据读取）
            b: b值（用于保持格式一致性）
        
        Returns:
            Slot对象
        """
        # 从主功能ID获取MainFunctionType
        main_type = get_main_function_type_from_id(main_func_id, self.config)
        if main_type is None:
            raise ValueError(f"无效的主功能ID: {main_func_id}")
        
        # 将z值转换为整数作为max_height（输入数据中的z值表示最大高度）
        max_height = int(z) if z > 0 else 5  # 如果z<=0，使用默认值5
        
        # 创建Slot
        slot = Slot(
            id=slot_id,
            main_type=main_type,
            main_func_id=main_func_id,  # 保存原始的主功能ID，用于动作掩码
            x=x,
            y=y,
            z=0.0,  # z坐标现在不再使用（保留字段用于兼容性）
            height=0,
            layers={},
            b=b,  # 存储b值
            max_height=max_height  # 从输入数据的z值读取最大高度
        )
        
        return slot
    
    def load_slots_from_month_file(
        self, 
        file_path: str | Path, 
        start_slot_id: int = 0
    ) -> List[Slot]:
        """
        从月度文件加载并创建Slot列表
        
        Args:
            file_path: 文件路径
            start_slot_id: 起始slot ID
        
        Returns:
            Slot列表
        """
        slot_data = self.load_month_file(file_path)
        slots = []
        
        for i, (main_func_id, x, y, z, b) in enumerate(slot_data):
            slot = self.create_slot_from_data(
                slot_id=start_slot_id + i,
                main_func_id=main_func_id,
                x=x,
                y=y,
                z=z,
                b=b
            )
            slots.append(slot)
        
        return slots

