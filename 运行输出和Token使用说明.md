# 运行输出和 Token 使用说明

## 📋 运行后会输出什么？

### 1. 控制台输出

#### 启动信息

```
Output directory: llm_output/llm_actor_20251205_123456
Using OpenAI API: https://api.openai.com/v1
Model: gpt-3.5-turbo

============================================================
Starting LLM Actor-Reflection inference...
Reflection: ENABLED (Actor + Reflector)
============================================================
```

#### 运行过程（每10步显示一次）

```
Step   10 | Month  1 | Action  5/15 | Reward:   12.50 | Total:   125.00
Step   20 | Month  1 | Action 15/15 | Reward:    8.30 | Total:   233.30
Step   30 | Month  2 | Action  3/15 | Reward:   15.20 | Total:   348.50
...
```

#### 最终结果

```
============================================================
Inference completed!
============================================================
Total steps: 156
Total reward (manual): 1234.56
Total reward (from env): 1234.56
Final month: 3
Output directory: llm_output/llm_actor_20251205_123456

Generated 3 action files:
  - actions_month_01.txt
  - actions_month_02.txt
  - actions_month_03.txt

Generated 4 reward detail files:
  - rewards_month_01.txt
  - rewards_month_02.txt
  - rewards_month_03.txt
  - rewards_episode_end.txt

Summary saved to: llm_output/llm_actor_20251205_123456/inference_summary.txt

[OK] LLM Actor-Reflection inference completed successfully!
```

---

### 2. 输出文件

#### 文件目录结构

```
llm_output/
└── llm_actor_20251205_123456/          # 以时间戳命名的输出目录
    ├── actions_month_01.txt            # 第1个月的所有动作
    ├── actions_month_02.txt            # 第2个月的所有动作
    ├── actions_month_03.txt            # 第3个月的所有动作
    ├── rewards_month_01.txt            # 第1个月的奖励详情
    ├── rewards_month_02.txt            # 第2个月的奖励详情
    ├── rewards_month_03.txt            # 第3个月的奖励详情
    ├── rewards_episode_end.txt         # Episode结束时的奖励
    └── inference_summary.txt           # 推理摘要信息
```

---

#### 文件内容格式

##### `actions_month_XX.txt`

每行一个动作，格式：`slot_id(x,y,z)function_id`

```
3(122.3,74.8,0.5)13
5(156.2,89.1,1.0)15
3(122.3,74.8,1.5)15
...
```

**说明**：
- `slot_id`: 建筑ID（如 3, 5）
- `(x,y,z)`: 坐标，其中 z 是楼层高度（0.5的倍数，从0.5开始）
- `function_id`: 功能ID（13/14/15/16/17）

---

##### `rewards_month_XX.txt`

每月每步的详细奖励分解：

```
Step 1:
  main_function: 5.0
  retail_public: 2.3
  office: 0.0
  green: 0.0
  station: 0.0
  consecutive_penalty: -1.2
  total: 6.1

Step 2:
  ...
```

---

##### `rewards_episode_end.txt`

Episode 结束时的奖励（建筑级和全局级）：

```
Building 3:
  main_function: -10.5
  office_continuous: 8.0
  station_alignment: 5.0
  total: 2.5

Building 5:
  ...
```

---

##### `inference_summary.txt`

推理摘要信息：

```
LLM Actor-Reflection Inference Summary
============================================================
Method: LLM Actor-Reflection
Reflection: Enabled
Config: default
Seed: 42
LLM API URL: https://api.openai.com/v1
Model: gpt-3.5-turbo
Temperature: 0.1
Total steps: 156
Total reward (manual): 1234.56
Total reward (from env): 1234.56
Final month: 3
Action files: 3
Reward detail files: 3
```

---

## 💰 Token 使用量估算

### Token 计算说明

每个 Step 需要：

#### 如果启用 Reflection（默认）

1. **Actor Prompt** (输入)
   - 状态描述：~40-60 tokens
   - 规则摘要：~20 tokens
   - Prompt 模板：~10 tokens
   - **总计输入**：~70-90 tokens

2. **Actor Response** (输出)
   - 功能ID（如 "13"）：~1-2 tokens
   - **总计输出**：~1-2 tokens

3. **Reflector Prompt** (输入)
   - 状态描述：~40-60 tokens
   - 规则摘要：~20 tokens
   - Actor动作：~2 tokens
   - Prompt 模板：~15 tokens
   - **总计输入**：~77-97 tokens

4. **Reflector Response** (输出)
   - 功能ID（如 "13"）：~1-2 tokens
   - **总计输出**：~1-2 tokens

**每个 Step 总 Token 量**：
- 输入：~147-187 tokens
- 输出：~2-4 tokens
- **合计**：~149-191 tokens/step

#### 如果禁用 Reflection (`--no-reflection`)

1. **Actor Prompt** (输入)：~70-90 tokens
2. **Actor Response** (输出)：~1-2 tokens

**每个 Step 总 Token 量**：
- 输入：~70-90 tokens
- 输出：~1-2 tokens
- **合计**：~71-92 tokens/step

