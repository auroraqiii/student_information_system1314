"""学籍异动申请实体（X6：在线申请与审批）。

状态流转是这一块的核心：
    提交 → 待审批 → （通过）已通过 / （驳回）已驳回
通过之后要联动改 student.status（休学/退学），这是"审批流程"真正的难点。
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

CHANGE_TYPES = ("转专业", "休学", "复学", "退学")
REQUEST_STATUSES = ("待审批", "已通过", "已驳回")

# 哪种异动通过后，学生学籍状态变成什么
STATUS_AFTER_APPROVE = {"休学": "休学", "退学": "退学", "复学": "在读"}


@dataclass
class ChangeRequest:
    student_id: int
    type: str
    reason: str = ""
    status: str = "待审批"
    apply_date: str = ""
    review_date: str = ""
    reviewer: str = ""
    id: int | None = None

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "ChangeRequest":
        return cls(
            id=row["id"],
            student_id=row["student_id"],
            type=row["type"],
            reason=row["reason"] or "",
            status=row["status"],
            apply_date=row["apply_date"] or "",
            review_date=row["review_date"] or "",
            reviewer=row["reviewer"] or "",
        )

    @property
    def is_pending(self) -> bool:
        return self.status == "待审批"

    def validate(self) -> list[str]:
        errors: list[str] = []
        if self.type not in CHANGE_TYPES:
            errors.append("异动类型只能是 转专业 / 休学 / 复学 / 退学")
        if self.type != "复学" and not self.reason.strip():
            errors.append("申请理由不能为空")
        return errors

    def __str__(self) -> str:
        return f"{self.type}（{self.status}）"
