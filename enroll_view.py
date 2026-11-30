"""选课与课表（P4 负责）。

X6 要求"在线自主选课、退课，个人课表查看与导出"：
    左边选学生、右边选课程，选课/退课前先问 DAO 能不能选（把原因转成中文提示），
    下面用「星期 × 节次」的表格显示他这学期的课表，并可导出 CSV 给 Excel 打开。

【结构模板】照 ui/student_view.py 的四段式：
    顶部筛选（学期 / 班级 / 学生关键字）
    左右分栏（学生列表 + 课程列表，带容量与已选人数）
    操作区（选课 / 退课 / 刷新 / 导出课表）
    底部两个子页（本周课表 / 选课记录，含已退）

【答辩要点】退课是软删除：只把 enrollment.status 改成"已退"，不删数据行，
所以课表里那门课消失了，但"选课记录"子页还能看到"已退"的历史。
"""

from __future__ import annotations

import sqlite3
import tkinter as tk
from datetime import date
from tkinter import filedialog, messagebox, ttk

from dao.course_dao import CourseDAO
from dao.enrollment_dao import EnrollmentDAO
from dao.student_dao import StudentDAO
from models.course import WEEKDAYS
from services.exporter import export_timetable_csv

ALL_CLASSES = "全部班级"
TIMETABLE_WEEKDAYS = (1, 2, 3, 4, 5)          # 课表按工作日画，周六日要加就改这一行
DEFAULT_PERIODS = ("1-2节", "3-4节", "5-6节", "7-8节")


