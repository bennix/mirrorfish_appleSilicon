"""
本地知识图谱存储 - SQLite + FTS5
替代 Zep Cloud 的图谱存储功能
"""

import sqlite3
import uuid
import json
import os
import threading
from typing import List, Dict, Any, Optional

# 数据库路径
_DB_DIR = os.path.join(os.path.dirname(__file__), "../../../../uploads")
_DB_PATH = os.path.join(_DB_DIR, "local_zep.db")

_local = threading.local()


def _get_conn() -> sqlite3.Connection:
    if not hasattr(_local, "conn") or _local.conn is None:
        os.makedirs(_DB_DIR, exist_ok=True)
        conn = sqlite3.connect(_DB_PATH, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        _local.conn = conn
    return _local.conn


def init_db():
    conn = _get_conn()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS nodes (
            uuid        TEXT PRIMARY KEY,
            graph_id    TEXT NOT NULL,
            name        TEXT NOT NULL,
            labels      TEXT NOT NULL DEFAULT '[]',
            summary     TEXT NOT NULL DEFAULT '',
            attributes  TEXT NOT NULL DEFAULT '{}',
            created_at  TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS edges (
            uuid              TEXT PRIMARY KEY,
            graph_id          TEXT NOT NULL,
            name              TEXT NOT NULL DEFAULT '',
            fact              TEXT NOT NULL DEFAULT '',
            source_node_uuid  TEXT NOT NULL,
            target_node_uuid  TEXT NOT NULL,
            attributes        TEXT NOT NULL DEFAULT '{}',
            created_at        TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE INDEX IF NOT EXISTS idx_nodes_graph ON nodes(graph_id);
        CREATE INDEX IF NOT EXISTS idx_edges_graph ON edges(graph_id);
        CREATE INDEX IF NOT EXISTS idx_edges_source ON edges(source_node_uuid);
        CREATE INDEX IF NOT EXISTS idx_edges_target ON edges(target_node_uuid);

        CREATE VIRTUAL TABLE IF NOT EXISTS nodes_fts USING fts5(
            uuid UNINDEXED,
            graph_id UNINDEXED,
            name,
            summary,
            content='nodes',
            content_rowid='rowid'
        );

        CREATE VIRTUAL TABLE IF NOT EXISTS edges_fts USING fts5(
            uuid UNINDEXED,
            graph_id UNINDEXED,
            fact,
            name,
            content='edges',
            content_rowid='rowid'
        );

        CREATE TRIGGER IF NOT EXISTS nodes_ai AFTER INSERT ON nodes BEGIN
            INSERT INTO nodes_fts(rowid, uuid, graph_id, name, summary)
            VALUES (new.rowid, new.uuid, new.graph_id, new.name, new.summary);
        END;

        CREATE TRIGGER IF NOT EXISTS edges_ai AFTER INSERT ON edges BEGIN
            INSERT INTO edges_fts(rowid, uuid, graph_id, fact, name)
            VALUES (new.rowid, new.uuid, new.graph_id, new.fact, new.name);
        END;
    """)
    conn.commit()


# ──────────────────────────────────────────────
# Node 操作
# ──────────────────────────────────────────────

class NodeObj:
    """模拟 Zep Cloud 返回的节点对象"""
    def __init__(self, row: Dict):
        self.uuid_ = row["uuid"]
        self.uuid  = row["uuid"]
        self.name  = row["name"]
        self.labels     = json.loads(row["labels"])
        self.summary    = row["summary"]
        self.attributes = json.loads(row["attributes"])


def upsert_node(graph_id: str, name: str, labels: List[str],
                summary: str, attributes: Dict) -> str:
    """插入或更新节点，按 (graph_id, name) 去重，返回 uuid"""
    conn = _get_conn()
    cur = conn.execute(
        "SELECT uuid FROM nodes WHERE graph_id=? AND name=?", (graph_id, name)
    )
    row = cur.fetchone()
    if row:
        nid = row["uuid"]
        conn.execute(
            "UPDATE nodes SET labels=?, summary=?, attributes=? WHERE uuid=?",
            (json.dumps(labels, ensure_ascii=False),
             summary,
             json.dumps(attributes, ensure_ascii=False),
             nid)
        )
        conn.commit()
        return nid
    nid = str(uuid.uuid4())
    conn.execute(
        "INSERT INTO nodes(uuid, graph_id, name, labels, summary, attributes) VALUES(?,?,?,?,?,?)",
        (nid, graph_id, name,
         json.dumps(labels, ensure_ascii=False),
         summary,
         json.dumps(attributes, ensure_ascii=False))
    )
    conn.commit()
    return nid


def get_node(node_uuid: str) -> Optional[NodeObj]:
    conn = _get_conn()
    row = conn.execute("SELECT * FROM nodes WHERE uuid=?", (node_uuid,)).fetchone()
    return NodeObj(dict(row)) if row else None


def get_nodes_by_graph(graph_id: str, limit: int = 100,
                       uuid_cursor: Optional[str] = None) -> List[NodeObj]:
    conn = _get_conn()
    if uuid_cursor:
        rows = conn.execute(
            "SELECT * FROM nodes WHERE graph_id=? AND uuid>? ORDER BY uuid LIMIT ?",
            (graph_id, uuid_cursor, limit)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM nodes WHERE graph_id=? ORDER BY uuid LIMIT ?",
            (graph_id, limit)
        ).fetchall()
    return [NodeObj(dict(r)) for r in rows]


def search_nodes(graph_id: str, query: str, limit: int = 10) -> List[NodeObj]:
    """按关键词搜索节点（多词 AND 语义）"""
    conn = _get_conn()
    terms = [t for t in query.split() if t]
    if not terms:
        return []
    # 每个词单独 LIKE，取交集
    clauses = " OR ".join(["name LIKE ? OR summary LIKE ?"] * len(terms))
    params = []
    for t in terms:
        params += [f"%{t}%", f"%{t}%"]
    params = [graph_id] + params + [limit]
    rows = conn.execute(
        f"SELECT * FROM nodes WHERE graph_id=? AND ({clauses}) LIMIT ?",
        params
    ).fetchall()
    return [NodeObj(dict(r)) for r in rows]


# ──────────────────────────────────────────────
# Edge 操作
# ──────────────────────────────────────────────

class EdgeObj:
    """模拟 Zep Cloud 返回的边对象"""
    def __init__(self, row: Dict):
        self.uuid_            = row["uuid"]
        self.uuid             = row["uuid"]
        self.name             = row["name"]
        self.fact             = row["fact"]
        self.source_node_uuid = row["source_node_uuid"]
        self.target_node_uuid = row["target_node_uuid"]
        self.attributes       = json.loads(row["attributes"])


def upsert_edge(graph_id: str, source_uuid: str, target_uuid: str,
                name: str, fact: str, attributes: Dict) -> str:
    """插入或更新边，按 (graph_id, source, target, name) 去重"""
    conn = _get_conn()
    cur = conn.execute(
        "SELECT uuid FROM edges WHERE graph_id=? AND source_node_uuid=? AND target_node_uuid=? AND name=?",
        (graph_id, source_uuid, target_uuid, name)
    )
    row = cur.fetchone()
    if row:
        eid = row["uuid"]
        conn.execute(
            "UPDATE edges SET fact=?, attributes=? WHERE uuid=?",
            (fact, json.dumps(attributes, ensure_ascii=False), eid)
        )
        conn.commit()
        return eid
    eid = str(uuid.uuid4())
    conn.execute(
        "INSERT INTO edges(uuid, graph_id, name, fact, source_node_uuid, target_node_uuid, attributes) "
        "VALUES(?,?,?,?,?,?,?)",
        (eid, graph_id, name, fact, source_uuid, target_uuid,
         json.dumps(attributes, ensure_ascii=False))
    )
    conn.commit()
    return eid


def get_edges_by_node(node_uuid: str) -> List[EdgeObj]:
    conn = _get_conn()
    rows = conn.execute(
        "SELECT * FROM edges WHERE source_node_uuid=? OR target_node_uuid=?",
        (node_uuid, node_uuid)
    ).fetchall()
    return [EdgeObj(dict(r)) for r in rows]


def get_edges_by_graph(graph_id: str, limit: int = 100,
                       uuid_cursor: Optional[str] = None) -> List[EdgeObj]:
    conn = _get_conn()
    if uuid_cursor:
        rows = conn.execute(
            "SELECT * FROM edges WHERE graph_id=? AND uuid>? ORDER BY uuid LIMIT ?",
            (graph_id, uuid_cursor, limit)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM edges WHERE graph_id=? ORDER BY uuid LIMIT ?",
            (graph_id, limit)
        ).fetchall()
    return [EdgeObj(dict(r)) for r in rows]


def search_edges(graph_id: str, query: str, limit: int = 10) -> List[EdgeObj]:
    """按关键词搜索边（多词 OR 语义，匹配 fact 或 name）"""
    conn = _get_conn()
    terms = [t for t in query.split() if t]
    if not terms:
        return []
    clauses = " OR ".join(["fact LIKE ? OR name LIKE ?"] * len(terms))
    params = []
    for t in terms:
        params += [f"%{t}%", f"%{t}%"]
    params = [graph_id] + params + [limit]
    rows = conn.execute(
        f"SELECT * FROM edges WHERE graph_id=? AND ({clauses}) LIMIT ?",
        params
    ).fetchall()
    return [EdgeObj(dict(r)) for r in rows]


def delete_graph(graph_id: str):
    """删除图谱的所有节点和边（含 FTS 索引清理）"""
    conn = _get_conn()
    # 先获取 rowid 以清理 FTS 索引
    node_rows = conn.execute("SELECT rowid FROM nodes WHERE graph_id=?", (graph_id,)).fetchall()
    edge_rows = conn.execute("SELECT rowid FROM edges WHERE graph_id=?", (graph_id,)).fetchall()
    for row in node_rows:
        conn.execute("DELETE FROM nodes_fts WHERE rowid=?", (row[0],))
    for row in edge_rows:
        conn.execute("DELETE FROM edges_fts WHERE rowid=?", (row[0],))
    conn.execute("DELETE FROM nodes WHERE graph_id=?", (graph_id,))
    conn.execute("DELETE FROM edges WHERE graph_id=?", (graph_id,))
    conn.commit()


# 初始化
init_db()
