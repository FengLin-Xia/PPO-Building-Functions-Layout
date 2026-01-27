# New-API 503错误排查（服务正在运行）

## 🔍 情况

- ✅ Web界面可以打开（`http://localhost:3000`）
- ❌ API调用返回503错误

## 📋 可能的原因

### 原因1: 模型渠道未配置

**问题**：New-API服务运行正常，但没有配置实际的模型渠道（如OpenAI、Claude等）

**检查方法**：
1. 登录New-API管理界面（`http://localhost:3000`）
2. 检查"渠道"或"模型"页面
3. 看是否有已添加的模型渠道

**解决方法**：
1. 在New-API管理界面中添加模型渠道
2. 输入真实的API Key（如OpenAI API Key）
3. 测试渠道是否可用

### 原因2: API Key未配置或无效

**问题**：代码中使用的API Key在New-API中不存在或无效

**检查方法**：
1. 在New-API管理界面查看"API Keys"页面
2. 确认你使用的API Key是否存在
3. 检查API Key是否有使用权限

**解决方法**：
1. 创建新的API Key（如果还没有）
2. 确保API Key有访问模型的权限
3. 在代码中使用正确的API Key

### 原因3: 模型名称不匹配

**问题**：代码中请求的模型名称（如`gpt-3.5-turbo`）在New-API中没有配置

**检查方法**：
1. 在New-API管理界面查看可用的模型列表
2. 确认模型名称是否匹配

**解决方法**：
1. 使用New-API中实际配置的模型名称
2. 或者添加相应的模型渠道

### 原因4: 请求格式问题

**问题**：请求的格式或参数不符合New-API的要求

**检查方法**：
查看New-API的日志或错误信息

---

## 🛠️ 排查步骤

### Step 1: 检查New-API配置

1. **登录管理界面**
   - 访问：`http://localhost:3000`
   - 默认账号：`root` / `123456`

2. **检查模型渠道**
   - 查看"渠道"或"模型管理"页面
   - 确认是否添加了模型渠道（如OpenAI）
   - 确认渠道状态是否正常

3. **检查API Keys**
   - 查看"API Keys"页面
   - 确认是否有可用的API Key
   - 确认API Key的状态

### Step 2: 测试API调用

**手动测试API调用**：

```powershell
# 使用PowerShell测试
$headers = @{
    "Authorization" = "Bearer sk-your-api-key-here"
    "Content-Type" = "application/json"
}

$body = @{
    model = "gpt-3.5-turbo"
    messages = @(
        @{
            role = "user"
            content = "Hello"
        }
    )
    max_tokens = 10
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:3000/v1/chat/completions" -Method Post -Headers $headers -Body $body
```

如果这个测试也返回503，说明是New-API配置问题。

### Step 3: 检查New-API日志

查看New-API的详细错误信息：
```bash
docker logs new-api
```

---

## 💡 常见问题和解决方案

### Q1: 没有添加模型渠道

**症状**：Web界面能打开，但API调用失败

**解决**：
1. 登录New-API管理界面
2. 添加模型渠道（如OpenAI）
3. 输入真实的API Key
4. 测试渠道连接

### Q2: API Key不存在

**症状**：使用错误的API Key

**解决**：
1. 在New-API中创建API Key
2. 确保API Key有访问模型的权限
3. 在代码中使用正确的API Key

### Q3: 模型名称错误

**症状**：请求的模型在New-API中不存在

**解决**：
1. 查看New-API中实际配置的模型名称
2. 使用正确的模型名称
3. 或添加对应的模型渠道

---

## 📝 检查清单

- [ ] 登录New-API管理界面（`http://localhost:3000`）
- [ ] 检查是否添加了模型渠道（如OpenAI）
- [ ] 检查模型渠道是否正常（状态正常）
- [ ] 检查API Keys是否存在
- [ ] 确认代码中使用的API Key是否正确
- [ ] 确认代码中使用的模型名称是否匹配
- [ ] 查看New-API日志（`docker logs new-api`）

---

## 🎯 下一步

1. 登录New-API管理界面
2. 检查模型渠道配置
3. 检查API Key配置
4. 测试API调用

如果都配置正确，但还有问题，可以查看New-API的日志来获取更详细的错误信息。


