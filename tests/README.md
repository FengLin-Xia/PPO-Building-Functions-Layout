# 测试目录

本目录包含所有测试脚本和检查工具。

## 📁 文件列表

### 测试脚本

- `test_system.py` - 系统级测试
- `test_output.py` - 月度动作输出测试
- `test_full_output.py` - 完整episode输出测试
- `test_z_continuity.py` - z值连续性测试
- `test_slot_distance.py` - 距离计算工具测试
- `test_rewards.py` - 奖励系统测试
- `test_slot_loader.py` - 数据加载器测试

### 检查脚本

- `check_first_build.py` - 检查首次建造z值
- `check_output_files.py` - 检查输出文件完整性

### 文档

- `TEST_FILES_SUMMARY.md` - 测试文件详细说明

## 🚀 运行测试

从项目根目录运行：

```bash
# 系统测试
python tests/test_system.py

# 输出测试
python tests/test_output.py

# 完整输出测试
python tests/test_full_output.py

# z值连续性测试
python tests/test_z_continuity.py

# 距离计算测试
python tests/test_slot_distance.py

# 奖励系统测试
python tests/test_rewards.py

# 数据加载测试
python tests/test_slot_loader.py
```

## 🔍 检查脚本

```bash
# 检查首次建造
python tests/check_first_build.py

# 检查输出文件
python tests/check_output_files.py
```

## 📝 注意事项

- 所有测试脚本已更新路径引用，指向项目根目录
- 测试脚本会自动添加项目根目录到 `sys.path`
- 确保从项目根目录运行测试脚本

