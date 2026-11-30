"""成绩实体。"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass


@dataclass
class Score:
    student_id: int
    course_id: int
    score: float
    exam_date: str = ""
    id: int | None = None

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "Score":
        return cls(
            id=row["id"],
            student_id=row["student_id"],
            course_id=row["course_id"],
            score=float(row["score"]),
            exam_date=row["exam_date"] or "",
        )

    @property
    def is_pass(self) -> bool:
        return self.score >= 60

    def validate(self) -> list[str]:
        errors: list[str] = []
        try:
            value = float(self.score)
        except (TypeError, ValueError):
            return ["分数必须是数字"]
        if not 0 <= value <= 100:
            errors.append("分数必须在 0~100 之间")
        return errors

    def __str__(self) -> str:
        return f"成绩 {self.score}"
