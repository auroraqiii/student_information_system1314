"""学生档案页面

查询学生、新增学生（新生注册）、修改、删除。
删有成绩的学生会被数据库拦住，那时候弹个提示告诉用户原因。
"""

import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

from dao.student_dao import StudentDAO
from models.student import GENDERS, STATUSES, Student

ALL_CLASS = "全部班级"
ALL_STATUS = "全部学籍"


class StudentView(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=12)

        self.dao = StudentDAO()

        self.key_var = tk.StringVar()
        self.class_var = tk.StringVar(value=ALL_CLASS)
        self.status_var = tk.StringVar(value=ALL_STATUS)

        self.build_ui()
        self.load_data()

    def build_ui(self):
        # ---------- 查询条件 ----------
        top = ttk.Frame(self)
        top.pack(fill="x", pady=(0, 10))

        ttk.Label(top, text="学号/姓名").pack(side="left")
        entry = ttk.Entry(top, textvariable=self.key_var, width=16)
        entry.pack(side="left", padx=(4, 10))
        entry.bind("<Return>", lambda e: self.load_data())

        ttk.Label(top, text="班级").pack(side="left")
        self.class_box = ttk.Combobox(top, textvariable=self.class_var,
                                      state="readonly", width=12)
        self.class_box.pack(side="left", padx=(4, 10))
        self.class_box.bind("<<ComboboxSelected>>", lambda e: self.load_data())

        ttk.Label(top, text="学籍").pack(side="left")
        status_box = ttk.Combobox(top, textvariable=self.status_var, state="readonly",
                                  width=10, values=[ALL_STATUS, "在读", "休学", "退学"])
        status_box.pack(side="left", padx=(4, 10))
        status_box.bind("<<ComboboxSelected>>", lambda e: self.load_data())

        ttk.Button(top, text="查询", command=self.load_data).pack(side="left")
        ttk.Button(top, text="重置", command=self.reset).pack(side="left", padx=6)

        # ---------- 学生表格 ----------
        table_frame = ttk.Frame(self)
        table_frame.pack(fill="both", expand=True)

        columns = ("sno", "name", "gender", "class_name", "status", "major")
        titles = ("学号", "姓名", "性别", "班级", "学籍", "专业")
        widths = (110, 90, 56, 106, 64, 120)

        self.tree = ttk.Treeview(table_frame, columns=columns,
                                 show="headings", selectmode="browse")
        i = 0
        while i < len(columns):
            self.tree.heading(columns[i], text=titles[i])
            self.tree.column(columns[i], width=widths[i], anchor="center")
            i = i + 1

        scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        self.tree.bind("<Double-1>", lambda e: self.open_edit())

        # ---------- 按钮 ----------
        bottom = ttk.Frame(self)
        bottom.pack(fill="x", pady=(10, 0))

        ttk.Button(bottom, text="新增", command=self.open_add).pack(side="left")
        ttk.Button(bottom, text="编辑", command=self.open_edit).pack(side="left", padx=8)
        ttk.Button(bottom, text="删除", command=self.do_delete).pack(side="left")

        self.info = ttk.Label(bottom, text="", foreground="#555")
        self.info.pack(side="right")

    def load_data(self):
        # 班级下拉框的内容要跟着数据变
        class_list = [ALL_CLASS]
        for name in self.dao.list_classes():
            class_list.append(name)
        self.class_box["values"] = class_list
        if self.class_var.get() not in class_list:
            self.class_var.set(ALL_CLASS)

        class_name = self.class_var.get()
        if class_name == ALL_CLASS:
            class_name = ""

        status = self.status_var.get()
        if status == ALL_STATUS:
            status = ""

        students = self.dao.search(self.key_var.get(), class_name, status)

        for item in self.tree.get_children():
            self.tree.delete(item)

        for student in students:
            self.tree.insert("", "end", iid=str(student.id),
                             values=(student.sno, student.name, student.gender,
                                     student.class_name, student.status, student.major))

        self.info.config(text="共 " + str(len(students)) + " 条")

    def reset(self):
        self.key_var.set("")
        self.class_var.set(ALL_CLASS)
        self.status_var.set(ALL_STATUS)
        self.load_data()

    def get_selected_id(self):
        selected = self.tree.selection()
        if len(selected) == 0:
            messagebox.showinfo("提示", "请先在表格里选中一行", parent=self)
            return None
        return int(selected[0])

    def open_add(self):
        window = StudentDialog(self, self.dao)
        if window.result is not None:
            self.load_data()

    def open_edit(self):
        student_id = self.get_selected_id()
        if student_id is None:
            return

        student = self.dao.get(student_id)
        if student is None:
            messagebox.showwarning("提示", "这个学生已经不存在了", parent=self)
            self.load_data()
            return

        window = StudentDialog(self, self.dao, student)
        if window.result is not None:
            self.load_data()

    def do_delete(self):
        student_id = self.get_selected_id()
        if student_id is None:
            return

        student = self.dao.get(student_id)
        if student is None:
            self.load_data()
            return

        answer = messagebox.askyesno("确认", "确定删除 " + student.sno + " " +
                                     student.name + " 吗？", parent=self)
        if answer is False:
            return

        try:
            self.dao.delete(student_id)
        except sqlite3.IntegrityError:
            messagebox.showerror("删不掉",
                                 student.name + " 还有成绩、选课或考勤记录，数据库不让删。\n\n"
                                 "如果学生离校了，应该去「学籍异动」改成退学，不是删掉。",
                                 parent=self)
            return

        self.load_data()
        self.info.config(text="已删除 " + student.name)


