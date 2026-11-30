"""登录账号实体。

X6 要求三类角色：教务管理员、教师、学生。
权限控制最简单的做法：登录成功后按 role 决定显示哪些页签，
不要在每个按钮里零散地判断 —— 那样加一个角色就要改十处。
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

ROLES = {"admin": "教务管理员", "teacher": "教师", "student": "学生"}


@dataclass
class User:
    username: str
    password: str = ""
    role: str = "admin"
    id: int | None = None

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "User":
        return cls(
            id=row["id"],
            username=row["username"],
            password=row["password"],
            role=row["role"],
        )

    @property
    def role_name(self) -> str:
        return ROLES.get(self.role, self.role)

    @property
    def is_admin(self) -> bool:
        """教务管理员：所有功能都能用。"""
        return self.role == "admin"

    @property
    def is_teacher(self) -> bool:
        return self.role == "teacher"

    @property
    def is_student(self) -> bool:
        """学生账号的用户名就是学号，登录后据此定位自己的记录。"""
        return self.role == "student"

    def __str__(self) -> str:
        return f"{self.username}（{self.role_name}）"
