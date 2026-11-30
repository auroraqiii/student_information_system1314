"""学籍异动：在线申请 + 审批（P5，X6 的难点，也是加分点）。

X6 要求"学籍异动的在线申请与审批"。这一页的关键不在界面，而在**状态机**：

    学生提交 → 待审批 ──通过──→ 已通过（同时联动改 student.status）
                     └──驳回──→ 已驳回

审批通过为什么要联动改学生学籍：否则申请记录说"已休学"、学生档案里还是
"在读"，两份数据互相打脸，就是脏数据。这两步由 ChangeRequestDAO.approve()
放在同一个事务里做（失败整体回滚），界面只负责接住异常并给出人话提示。

界面分两个子页（ttk.Notebook 套一层，和 P3 考勤页的做法一致）：
    子页一「提交申请」：选学生 + 选类型 + 填理由 → apply()
    子页二「审批处理」：列表 + 通过 / 驳回，默认只看待审批
"""

from __future__ import annotations

import sqlite3
import tkinter as tk   #美化工具
from datetime import date  #导入时间
from tkinter import messagebox, ttk #提示框，美化版的弹窗

from dao.change_request_dao import ChangeRequestDAO #申请单模板
from dao.student_dao import StudentDAO
from models.change_request import CHANGE_TYPES, ChangeRequest

ALL_STATUS = "全部状态"
REVIEW_STATUSES = ("待审批", "已通过", "已驳回", ALL_STATUS)#申请单的四种状态


class ChangeView(ttk.Frame):
    """两个子页的容器。申请提交成功后顺手刷新审批页，少点一次"刷新"。"""
    def __init__(self, master, user=None) -> None:#自动运行
        super().__init__(master, padding=12)
        self.dao = ChangeRequestDAO()
        self.student_dao = StudentDAO()
        self.user = user

        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True)

        self.apply_tab = ApplyTab(
            notebook, self.dao, self.student_dao, on_submitted=self._on_submitted
        )
        self.review_tab = ReviewTab(notebook, self.dao, user=user)
        notebook.add(self.apply_tab, text="  提交申请  ")
        notebook.add(self.review_tab, text="  审批处理  ")

    def _on_submitted(self) -> None:
        self.review_tab.refresh()


