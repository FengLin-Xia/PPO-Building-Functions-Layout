# LLM Actor-Reflection 系统设计文档（极简版）

## 📋 概述

使用LLM-based Actor-Reflection作为PPO对照系统。**核心设计原则：最大化简化状态描述，最小化token消耗。**

**关键决策:**
- ✅ 每次action都进行reflection（提高决策质量）
- ✅ 状态描述极简化（减少token，目标<100 tokens/step）
- ✅ Actor只输出功能ID数字（13/14/15/16/17）
- ✅ 支持直接接入LLM API

---

## 🏗️ 系统架构

### 工作流程

```
环境状态 
  ↓ (State Translator - 极简描述，~50 tokens)
Actor Prompt (~60 tokens)
  ↓ (Actor生成初始动作)
初始动作: "13"
  ↓ (Reflector评估，~50 tokens)
Reflector评估
  ↓ (如果建议改进)
最终动作: "15"
  ↓ (Action Validator)
环境执行
```

**每次action的总token估算: ~150-200 tokens**

---

## 📊 极简状态描述设计

### 状态描述模板

**核心思路**: 只包含决策必需的最小信息

```
状态: Slot {slot_id}({x},{y}): {main_type}主功能, 高{height}/{max}, 已建[{floors}], 本月{month}/{total}, 动作{count}/{budget}
规则: 13/14底层; 15非底层; 16顶层; 17非底层对齐; 主功能>50%; 连续<3层
```

**示例:**
```
状态: Slot 3(122.3,74.8): IND主功能, 高2/5, 已建[13,15], 本月1/10, 动作5/15
规则: 13/14底层; 15非底层; 16顶层; 17非底层对齐; 主功能>50%; 连续<3层
```

**Token估算: ~50-60 tokens**

### 已建楼层表示（极简）

如果slot已建楼层较多，只显示功能ID列表：

```
已建[13,15,15,17]  # 表示已建4层，功能分别是13,15,15,17
```

或只显示最近几层（如果需要）：
```
已建[...,15,15,17]  # 只显示最近3层
```

---

## 🤖 Actor设计

### Prompt模板（极简）

```
状态: Slot 3(122.3,74.8): IND主功能, 高2/5, 已建[13,15], 本月1/10, 动作5/15
规则: 13/14底层; 15非底层; 16顶层; 17非底层对齐; 主功能>50%; 连续<3层
选择功能ID (只输出数字, 13/14/15/16/17):
```

### 输出格式

**严格约束**: 只输出一个数字（13/14/15/16/17）

**输出解析**:
```python
import re

def extract_action_id(llm_output: str) -> int | None:
    """从LLM输出中提取功能ID"""
    match = re.search(r'\b(13|14|15|16|17)\b', llm_output)
    return int(match.group(1)) if match else None
```

### Token估算

- **输入**: ~50-60 tokens
- **输出**: ~1-2 tokens (只输出数字)
- **总计**: ~60 tokens per Actor call

---

## 🔄 Reflection设计

### Reflection流程

每次action都执行一次reflection：

1. **Actor生成初始动作**: "13"
2. **Reflector评估**: 评估是否符合规则，如果不符合建议改进
3. **最终决策**: 如果Reflector建议改进且建议合理，使用Reflector建议；否则使用Actor初始动作

### Reflector Prompt模板（极简）

```
评估动作{action}:
状态: Slot 3(122.3,74.8): IND主功能, 高2/5, 已建[13,15], 本月1/10, 动作5/15
规则: 13/14底层; 15非底层; 16顶层; 17非底层对齐; 主功能>50%; 连续<3层
是否符合规则? 如否, 输出改进的功能ID (13/14/15/16/17), 如是输出相同ID:
```

**Token估算: ~50-60 tokens**

### Reflection决策逻辑

```python
def reflection_decision(actor_action: int, reflector_suggestion: int) -> int:
    """
    决定使用Actor的初始动作还是Reflector的建议
    
    Args:
        actor_action: Actor生成的初始动作
        reflector_suggestion: Reflector建议的动作
    
    Returns:
        最终选择的动作
    """
    # 如果Reflector建议与Actor相同，直接使用
    if reflector_suggestion == actor_action:
        return actor_action
    
    # 如果Reflector建议不同，使用Reflector建议（Reflector认为需要改进）
    return reflector_suggestion
```

### Token优化策略

**策略1: 条件跳过Reflection**
- 如果Actor的动作明显符合规则（如底层选13/14），可以跳过Reflection
- 但这需要规则判断逻辑，可能增加代码复杂度

**策略2: 批量Reflection**
- 累积多个动作一起Reflection（但这不符合实时反馈的要求）

**建议**: 先实现每次都Reflection，然后根据实际效果和成本决定是否优化

---

## ⚙️ 动作验证和执行

### 验证流程

