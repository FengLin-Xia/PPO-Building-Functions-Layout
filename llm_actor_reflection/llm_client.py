"""
LLM API客户端模块

支持多种LLM后端，包括New-API、OpenAI等。
"""

from abc import ABC, abstractmethod
from typing import Optional
import os
import requests
from typing import Dict, Any


class LLMClient(ABC):
    """LLM客户端抽象接口"""
    
    @abstractmethod
    def generate(
        self,
        prompt: str,
        model: str = "gpt-3.5-turbo",
        max_tokens: int = 10,
        temperature: float = 0.1
    ) -> str:
        """
        生成文本
        
        Args:
            prompt: 输入提示
            model: 模型名称
            max_tokens: 最大输出token数
            temperature: 温度参数（0-1，越低越确定性）
        
        Returns:
            LLM生成的文本
        """
        pass


class NewAPIClient(LLMClient):
    """New-API客户端
    
    通过New-API统一管理多种模型，支持OpenAI格式接口。
    """
    
    def __init__(
        self,
        base_url: str = "http://localhost:3000/v1",
        api_key: Optional[str] = None,
        timeout: int = 30
    ):
        """
        初始化New-API客户端
        
        Args:
            base_url: New-API服务地址
            api_key: API Key（如果为None，从环境变量NEW_API_KEY读取）
            timeout: 请求超时时间（秒）
        """
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key or os.getenv("NEW_API_KEY")
        self.timeout = timeout
        
        if not self.api_key:
            raise ValueError(
                "API Key is required. Provide it as parameter or set NEW_API_KEY environment variable."
            )
    
    def generate(
        self,
        prompt: str,
        model: str = "gpt-3.5-turbo",
        max_tokens: int = 10,
        temperature: float = 0.1
    ) -> str:
        """
        通过New-API生成文本
        
        Args:
            prompt: 输入提示
            model: 模型名称（在New-API中配置的）
            max_tokens: 最大输出token数
            temperature: 温度参数
        
        Returns:
            LLM生成的文本
        """
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        data = {
            "model": model,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "max_tokens": max_tokens,
            "temperature": temperature
        }
        
        try:
            response = requests.post(url, json=data, headers=headers, timeout=self.timeout)
            response.raise_for_status()
            result = response.json()
            return result["choices"][0]["message"]["content"].strip()
        except requests.exceptions.RequestException as e:
            # 提供更详细的错误信息
            if hasattr(e.response, 'status_code'):
                if e.response.status_code == 401:
                    raise RuntimeError(
                        f"New-API Authentication failed (401 Unauthorized). "
                        f"Please check:\n"
                        f"  1. API Key is correct in New-API management interface\n"
                        f"  2. API Key has permission to access the model\n"
                        f"  3. API Key format is correct (should start with 'sk-')\n"
                        f"Original error: {e}"
                    )
                elif e.response.status_code == 503:
                    raise RuntimeError(
                        f"New-API Service Unavailable (503). "
                        f"Please check:\n"
                        f"  1. Model channel is configured in New-API\n"
                        f"  2. Model channel status is normal\n"
                        f"  3. Model channel can connect to actual model API\n"
                        f"Original error: {e}"
                    )
            raise RuntimeError(f"Failed to call New-API: {e}")


class OpenAIClient(LLMClient):
    """OpenAI客户端（可选，用于直接调用OpenAI API）"""
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: str = "https://api.openai.com/v1",
        timeout: int = 30
    ):
        """
        初始化OpenAI客户端
        
        Args:
            api_key: OpenAI API Key（如果为None，从环境变量OPENAI_API_KEY读取）
            base_url: OpenAI API地址
            timeout: 请求超时时间（秒）
        """
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.timeout = timeout
        
        if not self.api_key:
            raise ValueError(
                "API Key is required. Provide it as parameter or set OPENAI_API_KEY environment variable."
            )
    
    def generate(
        self,
        prompt: str,
        model: str = "gpt-3.5-turbo",
        max_tokens: int = 10,
        temperature: float = 0.1
    ) -> str:
        """
        通过OpenAI API生成文本
        
        Args:
            prompt: 输入提示
            model: 模型名称
            max_tokens: 最大输出token数
            temperature: 温度参数
        
        Returns:
            LLM生成的文本
        """
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        data = {
            "model": model,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "max_tokens": max_tokens,
            "temperature": temperature
        }
        
        try:
            response = requests.post(url, json=data, headers=headers, timeout=self.timeout)
            response.raise_for_status()
            result = response.json()
            return result["choices"][0]["message"]["content"].strip()
        except requests.exceptions.RequestException as e:
            # 提供更详细的错误信息
            if hasattr(e, 'response') and e.response is not None:
                if e.response.status_code == 401:
                    raise RuntimeError(
                        f"OpenAI API Authentication failed (401 Unauthorized). "
                        f"Please check:\n"
                        f"  1. API Key is correct and valid\n"
                        f"  2. API Key format is correct (should start with 'sk-')\n"
                        f"  3. API Key has not expired\n"
                        f"  4. API Key has permission to access the model '{model}'\n"
                        f"  5. API Key is properly set (check OPENAI_API_KEY env or --llm-api-key parameter)\n"
                        f"Original error: {e}"
                    )
                elif e.response.status_code == 429:
                    raise RuntimeError(
                        f"OpenAI API Rate limit exceeded (429). "
                        f"Please wait and try again later.\n"
                        f"Original error: {e}"
                    )
            raise RuntimeError(f"Failed to call OpenAI API: {e}")


