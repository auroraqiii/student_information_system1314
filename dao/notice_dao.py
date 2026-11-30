"""通知公告数据访问（X6：发布学校通知、活动公告）。"""

from __future__ import annotations

import sqlite3

from dao.base_dao import BaseDAO
from models.notice import Notice


class NoticeDAO(BaseDAO):
    table = "notice"

    def add(self, notice: Notice) -> int:
        return self._insert(
            "INSERT INTO notice(title, content, publisher, publish_date, pinned) "
            "VALUES (?, ?, ?, ?, ?)",
            (notice.title, notice.content, notice.publisher, notice.publish_date,
             1 if notice.pinned else 0),
        )

    def update(self, notice: Notice) -> int:
        if notice.id is None:
            raise ValueError("更新时必须带 id")
        return self._execute(
            "UPDATE notice SET title = ?, content = ?, publisher = ?, publish_date = ?, "
            "pinned = ? WHERE id = ?",
            (notice.title, notice.content, notice.publisher, notice.publish_date,
             1 if notice.pinned else 0, notice.id),
        )

    def delete(self, notice_id: int) -> int:
        return self.delete_by_id(notice_id)

    def get(self, notice_id: int) -> Notice | None:
        row = self._row("SELECT * FROM notice WHERE id = ?", (notice_id,))
        return Notice.from_row(row) if row else None

    def list_all(self, limit: int = 50) -> list[Notice]:
        """置顶的在最前，其余按发布日期倒序。"""
        rows = self._rows(
            "SELECT * FROM notice ORDER BY pinned DESC, publish_date DESC, id DESC LIMIT ?",
            (limit,),
        )
        return [Notice.from_row(r) for r in rows]

    def latest(self, n: int = 3) -> list[Notice]:
        return self.list_all(limit=n)
