"""
HUD生成工具
用于从奖励数据文件生成透明背景的HUD图像序列，用于视频后期叠加
"""

import re
import os
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from PIL import Image, ImageDraw, ImageFont
import glob


@dataclass
class ActionReward:
    """单个Action的奖励信息"""
    action_id: int
    building: int
    floor: int
    function_type: str  # 如 "IND", "Retail", "Green" 等
    main_type: str  # 主功能类型，如 "IND"
    reward_breakdown: Dict[str, float]  # 各项奖励明细
    total: float
    main_func_id: Optional[int] = None  # 主功能ID，如 3, 4, 5 等


@dataclass
class EpisodeRewards:
    """Episode结束时的奖励信息"""
    main_function: float
    retail_public: float
    office_continuous: float
    green: float
    station_alignment: float
    total: float


def extract_function_type(action_desc: str) -> str:
    """
    从Action描述部分提取功能类型
    例如：
    - "MainFunction(IND)" -> "IND"
    - "retail" -> "Retail"
    - "office" -> "Office"
    """
    # 匹配 MainFunction(TYPE) - 优先匹配
    main_func_match = re.search(r'MainFunction\(([A-Z]+)\)', action_desc)
    if main_func_match:
        return main_func_match.group(1)
    
    # 匹配功能类型（小写）- 直接匹配action_desc
    action_desc_lower = action_desc.strip().lower()
    
    func_types = {
        'retail': 'Retail',
        'public_space': 'Public Space',
        'office': 'Office',
        'green': 'Green',
        'station': 'Station'
    }
    
    # 精确匹配
    if action_desc_lower in func_types:
        return func_types[action_desc_lower]
    
    # 如果action_desc包含功能类型（如"retail"在某个位置）
    for key, value in func_types.items():
        if action_desc_lower == key or action_desc_lower.startswith(key):
            return value
    
    return "Unknown"


def parse_rewards_month_file(file_path: str) -> List[ActionReward]:
    """解析rewards_month_XX.txt文件"""
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    actions = []
    
    # 匹配每个Action块
    # 改进正则：使用[^\n\r]确保只匹配Action行的最后一个字段，不包括换行后的内容
    action_pattern = r'Action (\d+): Building=(\d+), Floor=(\d+), ([^\n\r]+)\n(.*?)(?=Action \d+:|$)'
    matches = re.finditer(action_pattern, content, re.DOTALL)
    
    for match in matches:
        action_id = int(match.group(1))
        building = int(match.group(2))
        floor = int(match.group(3))
        action_desc = match.group(4).strip()  # 去除首尾空白
        reward_block = match.group(5)
        
        # 提取主功能类型（从Reward Breakdown中，更可靠）
        main_type_match = re.search(r'MainType=([A-Z]+)', reward_block)
        main_type = main_type_match.group(1) if main_type_match else "Unknown"
        
        # 提取主功能ID
        main_func_id_match = re.search(r'MainFuncID=(\d+)', reward_block)
        main_func_id = int(main_func_id_match.group(1)) if main_func_id_match else None
        
        # 提取功能类型（优先使用MainType，如果action_desc是MainFunction类型）
        if action_desc.startswith('MainFunction') or 'MainFunction' in action_desc:
            # 对于主功能类型，直接使用MainType字段，更可靠
            function_type = main_type
        else:
            # 对于层功能类型（retail, office等），从action_desc提取
            function_type = extract_function_type(action_desc)
        
        # 解析奖励明细
        reward_breakdown = {}
        breakdown_lines = re.findall(r'(\w+(?:\s+\([^)]+\))?)\s*:\s*\+?\s*([+-]?\d+\.\d+)', reward_block)
        
        for key, value in breakdown_lines:
            key = key.strip()
            # 清理key，移除括号内的内容（仅保留作为标识）
            key_clean = re.sub(r'\s*\([^)]+\)', '', key).strip()
            reward_breakdown[key_clean] = float(value)
        
        # 提取总奖励
        total_match = re.search(r'total\s*:\s*([+-]?\d+\.\d+)', reward_block)
        total = float(total_match.group(1)) if total_match else sum(reward_breakdown.values())
        
        actions.append(ActionReward(
            action_id=action_id,
            building=building,
            floor=floor,
            function_type=function_type,
            main_type=main_type,
            main_func_id=main_func_id,
            reward_breakdown=reward_breakdown,
            total=total
        ))
    
    return actions


def parse_episode_end_file(file_path: str) -> Optional[EpisodeRewards]:
    """解析rewards_episode_end.txt文件"""
    if not os.path.exists(file_path):
        return None
    
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 提取各项奖励
    rewards = {}
    pattern = r'(\w+)\s*:\s*\+?\s*([+-]?\d+\.\d+)'
    matches = re.findall(pattern, content)
    
    for key, value in matches:
        rewards[key.strip()] = float(value)
    
    return EpisodeRewards(
        main_function=rewards.get('main_function', 0.0),
        retail_public=rewards.get('retail_public', 0.0),
        office_continuous=rewards.get('office_continuous', 0.0),
        green=rewards.get('green', 0.0),
        station_alignment=rewards.get('station_alignment', 0.0),
        total=rewards.get('total', 0.0)
    )


def format_reward_value(value: float) -> str:
    """格式化奖励值，正数带+号"""
    if value >= 0:
        return f"+{value:.2f}"
    return f"{value:.2f}"


