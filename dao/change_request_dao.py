"""学籍异动数据访问（X6：在线申请与审批）。

【这一块是 X6 真正的难点，答辩重点】
    审批不是"改个状态"就完了：
      休学通过 → 学生学籍变"休学"
      退学通过 → 学生学籍变"退学"
      复学通过 → 学生学籍变"在读"
      转专业通过 → 学籍不变，只记录审批结果
    两步必须在一个事务里，否则会出现"申请通过了但学生还是在读"的脏数据。
"""

from __future__ import annotations

import sqlite3

from dao.base_dao import BaseDAO
from models.change_request import STATUS_AFTER_APPROVE


class ChangeRequestDAO(BaseDAO):
    table = "change_request"

    # ---------------- 申请 ----------------
    def apply(self, student_id: int, type_: str, reason: str, apply_date: str) -> int:
        """提交申请。同一学生同一类型已有"待审批"时拒绝，防止重复提交。"""
        row = self._row(
            "SELECT 1 FROM change_request WHERE student_id = ? AND type = ? AND status = '待审批'",
            (student_id, type_),
        )
        if row is not None:
            raise sqlite3.IntegrityError(f"已有一条待审批的「{type_}」申请，请等待处理")
        return self._insert(
            "INSERT INTO change_request(student_id, type, reason, status, apply_date) "
            "VALUES (?, ?, ?, '待审批', ?)",
            (student_id, type_, reason, apply_date),
        )

    # ---------------- 审批 ----------------
    def approve(self, request_id: int, reviewer: str, review_date: str) -> str:
        """通过申请：改申请状态 + 联动改学生学籍，两步放一个事务里。

        返回审批后学生的学籍状态，界面可以直接显示"已通过，学籍改为休学"。
        """
        row = self._row(
            "SELECT id, student_id, type, status FROM change_request WHERE id = ?",
            (request_id,),
        )
        if row is None:
            raise ValueError("申请不存在")
        if row["status"] != "待审批":
            raise ValueError(f"这条申请已经是「{row['status']}」，不能重复审批")

        new_status = STATUS_AFTER_APPROVE.get(row["type"])
        conn = self.conn
        try:
            conn.execute(
                "UPDATE change_request SET status = '已通过', review_date = ?, reviewer = ? "
                "WHERE id = ?",
                (review_date, reviewer, request_id),
            )
            if new_status:
                conn.execute(
                    "UPDATE student SET status = ? WHERE id = ?",
                    (new_status, row["student_id"]),
                )
            conn.commit()
        except Exception:
            conn.rollback()          # 关键：任何一步失败就整体回滚
            raise
        return new_status or "（学籍不变）"

    def reject(self, request_id: int, reviewer: str, review_date: str) -> int:
        return self._execute(
            "UPDATE change_request SET status = '已驳回', review_date = ?, reviewer = ? "
            "WHERE id = ? AND status = '待审批'",
            (review_date, reviewer, request_id),
        )

    # ---------------- 查 ----------------
    def list_by_status(self, status: str = "") -> list[sqlite3.Row]:
        """审批列表。字段：id, sno, name, class_name, type, reason, status, apply_date。"""
        sql = """
            SELECT cr.id, st.sno, st.name, st.class_name,
                   cr.type, cr.reason, cr.status, cr.apply_date, cr.review_date, cr.reviewer
              FROM change_request cr
              JOIN student st ON st.id = cr.student_id
             WHERE 1 = 1
        """
        params: list = []
        if status:
            sql += " AND cr.status = ?"
            params.append(status)
        sql += " ORDER BY CASE cr.status WHEN '待审批' THEN 0 ELSE 1 END, cr.apply_date DESC"
        return self._rows(sql, tuple(params))

    def list_by_student(self, student_id: int) -> list[sqlite3.Row]:
        return self._rows(
            "SELECT * FROM change_request WHERE student_id = ? ORDER BY apply_date DESC",
            (student_id,),
        )

    def count_pending(self) -> int:
        row = self._row("SELECT COUNT(*) AS n FROM change_request WHERE status = '待审批'")
        return int(row["n"]) if row else 0

    def get(self, request_id: int) -> sqlite3.Row | None:
        return self._row("SELECT * FROM change_request WHERE id = ?", (request_id,))
