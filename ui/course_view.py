"""课程管理（P5）—— 照 ui/student_view.py 的样板页改写。

X6 的课程不只是"名字 + 学分"，还要有老师、教室、星期、节次、容量，
因为要支撑"个人课表查看与导出"和"选课容量校验"。

与样板页（学生档案）的四处差异：
    1. 实体换成 Course，DAO 换成 CourseDAO，主键字段 sno → cno，name → cname
    2. 课程多出 学分 / 教师 / 教室 / 星期 / 节次 / 容量 六个字段，表单要都能填
    3. 课程被"选课 / 成绩"引用时数据库外键会拦住删除，要接住 IntegrityError
    4. CourseDAO 没有 search()，只有 list_all()，所以关键字和星期筛选在内存里做
       —— 课程表只有几十行，全量取回来再筛完全够用，不必去改 DAO 的函数签名

【四段式结构】和学生档案保持一致，方便答辩时两页对照着讲：
    搜索区（Entry + Combobox + 查询/重置）
    表格区（ttk.Treeview + 滚动条）
    操作区（新增/编辑/删除 + 状态提示）
    弹窗表单（tkinter.Toplevel，模态，自己负责校验）
"""

from __future__ import annotations

import sqlite3#数据库工具
import tkinter as tk#窗口工具包
from tkinter import messagebox, ttk#拿出弹窗,美化工具

from dao.course_dao import CourseDAO#从dao文件夹拿出课程数据库帮手,里边有许多函数
from dao.enrollment_dao import EnrollmentDAO
from models.course import WEEKDAYS, Course

ALL_WEEKDAYS = "全部星期"
# 本校常用的节次，下拉框里给几个选项，同时允许手输（state="normal"）
PERIOD_CHOICES = ("1-2节", "3-4节", "5-6节", "7-8节", "9-10节", "1-4节")