class ApplyTab(ttk.Frame):
    """子页一：提交异动申请。"""

    def __init__(self, master, dao: ChangeRequestDAO, student_dao: StudentDAO,
                 on_submitted=None) -> None:
        super().__init__(master, padding=(4, 12))
        self.dao = dao
        self.student_dao = student_dao
        self.on_submitted = on_submitted
        self.students: list = []
        self.kw_var = tk.StringVar()
        self.student_var = tk.StringVar()
        self.type_var = tk.StringVar(value=CHANGE_TYPES[0])
        self.date_var = tk.StringVar(value=date.today().isoformat())
        self._build()
        self.search()

    def _build(self) -> None:
        body = ttk.Frame(self)
        body.pack(fill="x", anchor="nw")

        # --- 选学生：先搜再选，避免一次性把 100 个人塞进下拉框（那样没法用） ---
        ttk.Label(body, text="学号/姓名").grid(row=0, column=0, sticky="e", pady=6, padx=(0, 10))
        search_box = ttk.Frame(body)
        search_box.grid(row=0, column=1, sticky="w", pady=6)
        entry = ttk.Entry(search_box, textvariable=self.kw_var, width=20)
        entry.pack(side="left")
        entry.bind("<Return>", lambda _e: self.search())
        ttk.Button(search_box, text="搜索", command=self.search).pack(side="left", padx=(6, 0))

        ttk.Label(body, text="学生 *").grid(row=1, column=0, sticky="e", pady=6, padx=(0, 10))
        self.student_combo = ttk.Combobox(
            body, textvariable=self.student_var, state="readonly", width=34
        )
        self.student_combo.grid(row=1, column=1, sticky="w", pady=6)
        self.student_combo.bind("<<ComboboxSelected>>", lambda _e: self._show_current_status())

        ttk.Label(body, text="当前学籍").grid(row=2, column=0, sticky="e", pady=6, padx=(0, 10))
        self.status_label = ttk.Label(body, text="—", foreground="#555")
        self.status_label.grid(row=2, column=1, sticky="w", pady=6)

        ttk.Label(body, text="异动类型 *").grid(row=3, column=0, sticky="e", pady=6, padx=(0, 10))
        ttk.Combobox(
            body, textvariable=self.type_var, values=list(CHANGE_TYPES),
            state="readonly", width=32,
        ).grid(row=3, column=1, sticky="w", pady=6)

        ttk.Label(body, text="申请日期").grid(row=4, column=0, sticky="e", pady=6, padx=(0, 10))
        ttk.Entry(body, textvariable=self.date_var, width=35).grid(
            row=4, column=1, sticky="w", pady=6
        )

        ttk.Label(body, text="申请理由 *").grid(
            row=5, column=0, sticky="ne", pady=6, padx=(0, 10)
        )
        self.reason_text = tk.Text(body, width=44, height=6, wrap="word")
        self.reason_text.grid(row=5, column=1, sticky="w", pady=6)

        ttk.Label(
            body,
            text="说明：通过「休学 / 退学 / 复学」后会自动联动改学生学籍；"
                 "「转专业」只留审批记录，学籍不变。",
            foreground="#8a8a8a",
            wraplength=420,
            justify="left",
        ).grid(row=6, column=1, sticky="w", pady=(4, 8))

        buttons = ttk.Frame(body)
        buttons.grid(row=7, column=1, sticky="w")
        ttk.Button(buttons, text="提交申请", command=self.on_submit).pack(side="left")
        ttk.Button(buttons, text="清空理由", command=lambda: self.reason_text.delete("1.0", "end")
                   ).pack(side="left", padx=8)

    # ---------------- 数据 ----------------
    def search(self) -> None:
        self.students = self.student_dao.search(self.kw_var.get().strip())
        values = [
            f"{s.sno} {s.name}（{s.class_name}）" for s in self.students
        ]
        self.student_combo["values"] = values
        if values:
            self.student_combo.current(0)
            self._show_current_status()
        else:
            self.student_var.set("")
            self.status_label.config(text="没有匹配的学生")

    def _current_student(self):
        index = self.student_combo.current()
        if index < 0 or index >= len(self.students):
            return None
        return self.students[index]

    def _show_current_status(self) -> None:
        student = self._current_student()
        if student is None:
            self.status_label.config(text="—")
            return
        self.status_label.config(text=f"{student.status}")

    # ---------------- 提交 ----------------
    def on_submit(self) -> None:
        student = self._current_student()
        if student is None:
            messagebox.showinfo("提示", "请先搜索并选中一个学生", parent=self)
            return

        request = ChangeRequest(
            student_id=student.id,
            type=self.type_var.get(),
            reason=self.reason_text.get("1.0", "end").strip(),
            apply_date=self.date_var.get().strip(),
        )

        errors = request.validate()      # 复用模型自带的规则（复学可以只写很少的理由）
        if not request.apply_date:
            errors.append("申请日期不能为空，格式 2026-11-30")

        if errors:
            messagebox.showerror(
                "校验未通过", "\n".join(f"· {e}" for e in errors), parent=self
            )
            return

        try:
            request_id = self.dao.apply(
                student.id, request.type, request.reason, request.apply_date
            )
        except sqlite3.IntegrityError as exc:
            # apply() 里"同一学生同一类型已有待审批"就是抛这个，提示语已经在异常里写好了
            messagebox.showwarning("不能重复提交", str(exc), parent=self)
            return

        messagebox.showinfo(
            "提交成功",
            f"已提交 {student.sno} {student.name} 的「{request.type}」申请（申请号 {request_id}）。\n"
            "请到「审批处理」子页处理（当前账号有审批权限时）。",
            parent=self,
        )
        self.reason_text.delete("1.0", "end")
        self._show_current_status()
        if self.on_submitted is not None:
            self.on_submitted()


