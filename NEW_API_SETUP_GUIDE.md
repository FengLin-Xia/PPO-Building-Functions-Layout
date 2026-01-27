# New-API 接入配置指南

## 📋 概述

New-API 是一个 AI 模型聚合管理中转分发系统，可以统一管理多个 LLM 模型，并提供一个统一的 OpenAI 格式接口。

## 🏗️ 架构说明

```
你的代码 (LLM Actor-Reflection)
    ↓
    HTTP请求 (OpenAI格式)
    ↓
New-API服务 (本地或远程, 端口3000)
    ↓
    API Key验证
    ↓
    负载均衡/重试
    ↓
实际模型API (OpenAI/Claude/Gemini/自定义)
```

**关键点：**
- 你的代码只需要按照 OpenAI 格式调用 New-API
- New-API 负责转发到实际的模型 API
- 你可以在 New-API 管理界面中轻松切换模型、查看使用情况等

---

## 🚀 第一步：部署 New-API 服务

### 方案1: Docker Compose（推荐）

1. **克隆项目**
```bash
git clone https://github.com/QuantumNous/new-api.git
cd new-api
```

2. **编辑配置**（可选）
```bash
nano docker-compose.yml
```

3. **启动服务**
```bash
docker-compose up -d
```

4. **访问管理界面**
- 打开浏览器访问: `http://localhost:3000`
- 默认管理员账号:
  - 用户名: `root`
  - 密码: `123456` (首次登录后会要求修改)

### 方案2: Docker 命令（简单）

**使用 SQLite（最简单，适合个人使用）:**
```bash
docker run --name new-api -d --restart always \
  -p 3000:3000 \
  -e TZ=Asia/Shanghai \
  -v ./data:/data \
  calciumion/new-api:latest
```

**参数说明:**
- `-p 3000:3000`: 端口映射，New-API 服务在 3000 端口
- `-v ./data:/data`: 数据持久化，SQLite 数据库保存在 `./data` 目录
- `-e TZ=Asia/Shanghai`: 时区设置

**访问:** `http://localhost:3000`

### 方案3: 使用 MySQL（适合多机部署）

```bash
docker run --name new-api -d --restart always \
  -p 3000:3000 \
  -e SQL_DSN="root:123456@tcp(localhost:3306)/oneapi" \
  -e TZ=Asia/Shanghai \
  -v ./data:/data \
  calciumion/new-api:latest
```

**注意:** 需要先安装并配置 MySQL

---

## 🔑 第二步：配置模型渠道

### 1. 登录管理界面

访问 `http://localhost:3000`，使用默认账号登录。

### 2. 添加渠道（Channel）

渠道 = 一个实际的模型 API 端点

**操作步骤:**
1. 进入 `渠道管理` → `新增渠道`
2. 选择模型类型（如 OpenAI、Claude、Gemini 等）
3. 填写配置信息

#### 示例1: 添加 OpenAI 渠道

```
渠道名称: GPT-3.5-Turbo
模型类型: OpenAI GPTs
API Key: sk-xxxxx... (你的 OpenAI API Key)
Base URL: https://api.openai.com/v1 (默认)
模型映射: gpt-3.5-turbo → gpt-3.5-turbo
```

#### 示例2: 添加 Claude 渠道

```
渠道名称: Claude-3.5-Sonnet
模型类型: Claude (Anthropic)
API Key: sk-ant-xxxxx... (你的 Claude API Key)
Base URL: https://api.anthropic.com (默认)
```

#### 示例3: 添加自定义渠道

如果你有自己的模型 API（如本地部署的模型）:
```
渠道名称: 自定义模型
模型类型: 自定义
Base URL: http://your-model-api.com/v1
API Key: your-api-key (如果有)
```

### 3. 测试渠道

添加后，可以在 `渠道管理` 中测试渠道是否正常工作。

---

## 🔐 第三步：创建 API Key

### 在 New-API 中创建 Key

1. 进入 `令牌管理` → `新增令牌`
2. 设置:
   - **名称**: 如 "LLM Actor-Reflection"
   - **额度**: 设置使用额度限制（可选）
   - **过期时间**: 设置过期时间（可选）
   - **权限**: 选择允许访问的模型

