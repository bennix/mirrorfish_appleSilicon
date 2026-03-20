"""
配置管理
统一从项目根目录的 .env 文件加载配置
"""

import os
from dotenv import load_dotenv

# 加载项目根目录的 .env 文件
# 路径: MiroFish/.env (相对于 backend/app/config.py)
project_root_env = os.path.join(os.path.dirname(__file__), '../../.env')

if os.path.exists(project_root_env):
    load_dotenv(project_root_env, override=True)
else:
    # 如果根目录没有 .env，尝试加载环境变量（用于生产环境）
    load_dotenv(override=True)


class Config:
    """Flask配置类"""
    
    # Flask配置
    SECRET_KEY = os.environ.get('SECRET_KEY', 'mirofish-secret-key')
    DEBUG = os.environ.get('FLASK_DEBUG', 'True').lower() == 'true'
    
    # JSON配置 - 禁用ASCII转义，让中文直接显示（而不是 \uXXXX 格式）
    JSON_AS_ASCII = False
    
    # LLM配置（统一使用OpenAI格式）
    LLM_API_KEY = os.environ.get('LLM_API_KEY')
    LLM_BASE_URL = os.environ.get('LLM_BASE_URL', 'https://api.openai.com/v1')
    LLM_MODEL_NAME = os.environ.get('LLM_MODEL_NAME', 'gpt-4o-mini')
    
    # Zep配置
    ZEP_API_KEY = os.environ.get('ZEP_API_KEY')
    
    # 文件上传配置
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50MB
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), '../uploads')
    ALLOWED_EXTENSIONS = {'pdf', 'md', 'txt', 'markdown'}
    
    # 文本处理配置
    DEFAULT_CHUNK_SIZE = 500  # 默认切块大小
    DEFAULT_CHUNK_OVERLAP = 50  # 默认重叠大小
    
    # OASIS模拟配置
    OASIS_DEFAULT_MAX_ROUNDS = int(os.environ.get('OASIS_DEFAULT_MAX_ROUNDS', '10'))
    OASIS_SIMULATION_DATA_DIR = os.path.join(os.path.dirname(__file__), '../uploads/simulations')
    
    # OASIS平台可用动作配置
    OASIS_TWITTER_ACTIONS = [
        'CREATE_POST', 'LIKE_POST', 'REPOST', 'FOLLOW', 'DO_NOTHING', 'QUOTE_POST'
    ]
    OASIS_REDDIT_ACTIONS = [
        'LIKE_POST', 'DISLIKE_POST', 'CREATE_POST', 'CREATE_COMMENT',
        'LIKE_COMMENT', 'DISLIKE_COMMENT', 'SEARCH_POSTS', 'SEARCH_USER',
        'TREND', 'REFRESH', 'DO_NOTHING', 'FOLLOW', 'MUTE'
    ]
    
    # Report Agent配置
    REPORT_AGENT_MAX_TOOL_CALLS = int(os.environ.get('REPORT_AGENT_MAX_TOOL_CALLS', '5'))
    REPORT_AGENT_MAX_REFLECTION_ROUNDS = int(os.environ.get('REPORT_AGENT_MAX_REFLECTION_ROUNDS', '2'))
    REPORT_AGENT_TEMPERATURE = float(os.environ.get('REPORT_AGENT_TEMPERATURE', '0.5'))

    # ── 角色模型分配 ──
    # provider: 'zenmux'（云端） | 'ollama'（本地 Ollama） | 'mlx'（本地 mlx-lm，Apple Silicon 专用）
    OLLAMA_BASE_URL  = os.environ.get('OLLAMA_BASE_URL', 'http://localhost:11434/v1')
    MLX_BASE_URL     = os.environ.get('MLX_BASE_URL',    'http://localhost:8080/v1')
    AGENT_PROVIDER   = os.environ.get('AGENT_PROVIDER',     'zenmux')
    AGENT_MODEL      = os.environ.get('AGENT_MODEL',        '')
    REASONING_PROVIDER = os.environ.get('REASONING_PROVIDER', 'zenmux')
    REASONING_MODEL    = os.environ.get('REASONING_MODEL',     '')
    REPORT_PROVIDER  = os.environ.get('REPORT_PROVIDER',    'zenmux')
    REPORT_MODEL     = os.environ.get('REPORT_MODEL',       '')
    ANALYSIS_PROVIDER = os.environ.get('ANALYSIS_PROVIDER', 'zenmux')  # 文件分析 / 本体生成
    ANALYSIS_MODEL    = os.environ.get('ANALYSIS_MODEL',    '')

    @classmethod
    def get_role_llm_params(cls, role: str) -> dict:
        """
        返回指定角色的 (api_key, base_url, model) 字典。
        role: 'agent' | 'reasoning' | 'report'
        """
        provider = getattr(cls, f'{role.upper()}_PROVIDER', 'zenmux')
        model    = getattr(cls, f'{role.upper()}_MODEL', '') or cls.LLM_MODEL_NAME or 'openai/gpt-4.1-mini'
        if provider == 'ollama':
            return {
                'api_key':  'ollama',
                'base_url': cls.OLLAMA_BASE_URL,
                'model':    model,
            }
        if provider == 'mlx':
            return {
                'api_key':  'mlx',
                'base_url': cls.MLX_BASE_URL,
                'model':    model,
            }
        return {
            'api_key':  cls.LLM_API_KEY,
            'base_url': cls.LLM_BASE_URL,
            'model':    model,
        }

    @classmethod
    def validate(cls):
        """验证必要配置（ZEP_API_KEY 为可选，留空则使用本地 SQLite 模式）"""
        errors = []
        if not cls.LLM_API_KEY:
            errors.append("LLM_API_KEY 未配置")
        return errors

