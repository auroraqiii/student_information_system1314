"""成绩查询页面

左边是筛选条件，中间是成绩表格，下面可以改分数、删成绩。
不及格的分数显示成红色。
"""

import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

from dao.course_dao import CourseDAO
from dao.score_dao import ScoreDAO
from dao.student_dao import StudentDAO

ALL_CLASS = "全部班级"
ALL_COURSE = "全部课程"
ALL_PASS = "全部"


class ScoreQueryView(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=12)

        self.score_dao = ScoreDAO()
        self.course_dao = CourseDAO()
        self.student_dao = StudentDAO()

        self.key_var = tk.StringVar()
        self.class_var = tk.StringVar(value=ALL_CLASS)
        self.course_var = tk.StringVar(value=ALL_COURSE)
        self.pass_var = tk.StringVar(value=ALL_PASS)

        self.build_ui()
        self.load_data()

    def build_ui(self):
        # ---------- 上面一排筛选条件 ----------
        top = ttk.Frame(self)
        top.pack(fill="x", pady=(0, 8))

        ttk.Label(top, text="关键字").pack(side="left")
        entry = ttk.Entry(top, textvariable=self.key_var, width=9)
        entry.pack(side="left", padx=(4, 6))
        entry.bind("<Return>", lambda e: self.load_data())

        ttk.Label(top, text="班级").pack(side="left")
        self.class_box = ttk.Combobox(top, textvariable=self.class_var,
                                      state="readonly", width=8)
        self.class_box.pack(side="left", padx=(4, 6))
        self.class_box.bind("<<ComboboxSelected>>", lambda e: self.load_data())

        ttk.Label(top, text="课程").pack(side="left")
        self.course_box = ttk.Combobox(top, textvariable=self.course_var,
                                       state="readonly", width=11)
        self.course_box.pack(side="left", padx=(4, 6))
        self.course_box.bind("<<ComboboxSelected>>", lambda e: self.load_data())

        ttk.Label(top, text="成绩").pack(side="left")
        pass_box = ttk.Combobox(top, textvariable=self.pass_var, state="readonly",
                                width=5, values=[ALL_PASS, "及格", "不及格"])
        pass_box.pack(side="left", padx=(4, 6))
        pass_box.bind("<<ComboboxSelected>>", lambda e: self.load_data())

        ttk.Button(top, text="查询", command=self.load_data).pack(side="left")
        ttk.Button(top, text="重置", command=self.reset).pack(side="left", padx=6)

        # ---------- 中间的成绩表格 ----------
        table_frame = ttk.Frame(self)
        table_frame.pack(fill="both", expand=True)

        columns = ("sno", "name", "class_name", "cname", "score", "exam_date")
        titles = ("学号", "姓名", "班级", "课程", "成绩", "考试日期")
        widths = (110, 90, 110, 150, 80, 110)

        self.tree = ttk.Treeview(table_frame, columns=columns,
                                 show="headings", selectmode="browse")
        i = 0
        while i < len(columns):
            self.tree.heading(columns[i], text=titles[i])
            self.tree.column(columns[i], width=widths[i], anchor="center")
            i = i + 1

        # 不及格的行用红色显示（这个叫 tag）
        self.tree.tag_configure("fail", foreground="red")

        scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        # 双击一行就打开修改窗口
        self.tree.bind("<Double-1>", self.on_double_click)

        # ---------- 下面一排按钮 ----------
        bottom = ttk.Frame(self)
        bottom.pack(fill="x", pady=(10, 0))

        ttk.Button(bottom, text="修改分数", command=self.on_edit).pack(side="left")
        ttk.Button(bottom, text="删除成绩", command=self.on_delete).pack(side="left", padx=8)

        self.info = ttk.Label(bottom, text="", foreground="#555")
        self.info.pack(side="right")

        ttk.Label(self, text="提示：双击某一行也能修改分数。",
                  foreground="#888").pack(anchor="w", pady=(8, 0))

    def load_data(self):
        # 先把下拉框的内容准备好
        class_list = [ALL_CLASS]
        for name in self.student_dao.list_classes():
            class_list.append(name)
        self.class_box["values"] = class_list
        if self.class_var.get() not in class_list:
            self.class_var.set(ALL_CLASS)

        course_list = [ALL_COURSE]
        for c in self.course_dao.list_all():
            course_list.append(c.label)
        self.course_box["values"] = course_list
        if self.course_var.get() not in course_list:
            self.course_var.set(ALL_COURSE)

        # 把用户选的条件换成查询用的参数
        class_name = self.class_var.get()
        if class_name == ALL_CLASS:
            class_name = ""

        course_id = None
        course_text = self.course_var.get()
        if course_text != ALL_COURSE:
            for c in self.course_dao.list_all():
                if c.label == course_text:
                    course_id = c.id
                    break

        rows = self.score_dao.search(self.key_var.get(), class_name, course_id)

        # 再按"及格/不及格"筛选一遍
        pass_type = self.pass_var.get()
        final_rows = []
        for row in rows:
            score = float(row["score"])
            if pass_type == "及格" and score < 60:
                continue
            if pass_type == "不及格" and score >= 60:
                continue
            final_rows.append(row)

        # 清空表格重新填
        for item in self.tree.get_children():
            self.tree.delete(item)

        for row in final_rows:
            score = float(row["score"])
            if score < 60:
                tag_list = ("fail",)
            else:
                tag_list = ()
            self.tree.insert("", "end", iid=str(row["id"]),
                             values=(row["sno"], row["name"], row["class_name"],
                                     row["cname"], row["score"],
                                     row["exam_date"] or ""),
                             tags=tag_list)

        self.info.config(text="共 " + str(len(final_rows)) + " 条")

    def reset(self):
        self.key_var.set("")
        self.class_var.set(ALL_CLASS)
        self.course_var.set(ALL_COURSE)
        self.pass_var.set(ALL_PASS)
        self.load_data()

    def get_selected_id(self):
        selected = self.tree.selection()
        if len(selected) == 0:
            messagebox.showinfo("提示", "请先在表格里选中一行", parent=self)
            return None
        return int(selected[0])

    def on_double_click(self, event):
        if self.tree.selection():
            self.on_edit()

    def on_edit(self):
        score_id = self.get_selected_id()
        if score_id is None:
            return

        row = self.score_dao.get(score_id)
        if row is None:
            messagebox.showwarning("提示", "这条记录已经不存在了", parent=self)
            self.load_data()
            return

        # 打开一个小窗口输入新分数
        window = tk.Toplevel(self)
        window.title("修改分数")
        window.resizable(False, False)
        window.grab_set()

        frame = ttk.Frame(window, padding=18)
        frame.pack()

        ttk.Label(frame, text="新分数").grid(row=0, column=0, sticky="e", pady=8)
        value_var = tk.StringVar(value=str(row.score))
        entry = ttk.Entry(frame, textvariable=value_var, width=16)
        entry.grid(row=0, column=1, padx=8, pady=8)
        entry.focus_set()

        def save():
            text = value_var.get().strip()
            try:
                new_score = float(text)
            except ValueError:
                messagebox.showerror("不对", "分数要填数字", parent=window)
                return
            if new_score < 0 or new_score > 100:
                messagebox.showerror("不对", "分数要在 0 到 100 之间", parent=window)
                return
            self.score_dao.update_value(score_id, new_score, row.exam_date or "")
            window.destroy()
            self.load_data()
            self.info.config(text="修改成功")

        ttk.Button(frame, text="保存", command=save).grid(row=1, column=0, pady=(10, 0))
        ttk.Button(frame, text="取消", command=window.destroy).grid(row=1, column=1, pady=(10, 0))

    def on_delete(self):
        score_id = self.get_selected_id()
        if score_id is None:
            return

        answer = messagebox.askyesno("确认", "确定要删除这条成绩吗？", parent=self)
        if answer is False:
            return

        try:
            self.score_dao.delete(score_id)
        except sqlite3.IntegrityError:
            messagebox.showerror("删除失败", "这条成绩不能删除", parent=self)
            return

        self.load_data()
        self.info.config(text="已删除 1 条")

