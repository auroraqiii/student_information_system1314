"""主窗口：顶部用户栏 + 十个功能页（Notebook 标签）。

X6 学生信息管理系统 —— 九个业务页 + 一个系统页，正好对上任务书的六条要求：
    1 用户与权限   → 用户与权限（P1）
    2 学生信息与学籍 → 学生档案（P1，已完成）+ 学籍异动（P5）
    3 课程与教学    → 课程管理（P5）+ 选课与课表（P4）
    4 成绩与学业    → 成绩录入 / 成绩查询（P1）+ 统计分析（P2）
    5 考勤与日常    → 考勤管理（P3）
    6 通知公告      → 通知公告（P4）

分工：组长约 60%（框架 + 学生档案 + 成绩两块 + 权限），组员各一块。
组员完成后把对应的 PlaceholderView 换成自己的 View 类即可，只改 nb.add(...) 那一行。
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from models.user import User
from ui.change_view import ChangeView
from ui.course_view import CourseView
from ui.placeholder import PlaceholderView
from ui.score_entry_view import ScoreEntryView
from ui.student_view import StudentView
from ui.attendance_view import AttendanceView
from ui.enroll_view import EnrollView
from ui.notice_view import NoticeView


class MainWindow(ttk.Frame):
    def __init__(self, master, user: User, on_logout) -> None:
        super().__init__(master)
        self.user = user
        self.on_logout = on_logout
        self._build()

    def _build(self) -> None:
        header = ttk.Frame(self, padding=(18, 12))
        header.pack(fill="x")

        ttk.Label(
            header, text="学生信息管理系统",
            font=("Microsoft YaHei", 15, "bold"),
        ).pack(side="left")

        ttk.Button(header, text="退出登录", command=self.on_logout).pack(side="right")
        ttk.Label(
            header, text=f"当前用户：{self.user}", foreground="#555"
        ).pack(side="right", padx=14)

        ttk.Separator(self).pack(fill="x")

        notebook = ttk.Notebook(self, padding=(14, 10))
        notebook.pack(fill="both", expand=True)

        # ---------------- 1. 学生档案（P1 组长，已完整实现） ----------------
        notebook.add(StudentView(notebook), text="  学生档案  ")

        # ---------------- 2. 课程管理（P5，已完成） ----------------
        notebook.add(CourseView(notebook), text="  课程管理  ")

        # ---------------- 3. 选课与课表（P4，已完成） ----------------
        notebook.add(EnrollView(notebook), text="  选课与课表  ")

        # ---------------- 4. 成绩录入（P1 组长，已完整实现） ----------------
        notebook.add(ScoreEntryView(notebook), text="  成绩录入  ")

        # ---------------- 5. 成绩查询（P1 组长） ----------------
        notebook.add(
            PlaceholderView(
                notebook,
                "成绩查询",
                "P1 组长",
                [
                    "四个筛选条件：学号/姓名关键字、班级、课程、及格与否，可组合",
                    "表格显示：学号、姓名、班级、课程、成绩、考试日期",
                    "不及格的分数标红（Treeview 用 tag 设置前景色）",
                    "支持修改单条成绩、删除单条成绩",
                ],
                [
                    "ScoreDAO.search(keyword, class_name, course_id) -> list[sqlite3.Row]",
                    "ScoreDAO.update_value(score_id, value, exam_date) -> int",
                    "ScoreDAO.delete(score_id) -> int",
                ],
                view_file="ui/score_query_view.py",
            ),
            text="  成绩查询  ",
        )

        # ---------------- 6. 统计分析（P2） ----------------
        notebook.add(
            PlaceholderView(
                notebook,
                "统计分析",
                "P2",
                [
                    "选一门课 → 人数、平均分、最高分、最低分、及格率",
                    "分数段柱状图（0-59 / 60-69 / 70-79 / 80-89 / 90-100）",
                    "按班级出「总分 + 学分 + 排名」表，名次用 RANK 语义（并列同名次、下一名跳号）",
                    "先写函数再用 unittest 测一遍，别直接在界面上试",
                ],
                [
                    "stats.course_stats(course_id) -> dict          # 已实现，照它写",
                    "stats.rank_by_total(class_name) -> list[tuple[str, str, float, int]]",
                    "stats.score_distribution(course_id) -> dict",
                    "stats.overall_pass_rate() -> float",
                    "ScoreDAO.total_by_class(class_name) -> list[Row]",
                    "EnrollmentDAO.credits_of(student_id, term) -> float",
                ],
                view_file="ui/stats_view.py",
            ),
            text="  统计分析  ",
        )

        # ---------------- 7. 考勤管理（P3，已完成） ----------------
        notebook.add(AttendanceView(notebook), text="  考勤管理  ")

        # ---------------- 8. 学籍异动（P5，已完成） ----------------
        notebook.add(ChangeView(notebook, user=self.user), text="  学籍异动  ")

        # ---------------- 9. 通知公告（P4，已完成） ----------------
        notebook.add(NoticeView(notebook, publisher=str(self.user)), text="  通知公告  ")

        # ---------------- 10. 用户与权限（P1 组长） ----------------
        notebook.add(
            PlaceholderView(
                notebook,
                "用户与权限",
                "P1 组长",
                [
                    "账号列表：用户名、角色（教务管理员 / 教师 / 学生）、关联学号",
                    "新增账号、重置密码（改为 123456 并提示）、删除账号",
                    "权限：登录后按角色隐藏页签（学生只看自己成绩/课表/公告）",
                    "学生账号的用户名就是学号，登录后自动定位到自己那条记录",
                ],
                [
                    "UserDAO.list_all() -> list[User]",
                    "UserDAO.add(user) -> int",
                    "UserDAO.reset_password(username, new) -> int",
                    "UserDAO.delete(username) -> int",
                    "User.is_admin / User.is_student",
                ],
                view_file="ui/user_view.py",
            ),
            text="  用户与权限  ",
        )
