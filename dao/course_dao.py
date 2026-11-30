"""课程数据访问（P1 组长，已完整实现；课程管理页由 P5 来做）。

X6 的课程不只是"名字 + 学分"，还要有老师、教室、星期、节次、容量，
因为要支撑"个人课表查看与导出"和"选课容量校验"。
"""

from __future__ import annotations

from dao.base_dao import BaseDAO
from models.course import Course


class CourseDAO(BaseDAO):
    table = "course"

    # ---------------- 增 ----------------
    def add(self, course: Course) -> int:
        return self._insert(
            "INSERT INTO course(cno, cname, credit, teacher, classroom, weekday, period, "
            "capacity, term) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (course.cno, course.cname, course.credit, course.teacher, course.classroom,
             course.weekday, course.period, course.capacity, course.term),
        )

    # ---------------- 改 ----------------
    def update(self, course: Course) -> int:
        if course.id is None:
            raise ValueError("更新时必须带 id")
        return self._execute(
            "UPDATE course SET cno = ?, cname = ?, credit = ?, teacher = ?, classroom = ?, "
            "weekday = ?, period = ?, capacity = ?, term = ? WHERE id = ?",
            (course.cno, course.cname, course.credit, course.teacher, course.classroom,
             course.weekday, course.period, course.capacity, course.term, course.id),
        )

    # ---------------- 查 ----------------
    def get(self, course_id: int) -> Course | None:
        row = self._row("SELECT * FROM course WHERE id = ?", (course_id,))
        return Course.from_row(row) if row else None

    def get_by_cno(self, cno: str) -> Course | None:
        row = self._row("SELECT * FROM course WHERE cno = ?", (cno,))
        return Course.from_row(row) if row else None

    def list_all(self) -> list[Course]:
        return [Course.from_row(r) for r in self._rows("SELECT * FROM course ORDER BY cno")]

    def list_by_term(self, term: str) -> list[Course]:
        rows = self._rows("SELECT * FROM course WHERE term = ? ORDER BY weekday, period", (term,))
        return [Course.from_row(r) for r in rows]

    def labels(self) -> list[str]:
        """下拉框用的显示文本列表，顺序与 list_all() 一致。"""
        return [c.label for c in self.list_all()]

    def cno_exists(self, cno: str, exclude_id: int | None = None) -> bool:
        sql = "SELECT 1 FROM course WHERE cno = ?"
        params: list = [cno]
        if exclude_id is not None:
            sql += " AND id <> ?"
            params.append(exclude_id)
        return self._row(sql, tuple(params)) is not None

    def terms(self) -> list[str]:
        rows = self._rows("SELECT DISTINCT term FROM course ORDER BY term DESC")
        return [r["term"] for r in rows] or ["2026-2027-1"]
