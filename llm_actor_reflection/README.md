# LLM Actor-Reflection 模块

基于LLM的Actor-Reflection方法，作为强化学习的对照baseline。

## 模块结构

```
llm_actor_reflection/
├── __init__.py              # 模块导出
├── llm_client.py           # LLM API客户端（支持New-API、OpenAI等）
├── state_translator.py     # 状态转换器（将环境状态转为文本描述）
├── actor.py                # Actor组件（生成初始动作）
├── reflector.py            # Reflector组件（评估和改进动作）
├── action_validator.py     # 动作验证器（确保动作合法）
└── prompts.py              # Prompt模板管理
```

## 快速开始

```python
from llm_actor_reflection import (
    NewAPIClient,
    StateTranslator,
    Actor,
    Reflector,
    ActionValidator
)
from city_building_rl.envs.building_env_1117 import BuildingEnv1117

# 1. 创建LLM客户端
llm_client = NewAPIClient(
    base_url="http://localhost:3000/v1",
    api_key="sk-xxxxx..."
)

# 2. 创建组件
translator = StateTranslator()
actor = Actor(llm_client, model="gpt-3.5-turbo")
reflector = Reflector(llm_client, model="gpt-3.5-turbo")
validator = ActionValidator()

# 3. 在推理循环中使用
env = BuildingEnv1117(mode="inference")
obs, info = env.reset(seed=42)

while not done:
    # 转换状态
    state_text = translator.translate(env)
    rules = translator.get_reward_rules_summary()
    
    # Actor生成动作
    action = actor.generate_action(state_text, rules)
    
    # Reflector评估和改进
    final_action = reflector.reflect_and_decide(state_text, rules, action)
    
    # 验证并执行
    action_mask = env.get_action_mask()
    valid_action = validator.validate(str(final_action), action_mask)
    obs, reward, done, ... = env.step(valid_action)
```

## 运行推理

使用提供的推理脚本：

```bash
python inference_llm.py \
    --llm-api-url http://localhost:3000/v1 \
    --llm-api-key sk-xxxxx... \
    --model gpt-3.5-turbo \
    --seed 42
```

## 模块说明

### llm_client.py

LLM API客户端抽象，支持多种后端：

- `NewAPIClient`: 通过New-API调用（推荐）
- `OpenAIClient`: 直接调用OpenAI API

### state_translator.py

将环境状态转换为极简文本描述，用于LLM理解。

### actor.py

Actor组件，根据状态描述生成初始动作决策。

### reflector.py

Reflector组件，评估Actor的动作并改进。

### action_validator.py

验证LLM生成的动作，确保合法。

### prompts.py

管理Actor和Reflector使用的Prompt模板。

## 设计特点

1. **极简状态描述**: 最小化token消耗（~50-60 tokens）
2. **每次action都reflection**: 提高决策质量
3. **模块化设计**: 易于维护和扩展
4. **与PPO并行**: 使用相同的环境和配置

## 依赖

- `city_building_rl`: 环境代码（共享）
- `requests`: HTTP请求
- `numpy`: 数组处理

## 配置

通过环境变量或命令行参数配置：

- `NEW_API_BASE_URL`: New-API服务地址
- `NEW_API_KEY`: New-API的API Key
- `--llm-api-url`: 命令行参数
- `--llm-api-key`: 命令行参数

## 输出

推理结果保存在 `llm_output/llm_actor_<timestamp>/` 目录下，格式与PPO推理输出相同，便于对比分析。



