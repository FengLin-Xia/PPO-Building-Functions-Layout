"""
Prompt模板管理模块

定义Actor和Reflector使用的Prompt模板。
"""

# Actor Prompt模板（增强版，明确主功能ID和层功能ID的使用）
ACTOR_PROMPT_TEMPLATE = """状态: {state}
规则: {rules}
选择功能ID (只输出数字, 0-11为主功能ID, 13/14/15/16/17为层功能ID):"""

# Reflector Prompt模板（增强版，包含多样性检查和主功能ID说明）
REFLECTOR_PROMPT_TEMPLATE = """评估动作{action}:
状态: {state}
规则: {rules}{diversity_section}
多样性检查规则:
- 如果当前建筑单一功能占比>70%,且动作会继续增加该功能,输出其他功能ID(0-11为主功能ID,13-17为层功能ID)
- 如果功能分布合理(单一功能占比≤70%),输出相同ID

输出功能ID (0-11为主功能ID, 13/14/15/16/17为层功能ID):"""


def format_actor_prompt(state_description: str, reward_rules: str) -> str:
    """
    格式化Actor Prompt
    
    Args:
        state_description: 状态描述
        reward_rules: 奖励规则摘要
    
    Returns:
        格式化后的Prompt
    """
    return ACTOR_PROMPT_TEMPLATE.format(
        state=state_description,
        rules=reward_rules
    )


def format_reflector_prompt(
    state_description: str,
    reward_rules: str,
    proposed_action: int,
    diversity_info: str = ""
) -> str:
    """
    格式化Reflector Prompt（增强版，包含多样性检查）
    
    Args:
        state_description: 状态描述
        reward_rules: 奖励规则摘要
        proposed_action: Actor提出的动作
        diversity_info: 多样性检查信息（可选）
    
    Returns:
        格式化后的Prompt
    """
    # 如果有多样性信息，添加到Prompt中
    if diversity_info:
        diversity_section = f"\n{diversity_info}"
    else:
        diversity_section = ""
    
    return REFLECTOR_PROMPT_TEMPLATE.format(
        action=proposed_action,
        state=state_description,
        rules=reward_rules,
        diversity_section=diversity_section
    )



