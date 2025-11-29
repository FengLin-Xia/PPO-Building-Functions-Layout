# 测试文件汇总

**更新日期**: 2025-11-18  
**位置**: `tests/` 目录

> **注意**: 所有测试文件已移动到 `tests/` 目录。运行测试时，请从项目根目录执行：
> ```bash
> python tests/test_xxx.py
> ```

---

## 📋 测试文件列表

### 根目录测试文件

#### 1. `test_system.py`
**用途**: 系统级测试  
**功能**:
- 测试所有模块导入
- 测试环境创建和基本功能
- 系统完整性检查

**位置**: 项目根目录

---

#### 2. `test_output.py`
**用途**: 测试月度动作输出功能  
**功能**:
- 测试 `BuildingEnv1117` 的动作输出功能
- 验证输出文件格式
- 检查输出目录创建

**位置**: 项目根目录

---

#### 3. `test_full_output.py`
**用途**: 测试完整episode的月度动作输出  
**功能**:
- 运行完整episode
- 验证所有月份的文件都能正常输出
- 检查文件完整性

**位置**: 项目根目录

---

#### 4. `test_z_continuity.py`
**用途**: 测试z值连续性  
**功能**:
- 检查是否会出现"空中楼阁"问题
- 验证z值是否从1开始
- 检查z值是否连续

**位置**: 项目根目录

---

#### 5. `test_slot_distance.py`
**用途**: 测试槽位距离计算功能  
**功能**:
- 测试 `SlotDistanceCalculator` 的各种距离计算方法
- 测试空间查询功能（找邻居、找特定功能等）
- 验证距离计算的正确性

**位置**: 项目根目录

---

### 检查脚本

#### 6. `check_first_build.py`
**用途**: 检查每个slot第一次建造时z值是否从1开始  
**功能**:
- 记录每个slot第一次建造的z值
- 验证z值连续性规则

**位置**: 项目根目录

---

#### 7. `check_output_files.py`
**用途**: 检查输出文件完整性  
**功能**:
- 检查所有月份文件是否都已生成
- 检查文件格式是否正确
- 识别缺失或多余的月份文件

**位置**: 项目根目录

---

### 模块内测试文件

#### 8. `city_building_rl/test_rewards.py`
**用途**: 测试奖励系统  
**功能**:
- 测试步骤奖励（step rewards）
- 测试episode结束奖励
- 测试各种奖励规则（零售、办公、绿地、车站、主功能比例等）

**位置**: `city_building_rl/` 目录

---

#### 9. `city_building_rl/test_slot_loader.py`
**用途**: 测试Slot数据加载器  
**功能**:
- 测试解析单行数据
- 测试从文件加载slot数据
- 测试配置自动检测功能

**位置**: `city_building_rl/` 目录

---

## 📊 测试文件分类

### 按测试类型分类

| 类型 | 文件 | 说明 |
|------|------|------|
| **系统测试** | `test_system.py` | 系统级完整性测试 |
| **功能测试** | `test_output.py`, `test_full_output.py` | 测试特定功能 |
| **数据测试** | `test_slot_loader.py` | 测试数据加载 |
| **逻辑测试** | `test_rewards.py`, `test_z_continuity.py` | 测试业务逻辑 |
| **工具测试** | `test_slot_distance.py` | 测试工具类 |
| **检查脚本** | `check_first_build.py`, `check_output_files.py` | 验证和检查 |

### 按测试对象分类

| 测试对象 | 文件 |
|---------|------|
| **环境** | `test_system.py`, `test_output.py`, `test_full_output.py` |
| **Slot系统** | `test_slot_loader.py`, `test_z_continuity.py`, `check_first_build.py` |
| **奖励系统** | `test_rewards.py` |
| **距离工具** | `test_slot_distance.py` |
| **输出系统** | `test_output.py`, `test_full_output.py`, `check_output_files.py` |

---

## 🔍 测试覆盖范围

### ✅ 已覆盖

- [x] 模块导入
- [x] 环境创建和基本功能
- [x] 动作输出功能
- [x] 数据加载功能
- [x] 奖励计算
- [x] z值连续性
- [x] 距离计算工具
- [x] 输出文件完整性

### ❌ 未覆盖（可能需要）

- [ ] PPO训练流程测试
- [ ] 推理脚本测试
- [ ] 配置加载测试
- [ ] 动作执行器测试
- [ ] 完整训练-推理流程测试
- [ ] 性能测试
- [ ] 边界条件测试

---

## 💡 建议

### 1. 创建测试套件

可以创建一个统一的测试运行脚本：

```python
# run_tests.py
import subprocess
import sys

tests = [
    "test_system.py",
    "test_output.py",
    "test_full_output.py",
    "test_z_continuity.py",
    "test_slot_distance.py",
    "city_building_rl/test_rewards.py",
    "city_building_rl/test_slot_loader.py",
]

for test in tests:
    print(f"\n运行 {test}...")
    result = subprocess.run([sys.executable, test])
    if result.returncode != 0:
        print(f"❌ {test} 失败")
    else:
        print(f"✅ {test} 通过")
```

### 2. 添加单元测试框架

考虑使用 `pytest` 或 `unittest` 框架，提供更好的测试组织和报告。

### 3. 添加集成测试

创建端到端的集成测试，验证完整的训练-推理流程。

---

## 📝 运行测试

### 单独运行

```bash
# 系统测试
python test_system.py

# 输出测试
python test_output.py

# 完整输出测试
python test_full_output.py

# z值连续性测试
python test_z_continuity.py

# 距离计算测试
python test_slot_distance.py

# 奖励系统测试
python city_building_rl/test_rewards.py

# 数据加载测试
python city_building_rl/test_slot_loader.py
```

### 检查脚本

```bash
# 检查首次建造
python check_first_build.py

# 检查输出文件
python check_output_files.py
```

---

**文档版本**: 1.0  
**最后更新**: 2025-11-18

