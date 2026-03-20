"""
LLM客户端封装
统一使用OpenAI格式调用
"""

import json
import re
from typing import Optional, Dict, Any, List
from openai import OpenAI

from ..config import Config


def get_llm_for_role(role: str) -> 'LLMClient':
    """
    根据角色返回对应配置的 LLMClient。
    role: 'agent' | 'reasoning' | 'report'
    """
    params = Config.get_role_llm_params(role)
    return LLMClient(
        api_key=params['api_key'],
        base_url=params['base_url'],
        model=params['model'],
    )


class LLMClient:
    """LLM客户端"""
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None
    ):
        self.api_key = api_key or Config.LLM_API_KEY
        self.base_url = base_url or Config.LLM_BASE_URL
        self.model = model or Config.LLM_MODEL_NAME
        
        if not self.api_key:
            raise ValueError("LLM_API_KEY 未配置")
        
        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url
        )
    
    def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 4096,
        response_format: Optional[Dict] = None
    ) -> str:
        """
        发送聊天请求
        
        Args:
            messages: 消息列表
            temperature: 温度参数
            max_tokens: 最大token数
            response_format: 响应格式（如JSON模式）
            
        Returns:
            模型响应文本
        """
        kwargs = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        
        if response_format:
            kwargs["response_format"] = response_format
        
        response = self.client.chat.completions.create(**kwargs)
        msg = response.choices[0].message
        content = msg.content or ""
        # Ollama / mlx-lm 思考模型（qwen3 等）：reasoning 在独立字段，content 可能为空
        if not content.strip() and getattr(msg, 'reasoning', None):
            content = msg.reasoning or ""
        # 部分模型（如MiniMax M2.5）会在content中包含<think>思考内容，需要移除
        content = re.sub(r'<think>[\s\S]*?</think>', '', content).strip()
        return content
    
    def chat_json(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.3,
        max_tokens: int = 4096
    ) -> Dict[str, Any]:
        """
        发送聊天请求并返回JSON

        Ollama 模型（api_key='ollama'）不传 response_format，
        并从响应中提取第一个完整 JSON 对象。
        """
        # ollama 和 mlx-lm 均不支持 response_format，依赖后续 JSON 提取逻辑
        skip_json_mode = self.api_key in ('ollama', 'mlx')

        response = self.chat(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            response_format=None if skip_json_mode else {"type": "json_object"}
        )

        # 清理 markdown 代码块标记
        cleaned = response.strip()
        cleaned = re.sub(r'^```(?:json)?\s*\n?', '', cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r'\n?```\s*$', '', cleaned)
        cleaned = cleaned.strip()

        # 直接尝试解析
        if cleaned:
            try:
                return json.loads(cleaned)
            except json.JSONDecodeError:
                pass

        # 从响应中提取第一个完整 JSON 对象（兼容思考模型输出混杂文本的情况）
        start = cleaned.find('{')
        if start != -1:
            # 找到匹配的右括号
            depth = 0
            for i, ch in enumerate(cleaned[start:], start):
                if ch == '{':
                    depth += 1
                elif ch == '}':
                    depth -= 1
                    if depth == 0:
                        candidate = cleaned[start:i + 1]
                        try:
                            return json.loads(candidate)
                        except json.JSONDecodeError:
                            break

        raise ValueError(f"LLM返回的JSON格式无效: {cleaned[:200]}")

