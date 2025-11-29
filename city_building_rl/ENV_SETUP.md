# 🐍 Conda虚拟环境使用指南

## 目录
- [1. 环境信息](#1-环境信息)
- [2. 激活虚拟环境](#2-激活虚拟环境)
- [3. 运行程序](#3-运行程序)
- [4. 安装/更新依赖](#4-安装更新依赖)
- [5. 常见问题](#5-常见问题)

---

## 1. 环境信息

### 环境名称
`city-marl`

### 环境路径
```
C:\Users\Fenglin\.conda\envs\city-marl
```

### Python版本
```
Python 3.10.18
```

### 已安装的主要包及版本

#### 核心依赖（本项目必需）
| 包名 | 版本 | 说明 |
|------|------|------|
| Python | 3.10.18 | Python解释器 |
| numpy | 1.26.4 | 数值计算库 |
| gymnasium | 0.29.1 | 强化学习环境库 |
| PyYAML | 6.0.2 | YAML配置文件解析 |

#### 强化学习相关
| 包名 | 版本 | 说明 |
|------|------|------|
| stable-baselines3 | 2.3.2 | 强化学习算法库 |
| pettingzoo | 1.24.3 | 多智能体环境库 |

#### 深度学习框架
| 包名 | 版本 | 说明 |
|------|------|------|
| torch | 2.5.1 | PyTorch深度学习框架 |
| torchaudio | 2.5.1 | PyTorch音频处理 |
| torchvision | 0.20.1 | PyTorch视觉处理 |

#### 数据处理与可视化
| 包名 | 版本 | 说明 |
|------|------|------|
| pandas | 2.3.1 | 数据分析库 |
| scipy | 1.15.3 | 科学计算库 |
| matplotlib | 3.9.1 | 绘图库 |
| opencv-python | 4.7.0 | 计算机视觉库 |
| PyQt5 | 5.15.9 | GUI框架 |

#### 其他工具
| 包名 | 版本 | 说明 |
|------|------|------|
| tensorboard | 2.20.0 | 训练可视化工具 |
| cloudpickle | 3.1.1 | 序列化库 |
| typing-extensions | 4.12.2 | 类型提示扩展 |

> 📝 **完整包列表**：查看 `requirements_city-marl.txt` 文件（仅主要依赖）或运行 `pip list` 查看全部

---

## 2. 激活虚拟环境

### 方法一：使用conda activate（推荐）

**前提条件**：需要先初始化conda for PowerShell

```powershell
# 首次使用需要初始化（只需执行一次）
conda init powershell

# 关闭并重新打开PowerShell后，激活环境
conda activate city-marl
```

**验证是否激活成功**：
```powershell
# 应该看到 (city-marl) 前缀
(city-marl) PS C:\Users\Fenglin> python --version
Python 3.10.18

# 检查Python路径
(city-marl) PS C:\Users\Fenglin> where python
C:\Users\Fenglin\.conda\envs\city-marl\python.exe
```

### 方法二：直接使用完整路径（无需激活）

如果conda未初始化，可以直接使用完整路径：

```powershell
# 使用完整路径运行Python
& "C:\Users\Fenglin\.conda\envs\city-marl\python.exe" --version

# 使用完整路径运行脚本
& "C:\Users\Fenglin\.conda\envs\city-marl\python.exe" city_building_rl\main_greedy_1117.py
```

---

## 3. 运行程序

### 步骤1：进入项目目录

```powershell
cd C:\Users\Fenglin\OneDrive\StudioV2\vacation\wip\fenglin\building_rl
```

### 步骤2：激活环境（如果使用方法一）

```powershell
conda activate city-marl
```

### 步骤3：运行程序

#### 运行1117版本贪婪基线
```powershell
python city_building_rl\main_greedy_1117.py
```

#### 运行原始版本示例
```powershell
python city_building_rl\main_example.py
```

### 完整命令示例（方法二：直接使用路径）

```powershell
cd C:\Users\Fenglin\OneDrive\StudioV2\vacation\wip\fenglin\building_rl
& "C:\Users\Fenglin\.conda\envs\city-marl\python.exe" city_building_rl\main_greedy_1117.py
```

---

## 4. 安装/更新依赖

### 查看已安装的包

```powershell
# 方法1：使用conda（如果已激活环境）
conda list

# 方法2：使用pip
python -m pip list

# 方法3：使用完整路径
& "C:\Users\Fenglin\.conda\envs\city-marl\python.exe" -m pip list
```

### 安装新包

```powershell
# 如果环境已激活
pip install 包名

# 或使用完整路径
& "C:\Users\Fenglin\.conda\envs\city-marl\python.exe" -m pip install 包名
```

### 从requirements文件安装

```powershell
# 如果环境已激活
pip install -r requirements_city-marl.txt

# 或使用完整路径
& "C:\Users\Fenglin\.conda\envs\city-marl\python.exe" -m pip install -r requirements_city-marl.txt
```

### 更新包

```powershell
# 更新特定包
pip install --upgrade 包名

# 更新所有包（谨慎使用）
pip list --outdated
```

### 导出当前环境配置

```powershell
# 导出pip requirements
python -m pip freeze > requirements_city-marl.txt

# 导出conda环境（包含系统级依赖）
conda env export > environment_city-marl.yml
```

---

## 5. 常见问题

### Q1: 提示 "conda: 无法识别为 cmdlet"

**原因**：conda未初始化或未添加到PATH

**解决方案**：
```powershell
# 初始化conda for PowerShell（只需一次）
& "C:\ProgramData\miniconda3\Scripts\conda.exe" init powershell

# 关闭并重新打开PowerShell
```

### Q2: 运行程序时提示 "ModuleNotFoundError"

**原因**：缺少依赖包

**解决方案**：
```powershell
# 确保在正确的环境中
conda activate city-marl

# 安装缺失的包
pip install 缺失的包名

# 或重新安装所有依赖
pip install -r requirements_city-marl.txt
```

### Q3: 中文输出乱码

**原因**：Windows控制台编码问题

**解决方案**：
```powershell
# 设置控制台编码为UTF-8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
chcp 65001

# 或在Python脚本开头添加
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
```

### Q4: 如何确认当前使用的Python环境？

```powershell
# 检查Python路径
where python
# 或
python -c "import sys; print(sys.executable)"

# 检查环境变量
$env:CONDA_DEFAULT_ENV
$env:CONDA_PREFIX
```

### Q5: 如何切换到其他conda环境？

```powershell
# 切换到base环境
conda activate base

# 切换到其他环境
conda activate 环境名

# 退出当前环境
conda deactivate
```

---

## 6. 快速参考

### 常用命令速查表

| 操作 | 命令 |
|------|------|
| 激活环境 | `conda activate city-marl` |
| 退出环境 | `conda deactivate` |
| 查看环境列表 | `conda env list` |
| 查看已安装包 | `conda list` 或 `pip list` |
| 安装包 | `pip install 包名` |
| 卸载包 | `pip uninstall 包名` |
| 运行程序 | `python city_building_rl\main_greedy_1117.py` |

### 环境路径速查

```
Conda安装路径: C:\ProgramData\miniconda3
环境路径: C:\Users\Fenglin\.conda\envs\city-marl
Python路径: C:\Users\Fenglin\.conda\envs\city-marl\python.exe
项目路径: C:\Users\Fenglin\OneDrive\StudioV2\vacation\wip\fenglin\building_rl
```

---

## 7. 最佳实践

1. **每次运行前确认环境**：使用 `where python` 确认使用的是正确的Python
2. **使用requirements文件**：定期导出环境配置，方便复现
3. **保持环境独立**：不同项目使用不同的conda环境
4. **定期更新**：定期检查并更新包版本（注意兼容性）

---

## 8. 相关文件

- `requirements_city-marl.txt` - pip requirements文件
- `environment_city-marl.yml` - conda环境配置文件（可选）
- `city_building_rl/config/config.yaml` - 项目配置文件

---

**最后更新**：2025-11-16