class EnrollView(ttk.Frame):
    STUDENT_COLUMNS = (
        ("sno", "学号", 100),
        ("name", "姓名", 78),
        ("class_name", "班级", 92),
        ("status", "学籍", 54),
    )

    COURSE_COLUMNS = (
        ("cno", "编号", 58),
        ("cname", "课程名称", 132),
        ("credit", "学分", 44),
        ("schedule", "上课时间", 100),
        ("teacher", "教师", 60),
        ("seats", "已选/容量", 82),
        ("state", "我的状态", 76),
    )

    def __init__(self, master) -> None:
        super().__init__(master, padding=12)
        self.course_dao = CourseDAO()
        self.enroll_dao = EnrollmentDAO()
        self.student_dao = StudentDAO()

        self.term_var = tk.StringVar()
        self.class_var = tk.StringVar(value=ALL_CLASSES)
        self.kw_var = tk.StringVar()
        self._student_id: int | None = None

        # 课表格子要放两行文字（课程名 + 教室），行高得单独调大
        ttk.Style().configure("Timetable.Treeview", rowheight=44)

        self._build()
        self.reload_all()

    # ---------------- 界面 ----------------
    def _build(self) -> None:
        self._build_top()
        self._build_bottom()
        self._build_actions()
        self._build_paned()

    def _build_top(self) -> None:
        top = ttk.Frame(self)
        top.pack(fill="x", pady=(0, 8))

        ttk.Label(top, text="学期").pack(side="left")
        self.term_combo = ttk.Combobox(
            top, textvariable=self.term_var, state="readonly", width=13
        )
        self.term_combo.pack(side="left", padx=(6, 14))
        self.term_combo.bind("<<ComboboxSelected>>", lambda _e: self.reload_all(reset_student=True))

        ttk.Label(top, text="班级").pack(side="left")
        self.class_combo = ttk.Combobox(
            top, textvariable=self.class_var, state="readonly", width=10
        )
        self.class_combo.pack(side="left", padx=(6, 14))
        self.class_combo.bind("<<ComboboxSelected>>", lambda _e: self.reload_students())

        ttk.Label(top, text="学生").pack(side="left")
        kw_entry = ttk.Entry(top, textvariable=self.kw_var, width=14)
        kw_entry.pack(side="left", padx=(6, 6))
        kw_entry.bind("<Return>", lambda _e: self.reload_students())
        ttk.Button(top, text="查询", command=self.reload_students).pack(side="left")
        ttk.Button(top, text="重置", command=self.on_reset).pack(side="left", padx=6)

    def _build_paned(self) -> None:
        paned = ttk.PanedWindow(self, orient="horizontal")
        paned.pack(fill="both", expand=True)

        left = ttk.LabelFrame(paned, text=" 学生（选中一行，右侧显示他的选课） ", padding=6)
        right = ttk.LabelFrame(paned, text=" 课程（已选/容量，选课前先校验） ", padding=6)
        try:
            paned.add(left, weight=1)
            paned.add(right, weight=3)
        except tk.TclError:                 # 老版本 Tk 不支持 -weight
            paned.add(left)
            paned.add(right)

        # 左：学生列表
        wrap_left = ttk.Frame(left)
        wrap_left.pack(fill="both", expand=True)
        self.student_tree = ttk.Treeview(
            wrap_left,
            columns=[c[0] for c in self.STUDENT_COLUMNS],
            show="headings",
            selectmode="browse",
        )
        for key, text, width in self.STUDENT_COLUMNS:
            self.student_tree.heading(key, text=text)
            self.student_tree.column(key, width=width, anchor="center", stretch=(key == "class_name"))
        left_vsb = ttk.Scrollbar(wrap_left, orient="vertical", command=self.student_tree.yview)
        self.student_tree.configure(yscrollcommand=left_vsb.set)
        self.student_tree.pack(side="left", fill="both", expand=True)
        left_vsb.pack(side="right", fill="y")
        self.student_tree.bind("<<TreeviewSelect>>", self._on_student_select)

        # 右：课程列表
        wrap_right = ttk.Frame(right)
        wrap_right.pack(fill="both", expand=True)
        self.course_tree = ttk.Treeview(
            wrap_right,
            columns=[c[0] for c in self.COURSE_COLUMNS],
            show="headings",
            selectmode="browse",
        )
        for key, text, width in self.COURSE_COLUMNS:
            self.course_tree.heading(key, text=text)
            self.course_tree.column(
                key, width=width, anchor="center", stretch=(key == "cname")
            )
        right_vsb = ttk.Scrollbar(wrap_right, orient="vertical", command=self.course_tree.yview)
        self.course_tree.configure(yscrollcommand=right_vsb.set)
        self.course_tree.pack(side="left", fill="both", expand=True)
        right_vsb.pack(side="right", fill="y")
        self.course_tree.bind("<Double-1>", lambda _e: self.on_enroll())

        # 行颜色：已选=绿，已满=灰，已退=橙
        self.course_tree.tag_configure("enrolled", foreground="#047857")
        self.course_tree.tag_configure("full", foreground="#9ca3af")
        self.course_tree.tag_configure("dropped", foreground="#b45309")

    def _build_actions(self) -> None:
        bar = ttk.Frame(self)
        bar.pack(side="bottom", fill="x", pady=(8, 0))
        ttk.Button(bar, text="选课", command=self.on_enroll).pack(side="left")
        ttk.Button(bar, text="退课", command=self.on_drop).pack(side="left", padx=8)
        ttk.Button(bar, text="刷新", command=self.reload_all).pack(side="left")
        ttk.Button(bar, text="导出课表 CSV", command=self.on_export).pack(side="left", padx=8)
        # 状态提示跟着按钮走，总学分固定在右侧 —— 两个都常驻，不会被挤掉
        self.status = ttk.Label(bar, text="", foreground="#555")
        self.status.pack(side="left", padx=(16, 0))
        self.credit_label = ttk.Label(bar, text="未选择学生", foreground="#b45309")
        self.credit_label.pack(side="right")

    def _build_bottom(self) -> None:
        bottom = ttk.Notebook(self)
        bottom.pack(side="bottom", fill="x", pady=(8, 0))

        # 子页一：星期 × 节次的课表格子
        tab_grid = ttk.Frame(bottom, padding=(6, 6))
        bottom.add(tab_grid, text=" 本周课表 ")
        grid_columns = ("period", *[WEEKDAYS[d] for d in TIMETABLE_WEEKDAYS])
        self.timetable_tree = ttk.Treeview(
            tab_grid,
            columns=grid_columns,
            show="headings",
            height=4,
            selectmode="none",
            style="Timetable.Treeview",
        )
        self.timetable_tree.heading("period", text="节次")
        self.timetable_tree.column("period", width=76, anchor="center", stretch=False)
        for day in TIMETABLE_WEEKDAYS:
            name = WEEKDAYS[day]
            self.timetable_tree.heading(name, text=name)
            self.timetable_tree.column(name, width=166, anchor="center", stretch=True)
        self.timetable_tree.pack(fill="x")

        # 子页二：选课记录（含已退），用来证明"软删除能查历史"
        tab_history = ttk.Frame(bottom, padding=(6, 6))
        bottom.add(tab_history, text=" 选课记录（含已退） ")
        history_columns = (
            ("cno", "课程号", 80),
            ("cname", "课程名称", 170),
            ("credit", "学分", 56),
            ("schedule", "上课时间", 140),
            ("status", "状态", 64),
            ("created_at", "选课日期", 92),
        )
        self.record_tree = ttk.Treeview(
            tab_history,
            columns=[c[0] for c in history_columns],
            show="headings",
            height=4,
            selectmode="none",
        )
        for key, text, width in history_columns:
            self.record_tree.heading(key, text=text)
            self.record_tree.column(key, width=width, anchor="center", stretch=(key == "cname"))
        self.record_tree.tag_configure("dropped", foreground="#b45309")
        self.record_tree.pack(fill="x")

    # ---------------- 数据 ----------------
    def reload_all(self, reset_student: bool = False) -> None:
        """刷新学期选项 + 学生列表 + 课程列表 + 课表。"""
        if reset_student:
            self._student_id = None
        self._refresh_terms()
        self.reload_students()
        self.reload_courses()
        self.reload_history()

    def _refresh_terms(self) -> None:
        terms = sorted({*self.enroll_dao.terms(), *self.course_dao.terms()}, reverse=True)
        terms = terms or ["2026-2027-1"]
        self.term_combo["values"] = terms
        if self.term_var.get() not in terms:
            self.term_var.set(terms[0])

    def reload_students(self) -> None:
        keep_sno = ""
        if self._student_id is not None and self.student_tree.exists(str(self._student_id)):
            keep_sno = self.student_tree.set(str(self._student_id), "sno")

        class_name = "" if self.class_var.get() == ALL_CLASSES else self.class_var.get()
        students = self.student_dao.search(self.kw_var.get(), class_name, "")

        self.student_tree.delete(*self.student_tree.get_children())
        for stu in students:
            self.student_tree.insert(
                "", "end", iid=str(stu.id),
                values=(stu.sno, stu.name, stu.class_name, stu.status),
            )
        self._refresh_class_options()

        self._student_id = None
        if keep_sno:
            for iid in self.student_tree.get_children():
                if self.student_tree.set(iid, "sno") == keep_sno:
                    self.student_tree.selection_set(iid)
                    self.student_tree.see(iid)
                    break
        if not students:
            self.status.config(text="没有符合条件的学生，换个关键字或班级试试")

    def _refresh_class_options(self) -> None:
        values = [ALL_CLASSES, *self.student_dao.list_classes()]
        self.class_combo["values"] = values
        if self.class_var.get() not in values:
            self.class_var.set(ALL_CLASSES)

    def reload_courses(self) -> None:
        """右侧课程列表：容量、已选人数、以及"这个学生"的选课状态。"""
        term = self.term_var.get()
        courses = self.course_dao.list_by_term(term) or self.course_dao.list_all()

        states: dict[int, str] = {}
        if self._student_id is not None:
            for row in self.enroll_dao.list_by_student(self._student_id, term):
                states[int(row["course_id"])] = row["status"]

        selected = self.course_tree.selection()
        keep_iid = selected[0] if selected else ""

        self.course_tree.delete(*self.course_tree.get_children())
        for course in courses:
            used = self.enroll_dao.count_active(course.id, term)
            state = states.get(course.id, "")
            tag = ""
            if state == "已选":
                tag = "enrolled"
            elif state == "已退":
                tag = "dropped"
            elif used >= course.capacity:
                tag = "full"                      # 已满且不是自己选的课，灰掉
            self.course_tree.insert(
                "", "end", iid=str(course.id),
                values=(course.cno, course.cname, f"{course.credit:g}",
                        f"{course.weekday_name} {course.period}",
                        course.teacher, f"{used}/{course.capacity}", state or "—"),
                tags=(tag,) if tag else (),
            )

        if keep_iid and self.course_tree.exists(keep_iid):
            self.course_tree.selection_set(keep_iid)
            self.course_tree.see(keep_iid)

    def reload_history(self) -> None:
        """底部：课表格子 + 选课记录（含已退）+ 总学分。"""
        self.timetable_tree.delete(*self.timetable_tree.get_children())
        self.record_tree.delete(*self.record_tree.get_children())

        if self._student_id is None:
            self.credit_label.config(text="未选择学生")
            return

        term = self.term_var.get()
        timetable = self.enroll_dao.timetable(self._student_id, term)

        # ① 课表格子：先把数据摆成 {节次: {星期: 行}}，再按节次逐行画
        grid: dict[str, dict[int, object]] = {}
        periods = list(DEFAULT_PERIODS)
        for row in timetable:
            period = row["period"]
            if period not in periods:          # 出现课表里没预设的节次（比如 9-10节）也照画
                periods.append(period)
            grid.setdefault(period, {})[int(row["weekday"])] = row

        for period in periods:
            values: list[str] = [period]
            for day in TIMETABLE_WEEKDAYS:
                cell = grid.get(period, {}).get(day)
                values.append(f"{cell['cname']}\n{cell['classroom']}" if cell else "")
            self.timetable_tree.insert("", "end", values=values)

        # ② 选课记录（含已退）
        records = self.enroll_dao.list_by_student(self._student_id, term)
        for row in records:
            schedule = f"{WEEKDAYS[int(row['weekday'])]} {row['period']}"
            self.record_tree.insert(
                "", "end",
                values=(row["cno"], row["cname"], f"{float(row['credit']):g}", schedule,
                        row["status"], row["created_at"] or ""),
                tags=("dropped",) if row["status"] == "已退" else (),
            )

        credits = self.enroll_dao.credits_of(self._student_id, term)
        active = sum(1 for row in records if row["status"] == "已选")
        self.credit_label.config(text=f"已选 {active} 门 · 总学分 {credits:g}")

    # ---------------- 事件 ----------------
    def _on_student_select(self, _event=None) -> None:
        selection = self.student_tree.selection()
        if not selection:
            return
        student_id = int(selection[0])
        if student_id == self._student_id and self.course_tree.get_children():
            return
        self._student_id = student_id
        self.reload_courses()
        self.reload_history()
        self.status.config(text="")

    def on_reset(self) -> None:
        self.kw_var.set("")
        self.class_var.set(ALL_CLASSES)
        self.reload_students()
        self.reload_courses()
        self.reload_history()

    def _require_student(self) -> int | None:
        if self._student_id is None:
            messagebox.showinfo("提示", "请先在左边选中一个学生", parent=self)
            return None
        return self._student_id

    def _require_course(self) -> int | None:
        selection = self.course_tree.selection()
        if not selection:
            messagebox.showinfo("提示", "请先在右边选中一门课程", parent=self)
            return None
        return int(selection[0])

    def on_enroll(self) -> None:
        student_id = self._require_student()
        if student_id is None:
            return
        course_id = self._require_course()
        if course_id is None:
            return

        term = self.term_var.get()
        course = self.course_dao.get(course_id)
        if course is None:
            messagebox.showwarning("提示", "这门课已经不存在了，请刷新", parent=self)
            self.reload_courses()
            return

        # 关键：先问 DAO 能不能选，把原因直接给用户看，不要等数据库抛异常
        ok, why = self.enroll_dao.can_enroll(student_id, course_id, term, course.capacity)
        if not ok:
            messagebox.showinfo("不能选这门课", why, parent=self)
            return

        try:
            self.enroll_dao.enroll(student_id, course_id, term, date.today().isoformat())
        except sqlite3.IntegrityError as exc:
            messagebox.showerror("选课失败", f"数据库拒绝了这次选课：\n{exc}", parent=self)
            return

        self.reload_courses()
        self.reload_history()
        self.status.config(text=f"已选上「{course.cname}」")

    def on_drop(self) -> None:
        student_id = self._require_student()
        if student_id is None:
            return
        course_id = self._require_course()
        if course_id is None:
            return

        term = self.term_var.get()
        course = self.course_dao.get(course_id)
        if course is None:
            self.reload_courses()
            return
        if not self.enroll_dao.has_enrolled(student_id, course_id, term):
            messagebox.showinfo("提示", "这门课你还没选上（或已经退掉了）", parent=self)
            return

        if not messagebox.askyesno(
            "确认退课",
            f"确定退掉「{course.cname}」吗？\n\n"
            "退课只把状态改成「已退」，记录会保留，方便教务查历史；\n"
            "已录入的成绩不会自动删除（要改成绩请去成绩查询页）。",
            parent=self,
        ):
            return

        self.enroll_dao.drop(student_id, course_id, term)
        self.reload_courses()
        self.reload_history()
        self.status.config(text=f"已退掉「{course.cname}」（历史记录里显示为已退）")

    def on_export(self) -> None:
        student_id = self._require_student()
        if student_id is None:
            return

        term = self.term_var.get()
        student = self.student_dao.get(student_id)
        default_name = f"课表_{student.sno if student else student_id}_{term}.csv"
        path = filedialog.asksaveasfilename(
            parent=self,
            title="导出个人课表",
            defaultextension=".csv",
            initialfile=default_name,
            filetypes=[("CSV 文件", "*.csv"), ("所有文件", "*.*")],
        )
        if not path:
            return

        try:
            count = export_timetable_csv(path, student_id, term)
        except OSError as exc:
            messagebox.showerror("导出失败", f"写文件失败：\n{exc}", parent=self)
            return

        self.status.config(text=f"已导出 {count} 门课")
        messagebox.showinfo(
            "导出完成",
            f"已导出 {count} 门课到：\n{path}\n\n"
            "文件带 UTF-8 BOM，用 Excel 直接打开中文不会乱码。",
            parent=self,
        )
