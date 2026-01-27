# 问题分析报告

## 问题1：IND和EDU被识别为office

### 分析

从测试脚本结果看，提取逻辑本身是正确的：
- `MainFunction(IND)` -> `main_type=IND` -> `function_type=IND` ✓

但用户反馈显示实际运行时IND被识别为office。可能的原因：

#### 假设A：奖励分解项解析干扰
**可能性：高**

在解析Reward Breakdown时：
```python
breakdown_lines = re.findall(r'(\w+(?:\s+\([^)]+\))?)\s*:\s*\+?\s*([+-]?\d+\.\d+)', reward_block)
```

这个正则会匹配所有奖励项，包括：
- `office : + 0.00`

如果后续有任何逻辑基于reward_breakdown的键来判断功能类型，可能会误判。

#### 假设B：显示逻辑问题
**可能性：中**

可能功能类型提取是正确的，但在显示时：
- 从reward_breakdown中查找某个key
- 或者有其他地方覆盖了function_type

#### 假设C：main_type提取失败
**可能性：低**

如果main_type提取失败（返回"Unknown"），然后fallback到extract_function_type，而action_desc可能在某些情况下包含"office"字样。

### 需要检查的点

1. **main_type是否正确提取**：验证MainType字段是否都能正确提取
2. **reward_breakdown解析**：检查是否意外修改了function_type
3. **显示代码**：检查显示功能类型的代码逻辑

### 解决方案建议

**方案1：加强MainType验证**
- 确保main_type不为空或"Unknown"时才使用
- 添加调试日志输出实际的function_type值

**方案2：从reward_breakdown反推功能类型**
- 检查哪个奖励项有非零值
- `main_function`有值 -> 使用MainType
- `retail_public`有值 -> Retail
- `office`有值 -> Office
- 但这种方法需要所有奖励项都是0的情况处理

**方案3：双重验证机制**
- 同时从action_desc和MainType提取
- 如果两者不一致，优先使用MainType
- 添加警告日志

## 问题2：Emoji颜色

### 需求
不同建筑类型使用不同颜色的emoji图标。

### 当前实现
- Emoji目前使用统一的白色
- 需要根据功能类型设置不同颜色

### 颜色方案建议

参考系统架构，主功能类型：
- **IND（工业）**：橙红色/暖色系 `#FF6B35` 或 `#FF8C42`
- **EDU（教育）**：蓝色系 `#4A90E2` 或 `#5B9BD5`
- **RES（居住）**：绿色系 `#6BCB77` 或 `#7BE07B`
- **RND（研发）**：紫色系 `#9B59B6` 或 `#A569BD`

层功能类型：
- **Retail**：金色/暖黄 `#FFD700` 或 `#FFA500`
- **Public Space**：浅蓝色 `#87CEEB`
- **Office**：深蓝色 `#2E86AB`
- **Green**：绿色 `#7BE07B`（已有）
- **Station**：红色/橙红色 `#FF4444` 或 `#FF6B35`

### 实现方案

1. **定义颜色映射表**
```python
FUNCTION_COLORS = {
    "IND": (255, 107, 53, 255),  # #FF6B35
    "EDU": (74, 144, 226, 255),  # #4A90E2
    "RES": (107, 203, 119, 255),  # #6BCB77
    "RND": (155, 89, 182, 255),  # #9B59B6
    "Retail": (255, 215, 0, 255),  # #FFD700
    "Public Space": (135, 206, 235, 255),  # #87CEEB
    "Office": (46, 134, 171, 255),  # #2E86AB
    "Green": (123, 224, 123, 255),  # #7BE07B
    "Station": (255, 68, 68, 255),  # #FF4444
}
```

2. **在绘制emoji时使用对应颜色**
- 获取function_type
- 查找对应的颜色
- 使用该颜色绘制emoji

3. **文本仍使用白色**
- 保持文本颜色为白色
- 只有emoji使用彩色






