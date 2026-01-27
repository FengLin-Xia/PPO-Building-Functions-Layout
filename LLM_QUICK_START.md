# LLM Actor-Reflection 快速开始指南

## 📋 运行前检查清单

### ✅ 前置条件

1. **New-API服务已部署并运行**
   - 如果没有，参考 `NEW_API_SETUP_GUIDE.md`
   - 服务地址：`http://localhost:3000`（默认）

2. **New-API中已配置模型渠道**
   - 在New-API管理界面添加你的模型（如OpenAI）
   - 输入你的真实API Key

3. **已创建New-API的API Key**
   - 在New-API管理界面创建令牌
   - 复制生成的Key（这个就是你要提供的密钥）

### ✅ 安装依赖

确保已安装 `requests` 库：

```bash
pip install requests
```

其他依赖（numpy等）应该已经安装了。

---

## 🚀 三种运行方式

### 方式1: 命令行参数（推荐）

直接提供密钥作为命令行参数：

```bash
python inference_llm.py \
    --llm-api-url http://localhost:3000/v1 \
    --llm-api-key sk-your-newapi-key-here \
    --model gpt-3.5-turbo \
    --seed 42
```

**参数说明：**
- `--llm-api-key`: **你的New-API Key**（必须）
- `--llm-api-url`: New-API服务地址（默认：http://localhost:3000/v1）
- `--model`: 模型名称（默认：gpt-3.5-turbo）
- `--seed`: 随机种子（可选）

### 方式2: 环境变量

设置环境变量，然后运行：

```bash
# Windows (PowerShell)
$env:NEW_API_KEY="sk-your-newapi-key-here"
$env:NEW_API_BASE_URL="http://localhost:3000/v1"

# Windows (CMD)
set NEW_API_KEY=sk-your-newapi-key-here
set NEW_API_BASE_URL=http://localhost:3000/v1

# Linux/Mac
export NEW_API_KEY="sk-your-newapi-key-here"
export NEW_API_BASE_URL="http://localhost:3000/v1"

# 然后运行（不需要再指定密钥）
python inference_llm.py --model gpt-3.5-turbo --seed 42
```

### 方式3: .env 文件（需要python-dotenv）

创建 `.env` 文件：

```env
NEW_API_KEY=sk-your-newapi-key-here
NEW_API_BASE_URL=http://localhost:3000/v1
```

然后运行：

```bash
python inference_llm.py --model gpt-3.5-turbo --seed 42
```

---

## 🎯 最简单的运行方式

**如果你已经部署了New-API并创建了Key，只需要：**

```bash
python inference_llm.py --llm-api-key sk-your-key-here
```

其他参数都有默认值：
- API地址：`http://localhost:3000/v1`
- 模型：`gpt-3.5-turbo`
- 其他参数可选

---

## 📝 完整参数列表

```bash
python inference_llm.py \
    --llm-api-url http://localhost:3000/v1 \    # New-API服务地址
    --llm-api-key sk-xxxxx... \                 # New-API的API Key（必须）
    --model gpt-3.5-turbo \                      # 模型名称
    --temperature 0.1 \                          # 温度参数（0-1）
    --max-tokens 10 \                            # 最大输出token数
    --seed 42 \                                  # 随机种子
    --config city_building_rl/config/config.yaml \  # 环境配置文件
    --output-dir llm_output/my_run \            # 输出目录（可选）
    --no-reflection                              # 禁用reflection（只用Actor）
```

---

## 🔍 如何获取New-API Key？

1. **启动New-API服务**
   ```bash
   docker run --name new-api -d --restart always \
     -p 3000:3000 \
     -v ./newapi_data:/data \
     calciumion/new-api:latest
   ```

2. **访问管理界面**
   - 打开浏览器：`http://localhost:3000`
   - 登录（默认：root/123456）

3. **添加模型渠道**
   - 点击"渠道管理" → "新增渠道"
   - 选择模型类型（如OpenAI GPTs）
   - 输入你的真实API Key
   - 保存

4. **创建API Key**
   - 点击"令牌管理" → "新增令牌"
   - 设置名称
   - 复制生成的Key（**这就是你要提供的密钥**）

---

## ⚠️ 常见问题

### Q1: 只需要密钥就可以吗？

**A:** 几乎是的！但需要确保：

1. ✅ New-API服务正在运行
2. ✅ New-API中已经配置了模型渠道（添加了真实的OpenAI Key等）
3. ✅ 已经创建了New-API的API Key（这个就是你要提供的密钥）
4. ✅ 安装了 `requests` 库

### Q2: 密钥是什么格式？

**A:** New-API生成的Key格式类似：`sk-xxxxx...`（通常以`sk-`开头）

### Q3: 如何验证配置是否正确？

**A:** 运行测试：

```bash
python inference_llm.py \
    --llm-api-key sk-your-key-here \
    --seed 42
```

如果看到"Starting LLM Actor-Reflection inference..."说明配置正确。

### Q4: 如何禁用Reflection？

**A:** 添加 `--no-reflection` 参数：

```bash
python inference_llm.py \
    --llm-api-key sk-your-key-here \
    --no-reflection
```

这样只会使用Actor，不使用Reflector，速度更快但质量可能稍低。

---

## 📊 运行示例

```bash
# 最简单的运行方式
python inference_llm.py --llm-api-key sk-xxxxx...

# 指定模型和种子
python inference_llm.py \
    --llm-api-key sk-xxxxx... \
    --model gpt-3.5-turbo \
    --seed 42

# 禁用reflection（更快）
python inference_llm.py \
    --llm-api-key sk-xxxxx... \
    --no-reflection

# 自定义输出目录
python inference_llm.py \
    --llm-api-key sk-xxxxx... \
    --output-dir llm_output/my_experiment
```

---

## ✅ 总结

**最简流程：**

1. ✅ 部署New-API（如果还没有）
2. ✅ 在New-API中添加模型渠道
3. ✅ 创建New-API的API Key
4. ✅ 运行：`python inference_llm.py --llm-api-key sk-your-key-here`

**就这么简单！** 🎉



