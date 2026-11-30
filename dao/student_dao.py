"""学生数据访问（P1 组长，已完整实现 —— 全组照抄的样板）。

X6 比"成绩管理"多了一个东西：学籍状态（在读 / 休学 / 退学）。
它由"学籍异动审批"来改，所以这里只提供 update_status() 这一个入口，
不要在界面里直接 UPDATE student —— 否则审批流程就形同虚设。
"""

from __future__ import annotations

from dao.base_dao import BaseDAO
from models.student import Student


class StudentDAO(BaseDAO):
    table = "student"

    # ---------------- 增 ----------------
    def add(self, student: Student) -> int:
        """插入并返回新 id。学号重复会抛 sqlite3.IntegrityError，由界面接住提示。"""
        return self._insert(
            "INSERT INTO student(sno, name, gender, class_name, major, status, enroll_year) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (student.sno, student.name, student.gender, student.class_name, student.major,
             student.status, student.enroll_year),
        )

    # ---------------- 改 ----------------
    def update(self, student: Student) -> int:
        if student.id is None:
            raise ValueError("更新时必须带 id")
        return self._execute(
            "UPDATE student SET sno = ?, name = ?, gender = ?, class_name = ?, major = ?, "
            "status = ?, enroll_year = ? WHERE id = ?",
            (student.sno, student.name, student.gender, student.class_name, student.major,
             student.status, student.enroll_year, student.id),
        )

    def update_status(self, student_id: int, status: str) -> int:
        """改学籍状态。只有"学籍异动审批通过"才应该调它。"""
        return self._execute("UPDATE student SET status = ? WHERE id = ?", (status, student_id))

    # ---------------- 删 ----------------
    def delete(self, student_id: int) -> int:
        """删除学生。已有成绩 / 选课 / 考勤记录时会被外键拦住（抛 IntegrityError）。"""
        return self.delete_by_id(student_id)

    # ---------------- 查 ----------------
    def get(self, student_id: int) -> Student | None:
        row = self._row("SELECT * FROM student WHERE id = ?", (student_id,))
        return Student.from_row(row) if row else None

    def get_by_sno(self, sno: str) -> Student | None:
        row = self._row("SELECT * FROM student WHERE sno = ?", (sno,))
        return Student.from_row(row) if row else None

    def search(self, keyword: str = "", class_name: str = "", status: str = "") -> list[Student]:
        """按关键字（学号/姓名模糊）+ 班级 + 学籍状态筛选，三个条件可任意组合。"""
        sql = "SELECT * FROM student WHERE 1 = 1"
        params: list = []

        kw = keyword.strip()
        if kw:
            sql += " AND (sno LIKE ? OR name LIKE ?)"
            params.extend([f"%{kw}%", f"%{kw}%"])
        if class_name:
            sql += " AND class_name = ?"
            params.append(class_name)
        if status:
            sql += " AND status = ?"
            params.append(status)

        sql += " ORDER BY sno"
        return [Student.from_row(row) for row in self._rows(sql, tuple(params))]

    def list_classes(self) -> list[str]:
        """所有班级，供下拉框使用。"""
        rows = self._rows("SELECT DISTINCT class_name FROM student ORDER BY class_name")
        return [row["class_name"] for row in rows]

    def sno_exists(self, sno: str, exclude_id: int | None = None) -> bool:
        """新增/编辑前的重复校验。编辑时要排除自己，否则会误判。"""
        sql = "SELECT 1 FROM student WHERE sno = ?"
        params: list = [sno]
        if exclude_id is not None:
            sql += " AND id <> ?"
            params.append(exclude_id)
        return self._row(sql, tuple(params)) is not None

    def count_by_class(self, class_name: str) -> int:
        row = self._row("SELECT COUNT(*) AS n FROM student WHERE class_name = ?", (class_name,))
        return int(row["n"]) if row else 0

    def count_by_status(self) -> dict:
        """各学籍状态的人数，首页概览用。"""
        rows = self._rows("SELECT status, COUNT(*) AS n FROM student GROUP BY status")
        return {r["status"]: int(r["n"]) for r in rows}