3. **复制生成的 API Key**
   - 格式类似: `sk-xxxxx...`
   - **重要**: 这个 Key 只显示一次，请妥善保存！

---

## 💻 第四步：在你的代码中使用

### 使用方式

New-API 兼容 OpenAI API 格式，所以你只需要:

1. **将 API Base URL 改为 New-API 的地址**
   - 默认: `http://localhost:3000/v1`
   
2. **使用 New-API 生成的 API Key**

### Python 代码示例

```python
import openai

# 配置 New-API 的地址和 Key
client = openai.OpenAI(
    api_key="sk-xxxxx...",  # 你在 New-API 中创建的 Key
    base_url="http://localhost:3000/v1"  # New-API 服务地址
)

# 调用方式与 OpenAI 完全相同
response = client.chat.completions.create(
    model="gpt-3.5-turbo",  # 模型名称（在 New-API 中配置的）
    messages=[
        {"role": "user", "content": "选择功能ID (13/14/15/16/17):"}
    ],
    max_tokens=10,
    temperature=0.1
)

print(response.choices[0].message.content)
```

### 或者使用 requests（更灵活）

```python
import requests

def call_newapi(prompt: str, model: str = "gpt-3.5-turbo"):
    """通过 New-API 调用 LLM"""
    url = "http://localhost:3000/v1/chat/completions"
    headers = {
        "Authorization": "Bearer sk-xxxxx...",  # New-API 的 API Key
        "Content-Type": "application/json"
    }
    data = {
        "model": model,
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "max_tokens": 10,
        "temperature": 0.1
    }
    
    response = requests.post(url, json=data, headers=headers)
    result = response.json()
    return result["choices"][0]["message"]["content"]

# 使用
action = call_newapi("状态: Slot 3...\n选择功能ID:")
print(action)
```

---

## 📊 New-API 的优势

### 1. 统一管理

- 在一个界面管理所有模型
- 轻松切换模型（改个模型名就行）
- 查看使用统计和日志

### 2. 负载均衡和重试

- 可以添加多个相同模型的渠道
- New-API 自动负载均衡
- 失败自动重试其他渠道

### 3. 费用控制

- 设置使用额度限制
- 监控每个 Key 的使用量
- 防止超量使用

### 4. 灵活扩展

- 轻松添加新模型
- 支持自定义模型 API
- 支持多种模型格式（OpenAI、Claude、Gemini 等）

---

## ⚙️ 配置项说明

### 常用环境变量

如果使用 Docker，可以通过环境变量配置:

```bash
# 数据库（可选，默认使用 SQLite）
SQL_DSN="root:123456@tcp(localhost:3306)/oneapi"

# Redis 缓存（可选，但推荐）
REDIS_CONN_STRING="redis://localhost:6379"

# 会话密钥（多机部署必须）
SESSION_SECRET="your-secret-key"

# 加密密钥（Redis 必须）
CRYPTO_SECRET="your-crypto-secret"

# 流式超时（秒）
STREAMING_TIMEOUT=300
```

### 多机部署注意事项

如果部署在多台机器上:

1. **必须设置 `SESSION_SECRET`**: 否则登录状态不一致
2. **必须设置 `CRYPTO_SECRET`**: 如果使用 Redis
3. **使用 MySQL 而不是 SQLite**: 多机需要共享数据库

---

## 🔍 常见问题

### Q1: New-API 是否支持流式输出？

**A:** 是的，支持流式输出。只需要在请求中添加 `stream=True`:

```python
response = client.chat.completions.create(
    model="gpt-3.5-turbo",
    messages=[...],
    stream=True  # 启用流式输出
)
```

### Q2: 如何切换模型？

**A:** 在调用时直接改模型名即可。New-API 会自动找到对应的渠道:

```python
# 使用 GPT-3.5
response = client.chat.completions.create(model="gpt-3.5-turbo", ...)

# 切换到 Claude
response = client.chat.completions.create(model="claude-3-5-sonnet", ...)
```

前提是这些模型在 New-API 中都已经配置了渠道。

