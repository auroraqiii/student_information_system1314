"""账号数据访问（P1 组长）。

实训阶段明文比对密码；报告"改进方案"一节要写明生产环境应使用
hashlib.pbkdf2_hmac + 随机盐，这正好是加分点。
"""

from __future__ import annotations

import sqlite3

from dao.base_dao import BaseDAO
from models.user import User


class UserDAO(BaseDAO):
    table = "user"

    def authenticate(self, username: str, password: str) -> User | None:
        """登录校验。成功返回 User，失败返回 None。"""
        row = self._row(
            "SELECT * FROM user WHERE username = ? AND password = ?",
            (username.strip(), password),
        )
        return User.from_row(row) if row else None

    def add(self, user: User) -> int:
        return self._insert(
            "INSERT INTO user(username, password, role) VALUES (?, ?, ?)",
            (user.username, user.password, user.role),
        )

    def change_password(self, username: str, old: str, new: str) -> bool:
        """用户自己改密码。返回是否修改成功。"""
        if self.authenticate(username, old) is None:
            return False
        self._execute("UPDATE user SET password = ? WHERE username = ?", (new, username))
        return True

    def reset_password(self, username: str, new: str = "123456") -> int:
        """管理员重置密码，不需要旧密码。"""
        return self._execute("UPDATE user SET password = ? WHERE username = ?", (new, username))

    def set_role(self, username: str, role: str) -> int:
        return self._execute("UPDATE user SET role = ? WHERE username = ?", (role, username))

    def delete(self, username: str) -> int:
        """删除账号。用户名是唯一的，所以用它定位。"""
        return self._execute("DELETE FROM user WHERE username = ?", (username,))

    def get_by_username(self, username: str) -> User | None:
        row = self._row("SELECT * FROM user WHERE username = ?", (username,))
        return User.from_row(row) if row else None

    def list_all(self) -> list[User]:
        return [User.from_row(r) for r in self._rows("SELECT * FROM user ORDER BY role, username")]

    def username_exists(self, username: str) -> bool:
        return self._row("SELECT 1 FROM user WHERE username = ?", (username,)) is not None
