# 项目文件夹组织方案

## 📋 当前项目结构

```
building_rl/
├── train_ppo.py              # PPO训练脚本
├── inference_ppo.py          # PPO推理脚本
├── city_building_rl/         # 核心环境代码（共享）
│   ├── envs/
│   ├── config/
│   ├── core/
│   └── reward/
├── checkpoints/              # PPO模型checkpoints
├── inference_output/         # PPO推理输出
└── ...
```

## 🎯 设计目标

1. **与PPO并行**：LLM系统作为独立的baseline
2. **代码清晰**：模块化，易于维护
3. **共享资源**：复用环境、配置等
4. **易于扩展**：未来可以添加其他baseline

## 🏗️ 建议的文件夹结构

### 方案1：独立模块目录（推荐）✅

```
building_rl/
├── train_ppo.py                    # PPO训练脚本
├── inference_ppo.py                # PPO推理脚本
│
├── city_building_rl/               # 核心环境代码（共享）
│   ├── envs/
│   ├── config/
│   ├── core/
│   └── reward/
│
├── llm_actor_reflection/           # ⭐ NEW: LLM Actor-Reflection模块
│   ├── __init__.py
│   ├── llm_client.py               # LLM API客户端（支持New-API等）
│   ├── state_translator.py         # 状态转换为文本描述
│   ├── actor.py                    # Actor组件
│   ├── reflector.py                # Reflector组件
│   ├── action_validator.py         # 动作验证
│   └── prompts.py                  # Prompt模板管理
│
├── inference_llm.py                # ⭐ NEW: LLM推理脚本（与inference_ppo.py并行）
│
├── checkpoints/                    # PPO模型checkpoints
│   └── ppo_building_*.zip
│
├── inference_output/               # PPO推理输出
│   └── ppo_building_*/
│
└── llm_output/                     # ⭐ NEW: LLM推理输出（与PPO并行）
    └── llm_actor_*/
```

### 方案2：统一baselines目录

```
building_rl/
├── train_ppo.py
├── inference_ppo.py
│
├── city_building_rl/               # 核心环境代码（共享）
│
├── baselines/                      # ⭐ NEW: 所有baseline方法
│   ├── ppo/                        # PPO相关（可选，当前在根目录）
│   │   ├── train_ppo.py
│   │   └── inference_ppo.py
│   └── llm_actor_reflection/       # ⭐ NEW: LLM Actor-Reflection
│       ├── __init__.py
│       ├── llm_client.py
│       ├── state_translator.py
│       ├── actor.py
│       ├── reflector.py
│       └── ...
│
├── inference_llm.py                # 或在 baselines/llm_actor_reflection/inference.py
│
└── outputs/                        # 统一输出目录
    ├── ppo/                        # PPO输出
    └── llm/                        # LLM输出
```

### 方案3：最小改动（最简单）

```
building_rl/
├── train_ppo.py
├── inference_ppo.py
├── inference_llm.py                # ⭐ NEW: LLM推理脚本
│
├── city_building_rl/               # 核心环境代码（共享）
│
├── llm_baseline/                   # ⭐ NEW: LLM相关代码（简化命名）
│   ├── __init__.py
│   ├── client.py                   # LLM客户端
│   ├── translator.py               # 状态转换
│   ├── actor.py
│   └── reflector.py
│
├── checkpoints/                    # PPO checkpoints
├── inference_output/               # PPO输出
└── llm_output/                     # ⭐ NEW: LLM输出
```

## 💡 推荐方案：方案1（独立模块目录）

### 理由

1. **清晰的职责分离**
   - `city_building_rl/`: 环境代码（共享）
   - `llm_actor_reflection/`: LLM系统代码（独立）
   - 根目录脚本: 训练/推理入口

2. **与PPO并行**
   - `train_ppo.py` ↔ `inference_llm.py`（都是推理入口）
   - `checkpoints/` ↔ `llm_output/`（输出分开）

3. **易于扩展**
   - 未来可以添加其他baseline（如rule-based、other LLM方法）
   - 每个模块独立，互不干扰

4. **最小改动**
   - 不需要移动现有PPO代码
   - 只需要添加新目录和新脚本

### 详细目录结构

```
building_rl/
│
├── # ========== 训练/推理脚本（入口） ==========
├── train_ppo.py                          # PPO训练
├── inference_ppo.py                      # PPO推理
├── inference_llm.py                      # ⭐ LLM推理（新建）
│
├── # ========== 核心模块（共享） ==========
├── city_building_rl/                     # 环境代码
│   ├── envs/building_env_1117.py
│   ├── config/
│   ├── core/
│   └── reward/
│
├── # ========== LLM Actor-Reflection模块 ==========
├── llm_actor_reflection/                 # ⭐ 新建模块目录
│   ├── __init__.py
│   │
│   ├── llm_client.py                     # LLM API客户端
│   │   ├── class LLMClient (抽象基类)
│   │   ├── class NewAPIClient (New-API实现)
│   │   └── class OpenAIClient (OpenAI实现)
│   │
│   ├── state_translator.py               # 状态转换器
│   │   ├── class StateTranslator
│   │   └── def translate_to_text()
│   │
│   ├── actor.py                          # Actor组件
│   │   ├── class Actor
│   │   └── def generate_action()
│   │
│   ├── reflector.py                      # Reflector组件
│   │   ├── class Reflector
│   │   └── def reflect_and_improve()
│   │
│   ├── action_validator.py               # 动作验证
│   │   ├── def extract_action_id()
│   │   └── def validate_action()
│   │
│   └── prompts.py                        # Prompt模板
│       ├── ACTOR_PROMPT_TEMPLATE
│       └── REFLECTOR_PROMPT_TEMPLATE
│
├── # ========== 输出目录 ==========
├── checkpoints/                          # PPO模型
│   └── ppo_building_*.zip
│
├── inference_output/                     # PPO推理输出
│   └── ppo_building_*/
│       ├── actions_month_*.txt
│       └── rewards_month_*.txt
│
└── llm_output/                           # ⭐ LLM推理输出（新建）
    └── llm_actor_*/
        ├── actions_month_*.txt
        └── rewards_month_*.txt
```

