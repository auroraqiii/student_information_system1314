"""考勤数据访问（X6：迟到、早退、缺勤）。

【设计说明】
    正常出勤也记一行（status='出勤'），否则算"出勤率"时没有分母。
    统计口径统一放在这里，界面只负责显示，不要在界面里再算一遍。
"""

from __future__ import annotations

import sqlite3

from dao.base_dao import BaseDAO


class AttendanceDAO(BaseDAO):
    table = "attendance"

    # ---------------- 写 ----------------
    def add(self, student_id: int, date: str, status: str,
            course_id: int | None = None, remark: str = "") -> int:
        return self._insert(
            "INSERT INTO attendance(student_id, course_id, date, status, remark) "
            "VALUES (?, ?, ?, ?, ?)",
            (student_id, course_id, date, status, remark or None),
        )

    def add_many(self, records: list[tuple[int, int | None, str, str, str]]) -> int:
        """批量登记：records 为 (student_id, course_id, date, status, remark)。
        整体一个事务，中途出错全部回滚。"""
        conn = self.conn
        try:
            conn.executemany(
                "INSERT INTO attendance(student_id, course_id, date, status, remark) "
                "VALUES (?, ?, ?, ?, ?)",
                [(r[0], r[1], r[2], r[3], r[4] or None) for r in records],
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        return len(records)

    def delete(self, attendance_id: int) -> int:
        return self.delete_by_id(attendance_id)

    # ---------------- 查 ----------------
    def list_by_student(self, student_id: int) -> list[sqlite3.Row]:
        """某个学生的考勤流水。字段：id, date, status, remark, cname。"""
        return self._rows(
            """
            SELECT a.id, a.date, a.status, a.remark, c.cname
              FROM attendance a
              LEFT JOIN course c ON c.id = a.course_id
             WHERE a.student_id = ?
             ORDER BY a.date DESC
            """,
            (student_id,),
        )

    def list_by_date(self, date: str, class_name: str = "") -> list[sqlite3.Row]:
        """某一天的考勤，可按班级筛。字段：id, sno, name, class_name, status, cname。"""
        sql = """
            SELECT a.id, st.sno, st.name, st.class_name, a.status, a.remark, c.cname
              FROM attendance a
              JOIN student st ON st.id = a.student_id
              LEFT JOIN course c ON c.id = a.course_id
             WHERE a.date = ?
        """
        params: list = [date]
        if class_name:
            sql += " AND st.class_name = ?"
            params.append(class_name)
        sql += " ORDER BY st.sno"
        return self._rows(sql, tuple(params))

    def list_by_class(self, class_name: str) -> list[sqlite3.Row]:
        return self._rows(
            """
            SELECT a.id, st.sno, st.name, a.date, a.status, c.cname
              FROM attendance a
              JOIN student st ON st.id = a.student_id
              LEFT JOIN course c ON c.id = a.course_id
             WHERE st.class_name = ?
             ORDER BY a.date DESC, st.sno
            """,
            (class_name,),
        )

    # ---------------- 统计 ----------------
    def summary_by_student(self, student_id: int) -> dict:
        """单个学生：各状态次数 + 出勤率。出勤率 = (总次数 - 缺勤) / 总次数。"""
        rows = self._rows(
            "SELECT status, COUNT(*) AS n FROM attendance WHERE student_id = ? GROUP BY status",
            (student_id,),
        )
        counts = {r["status"]: int(r["n"]) for r in rows}
        total = sum(counts.values())
        absent = counts.get("缺勤", 0)
        return {
            "total": total,
            "出勤": counts.get("出勤", 0),
            "迟到": counts.get("迟到", 0),
            "早退": counts.get("早退", 0),
            "缺勤": absent,
            "请假": counts.get("请假", 0),
            "rate": round((total - absent) / total, 4) if total else 0.0,
        }

    def summary_by_class(self, class_name: str) -> list[sqlite3.Row]:
        """全班每人一行：字段 sno, name, total, 缺勤, 迟到, 早退, 出勤率。

        用一条 SQL 分组算完，不要在 Python 里循环查库（答辩会问性能）。
        """
        return self._rows(
            """
            SELECT st.sno, st.name,
                   COUNT(a.id) AS total,
                   SUM(CASE WHEN a.status = '缺勤' THEN 1 ELSE 0 END) AS absent,
                   SUM(CASE WHEN a.status = '迟到' THEN 1 ELSE 0 END) AS late,
                   SUM(CASE WHEN a.status = '早退' THEN 1 ELSE 0 END) AS early,
                   ROUND(
                       1.0 * SUM(CASE WHEN a.status = '缺勤' THEN 0 ELSE 1 END) / COUNT(a.id), 4
                   ) AS rate
              FROM student st
              JOIN attendance a ON a.student_id = st.id
             WHERE st.class_name = ?
             GROUP BY st.id
             ORDER BY rate ASC, st.sno
            """,
            (class_name,),
        )

    def dates(self, limit: int = 30) -> list[str]:
        """有考勤记录的日期，倒序，供日期下拉框。"""
        rows = self._rows(
            "SELECT DISTINCT date FROM attendance ORDER BY date DESC LIMIT ?", (limit,)
        )
        return [r["date"] for r in rows]
