"""课程管理（精简版，约 130 行）。

和完整版的区别：去掉了关键字/星期筛选、已选人数列、学期字段、
大量注释和拆出来的小函数；保留四件事——列表、增、改、删。
校验仍然复用 Course.validate()，唯一性仍然查 cno_exists()，
所以“编号重复被拦”和“有选课的课删不掉”这两条验收行为完全一样。
"""

from __future__ import annotations

import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

from dao.course_dao import CourseDAO
from models.course import WEEKDAYS, Course

FIELDS = (
    ("cno", "编号"), ("cname", "名称"), ("credit", "学分"),
    ("teacher", "教师"), ("classroom", "教室"), ("capacity", "容量"),
)
PERIODS = ("1-2节", "3-4节", "5-6节", "7-8节", "9-10节")


class CourseView(ttk.Frame):
    def __init__(self, master) -> None:
        super().__init__(master, padding=12)
        self.dao = CourseDAO()

        cols = ("cno", "cname", "credit", "teacher", "classroom", "weekday", "period", "capacity")
        titles = ("编号", "名称", "学分", "教师", "教室", "星期", "节次", "容量")
        self.tree = ttk.Treeview(self, columns=cols, show="headings", selectmode="browse")
        for col, title in zip(cols, titles):
            self.tree.heading(col, text=title)
            self.tree.column(col, width=100, anchor="center")
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<Double-1>", lambda _e: self.edit())

        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=8)
        for text, func in (("新增", self.add), ("编辑", self.edit), ("删除", self.delete)):
            ttk.Button(bar, text=text, command=func).pack(side="left", padx=4)
        self.status = ttk.Label(bar, text="", foreground="#555")
        self.status.pack(side="right")

        self.reload()

    def reload(self) -> None:
        self.tree.delete(*self.tree.get_children())
        for c in self.dao.list_all():
            self.tree.insert("", "end", iid=str(c.id), values=(
                c.cno, c.cname, c.credit, c.teacher, c.classroom,
                c.weekday_name, c.period, c.capacity,
            ))
        self.status.config(text=f"共 {len(self.tree.get_children())} 门课程")

    def _selected(self) -> Course | None:
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("提示", "请先选中一行", parent=self)
            return None
        return self.dao.get(int(sel[0]))

    def add(self) -> None:
        if CourseForm(self).result is not None:
            self.reload()

    def edit(self) -> None:
        course = self._selected()
        if course is not None and CourseForm(self, course).result is not None:
            self.reload()

    def delete(self) -> None:
        course = self._selected()
        if course is None or not messagebox.askyesno(
            "确认删除", f"确定删除 {course.cno} {course.cname}？", parent=self
        ):
            return
        try:
            self.dao.delete_by_id(course.id)
        except sqlite3.IntegrityError:
            messagebox.showerror(
                "删不掉",
                "这门课已经有选课或成绩记录，数据库外键拒绝了删除。\n"
                "先让学生退课、清掉成绩，再回来删。",
                parent=self,
            )
            return
        self.reload()


class CourseForm(tk.Toplevel):
    """新增/编辑课程的模态弹窗：字段循环生成，省掉一大堆重复代码。"""

    def __init__(self, master, course: Course | None = None) -> None:
        super().__init__(master)
        self.dao = CourseDAO()
        self.origin = course
        self.result: Course | None = None
        self.vars = {
            key: tk.StringVar(value=str(getattr(course, key)) if course else "")
            for key, _ in FIELDS
        }
        self.vars["weekday"] = tk.StringVar(
            value=WEEKDAYS[course.weekday] if course else WEEKDAYS[1]
        )
        self.vars["period"] = tk.StringVar(value=course.period if course else PERIODS[0])
        self.title("编辑课程" if course else "新增课程")
        self.resizable(False, False)

        body = ttk.Frame(self, padding=16)
        body.pack()
        rows = (*FIELDS, ("weekday", "星期"), ("period", "节次"))
        for row, (key, label) in enumerate(rows):
            ttk.Label(body, text=label).grid(row=row, column=0, sticky="e", pady=4, padx=6)
            if key == "weekday":
                ttk.Combobox(body, textvariable=self.vars[key], values=list(WEEKDAYS.values()),
                             state="readonly", width=24).grid(row=row, column=1)
            elif key == "period":
                ttk.Combobox(body, textvariable=self.vars[key], values=list(PERIODS),
                             width=24).grid(row=row, column=1)
            else:
                ttk.Entry(body, textvariable=self.vars[key], width=26).grid(row=row, column=1)

        buttons = ttk.Frame(body)
        buttons.grid(row=len(rows) + 1, column=0, columnspan=2, pady=10)
        ttk.Button(buttons, text="保存", command=self.save).pack(side="left", padx=6)
        ttk.Button(buttons, text="取消", command=self.destroy).pack(side="left", padx=6)

        self.transient(master)
        self.grab_set()
        self.wait_window(self)

    def save(self) -> None:
        try:
            course = Course(
                cno=self.vars["cno"].get().strip(),
                cname=self.vars["cname"].get().strip(),
                credit=float(self.vars["credit"].get() or 0),
                teacher=self.vars["teacher"].get().strip(),
                classroom=self.vars["classroom"].get().strip(),
                weekday=[k for k, v in WEEKDAYS.items() if v == self.vars["weekday"].get()][0],
                period=self.vars["period"].get() or PERIODS[0],
                capacity=int(self.vars["capacity"].get() or 0),
                id=self.origin.id if self.origin else None,
            )
        except ValueError:
            messagebox.showerror("填写有误", "学分和容量必须是数字", parent=self)
            return

        errors = course.validate()
        if not errors and self.dao.cno_exists(course.cno, exclude_id=course.id):
            errors.append(f"课程编号 {course.cno} 已存在")
        if errors:
            messagebox.showerror("校验未通过", "\n".join(errors), parent=self)
            return

        if course.id is None:
            course.id = self.dao.add(course)
        else:
            self.dao.update(course)
        self.result = course
        self.destroy()