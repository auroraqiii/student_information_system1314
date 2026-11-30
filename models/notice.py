"""通知公告实体（X6：发布学校通知、活动公告）。"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass


@dataclass
class Notice:
    title: str
    content: str = ""
    publisher: str = ""
    publish_date: str = ""
    pinned: bool = False
    id: int | None = None

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "Notice":
        return cls(
            id=row["id"],
            title=row["title"],
            content=row["content"] or "",
            publisher=row["publisher"] or "",
            publish_date=row["publish_date"] or "",
            pinned=bool(row["pinned"]),
        )

    def validate(self) -> list[str]:
        errors: list[str] = []
        if not self.title.strip():
            errors.append("标题不能为空")
        if not self.content.strip():
            errors.append("正文不能为空")
        return errors

    def __str__(self) -> str:
        return self.title
