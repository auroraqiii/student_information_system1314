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
from ui.student_view import StudentView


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

        # ---------------- 3. 选课与课表（P4） ----------------
        notebook.add(
            PlaceholderView(
                notebook,
                "选课与课表",
                "P4",
                [
                    "左侧选学生（按学号/姓名搜），右侧列出全部课程，带容量与已选人数",
                    "「选课」调 EnrollmentDAO.enroll；选之前先 can_enroll 问一句，好弹中文提示",
                    "「退课」调 drop（只改状态不删行，能查选课历史）",
                    "下方课表：按 星期 × 节次 显示，导出 CSV（调 exporter.export_timetable_csv）",
                    "同时显示已选总学分（credits_of），这是 X6 明确要求的",
                ],
                [
                    "EnrollmentDAO.enroll(student_id, course_id, term, today) -> int",
                    "EnrollmentDAO.drop(student_id, course_id, term) -> int",
                    "EnrollmentDAO.can_enroll(student_id, course_id, term, capacity) -> (bool, str)",
                    "EnrollmentDAO.timetable(student_id, term) -> list[Row]",
                    "EnrollmentDAO.list_by_student(student_id, term) -> list[Row]",
                    "EnrollmentDAO.credits_of(student_id, term) -> float",
                    "exporter.export_timetable_csv(path, student_id, term) -> int",
                ],
                view_file="ui/enroll_view.py",
            ),
            text="  选课与课表  ",
        )

        # ---------------- 4. 成绩录入（P1 组长） ----------------
        notebook.add(
            PlaceholderView(
                notebook,
                "成绩录入",
                "P1 组长",
                [
                    "选课程 → 表格列出「选了这门课」的学生（EnrollmentDAO.list_by_course）",
                    "逐行填分数，一次提交；也支持搜学号单条录入",
                    "校验：0~100、非数字提示、同一学生同一课程不能重复",
                    "重复录入时给出友好提示，不要直接抛数据库异常",
                    "录入完成后显示「本次成功 N 条，失败 M 条」",
                ],
                [
                    "ScoreDAO.add(student_id, course_id, score, exam_date) -> int",
                    "ScoreDAO.add_many(records: list[tuple]) -> int   # 整体事务，失败全回滚",
                    "ScoreDAO.has_score(student_id, course_id) -> bool",
                    "EnrollmentDAO.list_by_course(course_id, term) -> list[Row]",
                    "CourseDAO.list_all() -> list[Course]",
                ],
                view_file="ui/score_entry_view.py",
            ),
            text="  成绩录入  ",
        )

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

        # ---------------- 7. 考勤管理（P3） ----------------
        notebook.add(
            PlaceholderView(
                notebook,
                "考勤管理",
                "P3",
                [
                    "顶部选日期 + 班级 → 列出该班学生，逐行选「出勤/迟到/早退/缺勤/请假」",
                    "批量保存调 AttendanceDAO.add_many（一个事务，失败全回滚）",
                    "第二个子页：班级考勤汇总，按出勤率倒序，缺勤多的排最前",
                    "第三个子页：单个学生的考勤流水 + 各状态次数",
                    "统计公式统一用 AttendanceDAO.summary_*，别在界面里自己再算一遍",
                ],
                [
                    "AttendanceDAO.add(student_id, date, status, course_id, remark) -> int",
                    "AttendanceDAO.add_many(records: list[tuple]) -> int",
                    "AttendanceDAO.list_by_date(date, class_name) -> list[Row]",
                    "AttendanceDAO.summary_by_class(class_name) -> list[Row]",
                    "AttendanceDAO.summary_by_student(student_id) -> dict",
                    "AttendanceDAO.dates() -> list[str]",
                ],
                view_file="ui/attendance_view.py",
            ),
            text="  考勤管理  ",
        )

        # ---------------- 8. 学籍异动（P5，已完成） ----------------
        notebook.add(ChangeView(notebook, user=self.user), text="  学籍异动  ")

        # ---------------- 9. 通知公告（P4） ----------------
        notebook.add(
            PlaceholderView(
                notebook,
                "通知公告",
                "P4",
                [
                    "列表显示标题、发布人、日期，置顶的排最前（pinned=1）",
                    "新增 / 编辑 / 删除，正文用 tkinter.Text 多行输入",
                    "双击某条 → 弹窗看全文；置顶用 Checkbutton",
                    "这一页做起来最快，可以顺手把「选课与课表」的截图一起补了",
                ],
                [
                    "NoticeDAO.add(notice) -> int",
                    "NoticeDAO.update(notice) -> int",
                    "NoticeDAO.delete(notice_id) -> int",
                    "NoticeDAO.list_all(limit) -> list[Notice]",
                    "NoticeDAO.get(notice_id) -> Notice | None",
                ],
                view_file="ui/notice_view.py",
            ),
            text="  通知公告  ",
        )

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
