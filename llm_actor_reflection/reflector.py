"""
Reflector组件模块

负责评估和改进Actor生成的初始动作。
"""

from typing import Optional
from .llm_client import LLMClient
from .prompts import format_reflector_prompt
from .action_validator import extract_action_id


class Reflector:
    """Reflector组件 - 评估和改进动作决策"""
    
    def __init__(
        self,
        llm_client: LLMClient,
        model: str = "gpt-3.5-turbo",
        max_tokens: int = 10,
        temperature: float = 0.1
    ):
        """
        初始化Reflector
        
        Args:
            llm_client: LLM客户端实例
            model: 使用的模型名称
            max_tokens: 最大输出token数
            temperature: 温度参数（越低越确定性）
        """
        self.llm_client = llm_client
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature
    
    def reflect(
        self,
        state_description: str,
        reward_rules: str,
        proposed_action: int,
        diversity_info: str = ""
    ) -> Optional[int]:
        """
        评估和改进动作（增强版，包含多样性检查）
        
        Args:
            state_description: 状态描述文本
            reward_rules: 奖励规则摘要
            proposed_action: Actor提出的初始动作
            diversity_info: 多样性检查信息（可选）
        
        Returns:
            评估后的动作ID（可能与原始动作相同或改进后的），如果评估失败则返回None
        """
        # 格式化Prompt（包含多样性信息）
        prompt = format_reflector_prompt(
            state_description=state_description,
            reward_rules=reward_rules,
            proposed_action=proposed_action,
            diversity_info=diversity_info
        )
        
        # 调用LLM评估
        try:
            llm_output = self.llm_client.generate(
                prompt=prompt,
                model=self.model,
                max_tokens=self.max_tokens,
                temperature=self.temperature
            )
            
            # 提取动作ID
            action_id = extract_action_id(llm_output)
            return action_id
        except Exception as e:
            print(f"[Reflector] Error reflecting action: {e}")
            return None
    
    def reflect_and_decide(
        self,
        state_description: str,
        reward_rules: str,
        actor_action: int,
        diversity_info: str = ""
    ) -> int:
        """
        评估动作并决定最终动作（增强版，包含多样性检查）
        
        如果Reflector建议与Actor相同，使用Actor的动作；
        如果Reflector建议不同，使用Reflector的建议。
        
        Args:
            state_description: 状态描述文本
            reward_rules: 奖励规则摘要
            actor_action: Actor生成的初始动作
            diversity_info: 多样性检查信息（可选）
        
        Returns:
            最终决定的动作ID
        """
        reflector_suggestion = self.reflect(
            state_description=state_description,
            reward_rules=reward_rules,
            proposed_action=actor_action,
            diversity_info=diversity_info
        )
        
        # 如果Reflector评估失败，使用Actor的动作
        if reflector_suggestion is None:
            return actor_action
        
        # 如果Reflector建议与Actor相同，使用Actor的动作
        if reflector_suggestion == actor_action:
            return actor_action
        
        # 如果Reflector建议不同，使用Reflector的建议
        return reflector_suggestion