## 📝 文件说明

### 1. `llm_actor_reflection/llm_client.py`

LLM API客户端抽象，支持多种后端：

```python
class LLMClient(ABC):
    """LLM客户端抽象接口"""
    def generate(prompt: str, max_tokens: int, temperature: float) -> str:
        pass

class NewAPIClient(LLMClient):
    """New-API客户端"""
    def __init__(self, base_url: str, api_key: str):
        ...

class OpenAIClient(LLMClient):
    """OpenAI客户端（可选，用于对比）"""
    ...
```

### 2. `llm_actor_reflection/state_translator.py`

将环境状态转换为极简文本描述：

```python
class StateTranslator:
    """状态转换器"""
    def translate(env, slot, config) -> str:
        """转换为极简状态描述"""
        # 返回类似: "状态: Slot 3(122.3,74.8): IND主功能..."
```

### 3. `llm_actor_reflection/actor.py`

Actor组件，生成初始动作：

```python
class Actor:
    def __init__(self, llm_client: LLMClient):
        self.llm_client = llm_client
    
    def generate_action(self, state_description: str) -> int:
        """生成动作（返回功能ID: 13/14/15/16/17）"""
        ...
```

### 4. `llm_actor_reflection/reflector.py`

Reflector组件，评估和改进动作：

```python
class Reflector:
    def __init__(self, llm_client: LLMClient):
        self.llm_client = llm_client
    
    def reflect(self, state_description: str, proposed_action: int) -> int:
        """评估动作，返回改进后的动作"""
        ...
```

### 5. `inference_llm.py`

推理脚本（与`inference_ppo.py`并行）：

```python
"""
LLM Actor-Reflection推理脚本

功能：
- 使用LLM Actor-Reflection方法运行episode
- 输出动作序列到文件
- 显示评估信息（总奖励等）
- 与PPO模型对比
"""

from llm_actor_reflection import Actor, Reflector, StateTranslator
from city_building_rl.envs.building_env_1117 import BuildingEnv1117
...

def main():
    # 创建环境
    # 创建LLM组件
    # 运行推理
    # 输出结果
```

## 🔄 使用示例

### 运行LLM推理

```bash
# 运行LLM Actor-Reflection推理
python inference_llm.py \
    --config city_building_rl/config/config.yaml \
    --llm-api-url http://localhost:3000/v1 \
    --llm-api-key sk-xxxxx... \
    --model gpt-3.5-turbo \
    --seed 42

# 与PPO推理对比
python inference_ppo.py --model ppo_building_final.zip --seed 42
```

### 代码中使用

```python
# inference_llm.py
from llm_actor_reflection import (
    NewAPIClient,
    Actor,
    Reflector,
    StateTranslator,
    ActionValidator
)
from city_building_rl.envs.building_env_1117 import BuildingEnv1117

# 创建LLM客户端
llm_client = NewAPIClient(
    base_url="http://localhost:3000/v1",
    api_key=os.getenv("NEW_API_KEY")
)

# 创建组件
translator = StateTranslator()
actor = Actor(llm_client)
reflector = Reflector(llm_client)
validator = ActionValidator()

# 创建环境
env = BuildingEnv1117(mode="inference")

# 运行推理
obs, info = env.reset(seed=42)
while not done:
    # 转换状态
    state_text = translator.translate(env, ...)
    
    # Actor生成动作
    action = actor.generate_action(state_text)
    
    # Reflector评估和改进
    final_action = reflector.reflect(state_text, action)
    
    # 验证并执行
    valid_action = validator.validate(final_action, env.get_action_mask())
    obs, reward, done, ... = env.step(valid_action)
```

## 📊 对比：PPO vs LLM

| 方面 | PPO | LLM Actor-Reflection |
|------|-----|---------------------|
| **入口脚本** | `train_ppo.py` / `inference_ppo.py` | `inference_llm.py` |
| **代码模块** | stable_baselines3 | `llm_actor_reflection/` |
| **输出目录** | `checkpoints/`, `inference_output/` | `llm_output/` |
| **共享资源** | `city_building_rl/` (环境、配置) | `city_building_rl/` (环境、配置) |

## 🎯 实施步骤

### Step 1: 创建目录结构

```bash
mkdir llm_actor_reflection
mkdir llm_output

# 创建模块文件
touch llm_actor_reflection/__init__.py
touch llm_actor_reflection/llm_client.py
touch llm_actor_reflection/state_translator.py
touch llm_actor_reflection/actor.py
touch llm_actor_reflection/reflector.py
touch llm_actor_reflection/action_validator.py
touch llm_actor_reflection/prompts.py
```

### Step 2: 创建推理脚本

```bash
touch inference_llm.py
```

### Step 3: 实现核心组件（按Phase 1-3逐步实现）

按照之前的设计文档逐步实现。

## ✅ 优势总结

1. **清晰的模块分离**：环境代码与baseline代码分开
2. **易于维护**：每个模块职责单一
3. **易于扩展**：可以轻松添加其他baseline
4. **与PPO并行**：结构对称，便于对比
5. **最小改动**：不需要修改现有代码

## 🤔 你觉得这个结构如何？

这个结构：
- ✅ 与PPO并行，结构清晰
- ✅ 模块化，易于维护
- ✅ 最小改动，不影响现有代码
- ✅ 易于扩展（未来可以添加其他baseline）

有什么需要调整的地方吗？