class ReviewTab(ttk.Frame):
    """子页二：审批处理。左侧列表默认只显示"待审批"，可切换看历史。"""

    COLUMNS = (
        ("id", "申请号", 64),
        ("sno", "学号", 86),
        ("name", "姓名", 76),
        ("class_name", "班级", 96),
        ("type", "类型", 70),
        ("reason", "理由", 200),
        ("apply_date", "申请日期", 90),
        ("status", "状态", 70),
        ("review", "审批人·日期", 132),
    )

    def __init__(self, master, dao: ChangeRequestDAO, user=None) -> None:
        super().__init__(master, padding=(4, 12))
        self.dao = dao
        self.user = user
        self.status_var = tk.StringVar(value="待审批")
        self._build()
        self.refresh()

    def _build(self) -> None:
        top = ttk.Frame(self)
        top.pack(fill="x", pady=(0, 10))

        ttk.Label(top, text="状态").pack(side="left")
        combo = ttk.Combobox(
            top, textvariable=self.status_var, values=list(REVIEW_STATUSES),
            state="readonly", width=10,
        )
        combo.pack(side="left", padx=(6, 12))
        combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh())
        ttk.Button(top, text="刷新", command=self.refresh).pack(side="left")

        self.pending_label = ttk.Label(top, text="", foreground="#c0392b")
        self.pending_label.pack(side="right")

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
        self.tree.bind("<Double-1>", lambda _e: self.on_detail())
        self.tree.bind("<<TreeviewSelect>>", lambda _e: self._sync_buttons())

        bottom = ttk.Frame(self)
        bottom.pack(fill="x", pady=(10, 0))
        self.approve_btn = ttk.Button(bottom, text="通过", command=self.on_approve)
        self.approve_btn.pack(side="left")
        self.reject_btn = ttk.Button(bottom, text="驳回", command=self.on_reject)
        self.reject_btn.pack(side="left", padx=8)
        ttk.Button(bottom, text="查看理由", command=self.on_detail).pack(side="left")

        self.status = ttk.Label(bottom, text="", foreground="#555")
        self.status.pack(side="right")

        # 权限：学生账号只能提交申请，不能审批（按角色禁用按钮，而不是零散地在回调里判断）
        if self.user is not None and getattr(self.user, "is_student", False):
            for button in (self.approve_btn, self.reject_btn):
                button.state(["disabled"])
            ttk.Label(
                bottom,
                text="学生账号只能提交申请，审批由教务管理员 / 教师完成",
                foreground="#8a8a8a",
            ).pack(side="left", padx=10)

    # ---------------- 数据 ----------------
    def refresh(self) -> None:
        chosen = self.status_var.get()
        status = "" if chosen == ALL_STATUS else chosen
        rows = self.dao.list_by_status(status)

        self.tree.delete(*self.tree.get_children())
        for row in rows:
            review = ""
            if row["reviewer"] or row["review_date"]:
                review = f"{row['reviewer'] or '—'} · {row['review_date'] or '—'}"
            self.tree.insert(
                "", "end", iid=str(row["id"]),
                values=(
                    row["id"], row["sno"], row["name"], row["class_name"],
                    row["type"], self._short(row["reason"]), row["apply_date"],
                    row["status"], review, "",
                ),
            )

        pending = self.dao.count_pending()
        self.pending_label.config(text=f"待审批 {pending} 条")
        self.status.config(text=f"当前列表 {len(rows)} 条")
        self._sync_buttons()

    def _sync_buttons(self) -> None:
        """只有"待审批"的行能审批；已经处理过的行按钮变灰，避免点了才报错。"""
        if self.user is not None and getattr(self.user, "is_student", False):
            return
        row = self._selected_row()
        can_review = row is not None and row["status"] == "待审批"
        for button in (self.approve_btn, self.reject_btn):
            button.state(["!disabled"] if can_review else ["disabled"])

    @staticmethod
    def _short(text: str, limit: int = 26) -> str:
        text = " ".join((text or "").split())
        return text if len(text) <= limit else text[:limit] + "…"

    def _selected_row(self):
        selection = self.tree.selection()
        if not selection:
            return None
        return self.dao.get(int(selection[0]))

    def _selected_pending(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("提示", "请先在表格里选中一条申请", parent=self)
            return None
        request_id = int(selection[0])
        row = self.dao.get(request_id)
        if row is None:
            messagebox.showwarning("提示", "这条申请已不存在，请刷新", parent=self)
            self.refresh()
            return None
        return row

    # ---------------- 事件 ----------------
    def on_detail(self) -> None:
        row = self._selected_pending()
        if row is None:
            return
        messagebox.showinfo(
            f"申请号 {row['id']}｜{row['type']}（{row['status']}）",
            f"申请日期：{row['apply_date']}\n"
            f"审批人：{row['reviewer'] or '—'}\n"
            f"审批日期：{row['review_date'] or '—'}\n\n"
            f"理由：\n{row['reason'] or '（未填写）'}",
            parent=self,
        )

    def _reviewer(self) -> str:
        return getattr(self.user, "username", None) or "管理员"

    def on_approve(self) -> None:
        row = self._selected_pending()
        if row is None:
            return
        if row["status"] != "待审批":
            messagebox.showwarning(
                "不能重复审批", f"这条申请已经是「{row['status']}」，不能再审批", parent=self
            )
            self.refresh()
            return
        if not messagebox.askyesno(
            "确认通过",
            f"通过 {row['sno']} {row['name']} 的「{row['type']}」申请？\n\n"
            "通过后会立即联动修改该学生的学籍状态。",
            parent=self,
        ):
            return

        try:
            new_status = self.dao.approve(
                row["id"], self._reviewer(), date.today().isoformat()
            )
        except ValueError as exc:          # 已被别人处理过 / 申请不存在
            messagebox.showwarning("审批未完成", str(exc), parent=self)
            self.refresh()
            return

        self.refresh()
        messagebox.showinfo(
            "审批通过",
            f"已通过。该学生学籍改为「{new_status}」。\n\n"
            f"剩余待审批 {self.dao.count_pending()} 条。",
            parent=self,
        )

    def on_reject(self) -> None:
        row = self._selected_pending()
        if row is None:
            return
        if row["status"] != "待审批":
            messagebox.showwarning(
                "不能重复审批", f"这条申请已经是「{row['status']}」，不能再审批", parent=self
            )
            self.refresh()
            return
        if not messagebox.askyesno(
            "确认驳回",
            f"驳回 {row['sno']} {row['name']} 的「{row['type']}」申请？\n\n"
            "驳回只改申请状态，不会影响学生学籍。",
            parent=self,
        ):
            return

        affected = self.dao.reject(
            row["id"], self._reviewer(), date.today().isoformat()
        )
        if affected == 0:
            messagebox.showwarning("驳回失败", "这条申请已经不是待审批状态，请刷新", parent=self)
        self.refresh()
