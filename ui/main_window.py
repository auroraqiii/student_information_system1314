"""主窗口

上面是标题和当前用户，下面是十个页签。
登录的人角色不一样，能看到的页签也不一样：
    教务管理员：全部
    教师：除了"用户与权限"
    学生：只有选课与课表、成绩查询、通知公告
"""

import tkinter as tk
from pathlib import Path
from tkinter import ttk

from ui.attendance_view import AttendanceView
from ui.change_view import ChangeView
from ui.course_view import CourseView
from ui.enroll_view import EnrollView
from ui.notice_view import NoticeView
from ui.score_entry_view import ScoreEntryView
from ui.score_query_view import ScoreQueryView
from ui.stats_view import StatsView
from ui.student_view import StudentView
from ui.user_view import UserView

LOGO_PATH = Path(__file__).resolve().parent.parent / "images" / "logo_32.png"


class MainWindow(ttk.Frame):
    def __init__(self, master, user, on_logout):
        super().__init__(master)

        self.user = user
        self.on_logout = on_logout

        self.build_ui()

    def build_ui(self):
        # ---------- 顶部标题栏 ----------
        header = ttk.Frame(self, padding=(18, 12))
        header.pack(fill="x")

        # 标题旁边放个小 logo
        try:
            logo = tk.PhotoImage(file=str(LOGO_PATH))
            logo_label = ttk.Label(header, image=logo)
            logo_label.image = logo     # 保留引用，不然图片不显示
            logo_label.pack(side="left", padx=(0, 8))
        except Exception:
            pass

        ttk.Label(header, text="学生信息管理系统",
                  font=("Microsoft YaHei", 15, "bold")).pack(side="left")

        ttk.Button(header, text="退出登录", command=self.on_logout).pack(side="right")
        ttk.Label(header, text="当前用户：" + str(self.user),
                  foreground="#555").pack(side="right", padx=14)

        ttk.Separator(self).pack(fill="x")

        # ---------- 页签 ----------
        notebook = ttk.Notebook(self, padding=(14, 10))
        notebook.pack(fill="both", expand=True)

        if self.can_see("学生档案"):
            notebook.add(StudentView(notebook), text="  学生档案  ")

        if self.can_see("课程管理"):
            notebook.add(CourseView(notebook), text="  课程管理  ")

        if self.can_see("选课与课表"):
            notebook.add(EnrollView(notebook), text="  选课与课表  ")

        if self.can_see("成绩录入"):
            notebook.add(ScoreEntryView(notebook), text="  成绩录入  ")

        if self.can_see("成绩查询"):
            notebook.add(ScoreQueryView(notebook), text="  成绩查询  ")

        if self.can_see("统计分析"):
            notebook.add(StatsView(notebook), text="  统计分析  ")

        if self.can_see("考勤管理"):
            notebook.add(AttendanceView(notebook), text="  考勤管理  ")

        if self.can_see("学籍异动"):
            notebook.add(ChangeView(notebook, user=self.user), text="  学籍异动  ")

        if self.can_see("通知公告"):
            notebook.add(NoticeView(notebook, publisher=str(self.user)),
                         text="  通知公告  ")

        if self.can_see("用户与权限"):
            notebook.add(UserView(notebook), text="  用户与权限  ")

    def can_see(self, page_name):
        # 教务管理员什么都能看
        if self.user.role == "admin":
            return True

        # 教师不能管账号
        if self.user.role == "teacher":
            if page_name == "用户与权限":
                return False
            return True

        # 学生只看跟自己有关的三个页面
        student_pages = ("选课与课表", "成绩查询", "通知公告")
        if page_name in student_pages:
            return True
        return False
