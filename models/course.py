"""课程实体。"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

WEEKDAYS = {1: "周一", 2: "周二", 3: "周三", 4: "周四", 5: "周五", 6: "周六", 7: "周日"}


@dataclass
class Course:
    cno: str
    cname: str
    credit: float = 2.0
    teacher: str = ""
    classroom: str = ""
    weekday: int = 1          # 1=周一 … 7=周日
    period: str = "1-2节"
    capacity: int = 60
    term: str = "2026-2027-1"
    id: int | None = None

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "Course":
        return cls(
            id=row["id"],
            cno=row["cno"],
            cname=row["cname"],
            credit=float(row["credit"]),
            teacher=row["teacher"],
            classroom=row["classroom"],
            weekday=int(row["weekday"]),
            period=row["period"],
            capacity=int(row["capacity"]),
            term=row["term"],
        )

    @property
    def label(self) -> str:
        """下拉框显示用，例如 "C001 Python程序设计"。"""
        return f"{self.cno} {self.cname}"

    @property
    def weekday_name(self) -> str:
        return WEEKDAYS.get(self.weekday, str(self.weekday))

    @property
    def schedule(self) -> str:
        """课表里显示的时间地点，例如 "周一 1-2节 教2-301"。"""
        return f"{self.weekday_name} {self.period} {self.classroom}".strip()

    def validate(self) -> list[str]:
        errors: list[str] = []
        if not self.cno.strip():
            errors.append("课程编号不能为空")
        if not self.cname.strip():
            errors.append("课程名称不能为空")
        if not (0 < self.credit <= 20):
            errors.append("学分必须在 0~20 之间")
        if not (1 <= self.weekday <= 7):
            errors.append("星期必须在 1~7 之间")
        if self.capacity <= 0:
            errors.append("容量必须大于 0")
        return errors

    def __str__(self) -> str:
        return self.label
