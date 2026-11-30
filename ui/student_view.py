"""学生档案管理（P1 组长）—— 全组的功能样板页，已完整实现。

X6 要求"学生个人档案信息维护，新生注册、学籍异动的在线申请与审批"：
    本页负责档案增删改查 + 新生注册（就是"新增"）；
    学籍状态只读显示，改它必须走「学籍异动」审批，否则审批流程形同虚设。

【结构模板】其它模块照这个抄，四段式：
    搜索区（Entry + 两个 Combobox + 查询/重置）
    表格区（ttk.Treeview + 滚动条）
    操作区（新增/编辑/删除 + 状态提示）
    弹窗表单（tkinter.Toplevel，模态，自己负责校验）
"""

from __future__ import annotations

import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

from dao.student_dao import StudentDAO
from models.student import GENDERS, STATUSES, Student

ALL_CLASSES = "全部班级"
ALL_STATUS = "全部学籍"


class StudentView(ttk.Frame):
    COLUMNS = (
        ("sno", "学号", 112),
        ("name", "姓名", 92),
        ("gender", "性别", 56),
        ("class_name", "班级", 106),
        ("status", "学籍", 64),
        ("major", "专业", 130),
    )

    def __init__(self, master) -> None:
        super().__init__(master, padding=12)
        self.dao = StudentDAO()
        self.kw_var = tk.StringVar()
        self.class_var = tk.StringVar(value=ALL_CLASSES)
        self.status_var = tk.StringVar(value=ALL_STATUS)
        self._build()
        self.reload()

    # ---------------- 界面 ----------------
    def _build(self) -> None:
        top = ttk.Frame(self)
        top.pack(fill="x", pady=(0, 10))

        ttk.Label(top, text="关键字").pack(side="left")
        entry = ttk.Entry(top, textvariable=self.kw_var, width=16)
        entry.pack(side="left", padx=(6, 12))
        entry.bind("<Return>", lambda _e: self.reload())

        ttk.Label(top, text="班级").pack(side="left")
        self.class_combo = ttk.Combobox(
            top, textvariable=self.class_var, state="readonly", width=12
        )
        self.class_combo.pack(side="left", padx=(6, 12))
        self.class_combo.bind("<<ComboboxSelected>>", lambda _e: self.reload())

        ttk.Label(top, text="学籍").pack(side="left")
        self.status_combo = ttk.Combobox(
            top, textvariable=self.status_var, state="readonly", width=10,
            values=[ALL_STATUS, *STATUSES],
        )
        self.status_combo.pack(side="left", padx=(6, 12))
        self.status_combo.bind("<<ComboboxSelected>>", lambda _e: self.reload())

        ttk.Button(top, text="查询", command=self.reload).pack(side="left")
        ttk.Button(top, text="重置", command=self.on_reset).pack(side="left", padx=8)

        # 表格：最后加一个空的"填充列"，让它吸收窗口变宽时的多余空间，
        # 否则要么右侧留灰边，要么某一列被拉得过宽（截图会很难看）
        wrap = ttk.Frame(self)
        wrap.pack(fill="both", expand=True)
        columns = [c[0] for c in self.COLUMNS] + ["_filler"]
        self.tree = ttk.Treeview(
            wrap,
            columns=columns,
            show="headings",
            selectmode="browse",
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

        # 操作区
        bottom = ttk.Frame(self)
        bottom.pack(fill="x", pady=(10, 0))
        ttk.Button(bottom, text="新增", command=self.on_add).pack(side="left")
        ttk.Button(bottom, text="编辑", command=self.on_edit).pack(side="left", padx=8)
        ttk.Button(bottom, text="删除", command=self.on_delete).pack(side="left")
        self.status = ttk.Label(bottom, text="", foreground="#555")
        self.status.pack(side="right")

    # ---------------- 数据 ----------------
    def reload(self) -> None:
        class_name = self.class_var.get()
        if class_name == ALL_CLASSES:
            class_name = ""
        status = self.status_var.get()
        if status == ALL_STATUS:
            status = ""

        rows = self.dao.search(self.kw_var.get(), class_name, status)
        self.tree.delete(*self.tree.get_children())
        for stu in rows:
            self.tree.insert(
                "", "end", iid=str(stu.id),
                values=(stu.sno, stu.name, stu.gender, stu.class_name, stu.status,
                        stu.major, ""),
            )
        self.status.config(text=f"共 {len(rows)} 条")
        self._refresh_class_options()

    def _refresh_class_options(self) -> None:
        values = [ALL_CLASSES, *self.dao.list_classes()]
        self.class_combo["values"] = values
        if self.class_var.get() not in values:
            self.class_var.set(ALL_CLASSES)

    def on_reset(self) -> None:
        self.kw_var.set("")
        self.class_var.set(ALL_CLASSES)
        self.status_var.set(ALL_STATUS)
        self.reload()

    def _selected_id(self) -> int | None:
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("提示", "请先在表格里选中一行", parent=self)
            return None
        return int(selection[0])

    # ---------------- 事件 ----------------
    def on_add(self) -> None:
        dialog = StudentDialog(self, self.dao)
        if dialog.result is not None:
            self.reload()

    def on_edit(self) -> None:
        student_id = self._selected_id()
        if student_id is None:
            return
        student = self.dao.get(student_id)
        if student is None:
            messagebox.showwarning("提示", "这条记录已不存在，请刷新", parent=self)
            self.reload()
            return
        dialog = StudentDialog(self, self.dao, student)
        if dialog.result is not None:
            self.reload()

    def on_delete(self) -> None:
        student_id = self._selected_id()
        if student_id is None:
            return
        student = self.dao.get(student_id)
        if student is None:
            self.reload()
            return
        if not messagebox.askyesno(
            "确认删除", f"确定删除 {student.sno} {student.name} 吗？此操作不可撤销。", parent=self
        ):
            return
        try:
            self.dao.delete(student_id)
        except sqlite3.IntegrityError:
            messagebox.showerror(
                "无法删除",
                f"{student.name} 还有成绩 / 选课 / 考勤 / 异动记录，数据库外键拒绝了删除。\n\n"
                "正确做法：先清理他的成绩和选课，再回来删人；\n"
                "如果只是学生离校，应该走「学籍异动 → 退学」改状态，而不是删记录。\n\n"
                "（这就是为什么这些表要设外键 —— 防止产生找不到人的孤儿数据）",
                parent=self,
            )
            return
        self.reload()
        self.status.config(text=f"已删除 {student.name}")


class StudentDialog(tk.Toplevel):
    """新增/编辑学生的模态弹窗。校验不通过时不关窗，把错误一次性列出来。"""

    def __init__(self, master, dao: StudentDAO, student: Student | None = None) -> None:
        super().__init__(master)
        self.dao = dao
        self.origin = student
        self.result: Student | None = None

        self.title("编辑学生" if student else "新生注册")
        self.resizable(False, False)
        self.vars = {
            "sno": tk.StringVar(value=student.sno if student else ""),
            "name": tk.StringVar(value=student.name if student else ""),
            "gender": tk.StringVar(value=student.gender if student else GENDERS[0]),
            "class_name": tk.StringVar(value=student.class_name if student else ""),
            "status": tk.StringVar(value=student.status if student else STATUSES[0]),
            "major": tk.StringVar(value=student.major if student else "移动软件"),
        }
        self._build()
        self._center(master)
        self.transient(master)
        self.grab_set()          # 模态：挡住主窗口
        self.wait_window(self)   # 阻塞到这里，关窗后才继续

    def _build(self) -> None:
        body = ttk.Frame(self, padding=18)
        body.pack(fill="both", expand=True)

        fields = (
            ("sno", "学号 *"),
            ("name", "姓名 *"),
            ("gender", "性别"),
            ("class_name", "班级 *"),
            ("status", "学籍"),
            ("major", "专业"),
        )
        for row, (key, label) in enumerate(fields):
            ttk.Label(body, text=label).grid(row=row, column=0, sticky="e", pady=6, padx=(0, 10))
            if key == "gender":
                widget: tk.Widget = ttk.Combobox(
                    body, textvariable=self.vars[key], values=list(GENDERS),
                    state="readonly", width=26,
                )
            elif key == "status":
                widget = ttk.Combobox(
                    body, textvariable=self.vars[key], values=list(STATUSES),
                    state="readonly", width=26,
                )
            else:
                widget = ttk.Entry(body, textvariable=self.vars[key], width=28)
            widget.grid(row=row, column=1, sticky="w", pady=6)

        ttk.Label(
            body,
            text="提示：学籍状态改「休学/退学」应走「学籍异动」审批，这里只是给管理员纠正错录用。",
            foreground="#8a8a8a",
            wraplength=320,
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
        student = Student(
            sno=self.vars["sno"].get().strip(),
            name=self.vars["name"].get().strip(),
            gender=self.vars["gender"].get(),
            class_name=self.vars["class_name"].get().strip(),
            major=self.vars["major"].get().strip(),
            status=self.vars["status"].get(),
            id=self.origin.id if self.origin else None,
            enroll_year=self.origin.enroll_year if self.origin else 2025,
        )

        errors = student.validate()
        if not errors and self.dao.sno_exists(student.sno, exclude_id=student.id):
            errors.append(f"学号 {student.sno} 已存在，请换一个")

        if errors:
            messagebox.showerror("校验未通过", "\n".join(f"· {e}" for e in errors), parent=self)
            return

        try:
            if student.id is None:
                student.id = self.dao.add(student)
            else:
                self.dao.update(student)
        except sqlite3.IntegrityError as exc:
            messagebox.showerror("数据库拒绝保存", f"违反唯一性约束：\n{exc}", parent=self)
            return

        self.result = student
        self.destroy()
