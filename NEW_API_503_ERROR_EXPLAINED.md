# New-API 503错误说明和排查

## 🔍 错误信息

```
Error generating action: Failed to call New-API: 503 Server Error: Service Unavailable for url: http://localhost:3000/v1/chat/completions
```

## 📋 错误含义

**HTTP 503错误**：Service Unavailable（服务不可用）

**可能的原因**：
1. New-API服务没有启动
2. New-API服务启动失败
3. 端口3000被占用
4. Docker容器没有运行
5. 服务正在启动中（暂时不可用）

---

## 🔍 排查步骤

### Step 1: 检查New-API服务是否运行

**方法1：检查Docker容器**
```bash
docker ps | grep new-api
```

如果看到容器正在运行，说明服务应该可用。

**方法2：检查端口是否监听**
```bash
# Windows PowerShell
netstat -ano | findstr :3000

# 或者
Test-NetConnection -ComputerName localhost -Port 3000
```

**方法3：直接访问Web界面**
在浏览器中打开：`http://localhost:3000`

如果无法访问，说明服务没有运行。

---

### Step 2: 启动New-API服务

**如果服务没有运行，需要启动：**

**使用Docker运行：**
```bash
docker run --name new-api -d --restart always \
  -p 3000:3000 \
  -v ./newapi_data:/data \
  calciumion/new-api:latest
```

**或者使用Docker Compose：**
```bash
cd new-api  # 进入new-api目录
docker-compose up -d
```

---

### Step 3: 检查服务日志

**查看Docker容器日志：**
```bash
docker logs new-api
```

查看是否有错误信息。

---

### Step 4: 验证服务可用性

**测试连接：**
```bash
# 使用curl测试（如果有）
curl http://localhost:3000/v1/models

# 或者在浏览器中访问
http://localhost:3000
```

如果Web界面能打开，说明服务正常运行。

---

## 🛠️ 快速解决方案

### 方案1: 启动New-API服务（如果未启动）

```bash
# 检查容器是否存在
docker ps -a | grep new-api

# 如果存在但未运行，启动它
docker start new-api

# 如果不存在，创建并启动
docker run --name new-api -d --restart always \
  -p 3000:3000 \
  -v ./newapi_data:/data \
  calciumion/new-api:latest
```

### 方案2: 检查并修复端口冲突

如果端口3000被占用：
```bash
# 查看占用3000端口的进程
netstat -ano | findstr :3000

# 或者使用其他端口（修改配置）
docker run --name new-api -d --restart always \
  -p 3001:3000 \  # 使用3001端口
  -v ./newapi_data:/data \
  calciumion/new-api:latest

# 然后在代码中使用新端口
python inference_llm.py --llm-api-url http://localhost:3001/v1 --llm-api-key ...
```

### 方案3: 直接使用OpenAI API（临时方案）

如果New-API服务暂时无法使用，可以直接使用OpenAI API：

```python
from llm_actor_reflection import OpenAIClient

# 使用OpenAIClient代替NewAPIClient
llm_client = OpenAIClient(api_key="sk-your-openai-key")
```

---

## 📝 常见问题

### Q1: Docker命令找不到？

**A**: 确保Docker Desktop已安装并运行。

### Q2: 容器启动后立即退出？

**A**: 查看日志：`docker logs new-api`，检查错误信息。

### Q3: 端口已被占用？

**A**: 可以修改端口映射或关闭占用端口的程序。

### Q4: 如何确认服务正常运行？

**A**: 
1. 访问 `http://localhost:3000` 应该看到登录界面
2. 可以登录（默认：root/123456）
3. 能看到模型管理界面

---

## ✅ 验证服务状态

**完整的验证步骤**：

1. **检查Docker是否运行**
   ```bash
   docker --version
   ```

2. **检查New-API容器状态**
   ```bash
   docker ps -a | grep new-api
   ```

3. **如果容器不存在，创建并启动**
   ```bash
   docker run --name new-api -d --restart always \
     -p 3000:3000 \
     -v ./newapi_data:/data \
     calciumion/new-api:latest
   ```

4. **等待几秒钟，然后访问Web界面**
   ```
   http://localhost:3000
   ```

5. **如果Web界面能打开，服务就正常了**

---

## 🎯 总结

**503错误的根本原因**：
- New-API服务没有运行或无法访问

**解决方法**：
1. 启动New-API服务（Docker）
2. 确认服务正常运行（访问Web界面）
3. 检查端口是否正确（默认3000）
4. 验证API Key配置是否正确

**下一步**：
启动New-API服务后，重新运行 `inference_llm.py` 即可。