class CourseView(ttk.Frame):#C继承ttk是一个大白板，可以组装组件
    COLUMNS = (
        ("cno", "课程编号", 96),
        ("cname", "课程名称", 168),
        ("credit", "学分", 56),
        ("teacher", "任课教师", 92),
        ("classroom", "教室", 106),
        ("weekday", "上课星期", 74),
        ("period", "节次", 78),
        ("capacity", "已选/容量", 88),
    )

    def __init__(self, master) -> None:
        super().__init__(master, padding=12)
        self.dao = CourseDAO()
        self.enroll_dao = EnrollmentDAO()
        self.kw_var = tk.StringVar()
        self.weekday_var = tk.StringVar(value=ALL_WEEKDAYS)
        self._build()
        self.reload()

    # ---------------- 界面 ----------------
    def _build(self) -> None:
        top = ttk.Frame(self)
        top.pack(fill="x", pady=(0, 10))

        ttk.Label(top, text="关键字").pack(side="left")
        entry = ttk.Entry(top, textvariable=self.kw_var, width=18)
        entry.pack(side="left", padx=(6, 12))
        entry.bind("<Return>", lambda _e: self.reload())

        ttk.Label(top, text="星期").pack(side="left")
        self.weekday_combo = ttk.Combobox(
            top, textvariable=self.weekday_var, state="readonly", width=10,
            values=[ALL_WEEKDAYS, *WEEKDAYS.values()],
        )
        self.weekday_combo.pack(side="left", padx=(6, 12))
        self.weekday_combo.bind("<<ComboboxSelected>>", lambda _e: self.reload())

        ttk.Button(top, text="查询", command=self.reload).pack(side="left")
        ttk.Button(top, text="重置", command=self.on_reset).pack(side="left", padx=8)

        # 表格：最后加一个空"填充列"吸收窗口变宽时的多余空间（照学生页的做法）
        wrap = ttk.Frame(self)
        wrap.pack(fill="both", expand=True)
        columns = [c[0] for c in self.COLUMNS] + ["_filler"]
        self.tree = ttk.Treeview(
            wrap, columns=columns, show="headings", selectmode="browse"
        )
        for key, text, width in self.COLUMNS:
            self.tree.heading(key, text=text)
            self.tree.column(key, width=width, anchor="center", stretch=False)
        self.tree.heading("_filler", text="")
        self.tree.column("_filler", width=20, anchor="center", stretch=True)
        vsb = ttk.Scrollbar(wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", lambda _e: self.on_edit())

        bottom = ttk.Frame(self)
        bottom.pack(fill="x", pady=(10, 0))
        ttk.Button(bottom, text="新增", command=self.on_add).pack(side="left")
        ttk.Button(bottom, text="编辑", command=self.on_edit).pack(side="left", padx=8)
        ttk.Button(bottom, text="删除", command=self.on_delete).pack(side="left")
        self.status = ttk.Label(bottom, text="", foreground="#555")
        self.status.pack(side="right")

    # ---------------- 数据 ----------------
    def reload(self) -> None:
        kw = self.kw_var.get().strip()
        weekday_name = self.weekday_var.get()
        weekday = self._weekday_of(weekday_name) if weekday_name != ALL_WEEKDAYS else None

        rows = self.dao.list_all()          # DAO 没有 search()，这里在内存里筛
        if kw:
            rows = [
                c for c in rows
                if kw in c.cno or kw in c.cname or kw in c.teacher
            ]
        if weekday is not None:
            rows = [c for c in rows if c.weekday == weekday]

        self.tree.delete(*self.tree.get_children())
        for course in rows:
            enrolled = self.enroll_dao.count_active(course.id, course.term) if course.id else 0
            self.tree.insert(
                "", "end", iid=str(course.id),
                values=(
                    course.cno, course.cname, self._credit_text(course.credit),
                    course.teacher, course.classroom, course.weekday_name,
                    course.period, f"{enrolled}/{course.capacity}", "",
                ),
            )
        self.status.config(text=f"共 {len(rows)} 门课程")

    @staticmethod
    def _credit_text(credit: float) -> str:
        """4.0 显示成 4、3.5 还是 3.5，表格里看着整齐。"""
        return str(int(credit)) if float(credit).is_integer() else str(credit)

    @staticmethod
    def _weekday_of(name: str) -> int | None:
        for num, label in WEEKDAYS.items():
            if label == name:
                return num
        return None

    def on_reset(self) -> None:
        self.kw_var.set("")
        self.weekday_var.set(ALL_WEEKDAYS)
        self.reload()

    def _selected_id(self) -> int | None:
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("提示", "请先在表格里选中一行", parent=self)
            return None
        return int(selection[0])

    # ---------------- 事件 ----------------
    def on_add(self) -> None:
        dialog = CourseDialog(self, self.dao)
        if dialog.result is not None:
            self.reload()

    def on_edit(self) -> None:
        course_id = self._selected_id()
        if course_id is None:
            return
        course = self.dao.get(course_id)
        if course is None:
            messagebox.showwarning("提示", "这门课已不存在，请刷新", parent=self)
            self.reload()
            return
        dialog = CourseDialog(self, self.dao, course)
        if dialog.result is not None:
            self.reload()

    def on_delete(self) -> None:
        course_id = self._selected_id()
        if course_id is None:
            return
        course = self.dao.get(course_id)
        if course is None:
            self.reload()
            return
        enrolled = self.enroll_dao.count_active(course.id, course.term) if course.id else 0
        if not messagebox.askyesno(
            "确认删除",
            f"确定删除 {course.cno} {course.cname} 吗？\n\n"
            f"当前有 {enrolled} 人选了这门课。此操作不可撤销。",
            parent=self,
        ):
            return
        try:
            # 删除能力是从 BaseDAO 继承来的（delete_by_id），不用自己写 SQL
            self.dao.delete_by_id(course_id)
        except sqlite3.IntegrityError:
            messagebox.showerror(
                "无法删除",
                f"{course.cname} 已有选课 / 成绩 / 考勤记录，数据库外键拒绝了删除。\n\n"
                "正确做法：先让选课的学生退课、清掉这门课的成绩，再回来删课程；\n"
                "如果只是本学期不开课，更好的做法是改容量或学年学期，而不是删记录。\n\n"
                "（这就是为什么选课表和成绩表要对 course 设外键 —— 防止出现找不到课的孤儿数据）",
                parent=self,
            )
            return
        self.reload()
        self.status.config(text=f"已删除 {course.cname}")


class CourseDialog(tk.Toplevel):
    """新增/编辑课程的模态弹窗。校验不通过时不关窗，把错误一次性列出来。"""

    def __init__(self, master, dao: CourseDAO, course: Course | None = None) -> None:
        super().__init__(master)
        self.dao = dao
        self.origin = course
        self.result: Course | None = None

        self.title("编辑课程" if course else "新增课程")
        self.resizable(False, False)

        terms = dao.terms()
        default_term = course.term if course else terms[0]
        self.vars = {
            "cno": tk.StringVar(value=course.cno if course else ""),
            "cname": tk.StringVar(value=course.cname if course else ""),
            "credit": tk.StringVar(
                value=str(course.credit) if course else "2.0"
            ),
            "teacher": tk.StringVar(value=course.teacher if course else ""),
            "classroom": tk.StringVar(value=course.classroom if course else ""),
            "weekday": tk.StringVar(
                value=WEEKDAYS[course.weekday] if course else WEEKDAYS[1]
            ),
            "period": tk.StringVar(value=course.period if course else PERIOD_CHOICES[0]),
            "capacity": tk.StringVar(value=str(course.capacity) if course else "60"),
            "term": tk.StringVar(value=default_term),
        }
        self._build(terms)
        self._center(master)
        self.transient(master)
        self.grab_set()
        self.wait_window(self)

    def _build(self, terms: list[str]) -> None:
        body = ttk.Frame(self, padding=18)
        body.pack(fill="both", expand=True)

        fields = (
            ("cno", "课程编号 *"),
            ("cname", "课程名称 *"),
            ("credit", "学分"),
            ("teacher", "任课教师"),
            ("classroom", "教室"),
            ("weekday", "上课星期"),
            ("period", "节次"),
            ("capacity", "容量"),
            ("term", "学期"),
        )
        for row, (key, label) in enumerate(fields):
            ttk.Label(body, text=label).grid(
                row=row, column=0, sticky="e", pady=6, padx=(0, 10)
            )
            if key == "weekday":
                widget: tk.Widget = ttk.Combobox(
                    body, textvariable=self.vars[key], values=list(WEEKDAYS.values()),
                    state="readonly", width=26,
                )
            elif key == "period":
                widget = ttk.Combobox(
                    body, textvariable=self.vars[key], values=list(PERIOD_CHOICES), width=26,
                )
            elif key == "term":
                widget = ttk.Combobox(
                    body, textvariable=self.vars[key], values=terms, width=26,
                )
            else:
                widget = ttk.Entry(body, textvariable=self.vars[key], width=28)
            widget.grid(row=row, column=1, sticky="w", pady=6)

        ttk.Label(
            body,
            text=(
                "提示：课程编号唯一（如 C001）；容量决定选课时能选进多少人；\n"
                "星期 1~7 对应周一~周日，和「选课与课表」里的课表排布是同一套口径。"
            ),
            foreground="#8a8a8a",
            wraplength=330,
            justify="left",
        ).grid(row=len(fields), column=0, columnspan=2, sticky="w", pady=(8, 0))

        buttons = ttk.Frame(body)
        buttons.grid(row=len(fields) + 1, column=0, columnspan=2, pady=(12, 0))
        ttk.Button(buttons, text="保存", command=self.on_save).pack(side="left", padx=6)
        ttk.Button(buttons, text="取消", command=self.destroy).pack(side="left", padx=6)

        self.bind("<Return>", lambda _e: self.on_save())
        self.bind("<Escape>", lambda _e: self.destroy())

    def _center(self, master) -> None:
        self.update_idletasks()
        width, height = self.winfo_width(), self.winfo_height()
        x = master.winfo_rootx() + (master.winfo_width() - width) // 2
        y = master.winfo_rooty() + (master.winfo_height() - height) // 3
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")

    def on_save(self) -> None:
        errors: list[str] = []

        # 数字字段先自己转，转不动就给中文提示，别让 ValueError 直接冒到控制台
        credit = 0.0
        try:
            credit = float(self.vars["credit"].get().strip())
        except ValueError:
            errors.append("学分必须是数字，例如 3 或 3.5")

        capacity = 0
        try:
            capacity = int(self.vars["capacity"].get().strip())
        except ValueError:
            errors.append("容量必须是整数，例如 60")

        weekday = CourseView._weekday_of(self.vars["weekday"].get()) or 1

        course = Course(
            cno=self.vars["cno"].get().strip(),
            cname=self.vars["cname"].get().strip(),
            credit=credit,
            teacher=self.vars["teacher"].get().strip(),
            classroom=self.vars["classroom"].get().strip(),
            weekday=weekday,
            period=self.vars["period"].get().strip(),
            capacity=capacity,
            term=self.vars["term"].get().strip(),
            id=self.origin.id if self.origin else None,
        )

        # 复用实体自带的校验（Course.validate），界面不重复写一遍规则
        errors.extend(course.validate())
        if not errors and self.dao.cno_exists(course.cno, exclude_id=course.id):
            errors.append(f"课程编号 {course.cno} 已存在，请换一个")

        if errors:
            messagebox.showerror(
                "校验未通过", "\n".join(f"· {e}" for e in errors), parent=self
            )
            return

        try:
            if course.id is None:
                course.id = self.dao.add(course)
            else:
                self.dao.update(course)
        except sqlite3.IntegrityError as exc:
            messagebox.showerror(
                "数据库拒绝保存", f"违反唯一性或取值范围约束：\n{exc}", parent=self
            )
            return

        self.result = course
        self.destroy()
