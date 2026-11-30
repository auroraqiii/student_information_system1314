"""选课数据访问（X6：在线选课 / 退课 / 课表查询）。

【设计说明·答辩会问】
    退课不删数据行，只把 status 改成"已退"。这样：
      1. 能查"这个学生这学期退过哪些课"，方便教务核查；
      2. 重新选同一门课时不会撞 UNIQUE 约束，只需要把状态改回来。
    这种"标记删除"在真实系统里非常常见，叫软删除。
"""

from __future__ import annotations

import sqlite3

from dao.base_dao import BaseDAO


class EnrollmentDAO(BaseDAO):
    table = "enrollment"

    # ---------------- 选课 / 退课 ----------------
    def enroll(self, student_id: int, course_id: int, term: str, today: str) -> int:
        """选课。已经退过的课再选回来，只改状态，不新增行。"""
        row = self._row(
            "SELECT id, status FROM enrollment WHERE student_id = ? AND course_id = ? AND term = ?",
            (student_id, course_id, term),
        )
        if row is None:
            return self._insert(
                "INSERT INTO enrollment(student_id, course_id, term, status, created_at) "
                "VALUES (?, ?, ?, '已选', ?)",
                (student_id, course_id, term, today),
            )
        if row["status"] == "已退":
            self._execute("UPDATE enrollment SET status = '已选', created_at = ? WHERE id = ?",
                          (today, row["id"]))
            return int(row["id"])
        raise sqlite3.IntegrityError("这门课已经选过了")

    def drop(self, student_id: int, course_id: int, term: str) -> int:
        """退课 = 改状态，不删行。"""
        return self._execute(
            "UPDATE enrollment SET status = '已退' WHERE student_id = ? AND course_id = ? AND term = ?",
            (student_id, course_id, term),
        )

    # ---------------- 校验（界面点之前先问一遍） ----------------
    def has_enrolled(self, student_id: int, course_id: int, term: str) -> bool:
        return self._row(
            "SELECT 1 FROM enrollment WHERE student_id = ? AND course_id = ? "
            "AND term = ? AND status = '已选'",
            (student_id, course_id, term),
        ) is not None

    def count_active(self, course_id: int, term: str) -> int:
        row = self._row(
            "SELECT COUNT(*) AS n FROM enrollment WHERE course_id = ? AND term = ? AND status = '已选'",
            (course_id, term),
        )
        return int(row["n"]) if row else 0

    def can_enroll(self, student_id: int, course_id: int, term: str, capacity: int) -> tuple[bool, str]:
        """返回 (能不能选, 不能选的原因)。界面直接拿原因弹提示。"""
        if self.has_enrolled(student_id, course_id, term):
            return False, "这门课你已经选过了"
        used = self.count_active(course_id, term)
        if used >= capacity:
            return False, f"这门课已满（{used}/{capacity} 人）"
        return True, ""

    # ---------------- 查询 ----------------
    def list_by_student(self, student_id: int, term: str) -> list[sqlite3.Row]:
        """某个学生这学期的选课（含已退的）。字段：enrollment_id, status, 课程信息。"""
        return self._rows(
            """
            SELECT e.id AS enrollment_id, e.status, e.created_at,
                   c.id AS course_id, c.cno, c.cname, c.credit,
                   c.teacher, c.classroom, c.weekday, c.period
              FROM enrollment e
              JOIN course c ON c.id = e.course_id
             WHERE e.student_id = ? AND e.term = ?
             ORDER BY c.weekday, c.period
            """,
            (student_id, term),
        )

    def timetable(self, student_id: int, term: str) -> list[sqlite3.Row]:
        """个人课表：只要选上的课，按星期和节次排序。"""
        return self._rows(
            """
            SELECT c.cno, c.cname, c.teacher, c.classroom, c.weekday, c.period, c.credit
              FROM enrollment e
              JOIN course c ON c.id = e.course_id
             WHERE e.student_id = ? AND e.term = ? AND e.status = '已选'
             ORDER BY c.weekday, c.period
            """,
            (student_id, term),
        )

    def list_by_course(self, course_id: int, term: str) -> list[sqlite3.Row]:
        """某门课的选课名单（教师视角）。字段：student_id, sno, name, class_name。

        `student_id` 必须带出来：成绩录入要拿它写入 score 表，
        只有学号是不够的（成绩表存的是 id 不是学号）。
        """
        return self._rows(
            """
            SELECT st.id AS student_id, st.sno, st.name, st.class_name
              FROM enrollment e
              JOIN student st ON st.id = e.student_id
             WHERE e.course_id = ? AND e.term = ? AND e.status = '已选'
             ORDER BY st.sno
            """,
            (course_id, term),
        )

    def credits_of(self, student_id: int, term: str) -> float:
        """已选课程总学分（X6 的"学分"口径）。"""
        row = self._row(
            """
            SELECT COALESCE(SUM(c.credit), 0) AS total
              FROM enrollment e
              JOIN course c ON c.id = e.course_id
             WHERE e.student_id = ? AND e.term = ? AND e.status = '已选'
            """,
            (student_id, term),
        )
        return float(row["total"]) if row else 0.0

    def terms(self) -> list[str]:
        """所有出现过的学期，供下拉框。"""
        rows = self._rows("SELECT DISTINCT term FROM enrollment ORDER BY term DESC")
        return [r["term"] for r in rows] or ["2026-2027-1"]