class StudentDialog(tk.Toplevel):
    def __init__(self, master, dao, student=None):
        super().__init__(master)

        self.dao = dao
        self.old_student = student
        self.result = None

        if student is None:
            self.title("新生注册")
        else:
            self.title("修改学生")

        self.resizable(False, False)

        if student is None:
            self.sno_var = tk.StringVar()
            self.name_var = tk.StringVar()
            self.gender_var = tk.StringVar(value=genders_first())
            self.class_var = tk.StringVar()
            self.status_var = tk.StringVar(value=STATUSES[0])
            self.major_var = tk.StringVar(value="移动软件")
        else:
            self.sno_var = tk.StringVar(value=student.sno)
            self.name_var = tk.StringVar(value=student.name)
            self.gender_var = tk.StringVar(value=student.gender)
            self.class_var = tk.StringVar(value=student.class_name)
            self.status_var = tk.StringVar(value=student.status)
            self.major_var = tk.StringVar(value=student.major)

        self.build_ui()
        self.center_window(master)

        self.transient(master)
        self.grab_set()
        self.wait_window(self)

    def build_ui(self):
        frame = ttk.Frame(self, padding=18)
        frame.pack()

        ttk.Label(frame, text="学号 *").grid(row=0, column=0, sticky="e", pady=6)
        ttk.Entry(frame, textvariable=self.sno_var, width=26).grid(
            row=0, column=1, padx=8, pady=6)

        ttk.Label(frame, text="姓名 *").grid(row=1, column=0, sticky="e", pady=6)
        ttk.Entry(frame, textvariable=self.name_var, width=26).grid(
            row=1, column=1, padx=8, pady=6)

        ttk.Label(frame, text="性别").grid(row=2, column=0, sticky="e", pady=6)
        ttk.Combobox(frame, textvariable=self.gender_var, state="readonly",
                     width=24, values=list(GENDERS)).grid(row=2, column=1, padx=8, pady=6)

        ttk.Label(frame, text="班级 *").grid(row=3, column=0, sticky="e", pady=6)
        ttk.Entry(frame, textvariable=self.class_var, width=26).grid(
            row=3, column=1, padx=8, pady=6)

        ttk.Label(frame, text="学籍").grid(row=4, column=0, sticky="e", pady=6)
        ttk.Combobox(frame, textvariable=self.status_var, state="readonly",
                     width=24, values=list(STATUSES)).grid(row=4, column=1, padx=8, pady=6)

        ttk.Label(frame, text="专业").grid(row=5, column=0, sticky="e", pady=6)
        ttk.Entry(frame, textvariable=self.major_var, width=26).grid(
            row=5, column=1, padx=8, pady=6)

        ttk.Button(frame, text="保存", command=self.save).grid(row=6, column=0, pady=(14, 0))
        ttk.Button(frame, text="取消", command=self.destroy).grid(row=6, column=1, pady=(14, 0))

    def center_window(self, master):
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = master.winfo_rootx() + (master.winfo_width() - width) // 2
        y = master.winfo_rooty() + (master.winfo_height() - height) // 3
        self.geometry("+" + str(x) + "+" + str(y))

    def save(self):
        student = Student(sno=self.sno_var.get().strip(),
                          name=self.name_var.get().strip(),
                          gender=self.gender_var.get(),
                          class_name=self.class_var.get().strip(),
                          status=self.status_var.get(),
                          major=self.major_var.get().strip())

        if self.old_student is not None:
            student.id = self.old_student.id
            student.enroll_year = self.old_student.enroll_year

        # 先看看格式对不对
        errors = student.validate()
        if len(errors) > 0:
            message = ""
            for e in errors:
                message = message + "· " + e + "\n"
            messagebox.showerror("填得不对", message, parent=self)
            return

        # 再看看学号有没有重复
        if self.dao.sno_exists(student.sno, student.id):
            messagebox.showerror("填得不对", "学号 " + student.sno + " 已经有人用了", parent=self)
            return

        try:
            if student.id is None:
                student.id = self.dao.add(student)
            else:
                self.dao.update(student)
        except sqlite3.IntegrityError:
            messagebox.showerror("保存失败", "数据库不接受这条数据", parent=self)
            return

        self.result = student
        self.destroy()


def genders_first():
    for g in GENDERS:
        return g
    return "男"
