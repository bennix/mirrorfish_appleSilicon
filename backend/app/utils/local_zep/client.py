"""
本地 Zep 客户端 - 完整模拟 zep_cloud.client.Zep 接口
"""

import uuid as _uuid
from typing import List, Optional, Any
from dataclasses import dataclass, field

from . import storage as db
from .extractor import extract_graph


# ──────────────────────────────────────────────
# 兼容数据类（替代 zep_cloud 中的同名类）
# ──────────────────────────────────────────────

@dataclass
class EpisodeData:
    """模拟 zep_cloud.EpisodeData"""
    data: str
    type: str = "text"


@dataclass
class EntityEdgeSourceTarget:
    """模拟 zep_cloud.EntityEdgeSourceTarget（本地模式下仅占位）"""
    source: str = "Entity"
    target: str = "Entity"


class _FakeEpisode:
    """add_batch 返回的占位 Episode 对象（本地处理是同步的，立即完成）"""
    def __init__(self):
        self.uuid_ = str(_uuid.uuid4())
        self.uuid = self.uuid_
        self.processed = True


# ──────────────────────────────────────────────
# 搜索结果对象（模拟 Zep Cloud 返回结构）
# ──────────────────────────────────────────────

@dataclass
class GraphSearchResult:
    edges: List[Any] = field(default_factory=list)
    nodes: List[Any] = field(default_factory=list)

    @property
    def facts(self) -> List[str]:
        return [e.fact for e in self.edges if e.fact]


# ──────────────────────────────────────────────
# 子 API：graph.episode
# ──────────────────────────────────────────────

class GraphEpisodeAPI:
    def get(self, uuid_: str = "", **kwargs):
        """本地处理是同步的，episode 总是已处理完成"""
        return _FakeEpisode()


# ──────────────────────────────────────────────
# 子 API：graph.node
# ──────────────────────────────────────────────

class GraphNodeAPI:
    def get(self, uuid_: str):
        """获取单个节点"""
        return db.get_node(uuid_)

    def get_entity_edges(self, node_uuid: str) -> List[Any]:
        """获取节点的所有相关边"""
        return db.get_edges_by_node(node_uuid)

    def get_by_graph_id(self, graph_id: str,
                        limit: int = 100,
                        uuid_cursor: Optional[str] = None) -> List[Any]:
        """分页获取图谱中的所有节点"""
        return db.get_nodes_by_graph(graph_id, limit=limit, uuid_cursor=uuid_cursor)


# ──────────────────────────────────────────────
# 子 API：graph.edge
# ──────────────────────────────────────────────

class GraphEdgeAPI:
    def get_by_graph_id(self, graph_id: str,
                        limit: int = 100,
                        uuid_cursor: Optional[str] = None) -> List[Any]:
        """分页获取图谱中的所有边"""
        return db.get_edges_by_graph(graph_id, limit=limit, uuid_cursor=uuid_cursor)


# ──────────────────────────────────────────────
# 子 API：graph
# ──────────────────────────────────────────────

class GraphAPI:
    def __init__(self):
        self.node    = GraphNodeAPI()
        self.edge    = GraphEdgeAPI()
        self.episode = GraphEpisodeAPI()

    def create(self, graph_id: str, name: str = "", description: str = "", **kwargs):
        """创建图谱（本地模式下 SQLite 按需创建，此方法为 noop）"""
        pass

    def set_ontology(self, graph_ids=None, entities=None, edges=None, **kwargs):
        """设置本体（本地模式下由 LLM 自动推断实体类型，此方法为 noop）"""
        pass

    def add(self, graph_id: str, type: str = "text", data: str = "", **kwargs):
        """
        向图谱添加文本记忆。
        使用 LLM 从文本中提取实体和关系，存入本地 SQLite。
        """
        if not data or not data.strip():
            return

        entities, relations = extract_graph(data)

        # 将实体存为节点
        name_to_uuid = {}
        for ent in entities:
            name = ent.get("name", "").strip()
            if not name:
                continue
            etype = ent.get("type", "Entity")
            summary = ent.get("summary", "")
            labels = ["Entity", etype] if etype != "Entity" else ["Entity"]
            nid = db.upsert_node(
                graph_id=graph_id,
                name=name,
                labels=labels,
                summary=summary,
                attributes={},
            )
            name_to_uuid[name] = nid

        # 将关系存为边
        for rel in relations:
            src_name = rel.get("source", "").strip()
            tgt_name = rel.get("target", "").strip()
            relation  = rel.get("relation", "").strip()
            fact      = rel.get("fact", "").strip()

            if not src_name or not tgt_name:
                continue

            if src_name not in name_to_uuid:
                nid = db.upsert_node(graph_id, src_name, ["Entity"], "", {})
                name_to_uuid[src_name] = nid
            if tgt_name not in name_to_uuid:
                nid = db.upsert_node(graph_id, tgt_name, ["Entity"], "", {})
                name_to_uuid[tgt_name] = nid

            db.upsert_edge(
                graph_id=graph_id,
                source_uuid=name_to_uuid[src_name],
                target_uuid=name_to_uuid[tgt_name],
                name=relation,
                fact=fact or f"{src_name} {relation} {tgt_name}",
                attributes={},
            )

    def add_batch(self, graph_id: str,
                  episodes: List[EpisodeData]) -> List[_FakeEpisode]:
        """批量添加 episodes，逐条调用 add()，返回占位 Episode 列表"""
        result = []
        for ep in episodes:
            self.add(graph_id, type=ep.type, data=ep.data)
            result.append(_FakeEpisode())
        return result

    def search(self, graph_id: str, query: str, limit: int = 10,
               **kwargs) -> GraphSearchResult:
        """在图谱中搜索，返回相关的边和节点"""
        edges = db.search_edges(graph_id, query, limit=limit)
        nodes = db.search_nodes(graph_id, query, limit=limit)
        return GraphSearchResult(edges=edges, nodes=nodes)

    def delete(self, graph_id: str, **kwargs):
        """删除图谱（本地模式：删除所有相关节点和边）"""
        db.delete_graph(graph_id)


# ──────────────────────────────────────────────
# 顶层客户端
# ──────────────────────────────────────────────

class Zep:
    """
    本地 Zep 客户端，完整模拟 zep_cloud.client.Zep 接口。
    数据存储在本地 SQLite，实体提取由 ZenMux LLM 完成。
    """

    def __init__(self, api_key: Optional[str] = None, **kwargs):
        # api_key 参数保留但忽略（本地无需）
        self.graph = GraphAPI()