---

### 完整 Episode Token 估算

#### 假设场景

- Episode 长度：~150-200 steps（典型值）
- 使用模型：`gpt-3.5-turbo`
- Reflection：启用

#### Token 使用量

**启用 Reflection**：
- 每个 Step：~149-191 tokens
- 150 Steps：~22,350 - 28,650 tokens
- 200 Steps：~29,800 - 38,200 tokens

**禁用 Reflection**：
- 每个 Step：~71-92 tokens
- 150 Steps：~10,650 - 13,800 tokens
- 200 Steps：~14,200 - 18,400 tokens

---

### 成本估算（OpenAI GPT-3.5-turbo）

#### 价格（2024年参考）

- **输入（Input）**：$0.50 / 1M tokens
- **输出（Output）**：$1.50 / 1M tokens

#### 单次 Episode 成本

**启用 Reflection**（150 steps）：
- 输入 Token：~14,850 tokens（平均）
- 输出 Token：~300 tokens（平均）
- 成本：
  - 输入：$0.0074
  - 输出：$0.0005
  - **总计**：**约 $0.008 / Episode**（约 ¥0.057）

**禁用 Reflection**（150 steps）：
- 输入 Token：~10,800 tokens（平均）
- 输出 Token：~150 tokens（平均）
- 成本：
  - 输入：$0.0054
  - 输出：$0.0002
  - **总计**：**约 $0.006 / Episode**（约 ¥0.043）

---

### 实际 Token 使用量跟踪

代码当前**不会自动统计 Token 使用量**，但你可以：

1. **查看 OpenAI 控制台**
   - 登录：https://platform.openai.com/usage
   - 查看实际使用量和费用

2. **修改代码添加统计**（可选）
   - 在 `llm_client.py` 中记录每次调用的 Token 数
   - 从 API 响应中获取 `usage` 字段

---

## 📊 运行前检查清单

### 必需设置

- [ ] ✅ OpenAI API Key 已设置（环境变量或命令行参数）
- [ ] ✅ 有足够的账号余额（建议至少 $1，约 ¥7）

### 可选设置

- [ ] ⬜ 是否启用 Reflection（默认启用，可加 `--no-reflection` 禁用节省成本）
- [ ] ⬜ 指定模型（默认 `gpt-3.5-turbo`，可用 `--model gpt-4` 但更贵）
- [ ] ⬜ 设置随机种子（`--seed 42` 可复现结果）
- [ ] ⬜ 指定输出目录（`--output-dir my_output`）

---

## 💡 节省 Token 的建议

### 1. 禁用 Reflection

如果对结果质量要求不高，可以禁用 Reflection：

```bash
python inference_llm.py --no-reflection
```

**节省**：~50% Token 使用量

---

### 2. 使用更便宜的模型

默认 `gpt-3.5-turbo` 已经很便宜了。如果使用 `gpt-4` 会更贵（约10倍）。

---

### 3. 限制 Episode 长度

如果 Episode 太长，可以修改环境配置减少最大步数（需要修改配置文件）。

---

## 📈 典型运行统计

### 示例运行（启用 Reflection）

```
Episode 长度：156 steps
Token 使用（估算）：
  - 输入：~14,800 tokens
  - 输出：~300 tokens
  - 总计：~15,100 tokens
成本（估算）：~$0.008（约 ¥0.057）
运行时间：~3-5分钟（取决于网络和API响应速度）
```

---

### 输出文件大小

- `actions_month_XX.txt`：~1-5 KB（取决于月份内的动作数）
- `rewards_month_XX.txt`：~5-20 KB（详细奖励分解）
- `rewards_episode_end.txt`：~2-10 KB
- `inference_summary.txt`：~0.5 KB

**总输出**：通常 < 100 KB

---

## ⚠️ 注意事项

1. **API 速率限制**
   - OpenAI 对免费账号有速率限制
   - 如果遇到限制，等待一会儿再继续

2. **成本控制**
   - 建议先运行一个 Episode 测试
   - 查看实际费用后再批量运行

3. **输出文件**
   - 每次运行会创建新的时间戳目录
   - 不会覆盖之前的输出

4. **网络连接**
   - 需要稳定的网络连接访问 OpenAI API
   - 如果网络不稳定，可能会有请求失败

---

## 📝 总结

### 输出内容

- ✅ **控制台**：运行进度、最终统计
- ✅ **动作文件**：每月的动作序列（`actions_month_XX.txt`）
- ✅ **奖励文件**：详细的奖励分解（`rewards_month_XX.txt`）
- ✅ **摘要文件**：推理配置和结果（`inference_summary.txt`）

### Token 使用量

- **启用 Reflection**：~150-190 tokens/step，约 $0.008/episode
- **禁用 Reflection**：~70-90 tokens/step，约 $0.006/episode

### 成本

- 单次 Episode：**约 ¥0.04 - 0.06**（非常便宜）
- 10次 Episode：**约 ¥0.4 - 0.6**
- 100次 Episode：**约 ¥4 - 6**

---

**最后更新**: 2025-12-05

