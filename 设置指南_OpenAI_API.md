# OpenAI API 设置指南

## 📋 你需要设置的

只需要 **一个东西**：**OpenAI API Key**

---

## 🔑 第一步：获取 OpenAI API Key

### 1. 注册/登录 OpenAI 账号

1. 访问：https://platform.openai.com/
2. 如果没有账号，点击 "Sign up" 注册
3. 如果有账号，直接登录

### 2. 创建 API Key

1. 登录后，点击右上角的头像
2. 选择 **"View API keys"** 或 **"API keys"**
3. 点击 **"Create new secret key"** 按钮
4. 输入一个名称（如 "Building RL"）
5. **复制生成的 API Key**（格式：`sk-...`）
   - ⚠️ **重要**：这个 Key 只显示一次！请立即复制保存

### 3. 充值账号（如果需要）

- 访问：https://platform.openai.com/account/billing
- 添加支付方式并充值
- 建议先充值少量金额测试

---

## 💻 第二步：设置环境变量（Windows）

### 方法 1: PowerShell（临时设置，关闭窗口后失效）

打开 **PowerShell**，运行：

```powershell
$env:OPENAI_API_KEY="sk-your-openai-key-here"
```

把 `sk-your-openai-key-here` 替换成你刚才复制的 API Key。

### 方法 2: PowerShell（永久设置）

1. 打开 **PowerShell**（以管理员身份运行）
2. 运行以下命令设置用户级环境变量：

```powershell
[Environment]::SetEnvironmentVariable("OPENAI_API_KEY", "sk-your-openai-key-here", "User")
```

3. 关闭并重新打开 PowerShell，环境变量才会生效

### 方法 3: 图形界面设置（推荐，最简单）

1. 按 `Win + R`，输入 `sysdm.cpl`，回车
2. 点击 **"高级"** 标签
3. 点击 **"环境变量"** 按钮
4. 在 **"用户变量"** 部分，点击 **"新建"**
5. 变量名：`OPENAI_API_KEY`
6. 变量值：`sk-your-openai-key-here`（你的 API Key）
7. 点击 **"确定"** 保存
8. **重新打开 PowerShell 或命令提示符**，环境变量才会生效

---

## ✅ 第三步：验证设置

### 验证环境变量是否设置成功

在 PowerShell 中运行：

```powershell
echo $env:OPENAI_API_KEY
```

如果显示你的 API Key（`sk-...`），说明设置成功！

### 或者创建一个测试脚本

创建文件 `test_openai_setup.py`：

```python
import os

api_key = os.getenv("OPENAI_API_KEY")
if api_key:
    print(f"✅ API Key 已设置: {api_key[:10]}...")
    print("✅ 可以运行 inference_llm.py 了！")
else:
    print("❌ API Key 未设置！")
    print("请先设置环境变量 OPENAI_API_KEY")
```

运行：
```powershell
python test_openai_setup.py
```

---

## 🚀 第四步：运行代码

### 最简单的运行方式

```powershell
python inference_llm.py
```

如果环境变量设置正确，代码会自动使用 OpenAI API！

### 或者直接传参数（不设置环境变量）

```powershell
python inference_llm.py --llm-api-key sk-your-openai-key-here
```

---

## ⚙️ 其他可选设置

### 1. 修改模型

默认使用 `gpt-3.5-turbo`，如果你想用其他模型：

```powershell
python inference_llm.py --model gpt-4
```

### 2. 指定配置文件

```powershell
python inference_llm.py --config path/to/config.yaml
```

### 3. 指定输出目录

```powershell
python inference_llm.py --output-dir my_output_folder
```

### 4. 设置随机种子（可复现）

```powershell
python inference_llm.py --seed 42
```

### 5. 关闭 Reflection（更快，但质量可能略低）

```powershell
python inference_llm.py --no-reflection
```

---

## 📊 完整的运行示例

### 基础运行（使用环境变量）

```powershell
# 1. 设置环境变量（只需一次）
$env:OPENAI_API_KEY="sk-your-openai-key-here"

# 2. 运行推理
python inference_llm.py
```

### 完整参数运行

```powershell
python inference_llm.py \
    --llm-api-key sk-your-openai-key-here \
    --model gpt-3.5-turbo \
    --seed 42 \
    --output-dir llm_output/test_run
```

---

## 🐛 常见问题

### Q1: 提示 "OpenAI API Key is required"

**原因**：环境变量未设置或设置不正确

**解决**：
1. 检查环境变量是否设置：`echo $env:OPENAI_API_KEY`
2. 如果没有显示，重新设置环境变量
3. 或者直接用 `--llm-api-key` 参数

---

### Q2: 提示 "401 Unauthorized"

**原因**：API Key 无效或账号余额不足

**解决**：
1. 检查 API Key 是否正确复制（应该以 `sk-` 开头）
2. 登录 OpenAI 平台检查账号余额
3. 确认 API Key 是否有使用权限

---

### Q3: 提示 "Rate limit exceeded"

**原因**：API 调用频率过高

**解决**：
1. 等待一段时间后重试
2. 升级 OpenAI 账号等级
3. 添加延迟（需要修改代码）

---

### Q4: 环境变量设置了但代码还是找不到

**原因**：环境变量设置后没有重新打开终端

**解决**：
1. 关闭当前的 PowerShell/命令提示符
2. 重新打开新的 PowerShell/命令提示符
3. 或者直接使用 `--llm-api-key` 参数（无需设置环境变量）

---

## 📝 设置检查清单

- [ ] ✅ 已注册/登录 OpenAI 账号
- [ ] ✅ 已创建 API Key 并复制保存
- [ ] ✅ 已设置环境变量 `OPENAI_API_KEY`（或使用 `--llm-api-key` 参数）
- [ ] ✅ 已验证环境变量设置成功
- [ ] ✅ 已测试运行 `python inference_llm.py`

---

## 💡 推荐设置方式

### 推荐：图形界面设置（永久）

1. 通过系统环境变量设置（方法 3）
2. 设置一次，永久有效
3. 无需每次打开终端都重新设置

### 或者：直接用命令行参数（临时）

如果不想设置环境变量，每次运行直接传参数：

```powershell
python inference_llm.py --llm-api-key sk-your-openai-key-here
```

---

## 🎯 快速开始

**最快的方式**（不设置环境变量）：

```powershell
python inference_llm.py --llm-api-key sk-你的API-Key
```

**最方便的方式**（设置环境变量一次）：

1. 通过图形界面设置环境变量（见上面的方法 3）
2. 重新打开 PowerShell
3. 直接运行：`python inference_llm.py`

---

**最后更新**: 2025-12-05

