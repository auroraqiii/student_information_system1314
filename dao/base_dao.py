"""DAO 基类。

【答辩要点】这是本项目"继承 + 模板方法"的落点：
    子类只声明 table，就自动拥有 delete_by_id / count / exists 等通用能力，
    各自再实现自己的 SQL。父类抽公共行为，子类只管差异 —— 这就是封装和继承。
"""

from __future__ import annotations

import sqlite3

from dao.db import get_conn


class BaseDAO:
    """所有 DAO 的父类。"""

    table: str = ""          # 子类必须覆盖，例如 table = "student"

    def __init__(self, conn: sqlite3.Connection | None = None) -> None:
        self.conn = conn or get_conn()

    # ---------------- 受保护的通用工具 ----------------
    def _rows(self, sql: str, params: tuple = ()) -> list[sqlite3.Row]:
        return self.conn.execute(sql, params).fetchall()

    def _row(self, sql: str, params: tuple = ()) -> sqlite3.Row | None:
        return self.conn.execute(sql, params).fetchone()

    def _execute(self, sql: str, params: tuple = ()) -> int:
        """执行写操作，返回受影响行数。"""
        cur = self.conn.execute(sql, params)
        self.conn.commit()
        return cur.rowcount

    def _insert(self, sql: str, params: tuple = ()) -> int:
        """执行 INSERT，返回新记录的自增 id。"""
        cur = self.conn.execute(sql, params)
        self.conn.commit()
        return int(cur.lastrowid or 0)

    # ---------------- 通用能力（子类直接继承） ----------------
    def delete_by_id(self, pk: int) -> int:
        return self._execute(f"DELETE FROM {self.table} WHERE id = ?", (pk,))

    def count(self) -> int:
        row = self._row(f"SELECT COUNT(*) AS n FROM {self.table}")
        return int(row["n"]) if row else 0

    def exists(self, pk: int) -> bool:
        return self._row(f"SELECT 1 FROM {self.table} WHERE id = ?", (pk,)) is not None