```python
def validate_and_execute_action(llm_action_output: str, action_mask: np.ndarray, env) -> int:
    """
    验证并执行动作
    
    Args:
        llm_action_output: LLM输出的动作（可能是数字或包含数字的文本）
        action_mask: 环境的动作掩码
        env: 环境实例
    
    Returns:
        验证后的合法动作ID
    """
    # 1. 提取功能ID
    action_id = extract_action_id(llm_action_output)
    
    # 2. 检查是否为合法功能ID
    if action_id not in [13, 14, 15, 16, 17]:
        return get_first_valid_action(action_mask)
    
    # 3. 检查动作掩码（确保动作在当前状态下合法）
    if not action_mask[action_id]:
        return get_first_valid_action(action_mask)
    
    return action_id

def get_first_valid_action(action_mask: np.ndarray) -> int:
    """获取第一个合法的动作（fallback机制）"""
    valid_actions = np.where(action_mask)[0]
    if len(valid_actions) > 0:
        return int(valid_actions[0])
    raise ValueError("No valid actions available")
```

---

## 🔧 LLM API接口设计

### 接口抽象

```python
from abc import ABC, abstractmethod
from typing import Optional

class LLMClient(ABC):
    """LLM客户端抽象接口"""
    
    @abstractmethod
    def generate(self, prompt: str, max_tokens: int = 10, temperature: float = 0.1) -> str:
        """
        生成文本
        
        Args:
            prompt: 输入提示
            max_tokens: 最大输出token数
            temperature: 温度参数（0-1，越低越确定性）
        
        Returns:
            LLM生成的文本
        """
        pass

class OpenAIClient(LLMClient):
    """OpenAI API客户端"""
    
    def __init__(self, model: str = "gpt-3.5-turbo", api_key: Optional[str] = None):
        self.model = model
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
    
    def generate(self, prompt: str, max_tokens: int = 10, temperature: float = 0.1) -> str:
        # 实现OpenAI API调用
        pass

class CustomAPIClient(LLMClient):
    """自定义API客户端（用户可以接入自己的API）"""
    
    def __init__(self, api_url: str, api_key: Optional[str] = None):
        self.api_url = api_url
        self.api_key = api_key
    
    def generate(self, prompt: str, max_tokens: int = 10, temperature: float = 0.1) -> str:
        # 实现自定义API调用
        pass
```

### 使用示例

```python
# 用户可以直接接入自己的API
llm_client = CustomAPIClient(api_url="https://your-api.com/chat", api_key="your-key")

# 或使用OpenAI
llm_client = OpenAIClient(model="gpt-3.5-turbo")
```

---

## 📊 Token使用估算

### 单步Token消耗

| 组件 | Input Tokens | Output Tokens | 总计 |
|------|-------------|---------------|------|
| Actor | ~60 | ~2 | ~62 |
| Reflector | ~60 | ~2 | ~62 |
| **单步总计** | ~120 | ~4 | **~124** |

### Episode Token消耗估算

假设一个episode有200步：
- **总Token**: 200 * 124 ≈ **24,800 tokens**
- 如果使用GPT-3.5-turbo ($0.0015/1K tokens):
  - **成本**: ~$0.037 per episode
- 如果使用GPT-4 ($0.03/1K tokens):
  - **成本**: ~$0.74 per episode

### 优化建议

1. **使用GPT-3.5-turbo**: 成本低，速度较快，质量通常足够
2. **缓存相同状态**: 相同状态相同动作可以缓存结果
3. **批量请求**: 如果API支持，可以批量发送请求

---

## 🚀 实现计划

### Phase 1: 核心组件（1-2天）

1. ✅ **State Translator**: 极简状态描述生成
2. ✅ **LLM Client抽象**: 支持自定义API接入
3. ✅ **Actor**: 基础动作生成
4. ✅ **Action Validator**: 动作验证和fallback
5. ✅ **基础推理脚本**: 运行一个episode（无reflection）

### Phase 2: Reflection机制（1天）

1. ✅ **Reflector**: Reflection评估
2. ✅ **Reflection流程**: Actor → Reflector → 最终决策
3. ✅ **完整推理脚本**: 带reflection的完整流程

### Phase 3: 优化和对比（1-2天）

1. ✅ **Token优化**: 进一步优化prompt长度
2. ✅ **与PPO对比**: 运行对比实验
3. ✅ **结果分析**: 性能对比和分析

---

## 📝 关键设计决策总结

### ✅ 已确定

1. **Reflection策略**: 每次action都执行reflection
2. **状态描述**: 极简描述（~50-60 tokens）
3. **输出格式**: Actor只输出功能ID数字（13/14/15/16/17）
4. **API接口**: 支持自定义API接入

### 🤔 待确认

1. **LLM选择**: 用户会接入哪个API？
2. **是否需要**: 
   - 历史决策上下文？（建议先不加，保持极简）
   - 奖励反馈？（建议先不加，保持零样本）
3. **Reflection优化**: 是否需要条件跳过reflection？

---

## 📋 下一步

1. **确认API接口**: 你准备接入哪个LLM API？有具体的接口格式吗？
2. **开始实现**: 我们可以先实现Phase 1的基础组件，你可以先测试一下状态描述和API调用
3. **迭代优化**: 根据实际效果调整prompt和流程

准备好后我们可以开始实现！
