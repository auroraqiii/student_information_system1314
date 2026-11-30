"""成绩数据访问（P2 负责写入，P3 / P4 负责读取与聚合）。

已经实现了"取分数列表"和"联表查询"，P4 写统计函数时直接用，
不用再碰 SQL；P3 写录入界面时直接用 add / update_value。
"""

from __future__ import annotations

import sqlite3

from dao.base_dao import BaseDAO
from models.score import Score


class ScoreDAO(BaseDAO):
    table = "score"

    # ---------------- 写 ----------------
    def add(self, student_id: int, course_id: int, score: float, exam_date: str = "") -> int:
        """录入一条成绩。同一学生同一课程重复录入会抛 IntegrityError。"""
        return self._insert(
            "INSERT INTO score(student_id, course_id, score, exam_date) VALUES (?, ?, ?, ?)",
            (student_id, course_id, float(score), exam_date or None),
        )

    def add_many(self, records: list[tuple[int, int, float, str]]) -> int:
        """批量录入：records 为 (student_id, course_id, score, exam_date)。
        整体放一个事务，中途出错全部回滚（P3 的"批量录入"用它）。"""
        conn = self.conn
        try:
            conn.executemany(
                "INSERT INTO score(student_id, course_id, score, exam_date) VALUES (?, ?, ?, ?)",
                [(r[0], r[1], float(r[2]), r[3] or None) for r in records],
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        return len(records)

    def update_value(self, score_id: int, value: float, exam_date: str = "") -> int:
        return self._execute(
            "UPDATE score SET score = ?, exam_date = ? WHERE id = ?",
            (float(value), exam_date or None, score_id),
        )

    def delete(self, score_id: int) -> int:
        return self.delete_by_id(score_id)

    def delete_by_student(self, student_id: int) -> int:
        return self._execute("DELETE FROM score WHERE student_id = ?", (student_id,))

    # ---------------- 读 ----------------
    def get(self, score_id: int) -> Score | None:
        row = self._row("SELECT * FROM score WHERE id = ?", (score_id,))
        return Score.from_row(row) if row else None

    def fetch_course_scores(self, course_id: int) -> list[float]:
        """某门课的所有分数，P4 的统计函数直接吃这个列表。"""
        rows = self._rows("SELECT score FROM score WHERE course_id = ?", (course_id,))
        return [float(r["score"]) for r in rows]

    def fetch_student_scores(self, student_id: int) -> list[float]:
        rows = self._rows("SELECT score FROM score WHERE student_id = ?", (student_id,))
        return [float(r["score"]) for r in rows]

    # ---------------- 给 services 层准备的只读方法（P2/P3/P4 直接用，不用写 SQL） ----------------
    def fetch_all_scores(self) -> list[float]:
        """全库所有分数。`overall_pass_rate()` 用。"""
        rows = self._rows("SELECT score FROM score")
        return [float(r["score"]) for r in rows]

    def fetch_student_detail(self, student_id: int) -> list[sqlite3.Row]:
        """某个学生的每科成绩，带课程名。字段：cname, score, credit。

        `analysis.student_report()` 用：要写出"Python程序设计 48.5"这种原因文本，
        光有分数没有课程名不行。
        """
        return self._rows(
            """
            SELECT c.cname, c.credit, sc.score
              FROM score sc
              JOIN course c ON c.id = sc.course_id
             WHERE sc.student_id = ?
             ORDER BY sc.score
            """,
            (student_id,),
        )

    def fetch_class_detail(self, class_name: str) -> list[sqlite3.Row]:
        """某个班所有学生的每科成绩。字段：student_id, sno, name, cname, score。

        `analysis.class_warning()` 用：一次拿全，回 Python 里按学生分组，
        比在循环里一个个查数据库快得多（100 人 × 5 门 = 500 次查询 vs 1 次）。
        """
        return self._rows(
            """
            SELECT st.id AS student_id, st.sno, st.name, c.cname, sc.score
              FROM score sc
              JOIN student st ON st.id = sc.student_id
              JOIN course  c  ON c.id = sc.course_id
             WHERE st.class_name = ?
             ORDER BY st.sno, sc.score
            """,
            (class_name,),
        )

    def map_by_course(self, course_id: int) -> dict[int, float]:
        """某门课"学生 id → 分数"的字典。成绩录入页用它标出"已录过"的行。

        一次查完拿成字典，比在循环里一行一行查快得多
        （60 个学生就是 1 次查询 vs 60 次查询）。
        """
        rows = self._rows(
            "SELECT student_id, score FROM score WHERE course_id = ?", (course_id,)
        )
        return {int(r["student_id"]): float(r["score"]) for r in rows}

    def has_score(self, student_id: int, course_id: int) -> bool:
        """录入前判重，让界面能给出友好提示（数据库唯一约束是最后一道防线）。"""
        return self._row(
            "SELECT 1 FROM score WHERE student_id = ? AND course_id = ?",
            (student_id, course_id),
        ) is not None

    def search(
        self,
        keyword: str = "",
        class_name: str = "",
        course_id: int | None = None,
    ) -> list[sqlite3.Row]:
        """联表查询，返回原始行（字段：id, sno, name, class_name, cname, score, exam_date）。

        返回 Row 而不是实体，是因为这一行同时包含学生和课程信息，
        硬塞进 Score 实体反而别扭 —— 这是"按场景选择返回类型"的设计取舍。
        """
        sql = """
            SELECT sc.id, st.sno, st.name, st.class_name,
                   c.cname, sc.score, sc.exam_date
              FROM score sc
              JOIN student st ON st.id = sc.student_id
              JOIN course  c  ON c.id  = sc.course_id
             WHERE 1 = 1
        """
        params: list = []

        kw = keyword.strip()
        if kw:
            sql += " AND (st.sno LIKE ? OR st.name LIKE ?)"
            params.extend([f"%{kw}%", f"%{kw}%"])
        if class_name:
            sql += " AND st.class_name = ?"
            params.append(class_name)
        if course_id:
            sql += " AND sc.course_id = ?"
            params.append(course_id)

        sql += " ORDER BY st.sno, c.cno"
        return self._rows(sql, tuple(params))

    def total_by_class(self, class_name: str) -> list[sqlite3.Row]:
        """P4 的排名功能用：每人总分，降序。字段 sno, name, total, cnt。"""
        return self._rows(
            """
            SELECT st.sno, st.name, SUM(sc.score) AS total, COUNT(*) AS cnt
              FROM score sc
              JOIN student st ON st.id = sc.student_id
             WHERE st.class_name = ?
             GROUP BY st.id
             ORDER BY total DESC
            """,
            (class_name,),
        )