### Q3: 可以同时配置多个相同模型的渠道吗？

**A:** 可以！New-API 会自动负载均衡和故障转移。

例如，你可以添加 3 个 GPT-3.5-Turbo 渠道，New-API 会自动:
- 轮询分配请求
- 某个渠道失败时自动切换到其他渠道
- 提高可用性和并发能力

### Q4: 如何查看使用统计？

**A:** 在 New-API 管理界面:
- `使用日志`: 查看详细的请求日志
- `统计`: 查看使用量统计
- `令牌管理`: 查看每个 Key 的使用情况

### Q5: 如何限制某个 Key 的使用量？

**A:** 在创建或编辑令牌时:
- 设置 `额度`: 限制总使用量
- 设置 `过期时间`: 限制使用期限
- 设置 `权限`: 限制可访问的模型

---

## 🎯 针对你的项目的配置建议

### 1. 最简单的配置（推荐开始）

```bash
# 1. 使用 Docker 启动 New-API（SQLite，本地使用）
docker run --name new-api -d --restart always \
  -p 3000:3000 \
  -e TZ=Asia/Shanghai \
  -v ./newapi_data:/data \
  calciumion/new-api:latest

# 2. 访问 http://localhost:3000
# 3. 登录后添加一个 OpenAI 渠道（使用你的 OpenAI API Key）
# 4. 创建一个 API Key（令牌）
# 5. 在你的代码中使用这个 Key
```

### 2. 在你的代码中的配置

```python
# llm_client.py
import requests
from typing import Optional

class NewAPIClient:
    """New-API 客户端"""
    
    def __init__(
        self,
        base_url: str = "http://localhost:3000/v1",
        api_key: Optional[str] = None
    ):
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key or os.getenv("NEW_API_KEY")
        if not self.api_key:
            raise ValueError("API Key is required")
    
    def generate(
        self,
        prompt: str,
        model: str = "gpt-3.5-turbo",
        max_tokens: int = 10,
        temperature: float = 0.1
    ) -> str:
        """生成文本"""
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        data = {
            "model": model,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "max_tokens": max_tokens,
            "temperature": temperature
        }
        
        response = requests.post(url, json=data, headers=headers)
        response.raise_for_status()
        result = response.json()
        return result["choices"][0]["message"]["content"]

# 使用
if __name__ == "__main__":
    client = NewAPIClient(
        base_url="http://localhost:3000/v1",
        api_key="sk-xxxxx..."  # 在 New-API 中创建的 Key
    )
    
    result = client.generate("选择功能ID (13/14/15/16/17):")
    print(result)
```

### 3. 环境变量配置（推荐）

创建 `.env` 文件:

```env
# New-API 配置
NEW_API_BASE_URL=http://localhost:3000/v1
NEW_API_KEY=sk-xxxxx...
NEW_API_MODEL=gpt-3.5-turbo
```

在代码中读取:

```python
import os
from dotenv import load_dotenv

load_dotenv()

client = NewAPIClient(
    base_url=os.getenv("NEW_API_BASE_URL"),
    api_key=os.getenv("NEW_API_KEY")
)
```

---

## 📝 总结

### 你需要做的事情:

1. ✅ **部署 New-API** (Docker 一键启动)
2. ✅ **添加模型渠道** (在管理界面添加你的模型 API)
3. ✅ **创建 API Key** (在管理界面创建令牌)
4. ✅ **在代码中使用** (按照 OpenAI 格式调用，改个 base_url)

### 优势:

- 🎯 **统一接口**: 所有模型都用 OpenAI 格式调用
- 🔄 **灵活切换**: 改个模型名就能切换
- 📊 **便于监控**: 在界面查看使用情况
- 💰 **成本控制**: 设置额度限制
- 🚀 **高可用**: 支持负载均衡和自动重试

### 下一步:

1. 先部署 New-API（Docker 最简单）
2. 添加一个测试渠道（用你的 OpenAI Key）
3. 创建 API Key
4. 测试一下能否正常调用
5. 然后我们可以把 New-API 客户端集成到 LLM Actor-Reflection 代码中

有问题随时问我！



