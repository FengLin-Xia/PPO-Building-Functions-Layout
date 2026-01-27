# New-API 部署说明（超详细版）

## 🤔 New-API 是什么？

**New-API 是一个独立的服务程序**，就像：
- 数据库服务（MySQL、PostgreSQL）
- Web服务器（Apache、Nginx）
- 消息队列（Redis、RabbitMQ）

它是一个**后台运行的服务**，不是IDE里的代码，也不是Python库。

---

## 📦 New-API 的工作原理

### 架构图

```
┌─────────────────────────────────────────────────┐
│  你的电脑/服务器                                  │
│                                                 │
│  ┌──────────────────────────────────────────┐  │
│  │  New-API 服务 (后台运行)                  │  │
│  │  端口: 3000                               │  │
│  │  URL: http://localhost:3000               │  │
│  │                                           │  │
│  │  管理界面: http://localhost:3000          │  │
│  │  管理界面: http://localhost:3000          │  │
│  │  管理界面: http://localhost:3000          │  │
│  └──────────────────────────────────────────┘  │
│           ↑                        ↓            │
│           │                        │            │
│  ┌────────┴────────┐    ┌─────────┴──────────┐ │
│  │ 你的Python代码   │    │ 真实的模型API      │ │
│  │ inference_llm.py │    │ (OpenAI/Claude等)  │ │
│  └─────────────────┘    └────────────────────┘ │
│                                                 │
└─────────────────────────────────────────────────┘
```

**工作流程：**
1. New-API 服务在后台运行（监听3000端口）
2. 你的Python代码发送HTTP请求到 `http://localhost:3000`
3. New-API 收到请求后，转发到真实的模型API（如OpenAI）
4. 真实API返回结果，New-API再返回给你的代码

---

## 🚀 部署方式

### 方式1: Docker（推荐，最简单）

**Docker是什么？**
- 就像"应用商店"，一键安装运行程序
- 不需要手动安装依赖、配置环境
- 程序运行在"容器"里，不会污染你的系统

**部署步骤：**

#### 1. 安装Docker（如果没有）

**Windows:**
- 下载：https://www.docker.com/products/docker-desktop
- 安装后重启电脑

**Linux:**
```bash
# Ubuntu/Debian
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh

# 或者用包管理器
sudo apt update
sudo apt install docker.io
```

**Mac:**
- 下载Docker Desktop：https://www.docker.com/products/docker-desktop

#### 2. 运行New-API（一条命令）

打开**命令行终端**（不是IDE），运行：

```bash
docker run --name new-api -d --restart always \
  -p 3000:3000 \
  -e TZ=Asia/Shanghai \
  -v ./newapi_data:/data \
  calciumion/new-api:latest
```

**这条命令做了什么？**
- 下载New-API镜像（第一次运行）
- 启动New-API服务
- 监听3000端口
- 数据保存在 `./newapi_data` 文件夹

**运行后：**
- New-API服务在后台运行
- 可以访问：`http://localhost:3000`
- 数据保存在当前目录的 `newapi_data` 文件夹

#### 3. 访问管理界面

打开浏览器，访问：`http://localhost:3000`

你会看到登录界面：
- 用户名：`root`
- 密码：`123456`（首次登录后会要求修改）

---

### 方式2: 源码编译（复杂，不推荐）

需要：
1. 安装Go语言环境
2. 安装数据库（MySQL/PostgreSQL）
3. 下载源码
4. 编译运行
5. 配置各种环境变量

**不推荐，除非你有特殊需求。**

---

## 🎯 在哪里部署？

### ❌ 不是部署在IDE里

- IDE（如VS Code、PyCharm）只是编辑代码的工具
- New-API是独立的后台服务，与IDE无关

### ✅ 部署位置

**本地部署（推荐）：**
- 部署在你的电脑上
- 服务地址：`http://localhost:3000`
- 你的Python代码也在同一台电脑上运行

**远程服务器部署：**
- 部署在远程服务器上
- 服务地址：`http://your-server-ip:3000`
- 你的Python代码可以远程访问

---

## 📝 完整的部署和使用流程

### Step 1: 部署New-API（一次性，5分钟）

```bash
# 1. 在命令行运行（不是在IDE里）
docker run --name new-api -d --restart always \
  -p 3000:3000 \
  -v ./newapi_data:/data \
  calciumion/new-api:latest

# 2. 等待几秒钟，让服务启动

# 3. 打开浏览器访问
# http://localhost:3000
```

