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
from ui.score_entry_view import ScoreEntryView
from ui.stats_view import StatsView
from ui.student_view import StudentView
from ui.attendance_view import AttendanceView
from ui.enroll_view import EnrollView
from ui.notice_view import NoticeView
from ui.score_query_view import ScoreQueryView
from ui.user_view import UserView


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

        # ---------------- 5. 成绩查询（P1，已完成） ----------------
        notebook.add(ScoreQueryView(notebook), text="  成绩查询  ")

        # ---------------- 6. 统计分析（P2） ----------------
        notebook.add(StatsView(notebook), text="  统计分析  ")

        # ---------------- 7. 考勤管理（P3，已完成） ----------------
        notebook.add(AttendanceView(notebook), text="  考勤管理  ")

        # ---------------- 8. 学籍异动（P5，已完成） ----------------
        notebook.add(ChangeView(notebook, user=self.user), text="  学籍异动  ")

        # ---------------- 9. 通知公告（P4，已完成） ----------------
        notebook.add(NoticeView(notebook, publisher=str(self.user)), text="  通知公告  ")

        # ---------------- 10. 用户与权限（P1，已完成） ----------------
        notebook.add(UserView(notebook), text="  用户与权限  ")
