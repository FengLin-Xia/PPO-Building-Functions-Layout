# New-API 超简单理解版

## 🎯 核心理解（用最直白的话说）

**New-API 就是一个"中间人"**：

```
你的 Python 代码
    ↓
    "我要调用 GPT-3.5"
    ↓
New-API（中间人）
    ↓
    "好的，我帮你转发给 OpenAI"
    ↓
OpenAI 的 API
```

**好处**：你只需要和 New-API 打交道，不用管后面是哪个模型。

---

## 📦 部署方式对比

### 方式1：Docker（推荐）✅

**为什么推荐？**
- ✅ **最简单**：一条命令就搞定
- ✅ **不需要安装其他东西**：Docker 会自动下载所有依赖
- ✅ **不会污染你的系统**：所有东西都在容器里
- ✅ **删除方便**：不要了直接删容器，系统还是干净的

**类比**：就像安装一个 App，装完直接用，卸载也干净。

### 方式2：直接安装（不推荐）❌

需要：
- 安装 Go 语言环境
- 安装数据库（MySQL/PostgreSQL）
- 配置各种环境变量
- 编译运行

**类比**：就像从源码编译软件，麻烦。

---

## 🔑 "输个密钥就能接上"是什么意思？

### 理解两个"密钥"概念：

#### 1️⃣ **你的真实模型 API Key**（比如 OpenAI 的 Key）
- 这是你从 OpenAI 官网申请的真实 Key
- 格式：`sk-xxxxx...`（从 OpenAI 官网获取的）

#### 2️⃣ **New-API 生成的 Key**（New-API 自己生成的）
- 这是 New-API 系统生成的，用来管理权限
- 格式也是：`sk-xxxxx...`（但这个是 New-API 生成的，不是真实的）

### 流程是这样的：

```
步骤1: 你把真实 OpenAI Key 告诉 New-API
       "我有 OpenAI Key: sk-real-xxxxx"
       ↓
步骤2: New-API 记住这个 Key，给你一个自己的 Key
       "好的，我给你一个我的 Key: sk-newapi-xxxxx"
       ↓
步骤3: 你的代码用 New-API 的 Key 调用
       "用 sk-newapi-xxxxx 调用 GPT-3.5"
       ↓
步骤4: New-API 用真实 Key 去调用 OpenAI
       "收到，我用 sk-real-xxxxx 去调用 OpenAI"
```

**所以答案是：是的，差不多就是"输个密钥就能接上"！**

---

## 🚀 完整流程（分步骤，超详细）

### 第一步：部署 New-API（5分钟）

**就是运行一条 Docker 命令：**

```bash
docker run --name new-api -d --restart always \
  -p 3000:3000 \
  -v ./newapi_data:/data \
  calciumion/new-api:latest
```

**这条命令做了什么？**
- 下载并运行 New-API 程序
- 让它监听 3000 端口
- 数据保存在 `./newapi_data` 文件夹

**然后做什么？**
- 打开浏览器，访问 `http://localhost:3000`
- 看到登录界面，输入：
  - 用户名：`root`
  - 密码：`123456`
- 登录成功！✅

---

### 第二步：添加你的模型（在网页上操作）

**这步是在浏览器里完成的，就像填表一样：**

1. **点击"渠道管理" → "新增渠道"**

2. **填写表单**：
   ```
   渠道名称: GPT-3.5（随便起个名字）
   模型类型: OpenAI GPTs（下拉选择）
   API Key: sk-proj-xxxxx...（粘贴你的真实 OpenAI Key）
   Base URL: https://api.openai.com/v1（默认，不用改）
   ```

3. **点击"保存"**

**这就完了！** New-API 现在知道你的 OpenAI Key 了。

---

### 第三步：创建 New-API 自己的 Key（在网页上操作）

**这也是在浏览器里操作：**

1. **点击"令牌管理" → "新增令牌"**

2. **填写表单**：
   ```
   名称: LLM Actor-Reflection（随便起个名字）
   额度: 不填（表示无限，或者填个数字限制）
   ```

3. **点击"创建"**

4. **复制生成的 Key**（类似 `sk-newapi-xxxxx...`）
   - ⚠️ **重要**：这个 Key 只显示一次，赶紧复制保存！

**这个 Key 就是你的代码要用的！**

---

### 第四步：在你的代码中使用

**代码里只需要两样东西：**
1. New-API 的地址：`http://localhost:3000/v1`
2. 第三步创建的 Key：`sk-newapi-xxxxx...`

**然后就像调用 OpenAI 一样调用：**

