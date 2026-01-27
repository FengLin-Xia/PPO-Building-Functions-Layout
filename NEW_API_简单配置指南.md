# New-API 简单配置指南（看不懂网页版？看这里）

## 🎯 你需要做的3件事

### 1️⃣ 打开New-API管理界面

在浏览器打开：`http://localhost:3000`

如果你看到登录页面，说明服务正常运行 ✅

---

### 2️⃣ 添加模型渠道（最关键！）

**渠道 = 告诉New-API用哪个AI模型（如GPT-3.5）**

#### 步骤：

1. **登录管理界面**
   - 默认账号：`root`
   - 默认密码：`123456`

2. **找到"渠道管理"或"模型管理"页面**
   - 可能在左侧菜单
   - 或者顶部导航栏

3. **点击"新增渠道"或"添加渠道"按钮**

4. **填写渠道信息**：
   ```
   渠道名称: GPT-3.5-Turbo（随便起个名字）
   模型类型: OpenAI GPTs 或 OpenAI
   API Key: sk-你的真实OpenAI-API-Key
   Base URL: https://api.openai.com/v1（默认，不用改）
   ```

5. **保存并测试**
   - 保存后，尝试测试连接
   - 如果成功，渠道状态会显示为"正常"

**重要**：如果你没有OpenAI API Key，需要：
- 去 https://platform.openai.com/ 注册账号
- 获取API Key（格式：`sk-...`）

---

### 3️⃣ 创建API Key（给代码用的）

**这个Key是给我们的代码用的，不是OpenAI的Key**

#### 步骤：

1. **找到"令牌管理"或"API Keys"页面**
   - 可能在左侧菜单

2. **点击"新增令牌"或"创建API Key"按钮**

3. **填写信息**：
   ```
   名称: LLM-Actor（随便起个名字）
   额度: 不填（无限制）
   过期时间: 不填（永不过期）
   权限: 选择所有模型 或 选择你刚才添加的渠道
   ```

4. **保存并复制生成的Key**
   - 格式类似：`sk-xxxxx...`
   - **重要**：这个Key只显示一次，请复制保存！

---

## 🧪 测试配置

配置完成后，运行测试脚本：

```bash
# 方法1: 使用环境变量
export NEW_API_KEY=sk-你刚才复制的Key
python test_new_api_connection.py

# 方法2: 直接传参数
python test_new_api_connection.py --llm-api-key sk-你刚才复制的Key
```

如果看到 `✅ 连接成功!`，说明配置正确！

---

## 🚀 运行代码

配置正确后，运行推理脚本：

```bash
# 使用环境变量
export NEW_API_KEY=sk-你的New-API-Key
python inference_llm.py

# 或直接传参数
python inference_llm.py --llm-api-key sk-你的New-API-Key
```

---

## ❓ 常见问题

### Q1: 网页界面找不到"渠道管理"在哪里？

**A**: 不同版本的New-API界面可能不同，但通常：
- 在左侧菜单栏（如果有）
- 在顶部导航栏
- 搜索"渠道"、"channel"、"模型"等关键词

### Q2: 我没有OpenAI API Key怎么办？

**A**: 你需要：
1. 访问 https://platform.openai.com/
2. 注册账号
3. 获取API Key（可能需要充值）

或者使用其他支持的模型（如Claude、Gemini等）

### Q3: 401错误怎么办？

**A**: 检查两点：
1. 是否添加了模型渠道？（如果没有渠道，New-API无法调用模型）
2. 创建的API Key是否正确？

### Q4: 503错误怎么办？

**A**: 通常是因为：
1. 没有添加模型渠道
2. 模型渠道无法连接（检查OpenAI API Key是否正确）

---

## 📋 快速检查清单

- [ ] New-API服务运行正常（`http://localhost:3000` 可以打开）
- [ ] 已登录管理界面
- [ ] **已添加模型渠道（最关键！）**
- [ ] 渠道状态正常
- [ ] 已创建API Key（给代码用的）
- [ ] 复制了API Key
- [ ] 运行测试脚本成功

---

## 💡 关键提示

**最重要的一点**：

New-API只是一个**中转服务**，它本身不提供AI能力。

你需要：
1. ✅ New-API服务运行（已完成）
2. ⬜ **添加实际的模型渠道（如OpenAI）** ← 这是最关键的！
3. ⬜ 输入真实的API Key（如OpenAI的API Key）
4. ⬜ 创建New-API的API Key（给代码用）

**如果没有添加模型渠道，New-API无法调用任何模型，就会返回401或503错误！**

---

## 🔧 如果还是有问题

运行诊断脚本，它会告诉你具体问题在哪里：

```bash
python test_new_api_connection.py --llm-api-key sk-你的Key
```

脚本会详细说明：
- 连接是否成功
- 如果失败，具体是什么错误
- 如何解决