def get_function_emoji(function_type: str) -> str:
    """获取功能类型对应的emoji图标（meme风格）"""
    emoji_map = {
        "IND": "🏭",  # 工厂
        "EDU": "🎓",  # 毕业帽
        "RES": "🏠",  # 房子
        "RND": "🔬",  # 科学实验室
        "Retail": "🛍️",  # 购物袋
        "Public Space": "🏛️",  # 公共建筑
        "Office": "🏢",  # 办公楼
        "Green": "🌳",  # 树
        "Station": "🚇",  # 地铁站
        # 额外的一些meme风格表情（如果匹配到其他类型）
        "Unknown": "❓"
    }
    return emoji_map.get(function_type, "📦")  # 默认用盒子表情


def get_function_color(action: ActionReward, generator: 'HUDGenerator') -> Tuple[int, int, int, int]:
    """
    根据功能类型和MainFuncID获取功能颜色
    
    Args:
        action: ActionReward对象
        generator: HUDGenerator实例（用于访问颜色常量）
    
    Returns:
        RGBA颜色元组
    """
    # 如果有MainFuncID，优先使用MainFuncID判断
    if action.main_func_id is not None:
        func_id = action.main_func_id
        if func_id in [3, 4, 5]:
            return generator.COLOR_FUNC_FACTORY  # 橙色：工厂
        elif func_id in [0, 1, 2]:
            return generator.COLOR_FUNC_CAMPUS  # 紫色：校园
        elif func_id in [6, 7, 8]:
            return generator.COLOR_FUNC_RES  # 青蓝色：res
        elif func_id in [9, 10, 11]:
            return generator.COLOR_FUNC_RESEARCH  # 深蓝色：research
    
    # 如果没有MainFuncID或不在主功能ID范围内，使用功能类型判断
    func_type = action.function_type
    if func_type == "Retail":
        return generator.COLOR_FUNC_RETAIL  # 红色
    elif func_type == "Public Space":
        return generator.COLOR_FUNC_PUBLIC  # 木色（肉色）
    elif func_type == "Station":
        return generator.COLOR_FUNC_STATION  # 灰色
    elif func_type == "Green":
        return generator.COLOR_FUNC_GREEN  # 浅绿色
    elif func_type == "IND":
        return generator.COLOR_FUNC_FACTORY  # 橙色：工厂
    elif func_type == "EDU":
        return generator.COLOR_FUNC_CAMPUS  # 紫色：校园
    elif func_type == "RES":
        return generator.COLOR_FUNC_RES  # 青蓝色：res
    elif func_type == "RND":
        return generator.COLOR_FUNC_RESEARCH  # 深蓝色：research
    
    # 默认颜色（白色）
    return generator.COLOR_WHITE


