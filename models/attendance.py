"""考勤实体（X6：迟到、早退、缺勤）。"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

ATTEND_STATUSES = ("出勤", "迟到", "早退", "缺勤", "请假")
ABNORMAL = ("迟到", "早退", "缺勤")        # 统计"异常次数"时用


@dataclass
class Attendance:
    student_id: int
    date: str
    status: str = "出勤"
    course_id: int | None = None
    remark: str = ""
    id: int | None = None

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "Attendance":
        return cls(
            id=row["id"],
            student_id=row["student_id"],
            course_id=row["course_id"],
            date=row["date"],
            status=row["status"],
            remark=row["remark"] or "",
        )

    @property
    def is_abnormal(self) -> bool:
        return self.status in ABNORMAL

    def validate(self) -> list[str]:
        errors: list[str] = []
        if not self.date or len(self.date) != 10:
            errors.append("日期格式应为 YYYY-MM-DD")
        if self.status not in ATTEND_STATUSES:
            errors.append("考勤状态只能是 出勤 / 迟到 / 早退 / 缺勤 / 请假")
        return errors

    def __str__(self) -> str:
        return f"{self.date} {self.status}"
