# New-API 503错误排查（服务已运行）

## ✅ 当前状态

- ✅ New-API服务正常运行（网页可以打开）
- ❌ API调用返回503错误

## 🎯 最可能的原因（按优先级）

### 原因1: 没有添加模型渠道 ⭐⭐⭐

**这是最常见的原因！**

New-API服务运行正常，但没有配置实际的模型渠道（如OpenAI API）。

**检查方法**：
1. 登录New-API管理界面：`http://localhost:3000`
2. 查看"渠道"或"模型管理"页面
3. 检查是否有已添加的渠道

**如果没有渠道，需要**：
1. 点击"添加渠道"或"添加模型"
2. 选择渠道类型（如"OpenAI"）
3. 输入真实的API Key（如OpenAI的API Key）
4. 保存并测试连接

---

### 原因2: API Key未创建或错误 ⭐⭐

**问题**：代码中使用的API Key在New-API中不存在。

**检查方法**：
1. 在New-API管理界面查看"API Keys"页面
2. 确认是否有API Key
3. 确认代码中使用的API Key是否正确

**如果API Key不存在**：
1. 在New-API中创建API Key
2. 复制生成的API Key
3. 在代码中使用：`--llm-api-key sk-your-key-here`

---

### 原因3: 模型名称不匹配 ⭐

**问题**：代码请求的模型在New-API中没有配置。

**检查方法**：
1. 查看New-API中可用的模型列表
2. 确认模型名称是否匹配

**代码默认使用**：`gpt-3.5-turbo`

**如果模型不存在**：
- 添加对应的模型渠道
- 或使用 `--model` 参数指定其他模型名称

---

## 🔍 快速检查步骤

### Step 1: 登录并检查渠道

1. 打开 `http://localhost:3000`
2. 登录（默认：`root` / `123456`）
3. 查看"渠道"或"模型管理"
4. **关键问题**：是否有添加的渠道？

**如果没有渠道** → 需要先添加渠道才能使用！

### Step 2: 检查API Key

1. 查看"API Keys"页面
2. **关键问题**：是否有API Key？

**如果没有API Key** → 需要创建API Key！

### Step 3: 验证配置

1. 确认已添加渠道（如OpenAI）
2. 确认渠道状态正常
3. 确认已创建API Key
4. 确认代码中使用的API Key正确

---

## 🛠️ 解决方案

### 方案A: 添加OpenAI渠道（推荐）

1. **登录New-API管理界面**
   - 访问：`http://localhost:3000`
   - 登录：`root` / `123456`

2. **添加OpenAI渠道**
   - 找到"渠道"或"模型管理"页面
   - 点击"添加渠道"
   - 选择"OpenAI"
   - 输入OpenAI的API Key（你的真实OpenAI API Key）
   - 保存并测试

3. **创建API Key**
   - 在"API Keys"页面创建新的API Key
   - 复制API Key（格式：`sk-...`）

4. **使用API Key运行代码**
   ```bash
   python inference_llm.py --llm-api-key sk-your-new-api-key
   ```

### 方案B: 直接使用OpenAI API（临时方案）

如果New-API配置有问题，可以直接使用OpenAI：

修改代码使用 `OpenAIClient` 代替 `NewAPIClient`（需要修改 `inference_llm.py`）

---

## 📝 检查清单

请按照以下清单逐一检查：

- [ ] ✅ Web界面可以打开（已完成）
- [ ] ⬜ 已登录New-API管理界面
- [ ] ⬜ **已添加模型渠道**（最关键！）
- [ ] ⬜ 渠道状态正常（能连接）
- [ ] ⬜ 已创建API Key
- [ ] ⬜ 代码中使用的API Key正确
- [ ] ⬜ 模型名称匹配

---

## 💡 关键提示

**最重要的一点**：

New-API只是一个**中转服务**，它本身不提供模型能力。

你需要：
1. ✅ New-API服务运行（已完成）
2. ⬜ **添加实际的模型渠道**（如OpenAI）- **这是最关键的！**
3. ⬜ 输入真实的API Key（如OpenAI的API Key）
4. ⬜ 创建New-API的API Key供代码使用

**如果没有添加模型渠道，New-API无法调用任何模型，就会返回503错误！**

---

## 🎯 下一步

1. 登录New-API管理界面
2. 检查是否添加了模型渠道
3. 如果没有，添加OpenAI渠道（或其他渠道）
4. 创建API Key
5. 重新运行代码