class HUDGenerator:
    """HUD图像生成器"""
    
    # 颜色规范
    COLOR_WHITE = (255, 255, 255, 255)  # #FFFFFF
    COLOR_GRAY = (204, 204, 204, 255)  # #CCCCCC
    COLOR_POSITIVE = (123, 224, 123, 255)  # #7BE07B 柔和绿
    COLOR_NEGATIVE = (255, 0, 0, 255)  # 红色
    COLOR_ZERO = (128, 128, 128, 255)  # 灰色
    COLOR_DIVIDER = (42, 42, 42, 255)  # #2A2A2A
    COLOR_BG_MAIN = (10, 10, 10, 128)  # rgba(10,10,10,0.5) - 更透明
    COLOR_BG_PANEL = (20, 20, 20, 166)  # rgba(20,20,20,0.65)
    
    # 功能颜色（基于功能ID）
    COLOR_FUNC_FACTORY = (255, 165, 0, 255)  # 橙色：工厂 3, 4, 5
    COLOR_FUNC_CAMPUS = (128, 0, 128, 255)  # 紫色：校园 0, 1, 2
    COLOR_FUNC_RES = (0, 191, 255, 255)  # 青蓝色：res 6, 7, 8
    COLOR_FUNC_RESEARCH = (0, 0, 139, 255)  # 深蓝色：research 9, 10, 11
    COLOR_FUNC_RETAIL = (255, 0, 0, 255)  # 红色：retail
    COLOR_FUNC_PUBLIC = (245, 222, 179, 255)  # 木色（肉色）：公共空间
    COLOR_FUNC_STATION = (128, 128, 128, 255)  # 灰色：车站
    COLOR_FUNC_GREEN = (144, 238, 144, 255)  # 浅绿色：绿地
    
    # 玩家颜色
    COLOR_PLAYER_IND = (255, 165, 0, 255)  # 橙色：IND player
    COLOR_PLAYER_COUNCIL = (128, 0, 128, 255)  # 紫色：Council player
    
    def __init__(self, width=1920, height=1080):
        self.width = width
        self.height = height
        
        # 字体层级体系
        self.font_size_h1 = 48  # EPISODE TOTAL SCORE
        self.font_size_h2 = 20  # Monthly Actions / Episode Rewards
        self.font_size_h3 = 16  # Action 1 — IND
        self.font_size_body = 14  # main_function: +7.00
        self.font_size_emoji = 18  # Emoji大小
        
        # 尝试加载字体，如果失败则使用默认字体
        try:
            self.font_h1 = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", self.font_size_h1)
            self.font_h2 = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", self.font_size_h2)
            self.font_h3 = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", self.font_size_h3)
            self.font_body = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", self.font_size_body)
            self.font_mono = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", self.font_size_h3)
            # 尝试加载emoji字体（Windows上常用Segoe UI Emoji）
            try:
                self.font_emoji = ImageFont.truetype("C:/Windows/Fonts/seguiemj.ttf", self.font_size_emoji)
            except:
                # 如果没有emoji字体，尝试其他字体或使用默认
                try:
                    self.font_emoji = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", self.font_size_emoji)
                except:
                    self.font_emoji = ImageFont.load_default()
        except:
            try:
                self.font_h1 = ImageFont.truetype("arial.ttf", self.font_size_h1)
                self.font_h2 = ImageFont.truetype("arial.ttf", self.font_size_h2)
                self.font_h3 = ImageFont.truetype("arial.ttf", self.font_size_h3)
                self.font_body = ImageFont.truetype("arial.ttf", self.font_size_body)
                self.font_mono = ImageFont.truetype("consola.ttf", self.font_size_h3)
                try:
                    self.font_emoji = ImageFont.truetype("seguiemj.ttf", self.font_size_emoji)
                except:
                    self.font_emoji = ImageFont.load_default()
            except:
                # 使用默认字体
                self.font_h1 = ImageFont.load_default()
                self.font_h2 = ImageFont.load_default()
                self.font_h3 = ImageFont.load_default()
                self.font_body = ImageFont.load_default()
                self.font_mono = ImageFont.load_default()
                self.font_emoji = ImageFont.load_default()
    
    def draw_rounded_rectangle_simple(self, width, height, fill, outline=None, radius=6):
        """简化的圆角矩形绘制（使用PIL的rounded_rectangle，如果支持）"""
        # 创建临时图像用于绘制圆角矩形
        temp_img = Image.new('RGBA', (width, height), (0, 0, 0, 0))
        temp_draw = ImageDraw.Draw(temp_img)
        
        # 使用rounded_rectangle（PIL 8.0+支持）
        try:
            temp_draw.rounded_rectangle(
                [(0, 0), (width, height)],
                radius=radius,
                fill=fill,
                outline=outline if outline else None,
                width=1 if outline else 0
            )
            return temp_img
        except (AttributeError, TypeError):
            # 如果PIL版本不支持rounded_rectangle，返回None使用降级方案
            return None
    
    def generate_hud_frame(
        self,
        total_score: float,
        actions: List[ActionReward],
        episode_rewards: Optional[EpisodeRewards],
        month_num: int,
        frame_idx: int = 0,
        month_actions_count: int = 0
    ) -> Image.Image:
        """
        生成一帧HUD图像
        
        Args:
            total_score: 累计总分数
            actions: 累积的Actions列表（用于滚动显示）
            episode_rewards: Episode结束奖励（如果有）
            month_num: 当前月份
            frame_idx: 当前帧索引（0-9，用于滚动效果）
            month_actions_count: 当月actions数量（用于判断是否需要滚动）
        """
        # 创建透明背景图像
        img = Image.new('RGBA', (self.width, self.height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        
        # HUD区域大小和位置（左下角）- 更激进地缩小窗口，减少底部空白
        hud_width = 700
        hud_height = 450  # 从520激进缩小到450
        hud_x = 40
        hud_y = self.height - hud_height - 5  # 更靠近底部（从-10改为-5）
        
        # 主背景（半透明深色，圆角）
        main_bg_rounded = self.draw_rounded_rectangle_simple(
            hud_width, hud_height,
            fill=self.COLOR_BG_MAIN,
            outline=self.COLOR_DIVIDER,
            radius=8
        )
        if main_bg_rounded:
            img.paste(main_bg_rounded, (hud_x, hud_y), main_bg_rounded)
        else:
            # 降级：普通矩形
            main_bg = Image.new('RGBA', (hud_width, hud_height), self.COLOR_BG_MAIN)
            img.paste(main_bg, (hud_x, hud_y), main_bg)
            draw.rectangle(
                [hud_x, hud_y, hud_x + hud_width, hud_y + hud_height],
                outline=self.COLOR_DIVIDER,
                width=1
            )
        
        # ========== 计算玩家分数 ==========
        ind_player_actions = [a for a in actions if a.function_type in ['IND', 'RND']]
        council_player_actions = [a for a in actions if a.function_type not in ['IND', 'RND']]
        ind_player_score = sum(action.total for action in ind_player_actions)
        council_player_score = sum(action.total for action in council_player_actions)
        
        # ========== 计算顶部行（month和player对齐）==========
        # Month面板高度（使用H2字体大小）
        month_panel_height = self.font_size_h2 + 20  # 月份面板高度（使用H2字体）
        
        # Player模块所需高度（两个player + padding）
        player_padding = 15  # 上下padding
        player_spacing = 20  # 两个player之间的间距
        player_item_height = self.font_size_h2  # 每个player的行高
        player_panel_padding = 15  # 面板padding
        player_panel_height = player_panel_padding + player_item_height + player_spacing + player_item_height + player_panel_padding
        
        # 顶部行高度取两者最大值（month和player对齐在同一高度）
        top_row_height = max(month_panel_height, player_panel_height)
        
        # ========== 计算Action模块高度（4个action的最大高度）==========
        # 计算每个action卡片的高度
        card_padding = 12
        card_spacing = 10
        action_heights = []
        
        # 遍历所有actions，计算每个卡片的高度
        for action in actions:
            card_content_height = self.font_size_h3 + 8  # Action标题行
            non_zero_items = {k: v for k, v in action.reward_breakdown.items() 
                            if k != 'total' and abs(v) > 0.01}
            if non_zero_items:
                card_content_height += len(non_zero_items) * (self.font_size_body + 6)
            card_height = card_content_height + card_padding * 2
            action_heights.append(card_height)
        
        # 计算4个action的最大高度（取前4个或最多4个的高度总和）
        max_actions_count = min(4, len(actions))
        if max_actions_count > 0:
            # 取最大的4个action的高度
            sorted_heights = sorted(action_heights, reverse=True)[:max_actions_count]
            # 计算总高度：标题 + 4个卡片高度 + 间距
            actions_title_height = self.font_size_h2 + 15  # 标题 + 下方间距
            actions_cards_height = sum(sorted_heights[:max_actions_count]) + (max_actions_count - 1) * card_spacing
            action_module_height = actions_title_height + actions_cards_height + 15  # 标题 + 卡片 + 底部padding
        else:
            # 如果没有actions，使用最小高度
            actions_title_height = self.font_size_h2 + 15
            action_module_height = actions_title_height + 15
        
        # ========== 计算窗口总高度 ==========
        top_padding = 20  # 顶部padding
        row_spacing = 15  # 顶部行和下方模块之间的间距
        bottom_padding = 15  # 底部padding
        
        # 窗口高度 = 顶部padding + 顶部行高度（month/player） + 间距 + action模块高度 + 底部padding
        hud_height = top_padding + top_row_height + row_spacing + action_module_height + bottom_padding
        
        # ========== 调整窗口宽度（缩短左侧宽度）==========
        left_col_width = 380  # 固定缩短左侧宽度（从之前的百分比改为固定值）
        right_top_width = 280  # 固定右侧宽度
        hud_width = 40 + left_col_width + 20 + right_top_width + 40  # 左边距 + 左侧宽度 + 间距 + 右侧宽度 + 右边距
        
        # HUD区域大小和位置（左下角）- 根据内容动态计算
        hud_x = 40
        hud_y = self.height - hud_height - 5
        
        # 主背景（半透明深色，圆角）
        main_bg_rounded = self.draw_rounded_rectangle_simple(
            hud_width, hud_height,
            fill=self.COLOR_BG_MAIN,
            outline=self.COLOR_DIVIDER,
            radius=8
        )
        if main_bg_rounded:
            img.paste(main_bg_rounded, (hud_x, hud_y), main_bg_rounded)
        else:
            # 降级：普通矩形
            main_bg = Image.new('RGBA', (hud_width, hud_height), self.COLOR_BG_MAIN)
            img.paste(main_bg, (hud_x, hud_y), main_bg)
            draw.rectangle(
                [hud_x, hud_y, hud_x + hud_width, hud_y + hud_height],
                outline=self.COLOR_DIVIDER,
                width=1
            )
        
        # ========== 顶部行：月份面板和Player面板对齐 ==========
        top_row_y = hud_y + top_padding
        
        # 月份面板（左上角）
        month_text = f"Month {month_num:02d}"
        month_panel_x = hud_x + 20
        month_panel_y = top_row_y  # 和player面板同一高度
        month_panel_w = left_col_width  # 和Monthly Actions一样宽
        month_panel_h = top_row_height  # 使用顶部行高度
        
        # 月份面板背景（圆角）
        month_panel_rounded = self.draw_rounded_rectangle_simple(
            month_panel_w, month_panel_h,
            fill=self.COLOR_BG_PANEL,
            outline=self.COLOR_DIVIDER,
            radius=6
        )
        if month_panel_rounded:
            img.paste(month_panel_rounded, (month_panel_x, month_panel_y), month_panel_rounded)
        else:
            # 降级：普通矩形
            month_panel = Image.new('RGBA', (month_panel_w, month_panel_height), self.COLOR_BG_PANEL)
            img.paste(month_panel, (month_panel_x, month_panel_y), month_panel)
            draw.rectangle(
                [month_panel_x, month_panel_y, month_panel_x + month_panel_w, month_panel_y + month_panel_h],
                outline=self.COLOR_DIVIDER,
                width=1
            )
        
        # 月份文字（使用H2字体，左侧对齐，垂直居中）
        month_text_x = month_panel_x + 15  # 左侧对齐，15px padding
        month_text_y = month_panel_y + (month_panel_h - self.font_size_h2) // 2  # 垂直居中
        draw.text((month_text_x, month_text_y), month_text, fill=self.COLOR_GRAY, font=self.font_h2)
        
        # ========== 主体Content区域（左侧Monthly Actions，右侧Episode Rewards）==========
        content_start_y = top_row_y + top_row_height + row_spacing
        content_height = action_module_height  # 使用action模块高度
        
        left_col_x = hud_x + 20
        
        # ========== 右上角：玩家分数区域（和month同一高度对齐）==========
        right_top_x = hud_x + left_col_width + 20
        right_top_y = top_row_y  # 和month面板同一高度
        right_top_width = 280  # 固定右侧宽度
        right_top_height = top_row_height  # 使用顶部行高度
        
        # 玩家分数面板背景（圆角，和month对齐）
        player_score_panel_rounded = self.draw_rounded_rectangle_simple(
            right_top_width, right_top_height,
            fill=self.COLOR_BG_PANEL,
            outline=self.COLOR_DIVIDER,
            radius=6
        )
        if player_score_panel_rounded:
            img.paste(player_score_panel_rounded, (right_top_x, right_top_y), player_score_panel_rounded)
        else:
            # 降级：普通矩形
            player_score_panel = Image.new('RGBA', (right_top_width, right_top_height), self.COLOR_BG_PANEL)
            img.paste(player_score_panel, (right_top_x, right_top_y), player_score_panel)
            draw.rectangle(
                [right_top_x, right_top_y, right_top_x + right_top_width, right_top_y + right_top_height],
                outline=self.COLOR_DIVIDER,
                width=1
            )
        
        # IND Player分数（使用橙色图标和文字）
        ind_label_y = right_top_y + 15
        player_icon = "👤"  # 统一的人形emoji
        ind_label_base = "IND Player"
        ind_color = self.COLOR_PLAYER_IND  # 橙色
        
        # 尝试绘制emoji，如果失败则用圆形图形
        text_x = right_top_x + 15
        icon_drawn = False
        try:
            # 尝试使用emoji字体绘制（使用橙色）
            draw.text((text_x, ind_label_y - 1), player_icon, fill=ind_color, font=self.font_emoji)
            icon_bbox = draw.textbbox((0, 0), player_icon, font=self.font_emoji)
            icon_w = icon_bbox[2] - icon_bbox[0]
            draw.text((text_x + icon_w + 5, ind_label_y), ind_label_base, 
                     fill=ind_color, font=self.font_h2)
            icon_drawn = True
            icon_width = icon_w
        except:
            # 如果emoji失败，使用圆形图形绘制（使用橙色）
            circle_radius = 8
            circle_center_y = ind_label_y + self.font_size_h2 // 2
            draw.ellipse(
                [text_x, circle_center_y - circle_radius, 
                 text_x + circle_radius * 2, circle_center_y + circle_radius],
                fill=ind_color,
                outline=ind_color
            )
            icon_drawn = True
            icon_width = circle_radius * 2
            draw.text((text_x + icon_width + 5, ind_label_y), ind_label_base, 
                     fill=ind_color, font=self.font_h2)
        
        # 图标已绘制，不需要在文本中重复
        
        ind_score_text = format_reward_value(ind_player_score)
        ind_score_color = self.COLOR_POSITIVE if ind_player_score >= 0 else self.COLOR_NEGATIVE
        # 计算IND Player标签宽度，调整分数位置
        label_bbox = draw.textbbox((0, 0), ind_label_base, font=self.font_h2)
        total_label_w = icon_width + 5 + (label_bbox[2] - label_bbox[0])
        ind_score_bbox = draw.textbbox((0, 0), ind_score_text, font=self.font_mono)
        ind_score_w = ind_score_bbox[2] - ind_score_bbox[0]
        ind_score_x = right_top_x + right_top_width - ind_score_w - 15
        ind_score_y = ind_label_y
        draw.text((ind_score_x, ind_score_y), ind_score_text, fill=ind_score_color, font=self.font_mono)
        
        # Council Player分数（使用紫色图标和文字）
        council_label_y = ind_label_y + self.font_size_h2 + 20
        council_label_base = "Council Player"
        council_color = self.COLOR_PLAYER_COUNCIL  # 紫色
        
        # 使用相同的图标（emoji或圆形），但使用紫色
        text_x = right_top_x + 15
        try:
            # 尝试使用emoji字体绘制（使用紫色）
            draw.text((text_x, council_label_y - 1), player_icon, fill=council_color, font=self.font_emoji)
            icon_bbox = draw.textbbox((0, 0), player_icon, font=self.font_emoji)
            icon_w = icon_bbox[2] - icon_bbox[0]
            draw.text((text_x + icon_w + 5, council_label_y), council_label_base, 
                     fill=council_color, font=self.font_h2)
            council_icon_width = icon_w
        except:
            # 如果emoji失败，使用圆形图形绘制（使用紫色）
            circle_radius = 8
            circle_center_y = council_label_y + self.font_size_h2 // 2
            draw.ellipse(
                [text_x, circle_center_y - circle_radius, 
                 text_x + circle_radius * 2, circle_center_y + circle_radius],
                fill=council_color,
                outline=council_color
            )
            council_icon_width = circle_radius * 2
            draw.text((text_x + council_icon_width + 5, council_label_y), council_label_base, 
                     fill=council_color, font=self.font_h2)
        
        council_score_text = format_reward_value(council_player_score)
        council_score_color = self.COLOR_POSITIVE if council_player_score >= 0 else self.COLOR_NEGATIVE
        # 计算Council Player标签宽度，调整分数位置
        council_label_bbox = draw.textbbox((0, 0), council_label_base, font=self.font_h2)
        council_total_label_w = council_icon_width + 5 + (council_label_bbox[2] - council_label_bbox[0])
        council_score_bbox = draw.textbbox((0, 0), council_score_text, font=self.font_mono)
        council_score_w = council_score_bbox[2] - council_score_bbox[0]
        council_score_x = right_top_x + right_top_width - council_score_w - 15
        council_score_y = council_label_y
        draw.text((council_score_x, council_score_y), council_score_text, fill=council_score_color, font=self.font_mono)
        
        # ========== 左侧：Monthly Actions 面板（固定高度，4个action最大高度）==========
        left_panel_height = action_module_height
        left_panel_bg_rounded = self.draw_rounded_rectangle_simple(
            left_col_width, left_panel_height,
            fill=self.COLOR_BG_PANEL,
            outline=self.COLOR_DIVIDER,
            radius=6
        )
        if left_panel_bg_rounded:
            img.paste(left_panel_bg_rounded, (left_col_x, content_start_y), left_panel_bg_rounded)
        else:
            # 降级：普通矩形
            left_panel_bg = Image.new('RGBA', (left_col_width, left_panel_height), self.COLOR_BG_PANEL)
            img.paste(left_panel_bg, (left_col_x, content_start_y), left_panel_bg)
            draw.rectangle(
                [left_col_x, content_start_y, left_col_x + left_col_width, content_start_y + left_panel_height],
                outline=self.COLOR_DIVIDER,
                width=1
            )
        
        # H2标题：Monthly Actions
        actions_title_y = content_start_y + 15
        draw.text((left_col_x + 15, actions_title_y), "Monthly Actions", 
                 fill=self.COLOR_GRAY, font=self.font_h2)
        
        # 卡片背景色（比面板背景略暗，形成卡片效果）
        CARD_BG = (15, 15, 15, 180)  # rgba(15,15,15,0.7) 略暗于面板背景
        CARD_BORDER = (255, 255, 255, 200)  # 白色边框，稍微透明
        card_padding = 12  # 卡片内边距
        card_spacing = 8  # 卡片之间的间距
        
        # 固定显示最多4个action，如果当月有超过4个则实现逐步滚动效果
        card_start_y = actions_title_y + self.font_size_h2 + 15
        max_actions_to_show = 4
        
        # 判断是否需要滚动：当月actions超过4个
        if month_actions_count > max_actions_to_show:
            # 如果当月actions超过4个，只在当月actions之间逐步滚动
            # 取当月的actions（actions列表的最后month_actions_count个）
            month_actions = actions[-month_actions_count:] if month_actions_count > 0 else actions
            
            # 逐步滚动效果：10帧从最早到最新逐步滚动
            # 计算可滚动的范围（从索引0到len(month_actions)-max_actions_to_show）
            max_start_idx = len(month_actions) - max_actions_to_show
            # 将frame_idx (0-9) 映射到起始索引 (0 到 max_start_idx)
            # 使用线性映射，使得帧0显示最早的，帧9显示最新的
            start_idx = int((frame_idx / 9.0) * max_start_idx) if max_start_idx > 0 else 0
            # 确保不超过范围
            start_idx = min(start_idx, max_start_idx)
            
            # 显示从start_idx开始的4个actions
            display_actions = month_actions[start_idx:start_idx + max_actions_to_show]
        else:
            # 如果当月不超过4个，显示所有累积的actions（最多4个）
            display_actions = actions[-max_actions_to_show:] if len(actions) > max_actions_to_show else actions
        
        y_offset = card_start_y
        
        for i, action in enumerate(display_actions):
            # 计算卡片高度（需要先知道内容高度）
            card_content_height = self.font_size_h3 + 8  # Action标题行
            
            # 计算分解项的高度
            non_zero_items = {k: v for k, v in action.reward_breakdown.items() 
                            if k != 'total' and abs(v) > 0.01}
            if non_zero_items:
                card_content_height += len(non_zero_items) * (self.font_size_body + 6)
            
            card_height = card_content_height + card_padding * 2
            card_y = y_offset
            card_x = left_col_x + 10
            card_w = left_col_width - 20
            
            # 绘制圆角卡片背景
            rounded_card = self.draw_rounded_rectangle_simple(
                card_w, card_height,
                fill=CARD_BG, 
                outline=CARD_BORDER, 
                radius=6
            )
            if rounded_card:
                img.paste(rounded_card, (card_x, card_y), rounded_card)
            else:
                # 降级方案：普通矩形
                card_bg = Image.new('RGBA', (card_w, card_height), CARD_BG)
                img.paste(card_bg, (card_x, card_y), card_bg)
                draw.rectangle(
                    [card_x, card_y, card_x + card_w, card_y + card_height],
                    outline=CARD_BORDER,
                    width=1
                )
            
            # 卡片内内容起始位置
            card_content_y = card_y + card_padding
            
            # Action ID和功能类型（H3，左对齐）
            emoji = get_function_emoji(action.function_type)
            action_text_start = f"Action {action.action_id} — "
            
            # 分别绘制文字和emoji（emoji需要特殊字体）
            text_x = left_col_x + 20
            text_y = card_content_y
            
            # 绘制Action文本
            draw.text((text_x, text_y), action_text_start, fill=self.COLOR_WHITE, font=self.font_h3)
            
            # 计算emoji位置（在文字后面）
            emoji_bbox = draw.textbbox((0, 0), action_text_start, font=self.font_h3)
            emoji_x = text_x + (emoji_bbox[2] - emoji_bbox[0])
            
            # 绘制emoji（尝试多种方法）
            if emoji:
                # 尝试使用emoji字体
                try:
                    draw.text((emoji_x, text_y - 2), emoji, fill=self.COLOR_WHITE, font=self.font_emoji)
                    # emoji后面的空格
                    emoji_bbox_draw = draw.textbbox((0, 0), emoji, font=self.font_emoji)
                    emoji_width = emoji_bbox_draw[2] - emoji_bbox_draw[0]
                    function_text_x = emoji_x + emoji_width + 5
                except:
                    # 如果emoji字体失败，尝试使用默认字体直接绘制Unicode
                    try:
                        # 尝试直接使用H3字体绘制（有些字体支持emoji）
                        draw.text((emoji_x, text_y - 1), emoji, fill=self.COLOR_WHITE, font=self.font_h3)
                        emoji_bbox_draw = draw.textbbox((0, 0), emoji, font=self.font_h3)
                        emoji_width = emoji_bbox_draw[2] - emoji_bbox_draw[0]
                        function_text_x = emoji_x + emoji_width + 5
                    except:
                        # 如果都失败，不使用emoji
                        function_text_x = emoji_x
            else:
                function_text_x = emoji_x
            
            # 绘制功能类型文本（使用功能颜色）
            func_color = get_function_color(action, self)
            draw.text((function_text_x, text_y), action.function_type, fill=func_color, font=self.font_h3)
            
            # 奖励值（右对齐，使用等宽字体）
            reward_text = format_reward_value(action.total)
            reward_color = self.COLOR_POSITIVE if action.total >= 0 else self.COLOR_NEGATIVE
            
            # 计算奖励值宽度
            reward_bbox = draw.textbbox((0, 0), reward_text, font=self.font_mono)
            reward_w = reward_bbox[2] - reward_bbox[0]
            reward_x = left_col_x + left_col_width - reward_w - 20
            
            # 绘制奖励值
            draw.text((reward_x, text_y), reward_text, fill=reward_color, font=self.font_mono)
            
            item_y = card_content_y + self.font_size_h3 + 8
            
            # 显示非零的分解项（Body，缩进显示）
            if non_zero_items:
                for key, value in non_zero_items.items():
                    item_label = f"{key}:"
                    item_text = format_reward_value(value)
                    item_color = self.COLOR_POSITIVE if value >= 0 else self.COLOR_NEGATIVE
                    
                    # 右对齐数值
                    item_value_bbox = draw.textbbox((0, 0), item_text, font=self.font_body)
                    item_value_w = item_value_bbox[2] - item_value_bbox[0]
                    item_value_x = left_col_x + left_col_width - item_value_w - 20
                    
                    draw.text((left_col_x + 30, item_y), item_label, fill=self.COLOR_GRAY, font=self.font_body)
                    draw.text((item_value_x, item_y), item_text, fill=item_color, font=self.font_body)
                    item_y += self.font_size_body + 6
            
            # 移动到下一个卡片位置
            y_offset += card_height + card_spacing
        
        # ========== 右下角：Episode Rewards 面板（和action模块同一高度对齐）==========
        right_bottom_width = right_top_width  # 与右上角同宽
        right_bottom_x = right_top_x
        right_bottom_y = content_start_y  # 和action模块同一高度
        right_bottom_height = action_module_height  # 和action模块同一高度
        
        # Episode Rewards面板背景（圆角，和action模块对齐）
        right_panel_bg_rounded = self.draw_rounded_rectangle_simple(
            right_bottom_width, right_bottom_height,
            fill=self.COLOR_BG_PANEL,
            outline=self.COLOR_DIVIDER,
            radius=6
        )
        if right_panel_bg_rounded:
            img.paste(right_panel_bg_rounded, (right_bottom_x, right_bottom_y), right_panel_bg_rounded)
        else:
            # 降级：普通矩形
            right_panel_bg = Image.new('RGBA', (right_bottom_width, right_bottom_height), self.COLOR_BG_PANEL)
            img.paste(right_panel_bg, (right_bottom_x, right_bottom_y), right_panel_bg)
            draw.rectangle(
                [right_bottom_x, right_bottom_y, right_bottom_x + right_bottom_width, right_bottom_y + right_bottom_height],
                outline=self.COLOR_DIVIDER,
                width=1
            )
        
        # H2标题：Episode Rewards
        rewards_title_y = right_bottom_y + 15
        draw.text((right_bottom_x + 15, rewards_title_y), "Episode Rewards", 
                 fill=self.COLOR_GRAY, font=self.font_h2)
        
        y_offset = rewards_title_y + self.font_size_h2 + 15
        
        if episode_rewards:
            # 显示所有奖励项（紧凑结构）
            reward_items = [
                ("Main Function", episode_rewards.main_function),
                ("Retail/Public", episode_rewards.retail_public),
                ("Office Continuous", episode_rewards.office_continuous, "Continuous Block Bonus"),
                ("Green", episode_rewards.green),
                ("Station Alignment", episode_rewards.station_alignment, "Station Alignment Bonus"),
            ]
            
            for item in reward_items:
                label = item[0]
                value = item[1]
                desc = item[2] if len(item) > 2 else None
                
                # 使用灰色显示零值，否则使用柔和绿/红
                if abs(value) < 0.01:
                    color = self.COLOR_ZERO
                else:
                    color = self.COLOR_POSITIVE if value >= 0 else self.COLOR_NEGATIVE
                
                # 标签（左对齐）
                draw.text((right_bottom_x + 15, y_offset), label + ":", fill=self.COLOR_WHITE, font=self.font_body)
                
                # 值（右对齐）
                value_text = format_reward_value(value)
                value_bbox = draw.textbbox((0, 0), value_text, font=self.font_body)
                value_w = value_bbox[2] - value_bbox[0]
                value_x = right_bottom_x + right_bottom_width - value_w - 15
                draw.text((value_x, y_offset), value_text, fill=color, font=self.font_body)
                
                # 描述（如果有，缩进显示）
                if desc:
                    y_offset += self.font_size_body + 4
                    draw.text((right_bottom_x + 25, y_offset), desc, fill=self.COLOR_GRAY, font=self.font_body)
                
                y_offset += self.font_size_body + 8
        else:
            # Episode未结束
            draw.text((right_bottom_x + 15, y_offset), "Episode not ended yet", 
                     fill=self.COLOR_GRAY, font=self.font_body)
        
        return img


def find_llm_output_directories(base_path: str = "llm_output") -> List[Tuple[str, str]]:
    """
    查找所有llm_actor_*目录及其时间戳
    
    Returns:
        List of (directory_path, timestamp) tuples
    """
    base = Path(base_path)
    if not base.exists():
        return []
    
    directories = []
    for item in base.iterdir():
        if item.is_dir() and item.name.startswith("llm_actor_"):
            timestamp = item.name.replace("llm_actor_", "")
            directories.append((str(item), timestamp))
    
    return directories


def process_llm_output_directory(dir_path: str, output_base: str = "hud_output", timestamp: str = None):
    """
    处理一个llm输出目录，生成HUD图像序列
    
    Args:
        dir_path: llm_actor_*目录路径，或直接包含奖励文件的目录
        output_base: 输出根目录
        timestamp: 输出目录的时间戳（如果为None，则从目录名提取或使用目录名）
    """
    dir_path_obj = Path(dir_path)
    if timestamp is None:
        if dir_path_obj.name.startswith("llm_actor_"):
            timestamp = dir_path_obj.name.replace("llm_actor_", "")
        else:
            # 对于非llm_actor_开头的目录，使用目录名作为timestamp
            timestamp = dir_path_obj.name
    
    # 创建输出目录
    output_dir = Path(output_base) / timestamp
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"Processing {dir_path} -> {output_dir}")
    
    # 查找所有rewards_month_XX.txt文件，按月份数字排序
    month_files = glob.glob(str(Path(dir_path) / "rewards_month_*.txt"))
    # 按月份数字排序，而不是字符串排序
    month_files = sorted(month_files, key=lambda x: int(re.search(r'rewards_month_(\d+)\.txt', x).group(1)))
    
    if not month_files:
        print(f"  No month files found in {dir_path}")
        return
    
    # 查找episode_end文件
    episode_end_file = Path(dir_path) / "rewards_episode_end.txt"
    episode_rewards = parse_episode_end_file(str(episode_end_file)) if episode_end_file.exists() else None
    
    # 累积的Actions和总分
    all_actions = []
    cumulative_total = 0.0
    
    # 初始化HUD生成器
    hud_gen = HUDGenerator()
    
    frame_number = 1
    
    # 处理每个月
    for month_file in month_files:
        # 提取月份编号
        month_match = re.search(r'rewards_month_(\d+)\.txt', month_file)
        if not month_match:
            continue
        
        month_num = int(month_match.group(1))
        print(f"  Processing Month {month_num:02d}...")
        
        # 解析当月Actions
        month_actions = parse_rewards_month_file(month_file)
        all_actions.extend(month_actions)
        
        # 累积总分
        month_total = sum(action.total for action in month_actions)
        cumulative_total += month_total
        
        # 如果是episode结束月份，加上episode奖励
        if episode_rewards and month_num == len(month_files):
            cumulative_total += episode_rewards.total
        
        # 生成10帧（1秒，10fps）
        for frame_idx in range(10):
            img = hud_gen.generate_hud_frame(
                total_score=cumulative_total,
                actions=all_actions,
                episode_rewards=episode_rewards if month_num == len(month_files) else None,
                month_num=month_num,
                frame_idx=frame_idx,
                month_actions_count=len(month_actions)
            )
            
            # 保存PNG
            frame_filename = output_dir / f"frame_{frame_number:06d}.png"
            img.save(frame_filename, 'PNG')
            frame_number += 1
    
    print(f"  Generated {frame_number - 1} frames")


def process_direct_directory(dir_path: str, output_base: str = "hud_output"):
    """
    处理直接包含奖励文件的目录（如my_inference_output）
    
    Args:
        dir_path: 包含奖励文件的目录路径
        output_base: 输出根目录
    """
    dir_path_obj = Path(dir_path)
    if not dir_path_obj.exists():
        print(f"Directory {dir_path} does not exist!")
        return
    
    # 使用目录名作为timestamp
    timestamp = dir_path_obj.name
    print(f"Processing direct directory {dir_path} -> {output_base}/{timestamp}")
    
    try:
        process_llm_output_directory(dir_path, output_base, timestamp)
    except Exception as e:
        print(f"Error processing {dir_path}: {e}")
        import traceback
        traceback.print_exc()


def main():
    """主函数"""
    # 查找所有llm输出目录
    llm_dirs = find_llm_output_directories()
    
    # 处理llm_output目录
    if llm_dirs:
        print(f"Found {len(llm_dirs)} llm_output directories")
        for dir_path, timestamp in llm_dirs:
            try:
                process_llm_output_directory(dir_path)
            except Exception as e:
                print(f"Error processing {dir_path}: {e}")
                import traceback
                traceback.print_exc()
    else:
        print("No llm_output directories found!")
    
    # 处理my_inference_output目录（如果存在）
    inference_output_dir = Path("my_inference_output")
    if inference_output_dir.exists() and inference_output_dir.is_dir():
        print(f"\nProcessing my_inference_output directory...")
        process_direct_directory("my_inference_output")
    else:
        print("\nmy_inference_output directory not found, skipping.")
    
    print("\nDone!")


if __name__ == "__main__":
    main()

