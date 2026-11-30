"""成绩录入页面

先选课程，表格里就会列出选了这门课的学生。
双击「本次录入」那一格，可以直接填分数，填完点提交。
已录过成绩的人用灰色显示，不能再录。
"""

import sqlite3
import tkinter as tk
from datetime import date
from tkinter import messagebox, ttk

from dao.course_dao import CourseDAO
from dao.enrollment_dao import EnrollmentDAO
from dao.score_dao import ScoreDAO
from dao.student_dao import StudentDAO

ALL_CLASS = "全部班级"


class ScoreEntryView(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=12)

        self.course_dao = CourseDAO()
        self.enroll_dao = EnrollmentDAO()
        self.score_dao = ScoreDAO()
        self.student_dao = StudentDAO()

        self.course_list = []
        self.key_var = tk.StringVar()
        self.class_var = tk.StringVar(value=ALL_CLASS)
        self.course_var = tk.StringVar()
        self.score_var = tk.StringVar()

        # 正在编辑的那个输入框，没在编辑时是 None
        self.edit_box = None
        self.edit_row = None

        self.build_ui()
        self.load_courses()

    def build_ui(self):
        # ---------- 上面选课程、班级 ----------
        top = ttk.Frame(self)
        top.pack(fill="x", pady=(0, 8))

        ttk.Label(top, text="课程").pack(side="left")
        self.course_box = ttk.Combobox(top, textvariable=self.course_var,
                                       state="readonly", width=24)
        self.course_box.pack(side="left", padx=(4, 12))
        self.course_box.bind("<<ComboboxSelected>>", lambda e: self.load_students())

        ttk.Label(top, text="班级").pack(side="left")
        self.class_box = ttk.Combobox(top, textvariable=self.class_var,
                                      state="readonly", width=12)
        self.class_box.pack(side="left", padx=(4, 12))
        self.class_box.bind("<<ComboboxSelected>>", lambda e: self.load_students())

        ttk.Label(top, text="学号/姓名").pack(side="left")
        entry = ttk.Entry(top, textvariable=self.key_var, width=14)
        entry.pack(side="left", padx=(4, 8))
        entry.bind("<Return>", lambda e: self.load_students())

        ttk.Button(top, text="筛选", command=self.load_students).pack(side="left")
        ttk.Button(top, text="重置", command=self.reset).pack(side="left", padx=6)

        # ---------- 学生表格 ----------
        table_frame = ttk.Frame(self)
        table_frame.pack(fill="both", expand=True)

        columns = ("sno", "name", "class_name", "existing", "new")
        titles = ("学号", "姓名", "班级", "已有成绩", "本次录入")
        widths = (110, 90, 110, 90, 90)

        self.tree = ttk.Treeview(table_frame, columns=columns,
                                 show="headings", selectmode="browse")
        i = 0
        while i < len(columns):
            self.tree.heading(columns[i], text=titles[i])
            self.tree.column(columns[i], width=widths[i], anchor="center")
            i = i + 1

        # 已经有成绩的行显示成灰色
        self.tree.tag_configure("done", foreground="gray")

        scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        self.tree.bind("<Double-1>", self.start_edit)

        # ---------- 下面填分数、提交 ----------
        bottom = ttk.Frame(self)
        bottom.pack(fill="x", pady=(10, 0))

        ttk.Label(bottom, text="分数").pack(side="left")
        score_entry = ttk.Entry(bottom, textvariable=self.score_var, width=8)
        score_entry.pack(side="left", padx=(4, 8))
        score_entry.bind("<Return>", lambda e: self.fill_selected())

        ttk.Button(bottom, text="填到选中行", command=self.fill_selected).pack(side="left")
        ttk.Button(bottom, text="清空本页", command=self.clear_all).pack(side="left", padx=8)
        ttk.Button(bottom, text="提交本页", command=self.do_submit).pack(side="left")

        self.info = ttk.Label(bottom, text="", foreground="#555")
        self.info.pack(side="right")

        ttk.Label(self, text="提示：双击「本次录入」那一格可以直接输入，按回车确定。",
                  foreground="#888").pack(anchor="w", pady=(8, 0))

    def load_courses(self):
        self.course_list = self.course_dao.list_all()

        labels = []
        for c in self.course_list:
            labels.append(c.label)
        self.course_box["values"] = labels

        if len(labels) > 0 and self.course_var.get() not in labels:
            self.course_var.set(labels[0])

        class_values = [ALL_CLASS]
        for name in self.student_dao.list_classes():
            class_values.append(name)
        self.class_box["values"] = class_values

        self.load_students()

    def get_course(self):
        index = self.course_box.current()
        if index < 0 or index >= len(self.course_list):
            return None
        return self.course_list[index]

    def load_students(self):
        course = self.get_course()

        for item in self.tree.get_children():
            self.tree.delete(item)

        if course is None:
            self.info.config(text="还没有课程，先去「课程管理」加一门")
            return

        rows = self.enroll_dao.list_by_course(course.id, course.term)
        scores = self.score_dao.map_by_course(course.id)

        class_name = self.class_var.get()
        if class_name == ALL_CLASS:
            class_name = ""
        keyword = self.key_var.get().strip()

        count = 0
        for row in rows:
            if class_name != "" and row["class_name"] != class_name:
                continue
            if keyword != "" and keyword not in row["sno"] and keyword not in row["name"]:
                continue

            student_id = int(row["student_id"])

            old_score = scores.get(student_id)
            if old_score is None:
                old_text = ""
                tags = ()
            else:
                old_text = str(old_score)
                tags = ("done",)

            # iid 直接用 student_id，提交的时候方便取
            self.tree.insert("", "end", iid=str(student_id),
                             values=(row["sno"], row["name"], row["class_name"],
                                     old_text, ""),
                             tags=tags)
            count = count + 1

        done = 0
        for item in self.tree.get_children():
            if self.tree.set(item, "existing") != "":
                done = done + 1

        self.info.config(text=course.cname + "：" + str(count) + " 人选课，已录 " +
                              str(done) + " 人")

    def reset(self):
        self.key_var.set("")
        self.class_var.set(ALL_CLASS)
        self.load_students()

    def start_edit(self, event):
        # 判断点的是不是"本次录入"那一列
        column = self.tree.identify_column(event.x)
        if column != "#5":
            return

        row = self.tree.identify_row(event.y)
        if row == "":
            return

        if self.tree.set(row, "existing") != "":
            messagebox.showinfo("已有成绩",
                                "这个学生这门课已经录过分数了，要改请去「成绩查询」。",
                                parent=self)
            return

        self.open_edit_box(row)

    def open_edit_box(self, row):
        # 把输入框放在格子上
        box = self.tree.bbox(row, "#5")
        if len(box) == 0:
            return

        if self.edit_box is not None:
            self.finish_edit(True)

        x = box[0]
        y = box[1]
        width = box[2]
        height = box[3]

        entry = ttk.Entry(self.tree, justify="center")
        entry.insert(0, self.tree.set(row, "new"))
        entry.place(x=x, y=y, width=width, height=height)
        entry.focus_set()

        entry.bind("<Return>", lambda e: self.finish_edit(True))
        entry.bind("<Escape>", lambda e: self.finish_edit(False))
        entry.bind("<FocusOut>", lambda e: self.finish_edit(True))

        self.edit_box = entry
        self.edit_row = row

    def finish_edit(self, save_it):
        if self.edit_box is None:
            return

        entry = self.edit_box
        row = self.edit_row

        # 先把变量清空，否则销毁输入框时会又调一次这个函数
        self.edit_box = None
        self.edit_row = None

        text = entry.get().strip()
        entry.destroy()

        if save_it and text != "":
            self.tree.set(row, "new", text)

        self.update_info()

    def update_info(self):
        filled = 0
        total = 0
        for item in self.tree.get_children():
            total = total + 1
            if self.tree.set(item, "new").strip() != "":
                filled = filled + 1

        self.info.config(text="共 " + str(total) + " 人，本次填了 " + str(filled) + " 人")

    def fill_selected(self):
        selected = self.tree.selection()
        if len(selected) == 0:
            messagebox.showinfo("提示", "请先在表格里选中一行", parent=self)
            return

        row = selected[0]
        if self.tree.set(row, "existing") != "":
            messagebox.showinfo("提示", "这个人已经录过了，要改请去「成绩查询」", parent=self)
            return

        text = self.score_var.get().strip()
        if text == "":
            messagebox.showinfo("提示", "先在「分数」框里填一个数字", parent=self)
            return

        self.tree.set(row, "new", text)
        self.score_var.set("")
        self.update_info()

    def clear_all(self):
        for item in self.tree.get_children():
            if self.tree.set(item, "existing") == "":
                self.tree.set(item, "new", "")
        self.update_info()

    def do_submit(self):
        course = self.get_course()
        if course is None:
            return

        if self.edit_box is not None:
            self.finish_edit(True)

        today = date.today().isoformat()
        records = []
        wrong_list = []

        for item in self.tree.get_children():
            if self.tree.set(item, "existing") != "":
                continue

            text = self.tree.set(item, "new").strip()
            if text == "":
                continue

            sno = self.tree.set(item, "sno")

            try:
                score = float(text)
            except ValueError:
                wrong_list.append(sno + "：" + text + " 不是数字")
                continue

            if score < 0 or score > 100:
                wrong_list.append(sno + "：" + str(score) + " 不在 0 到 100 之间")
                continue

            records.append((int(item), course.id, score, today))

        if len(records) == 0:
            messagebox.showinfo("没填分数", "还没填分数呢，双击格子输入再提交。", parent=self)
            return

        answer = messagebox.askyesno("确认", "确认提交 " + str(len(records)) + " 条成绩吗？",
                                     parent=self)
        if answer is False:
            return

        try:
            saved = self.score_dao.add_many(records)
        except sqlite3.IntegrityError as error:
            # add_many 里已经整体回滚了，这里只要提示用户
            messagebox.showerror("提交失败",
                                 "数据库拒绝写入：" + str(error) + "\n\n"
                                 "整批都回滚了，没有写一半的情况。\n"
                                 "一般是别人刚给同一个学生录过这门课，刷新再试。",
                                 parent=self)
            self.load_students()
            return

        self.load_students()

        message = "成功写入 " + str(saved) + " 条"
        if len(wrong_list) > 0:
            message = message + "，有 " + str(len(wrong_list)) + " 条格式不对被跳过"
        self.info.config(text=message)

        if len(wrong_list) > 0:
            detail = ""
            i = 0
            for line in wrong_list:
                if i >= 10:
                    break
                detail = detail + line + "\n"
                i = i + 1
            messagebox.showwarning("有些行没提交", detail, parent=self)
