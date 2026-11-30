"""学籍异动：申请 + 审批。

完整版用 Notebook 拆两个子页、还加了状态筛选、角色禁用、详情弹窗。
精简版把"提交申请"压成顶部一行表单，下面直接是审批列表，一屏看完。
业务行为一条没少：apply 防重复提交、approve 联动改学籍、重复审批被拦。
"""

from __future__ import annotations

import sqlite3
import tkinter as tk
from datetime import date
from tkinter import messagebox, ttk

from dao.change_request_dao import ChangeRequestDAO
from dao.student_dao import StudentDAO
from models.change_request import CHANGE_TYPES, ChangeRequest


class ChangeView(ttk.Frame):
    """构造时传当前登录用户，用它当审批人；不传就记成"管理员"。
    签名和 main_window.py 里的 ChangeView(notebook, user=self.user) 保持一致。"""

    def __init__(self, master, user=None) -> None:
        super().__init__(master, padding=12)
        self.dao = ChangeRequestDAO()
        self.reviewer = getattr(user, "username", None) or "管理员"
        self.students = StudentDAO().search()

        self._build_apply()
        self._build_list()
        self.reload()

    # ---------------- 顶部：提交申请 ----------------
    def _build_apply(self) -> None:
        box = ttk.LabelFrame(self, text="提交申请", padding=8)
        box.pack(fill="x", pady=(0, 10))

        self.student_var = tk.StringVar()
        self.combo = ttk.Combobox(
            box, textvariable=self.student_var, state="readonly", width=26,
            values=[f"{s.sno} {s.name}" for s in self.students],
        )
        self.combo.pack(side="left")
        self.combo.bind("<<ComboboxSelected>>", lambda _e: self._show_status())

        self.type_var = tk.StringVar(value=CHANGE_TYPES[0])
        ttk.Combobox(
            box, textvariable=self.type_var, values=list(CHANGE_TYPES),
            state="readonly", width=8,
        ).pack(side="left", padx=6)

        ttk.Label(box, text="理由").pack(side="left")
        self.reason = ttk.Entry(box, width=30)
        self.reason.pack(side="left", padx=6, fill="x", expand=True)
        ttk.Button(box, text="提交", command=self.apply).pack(side="left")

        self.hint = ttk.Label(self, text="", foreground="#555")
        self.hint.pack(fill="x")

    def _current_student(self):
        index = self.combo.current()
        return self.students[index] if 0 <= index < len(self.students) else None

    def _show_status(self) -> None:
        student = self._current_student()
        self.hint.config(text=f"当前学籍：{student.status}" if student else "")

    def apply(self) -> None:
        student = self._current_student()
        if student is None:
            messagebox.showinfo("提示", "请先选一个学生", parent=self)
            return

        request = ChangeRequest(
            student_id=student.id, type=self.type_var.get(),
            reason=self.reason.get().strip(), apply_date=date.today().isoformat(),
        )
        errors = request.validate()          # 空理由、非法类型都在这拦
        if errors:
            messagebox.showerror("校验未通过", "\n".join(errors), parent=self)
            return

        try:
            self.dao.apply(student.id, request.type, request.reason, request.apply_date)
        except sqlite3.IntegrityError as exc:   # DAO 里"已有待审批"就抛这个
            messagebox.showwarning("不能重复提交", str(exc), parent=self)
            return

        self.reason.delete(0, "end")
        self.reload()
        messagebox.showinfo("已提交", "申请已提交，等待审批", parent=self)

    # ---------------- 下部：审批列表 ----------------
    def _build_list(self) -> None:
        cols = ("id", "sno", "name", "type", "reason", "apply_date", "status")
        titles = ("申请号", "学号", "姓名", "类型", "理由", "申请日期", "状态")
        self.tree = ttk.Treeview(self, columns=cols, show="headings", selectmode="browse")
        for col, title, width in zip(cols, titles, (60, 90, 80, 70, 260, 100, 80)):
            self.tree.heading(col, text=title)
            self.tree.column(col, width=width, anchor="center")
        self.tree.pack(fill="both", expand=True, pady=(8, 6))

        bar = ttk.Frame(self)
        bar.pack(fill="x")
        ttk.Button(bar, text="通过", command=self.approve).pack(side="left")
        ttk.Button(bar, text="驳回", command=self.reject).pack(side="left", padx=6)
        ttk.Button(bar, text="刷新", command=self.reload).pack(side="left")
        self.status = ttk.Label(bar, text="", foreground="#555")
        self.status.pack(side="right")

    def reload(self) -> None:
        self.tree.delete(*self.tree.get_children())
        for row in self.dao.list_by_status(""):      # DAO 已把"待审批"排在最前
            self.tree.insert("", "end", iid=str(row["id"]), values=(
                row["id"], row["sno"], row["name"], row["type"],
                (row["reason"] or "")[:30], row["apply_date"], row["status"],
            ))
        self.status.config(text=f"待审批 {self.dao.count_pending()} 条")

    def _selected(self) -> dict | None:
        """从表格行取值，不要用 dao.get()：那条 SQL 只查 change_request 表，
        没有连接 student，拿不到学号和姓名。"""
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("提示", "请先选中一条申请", parent=self)
            return None
        iid = sel[0]
        vals = self.tree.item(iid, "values")
        return {
            "id": int(iid), "sno": vals[1], "name": vals[2],
            "type": vals[3], "status": vals[6],
        }

    def approve(self) -> None:
        row = self._selected()
        if row is None:
            return
        if row["status"] != "待审批":
            messagebox.showwarning("不能重复审批", f"已经是「{row['status']}」", parent=self)
            return
        if not messagebox.askyesno(
            "确认通过", f"通过 {row['name']} 的「{row['type']}」？", parent=self
        ):
            return
        try:
            new_status = self.dao.approve(row["id"], self.reviewer, date.today().isoformat())
        except ValueError as exc:
            messagebox.showwarning("审批失败", str(exc), parent=self)
            self.reload()
            return
        self.reload()
        messagebox.showinfo(
            "已通过",
            f"学籍改为「{new_status}」，剩余待审批 {self.dao.count_pending()} 条",
            parent=self,
        )

    def reject(self) -> None:
        row = self._selected()
        if row is None:
            return
        if row["status"] != "待审批":
            messagebox.showwarning("不能重复审批", f"已经是「{row['status']}」", parent=self)
            return
        if not messagebox.askyesno(
            "确认驳回", f"驳回 {row['name']} 的「{row['type']}」？", parent=self
        ):
            return
        if self.dao.reject(row["id"], self.reviewer, date.today().isoformat()) == 0:
            messagebox.showwarning("驳回失败", "这条已经不是待审批状态", parent=self)
        self.reload()