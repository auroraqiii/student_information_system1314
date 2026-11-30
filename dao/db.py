"""数据库连接与初始化。

全项目只通过 get_conn() 拿连接 —— 单进程桌面程序共用一个连接就够了，
不要在别处再写 sqlite3.connect()，否则事务和 PRAGMA 设置会不一致。
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "db" / "app.db"
SCHEMA_PATH = BASE_DIR / "db" / "schema.sql"

_conn: sqlite3.Connection | None = None


def get_conn() -> sqlite3.Connection:
    """返回全局唯一连接（懒加载）。row_factory=Row，可以用 row['字段名'] 取值。"""
    global _conn
    if _conn is None:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        _conn = sqlite3.connect(DB_PATH)
        _conn.row_factory = sqlite3.Row
        _conn.execute("PRAGMA foreign_keys = ON")   # 打开外键，删除学生时才会拦住
    return _conn


def init_db() -> None:
    """按 schema.sql 建表。幂等：缺表就建，已有数据和表都不动。"""
    if not SCHEMA_PATH.exists():
        raise FileNotFoundError(f"找不到建表脚本：{SCHEMA_PATH}")
    sql = SCHEMA_PATH.read_text(encoding="utf-8")
    conn = get_conn()
    conn.executescript(sql)
    conn.commit()


def close_conn() -> None:
    global _conn
    if _conn is not None:
        _conn.close()
        _conn = None
