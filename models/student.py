"""学生实体。"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

GENDERS = ("男", "女")
STATUSES = ("在读", "休学", "退学")


@dataclass
class Student:
    sno: str
    name: str
    gender: str = "男"
    class_name: str = ""
    major: str = ""
    status: str = "在读"
    enroll_year: int = 2025
    id: int | None = None

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "Student":
        """数据库行 → 实体对象。所有 DAO 都用它，避免各处手抄字段名。"""
        return cls(
            id=row["id"],
            sno=row["sno"],
            name=row["name"],
            gender=row["gender"],
            class_name=row["class_name"],
            major=row["major"] or "",
            status=row["status"],
            enroll_year=int(row["enroll_year"]),
        )

    def validate(self) -> list[str]:
        """返回错误信息列表，空列表表示校验通过。"""
        errors: list[str] = []
        if not self.sno.strip():
            errors.append("学号不能为空")
        elif not (self.sno.isdigit() and len(self.sno) == 8):
            errors.append("学号必须是 8 位数字（如 20250001）")
        if not self.name.strip():
            errors.append("姓名不能为空")
        elif len(self.name) > 20:
            errors.append("姓名不能超过 20 个字符")
        if self.gender not in GENDERS:
            errors.append("性别只能是 男 / 女")
        if not self.class_name.strip():
            errors.append("班级不能为空")
        if self.status not in STATUSES:
            errors.append("学籍状态只能是 在读 / 休学 / 退学")
        return errors

    def __str__(self) -> str:
        return f"{self.sno} {self.name}"
