"""
Zep 兼容层：在实例化时动态选择云端或本地实现。

- 有 ZEP_API_KEY（且不是占位符）→ Zep Cloud
- 否则 → 本地 SQLite + LLM 知识图谱

用法：
    from ..utils.zep_compat import Zep, InternalServerError, EpisodeData, EntityEdgeSourceTarget
"""

import os
import logging

logger = logging.getLogger("mirofish.zep_compat")

# ── 始终可用：本地兼容数据类 ──
from .local_zep.client import (
    EpisodeData,
    EntityEdgeSourceTarget,
)

# ── 占位异常（本地模式用，云端模式时被真实异常覆盖） ──
try:
    from zep_cloud import InternalServerError  # type: ignore
except ImportError:
    class InternalServerError(Exception):  # type: ignore
        pass


def _is_real_key(key: str) -> bool:
    """判断是否为有效的真实 API Key（非空、非占位符）"""
    if not key or not key.strip():
        return False
    placeholders = {"your_zep_api_key_here", "your_api_key_here"}
    return key.strip() not in placeholders


class Zep:
    """
    动态 Zep 客户端工厂。
    每次实例化时检查 api_key / ZEP_API_KEY 环境变量，
    决定使用 Zep Cloud 还是本地 SQLite 实现。
    """

    def __new__(cls, api_key: str = None, **kwargs):
        # 优先使用传入的 api_key，否则读环境变量
        key = api_key or os.environ.get("ZEP_API_KEY", "")

        if _is_real_key(key):
            logger.info("Zep: 使用 Zep Cloud")
            try:
                from zep_cloud.client import Zep as ZepCloud  # type: ignore
                return ZepCloud(api_key=key, **kwargs)
            except Exception as e:
                logger.warning(f"Zep Cloud 初始化失败，回退到本地模式: {e}")

        logger.info("Zep: 使用本地知识图谱（SQLite + LLM）")
        from .local_zep.client import Zep as LocalZep
        return LocalZep(api_key=key)


__all__ = ["Zep", "InternalServerError", "EpisodeData", "EntityEdgeSourceTarget"]
