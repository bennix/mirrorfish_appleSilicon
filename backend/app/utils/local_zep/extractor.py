"""
LLM 实体/关系提取器
用 ZenMux LLM 从自然语言文本中提取实体和关系，
模拟 Zep Cloud 内部的知识图谱构建过程
"""

import json
import re
import requests
from typing import List, Dict, Any, Tuple

from openai import OpenAI
from ...config import Config

_EXTRACT_PROMPT = """\
你是一个信息抽取专家。请仔细阅读下方【待分析文本】，从中提取真实存在的实体和关系。

【待分析文本】
{text}

【输出要求】
返回一个JSON对象，包含两个数组：
1. entities 数组：每项包含 name（实体的真实名称）、type（类型：Person/Organization/Location/Event/Topic/Concept）、summary（一句话描述）
2. relations 数组：每项包含 source（源实体真实名称）、relation（关系描述词）、target（目标实体真实名称）、fact（完整陈述句）

【注意】
- name/source/target 必须是文本中真实出现的具体名称，不能是"实体名称"、"源实体"等占位词
- 如文本中没有可提取内容，返回 {{"entities": [], "relations": []}}
- 只输出JSON，不要输出任何解释
"""


def extract_graph(text: str) -> Tuple[List[Dict], List[Dict]]:
    """
    从文本提取实体和关系

    Returns:
        (entities, relations)
        entities: [{"name", "type", "summary"}, ...]
        relations: [{"source", "relation", "target", "fact"}, ...]
    """
    if not text or not text.strip():
        return [], []

    try:
        _p = Config.get_role_llm_params('reasoning')
        api_key = _p['api_key']

        if api_key == 'ollama':
            # Ollama 原生 /api/chat，think:false 禁用独立思考字段
            ollama_base = _p['base_url'].rstrip('/').replace('/v1', '')
            payload = {
                "model": _p['model'],
                "messages": [{"role": "user", "content": _EXTRACT_PROMPT.format(text=text[:2000])}],
                "stream": False,
                "think": False,
                "options": {"temperature": 0.1},
            }
            r = requests.post(f"{ollama_base}/api/chat", json=payload, timeout=300)
            r.raise_for_status()
            raw = r.json().get("message", {}).get("content", "")
        else:
            # mlx-lm 或云端：使用 OpenAI 兼容接口
            client = OpenAI(api_key=api_key, base_url=_p['base_url'])
            prompt = _EXTRACT_PROMPT.format(text=text[:2000])
            if api_key == 'mlx':
                # Qwen3 思考模式会占满 token，/no_think 禁用思考直接输出答案
                prompt = prompt + "\n/no_think"
            kwargs = dict(
                model=_p['model'],
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=2048,
            )
            if api_key != 'mlx':
                kwargs["response_format"] = {"type": "json_object"}
            resp = client.chat.completions.create(**kwargs)
            raw = resp.choices[0].message.content or ""

        # qwen3 思考内容混在 content 里，JSON 答案在末尾 —— 从末尾反向提取最后一个完整 JSON
        raw = re.sub(r"<think>[\s\S]*?</think>", "", raw).strip()
        last_brace = raw.rfind('}')
        if last_brace == -1:
            return [], []
        depth = 0
        start = -1
        for i in range(last_brace, -1, -1):
            if raw[i] == '}':
                depth += 1
            elif raw[i] == '{':
                depth -= 1
                if depth == 0:
                    start = i
                    break
        if start == -1:
            return [], []
        raw = raw[start:last_brace + 1]

        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            return [], []

        entities = data.get("entities", [])
        relations = data.get("relations", [])
        return entities, relations
    except Exception:
        # 提取失败时静默返回空，不阻断主流程
        return [], []