```python
import requests

url = "http://localhost:3000/v1/chat/completions"
headers = {
    "Authorization": "Bearer sk-newapi-xxxxx...",  # 第三步创建的 Key
    "Content-Type": "application/json"
}
data = {
    "model": "gpt-3.5-turbo",  # 模型名（在 New-API 中配置的）
    "messages": [
        {"role": "user", "content": "选择功能ID (13/14/15/16/17):"}
    ],
    "max_tokens": 10,
    "temperature": 0.1
}

response = requests.post(url, json=data, headers=headers)
result = response.json()
print(result["choices"][0]["message"]["content"])
```

**就这么简单！**

---

## 💡 关键理解点

### 1. 两个 Key 的区别

| Key 类型 | 从哪里来 | 用来做什么 |
|---------|---------|-----------|
| **真实模型 Key** | OpenAI/Claude 官网申请 | 告诉 New-API "我有这个模型的权限" |
| **New-API Key** | New-API 系统生成 | 你的代码用来调用 New-API |

**关系**：
- 你把真实 Key 告诉 New-API（在网页上配置）
- New-API 给你一个自己的 Key（在网页上生成）
- 你的代码用 New-API 的 Key 调用

### 2. Docker 做了什么？

**Docker 就是把 New-API 程序打包好，你直接运行就行：**

```
没有 Docker：
  下载源码 → 安装 Go → 安装数据库 → 编译 → 配置 → 运行
  （10+ 步骤，容易出错）

有 Docker：
  运行一条命令 → 完成 ✅
  （1 步，不会出错）
```

### 3. "输个密钥就能接上"准确吗？

**基本准确，但需要两个步骤：**

1. ✅ **第一次配置**（在网页上）：
   - 输入你的真实 OpenAI Key
   - 创建 New-API 的 Key

2. ✅ **之后使用**（在代码里）：
   - 只用 New-API 的 Key
   - 就像"输个密钥就能接上"

**第一次配置是一次性的，之后就是"输个密钥就能接上"！**

---

## 📝 总结（用最简单的话）

### 你需要做什么？

1. **运行 Docker 命令**（启动 New-API）
   ```bash
   docker run ... （一条命令）
   ```

2. **打开浏览器，登录**（`localhost:3000`）

3. **添加模型**（把你的 OpenAI Key 告诉 New-API）
   - 点击"渠道管理" → "新增渠道"
   - 填表：模型类型、API Key
   - 保存

4. **创建 New-API Key**（让 New-API 给你一个 Key）
   - 点击"令牌管理" → "新增令牌"
   - 复制生成的 Key

5. **在代码里用这个 Key 调用**（就像调用 OpenAI）

### 类比理解

**New-API 就像：**
- 一个"智能遥控器"，可以控制多个"设备"（模型）
- 你把各个设备的密码（真实 Key）告诉遥控器
- 遥控器给你一个"万能密码"（New-API Key）
- 你以后用万能密码就能控制所有设备

### Docker 就像：
- 一个"应用商店"，点击安装就能用
- 不需要自己编译、配置、安装依赖
- 卸载也干净，不会留下垃圾文件

---

## ❓ 常见疑惑解答

### Q1: 一定要用 Docker 吗？

**不一定**，但 Docker 最简单。如果：
- ✅ 你想快速开始 → 用 Docker
- ❌ 你不想用 Docker → 可以自己编译安装（更麻烦）

### Q2: 不用 Docker 怎么做？

需要：
1. 安装 Go 语言环境
2. 安装数据库（MySQL 或 PostgreSQL）
3. 下载 New-API 源码
4. 编译运行
5. 配置各种环境变量

**对比**：Docker 一条命令 vs 手动安装 5+ 步骤

### Q3: Docker 安装的 New-API 会不会占用很多资源？

**不会**，New-API 很轻量：
- 内存占用：几十 MB 到几百 MB
- CPU：平时基本不占用，调用时才用
- 磁盘：数据库文件，很小（几 MB）

### Q4: 我的真实 OpenAI Key 安全吗？

**安全**：
- Key 存在 New-API 的数据库里（本地）
- 不会泄露到网上
- 只有你能访问（localhost）
- 也可以设置额度限制，防止滥用

### Q5: 为什么需要两个 Key？

**好处**：
- 你可以在 New-API 里管理多个真实 Key
- 可以随时切换、禁用某个 Key
- 可以查看每个 Key 的使用情况
- 代码不需要改，只需要用 New-API 的 Key

**类比**：就像银行卡（真实 Key）和电子钱包（New-API Key），你用电子钱包更方便管理。

---

## 🎯 现在你明白了吗？

**核心就是**：
1. Docker 一条命令启动 New-API（最简单）
2. 在网页上输入你的真实 OpenAI Key（一次配置）
3. 在网页上创建 New-API 的 Key（一次配置）
4. 在代码里用 New-API 的 Key 调用（之后就是"输个密钥就能接上"）

**还有什么不清楚的？**



