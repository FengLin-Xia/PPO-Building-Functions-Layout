# LLM Actor输出格式说明：与PPO逻辑一致

## 🎯 核心理解

**你的需求**：
- LLM Actor的输出与txt文件格式保持一致：`a(x,y,z)b`
- **坐标由环境提供**，和原有PPO逻辑一致
- LLM只需要选择功能ID（a）

## 🔍 z值是如何决定的？

### 环境自动决定z值（与PPO一致）

**PPO的逻辑**：
1. 环境自动选择slot（`current_selected_slot_id`）
2. Agent只选择功能ID（a）
3. 环境自动计算z值（基于slot的当前height）

**LLM的逻辑应该相同**：
1. 环境自动选择slot（`current_selected_slot_id`）
2. LLM只选择功能ID（a）
3. 环境自动提供：x, y, z, b

### z值计算过程

```
Step 1: 环境状态
  slot.height = 2  （已建2层：第1层和第2层）

Step 2: 计算下一个要建的楼层
  z_original = slot.height + 1 = 3  （要建第3层，1-based）

Step 3: 转换为txt格式
  z_txt = (z_original - 1) * 0.5
        = (3 - 1) * 0.5
        = 1.0
  
  或者直接：z_txt = slot.height * 0.5 = 2 * 0.5 = 1.0
```

### 完整示例

**当前状态**：
- Slot 3: height=2, x=122.3, y=74.8, b=339.2
- 下一个要建的楼层：z_txt = 2 * 0.5 = 1.0

**状态描述提供给LLM**：
```
状态: Slot 3(122.3,74.8): IND主功能, 高2/5, 已建[13,15], 本月1/10, 动作5/15
坐标: x=122.3, y=74.8, z=1.0, b=339.2
规则: 13/14底层; 15非底层; 16顶层; 17非底层对齐; 主功能>50%; 连续<3层
```

**LLM输出**：
```
15(122.3,74.8,1.0)339.2
```

**关键点**：
- ✅ x, y, b 由环境提供（slot的属性）
- ✅ z 由环境计算（基于slot.height）
- ✅ LLM只需要填入功能ID（15）

---

## 📋 实现方案

### 1. 状态描述中添加坐标信息

在`StateTranslator.translate()`中：
```python
# 计算txt格式的z值
slot = env.slot_pool.get_slot_by_id(slot_id)
z_txt = slot.height * 0.5  # 下一个要建的楼层z值（txt格式）

state_description = f"""
状态: Slot {slot_id}({slot.x:.1f},{slot.y:.1f}): {slot.main_type.value}主功能, 高{slot.height}/{slot.max_height}, 已建{built_floors}, 本月{env.current_month}/{env.env_1117.episode_months}, 动作{env.monthly_action_count}/{env.env_1117.monthly_action_budget}
坐标: x={slot.x:.1f}, y={slot.y:.1f}, z={z_txt:.1f}, b={slot.b:.1f}
规则: {rules}
"""
```

### 2. Prompt要求输出完整格式

```
输出格式: {功能ID}({x},{y},{z}){b}
示例: 15(122.3,74.8,1.0)339.2

当前信息:
{state_description}

输出动作（只输出a(x,y,z)b格式，不要其他文字）:
```

### 3. 解析和验证

```python
def parse_action_output(llm_output: str) -> Optional[int]:
    """
    解析LLM输出，提取功能ID
    
    Args:
        llm_output: LLM输出的文本，应该是 a(x,y,z)b 格式
    
    Returns:
        功能ID（a），如果解析失败返回None
    """
    # 提取 a(x,y,z)b 格式
    import re
    pattern = r'(\d+)\([^)]+\)[\d.]+'
    match = re.search(pattern, llm_output)
    
    if match:
        func_id = int(match.group(1))
        # 验证功能ID是否合法
        if 0 <= func_id <= 17:
            return func_id
    
    # 如果格式解析失败，尝试提取纯数字
    numbers = re.findall(r'\d+', llm_output)
    if numbers:
        func_id = int(numbers[0])
        if 0 <= func_id <= 17:
            return func_id
    
    return None
```

### 4. 执行流程

```
1. 环境状态 → StateTranslator
   ↓ 提供：x, y, z, b（环境自动计算）
2. 生成状态描述（包含坐标信息）
   ↓
3. Actor生成输出: "15(122.3,74.8,1.0)339.2"
   ↓ 解析提取功能ID: 15
4. 传递给环境执行（只传功能ID）
   ↓
5. 环境执行后，写入txt文件（格式由环境格式化）
```

---

## ✅ 总结

**核心逻辑**（与PPO一致）：
- ✅ 环境自动选择slot
- ✅ 环境自动提供坐标（x, y, z, b）
- ✅ LLM只选择功能ID（a）
- ✅ 输出格式与txt文件一致：`a(x,y,z)b`

**z值决定方式**：
- ✅ 完全由环境决定（基于slot.height）
- ✅ 计算公式：`z_txt = slot.height * 0.5`
- ✅ LLM只需要知道z值，不需要决定z值


