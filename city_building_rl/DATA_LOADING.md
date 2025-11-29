# 📁 数据加载功能说明

## 概述

系统现在支持从外部文件加载slot数据，而不是随机生成。文件格式为：`a(x,y,z)b`，其中：
- `a`: 主功能ID (0-11)
- `(x, y, z)`: 坐标
- `b`: 当前不使用

## 文件格式

### 文件命名
- 格式：`export_month_MM.txt`，其中 `MM` 是月份（01-12）
- 示例：`export_month_01.txt`, `export_month_02.txt`, ...

### 文件内容格式
```
a(x,y,z)b, a(x,y,z)b, ...
```

**示例**：
```
5(120.5,75.8,0)106.4, 4(126.5,77.5,0)106.4, 5(119.1,80.9,0)106.4
```

**说明**：
- 每行可以包含多个slot，用逗号分隔
- 支持多行（每行都会被解析）
- 以 `#` 开头的行会被忽略（注释）
- 空行会被忽略

### 主功能ID映射

| ID范围 | 主功能类型 | 说明 |
|--------|-----------|------|
| 0-2 | EDU | 教育 |
| 3-5 | IND | 工业 |
| 6-8 | RES | 居住 |
| 9-11 | RND | 研发 |

## 使用方法

### 1. 准备数据文件

在数据目录中创建月度文件，例如：
```
data/
  export_month_01.txt
  export_month_02.txt
  export_month_03.txt
  ...
```

### 2. 运行程序

#### 使用命令行参数
```bash
python city_building_rl/main_greedy_1117.py --data-dir city_building_rl/data
```

#### 在代码中使用
```python
from city_building_rl.greedy.greedy_baseline import GreedyBaseline
from city_building_rl.config.loader import load_config

config = load_config()
greedy = GreedyBaseline(config, seed=42, data_dir="city_building_rl/data")
```

### 3. 文件加载逻辑

- **如果文件存在**：从文件加载对应月份的slot数据
- **如果文件不存在**：随机生成slot（使用配置中的 `slots_per_month`）
- **混合模式**：可以部分月份有文件，部分月份随机生成

## 示例

### 示例1：完整文件加载

**文件：`data/export_month_01.txt`**
```
5(120.5,75.8,0)106.4, 4(126.5,77.5,0)106.4, 5(119.1,80.9,0)106.4
```

**运行结果**：
- 第1个月：加载3个slot（主功能ID=5, 4, 5）
- 第2-12个月：如果没有对应文件，随机生成

### 示例2：多行文件

**文件：`data/export_month_02.txt`**
```
# 这是注释
5(120.5,75.8,0)106.4, 4(126.5,77.5,0)106.4
5(119.1,80.9,0)106.4, 3(125.0,78.0,0)106.4
```

**运行结果**：
- 第2个月：加载4个slot

### 示例3：部分月份有文件

**文件结构**：
```
data/
  export_month_01.txt  # 存在
  export_month_03.txt  # 存在
  # export_month_02.txt 不存在
```

**运行结果**：
- 第1个月：从文件加载
- 第2个月：随机生成
- 第3个月：从文件加载
- 第4-12个月：随机生成

## Slot坐标信息

从文件加载的slot会保留坐标信息：
- `x`, `y`, `z`: 从文件中读取的坐标值
- 这些坐标可以用于：
  - 可视化
  - 空间相关的奖励计算（未来扩展）
  - 距离计算（未来扩展）

## 代码实现

### 核心类

1. **`SlotDataLoader`** (`core/slot_loader.py`)
   - 解析文件格式
   - 创建Slot对象

2. **`SlotPool`** (`core/slot_pool.py`)
   - 管理slot候选池
   - 支持从文件加载或随机生成

3. **`Slot`** (`core/slot.py`)
   - 新增 `x`, `y`, `z` 属性存储坐标

### 关键方法

```python
# 解析单行数据
loader.parse_slot_line("5(120.5,75.8,0)106.4, 4(126.5,77.5,0)106.4")

# 加载月度文件
loader.load_month_file("export_month_01.txt")

# 创建Slot对象
loader.create_slot_from_data(slot_id=0, main_func_id=5, x=120.5, y=75.8, z=0.0)
```

## 测试

运行测试脚本：
```bash
python city_building_rl/test_slot_loader.py
```

## 注意事项

1. **文件路径**：使用相对路径或绝对路径都可以
2. **文件编码**：默认使用UTF-8编码
3. **错误处理**：如果文件格式错误，会抛出异常
4. **主功能ID验证**：如果主功能ID不在0-11范围内，会抛出异常
5. **坐标值**：坐标值可以是任意浮点数，系统不做限制

## 未来扩展

- [ ] 支持更多文件格式（JSON, CSV等）
- [ ] 支持批量加载所有月份
- [ ] 支持坐标验证和约束
- [ ] 支持从数据库加载
- [ ] 支持动态文件更新

---

**最后更新**：2025-11-16

