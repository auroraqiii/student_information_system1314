"""选课实体（X6：在线自主选课、退课）。"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

ENROLL_STATUSES = ("已选", "已退")


@dataclass
class Enrollment:
    student_id: int
    course_id: int
    term: str = "2026-2027-1"
    status: str = "已选"
    created_at: str = ""
    id: int | None = None

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "Enrollment":
        return cls(
            id=row["id"],
            student_id=row["student_id"],
            course_id=row["course_id"],
            term=row["term"],
            status=row["status"],
            created_at=row["created_at"] or "",
        )

    @property
    def is_active(self) -> bool:
        return self.status == "已选"

    def __str__(self) -> str:
        return f"选课 {self.student_id} → {self.course_id}（{self.status}）"
