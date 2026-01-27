"""
Actor组件模块

负责生成初始动作决策。
"""

from typing import Optional
from .llm_client import LLMClient
from .prompts import format_actor_prompt
from .action_validator import extract_action_id


class Actor:
    """Actor组件 - 生成初始动作决策"""
    
    def __init__(
        self,
        llm_client: LLMClient,
        model: str = "gpt-3.5-turbo",
        max_tokens: int = 10,
        temperature: float = 0.1
    ):
        """
        初始化Actor
        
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
    
    def generate_action(
        self,
        state_description: str,
        reward_rules: str
    ) -> Optional[int]:
        """
        生成初始动作
        
        Args:
            state_description: 状态描述文本
            reward_rules: 奖励规则摘要
        
        Returns:
            生成的功能ID（13/14/15/16/17），如果生成失败则返回None
        """
        # 格式化Prompt
        prompt = format_actor_prompt(state_description, reward_rules)
        
        # 调用LLM生成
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
            print(f"[Actor] Error generating action: {e}")
            return None



