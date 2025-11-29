# core/types.py
from __future__ import annotations
from enum import Enum
from typing import Optional


class MainFunctionType(str, Enum):
    EDU = "EDU"
    IND = "IND"
    RES = "RES"
    RND = "RND"


class LayerFunction(str, Enum):
    RES_LAYER = "residential_layer"
    RETAIL = "retail"
    PUBLIC = "public_space"
    OFFICE = "office"
    GREEN = "green"
    STATION = "station"

    @staticmethod
    def from_id(func_id: int) -> Optional["LayerFunction"]:
        mapping = {
            12: LayerFunction.RES_LAYER,
            13: LayerFunction.RETAIL,
            14: LayerFunction.PUBLIC,
            15: LayerFunction.OFFICE,
            16: LayerFunction.GREEN,
            17: LayerFunction.STATION,
        }
        return mapping.get(func_id)


def is_main_function_id(func_id: int) -> bool:
    """检查功能ID是否为主功能ID (0-11)"""
    return 0 <= func_id <= 11


def is_layer_function_id(func_id: int) -> bool:
    """检查功能ID是否为层功能ID (12-17)"""
    return 12 <= func_id <= 17


def is_valid_function_id(func_id: int) -> bool:
    """检查功能ID是否有效 (0-17)"""
    return 0 <= func_id <= 17


def get_main_function_type_from_id(func_id: int, config) -> Optional[MainFunctionType]:
    """从主功能ID获取MainFunctionType"""
    if not is_main_function_id(func_id):
        return None
    
    for main_type_name, main_cfg in config.main_types.items():
        if func_id in main_cfg.ids:
            return MainFunctionType(main_type_name)
    return None