### Step 2: 在浏览器中配置（一次性）

1. **登录管理界面**
   - 访问：`http://localhost:3000`
   - 用户名：`root`
   - 密码：`123456`

2. **添加模型渠道**
   - 点击"渠道管理" → "新增渠道"
   - 选择"OpenAI GPTs"
   - 输入你的真实OpenAI API Key
   - 保存

3. **创建API Key**
   - 点击"令牌管理" → "新增令牌"
   - 设置名称（如"LLM Actor-Reflection"）
   - 复制生成的Key（这就是你要用的密钥）

### Step 3: 在Python代码中使用（每次运行）

```bash
# 在你的项目目录运行（可以在IDE的终端，也可以在命令行）
python inference_llm.py --llm-api-key sk-your-key-here
```

---

## 🔍 常见误解澄清

### ❌ 误解1: "New-API是IDE插件？"
**不是！** New-API是独立的后台服务，与IDE无关。

### ❌ 误解2: "New-API是Python库？"
**不是！** New-API是独立的服务程序，通过HTTP调用。

### ❌ 误解3: "需要在IDE里运行New-API？"
**不是！** New-API是后台服务，通过Docker运行，与IDE无关。

### ✅ 正确理解

- **New-API** = 后台服务（通过Docker运行）
- **你的Python代码** = 可以 anywhere 运行（IDE、命令行等）
- **它们通过HTTP通信** = 就像访问网站一样

---

## 🖥️ 实际运行示例

### 场景：在Windows上运行

**终端1（命令行）：**
```bash
# 启动New-API服务（后台运行）
docker run --name new-api -d --restart always \
  -p 3000:3000 \
  -v ./newapi_data:/data \
  calciumion/new-api:latest

# 服务已经在后台运行了，这个终端可以关闭
```

**浏览器：**
```
访问: http://localhost:3000
登录、配置模型、创建Key
```

**终端2（或者IDE的终端）：**
```bash
# 运行你的Python代码
cd C:\Users\Fenglin\OneDrive\StudioV2\vacation\wip\fenglin\building_rl
python inference_llm.py --llm-api-key sk-xxxxx...
```

**就是这么简单！**

---

## 🎯 最简流程总结

1. **部署New-API（一次）：**
   ```bash
   docker run --name new-api -d --restart always \
     -p 3000:3000 \
     -v ./newapi_data:/data \
     calciumion/new-api:latest
   ```

2. **在浏览器配置（一次）：**
   - 访问 `http://localhost:3000`
   - 添加模型渠道
   - 创建API Key

3. **在Python代码中使用（每次）：**
   ```bash
   python inference_llm.py --llm-api-key sk-your-key
   ```

---

## ❓ 如果我没有Docker怎么办？

### 选项1: 安装Docker（推荐）
- Windows: 下载Docker Desktop
- Mac: 下载Docker Desktop
- Linux: 用包管理器安装

### 选项2: 使用已有服务器
- 如果有Linux服务器，可以在服务器上部署
- 然后在本地Python代码中连接远程服务

### 选项3: 直接使用OpenAI API（不需要New-API）
- 修改代码，直接调用OpenAI API
- 但就失去了New-API的统一管理优势

---

## 💡 类比理解

**New-API就像：**

- **数据库服务**：MySQL运行在后台，你的代码连接它
- **Web服务器**：Nginx运行在后台，浏览器访问它
- **消息队列**：Redis运行在后台，你的代码使用它

**New-API也是：**
- 运行在后台的服务
- 你的Python代码通过HTTP访问它
- 它在中间帮你管理和转发请求

---

## ✅ 现在明白了吗？

**总结：**
1. ✅ New-API是**独立的后台服务**，不是IDE插件
2. ✅ 通过**Docker部署**（一条命令）
3. ✅ 运行在**你的电脑上**（localhost:3000）
4. ✅ 你的Python代码通过**HTTP调用**它
5. ✅ 只需要**部署一次**，之后一直运行
6. ✅ 在**浏览器**中配置和管理

**你现在需要：**
1. 安装Docker（如果还没有）
2. 运行Docker命令启动New-API
3. 在浏览器中配置
4. 就可以在Python代码中使用了

还有哪里不清楚的吗？



