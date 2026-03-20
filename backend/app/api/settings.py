"""
Settings API - 配置管理接口
支持读取/保存 .env 配置，以及实时测试 LLM 连接
"""

import os
import re
import time
from flask import request, jsonify
from openai import OpenAI
import urllib.request
import json as _json

from . import settings_bp
from ..config import Config
from ..utils.logger import get_logger

logger = get_logger('mirofish.settings')

# .env 文件路径
_ENV_PATH = os.path.join(os.path.dirname(__file__), '../../../.env')


def _read_env() -> dict:
    """读取 .env 文件，返回 key-value 字典"""
    result = {}
    if not os.path.exists(_ENV_PATH):
        return result
    with open(_ENV_PATH, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            if '=' in line:
                k, v = line.split('=', 1)
                result[k.strip()] = v.strip()
    return result


def _write_env(updates: dict):
    """将 updates 中的 key 写入 .env（保留注释和其他行）"""
    lines = []
    written_keys = set()

    if os.path.exists(_ENV_PATH):
        with open(_ENV_PATH, 'r', encoding='utf-8') as f:
            lines = f.readlines()

    new_lines = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith('#') or not stripped:
            new_lines.append(line)
            continue
        if '=' in stripped:
            k = stripped.split('=', 1)[0].strip()
            if k in updates:
                new_lines.append(f"{k}={updates[k]}\n")
                written_keys.add(k)
                continue
        new_lines.append(line)

    # 追加还没写入的 key
    for k, v in updates.items():
        if k not in written_keys:
            new_lines.append(f"{k}={v}\n")

    with open(_ENV_PATH, 'w', encoding='utf-8') as f:
        f.writelines(new_lines)


def _mask_key(key: str) -> str:
    """遮盖 API Key 只显示首尾各 6 位"""
    if not key or len(key) <= 12:
        return '••••••••'
    return key[:6] + '••••••••' + key[-6:]


# ─────────────────────────────────────────────
# GET /api/settings  — 读取当前配置（脱敏）
# ─────────────────────────────────────────────

@settings_bp.route('', methods=['GET'])
def get_settings():
    env = _read_env()
    llm_key = env.get('LLM_API_KEY', '') or Config.LLM_API_KEY or ''
    zep_key = env.get('ZEP_API_KEY', '') or Config.ZEP_API_KEY or ''

    def _ev(key, fallback=''):
        return env.get(key, '') or fallback

    return jsonify({
        'success': True,
        'data': {
            'llm': {
                'api_key_masked': _mask_key(llm_key),
                'api_key_set':    bool(llm_key),
                'base_url':       _ev('LLM_BASE_URL', Config.LLM_BASE_URL or ''),
                'model_name':     _ev('LLM_MODEL_NAME', Config.LLM_MODEL_NAME or ''),
            },
            'zep': {
                'api_key_masked': _mask_key(zep_key),
                'api_key_set':    bool(zep_key),
                'mode':           'cloud' if zep_key else 'local',
            },
            'roles': {
                'analysis':  {'provider': _ev('ANALYSIS_PROVIDER',  Config.ANALYSIS_PROVIDER),
                              'model':    _ev('ANALYSIS_MODEL',      Config.ANALYSIS_MODEL)},
                'agent':     {'provider': _ev('AGENT_PROVIDER',     Config.AGENT_PROVIDER),
                              'model':    _ev('AGENT_MODEL',         Config.AGENT_MODEL)},
                'reasoning': {'provider': _ev('REASONING_PROVIDER', Config.REASONING_PROVIDER),
                              'model':    _ev('REASONING_MODEL',     Config.REASONING_MODEL)},
                'report':    {'provider': _ev('REPORT_PROVIDER',    Config.REPORT_PROVIDER),
                              'model':    _ev('REPORT_MODEL',        Config.REPORT_MODEL)},
            },
            'ollama_base_url': _ev('OLLAMA_BASE_URL', Config.OLLAMA_BASE_URL),
        }
    })


# ─────────────────────────────────────────────
# POST /api/settings/test  — 测试 LLM 连接
# ─────────────────────────────────────────────

@settings_bp.route('/test', methods=['POST'])
def test_settings():
    body = request.get_json(silent=True) or {}
    api_key  = body.get('api_key', '').strip()
    base_url = body.get('base_url', '').strip()
    model    = body.get('model_name', '').strip()

    # 如果传入的是脱敏后的 key（含 •），则使用当前已保存的 key
    if '•' in api_key or not api_key:
        env = _read_env()
        api_key = env.get('LLM_API_KEY', '') or Config.LLM_API_KEY or ''

    if not api_key:
        return jsonify({'success': False, 'error': 'API Key 未填写'}), 400
    if not base_url:
        return jsonify({'success': False, 'error': 'Base URL 未填写'}), 400
    if not model:
        return jsonify({'success': False, 'error': '模型名称未填写'}), 400

    try:
        client = OpenAI(api_key=api_key, base_url=base_url)
        t0 = time.time()
        resp = client.chat.completions.create(
            model=model,
            messages=[{'role': 'user', 'content': 'Reply with exactly: OK'}],
            max_tokens=5,
            temperature=0,
        )
        latency_ms = int((time.time() - t0) * 1000)
        reply = (resp.choices[0].message.content or '').strip()
        return jsonify({
            'success': True,
            'data': {
                'latency_ms': latency_ms,
                'model':      model,
                'reply':      reply,
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400


# ─────────────────────────────────────────────
# POST /api/settings  — 保存配置到 .env
# ─────────────────────────────────────────────

@settings_bp.route('', methods=['POST'])
def save_settings():
    body = request.get_json(silent=True) or {}
    updates = {}

    llm = body.get('llm', {})
    api_key  = llm.get('api_key', '').strip()
    base_url = llm.get('base_url', '').strip()
    model    = llm.get('model_name', '').strip()

    # 只有不含 • 的才是新填入的 key
    if api_key and '•' not in api_key:
        updates['LLM_API_KEY'] = api_key
    if base_url:
        updates['LLM_BASE_URL'] = base_url
    if model:
        updates['LLM_MODEL_NAME'] = model

    zep = body.get('zep', {})
    zep_key = zep.get('api_key', '').strip()
    if zep_key and '•' not in zep_key:
        updates['ZEP_API_KEY'] = zep_key
    elif zep.get('clear_key'):
        updates['ZEP_API_KEY'] = ''

    # 角色模型分配
    roles = body.get('roles', {})
    for role in ('analysis', 'agent', 'reasoning', 'report'):
        r = roles.get(role, {})
        provider = r.get('provider', '').strip()
        model    = r.get('model', '').strip()
        if provider:
            updates[f'{role.upper()}_PROVIDER'] = provider
        if model:
            updates[f'{role.upper()}_MODEL'] = model

    ollama_url = body.get('ollama_base_url', '').strip()
    if ollama_url:
        updates['OLLAMA_BASE_URL'] = ollama_url

    if not updates:
        return jsonify({'success': False, 'error': '没有需要更新的配置'}), 400

    try:
        _write_env(updates)

        # 立即更新运行时 Config（无需重启）
        _sync = {
            'LLM_API_KEY': 'LLM_API_KEY', 'LLM_BASE_URL': 'LLM_BASE_URL',
            'LLM_MODEL_NAME': 'LLM_MODEL_NAME', 'ZEP_API_KEY': 'ZEP_API_KEY',
            'ANALYSIS_PROVIDER': 'ANALYSIS_PROVIDER', 'ANALYSIS_MODEL': 'ANALYSIS_MODEL',
            'AGENT_PROVIDER': 'AGENT_PROVIDER', 'AGENT_MODEL': 'AGENT_MODEL',
            'REASONING_PROVIDER': 'REASONING_PROVIDER', 'REASONING_MODEL': 'REASONING_MODEL',
            'REPORT_PROVIDER': 'REPORT_PROVIDER', 'REPORT_MODEL': 'REPORT_MODEL',
            'OLLAMA_BASE_URL': 'OLLAMA_BASE_URL',
        }
        for env_key, attr in _sync.items():
            if env_key in updates:
                setattr(Config, attr, updates[env_key])

        logger.info(f"配置已更新: {list(updates.keys())}")
        return jsonify({'success': True, 'message': '配置已保存'})
    except Exception as e:
        logger.error(f"保存配置失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


# ─────────────────────────────────────────────
# GET /api/settings/ollama-models  — 列出本地 Ollama 模型
# ─────────────────────────────────────────────

@settings_bp.route('/ollama-models', methods=['GET'])
def get_ollama_models():
    ollama_url = Config.OLLAMA_BASE_URL.rstrip('/')
    # /v1 → http://localhost:11434  ;  keep base
    tags_url = ollama_url.replace('/v1', '') + '/api/tags'
    try:
        req = urllib.request.Request(tags_url, headers={'Accept': 'application/json'})
        with urllib.request.urlopen(req, timeout=3) as resp:
            data = _json.loads(resp.read().decode())
        models = [m['name'] for m in data.get('models', [])]
        # 过滤掉纯 embedding 模型
        chat_models = [m for m in models if 'embed' not in m.lower()]
        return jsonify({'success': True, 'models': chat_models, 'all_models': models})
    except Exception as e:
        return jsonify({'success': False, 'models': [], 'error': str(e)})
