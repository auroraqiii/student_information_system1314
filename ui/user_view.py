"""用户与权限页面

显示所有登录账号，可以新增账号、重置密码、删除账号。
用户名和角色的对应关系在 models/user.py 里的 ROLES 字典。
"""

import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

from dao.user_dao import UserDAO
from models.user import ROLES, User


class UserView(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=12)

        self.dao = UserDAO()

        self.build_ui()
        self.load_data()

    def build_ui(self):
        title = ttk.Label(self, text="账号列表", font=("Microsoft YaHei", 13, "bold"))
        title.pack(anchor="w", pady=(0, 8))

        # ---------- 表格 ----------
        table_frame = ttk.Frame(self)
        table_frame.pack(fill="both", expand=True)

        columns = ("username", "role", "note")
        titles = ("用户名", "角色", "说明")
        widths = (160, 120, 320)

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

        # ---------- 按钮 ----------
        bottom = ttk.Frame(self)
        bottom.pack(fill="x", pady=(10, 0))

        ttk.Button(bottom, text="新增账号", command=self.on_add).pack(side="left")
        ttk.Button(bottom, text="重置密码", command=self.on_reset).pack(side="left", padx=8)
        ttk.Button(bottom, text="删除账号", command=self.on_delete).pack(side="left")

        self.info = ttk.Label(bottom, text="", foreground="#555")
        self.info.pack(side="right")

        ttk.Label(self, text="说明：学生账号的用户名就是学号；重置密码后统一是 123456。",
                  foreground="#888").pack(anchor="w", pady=(8, 0))

    def load_data(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        users = self.dao.list_all()
        for user in users:
            if user.role == "student":
                note = "用户名即学号"
            elif user.role == "teacher":
                note = "可以录入和查看成绩"
            else:
                note = "教务管理员，全部功能"

            self.tree.insert("", "end", iid=user.username,
                             values=(user.username, user.role_name, note))

        self.info.config(text="共 " + str(len(users)) + " 个账号")

    def get_selected_username(self):
        selected = self.tree.selection()
        if len(selected) == 0:
            messagebox.showinfo("提示", "请先在表格里选中一个账号", parent=self)
            return None
        return selected[0]

    def on_add(self):
        window = tk.Toplevel(self)
        window.title("新增账号")
        window.resizable(False, False)
        window.grab_set()

        frame = ttk.Frame(window, padding=18)
        frame.pack()

        ttk.Label(frame, text="用户名").grid(row=0, column=0, sticky="e", pady=6)
        name_var = tk.StringVar()
        name_entry = ttk.Entry(frame, textvariable=name_var, width=20)
        name_entry.grid(row=0, column=1, padx=8, pady=6)
        name_entry.focus_set()

        ttk.Label(frame, text="密码").grid(row=1, column=0, sticky="e", pady=6)
        pwd_var = tk.StringVar(value="123456")
        ttk.Entry(frame, textvariable=pwd_var, width=20).grid(row=1, column=1, padx=8, pady=6)

        ttk.Label(frame, text="角色").grid(row=2, column=0, sticky="e", pady=6)
        role_name_var = tk.StringVar(value="学生")
        role_box = ttk.Combobox(frame, textvariable=role_name_var, state="readonly",
                                width=17, values=["学生", "教师", "教务管理员"])
        role_box.grid(row=2, column=1, padx=8, pady=6)

        def save():
            username = name_var.get().strip()
            password = pwd_var.get().strip()

            if username == "":
                messagebox.showerror("不对", "用户名不能空", parent=window)
                return
            if password == "":
                messagebox.showerror("不对", "密码不能空", parent=window)
                return
            if self.dao.username_exists(username):
                messagebox.showerror("不对", "这个用户名已经存在了", parent=window)
                return

            # 把中文角色名换成数据库里存的值
            role_key = "student"
            if role_name_var.get() == "教师":
                role_key = "teacher"
            elif role_name_var.get() == "教务管理员":
                role_key = "admin"

            user = User(username=username, password=password, role=role_key)
            try:
                self.dao.add(user)
            except sqlite3.IntegrityError:
                messagebox.showerror("失败", "数据库不接受这个账号", parent=window)
                return

            window.destroy()
            self.load_data()
            self.info.config(text="新增成功")

        ttk.Button(frame, text="保存", command=save).grid(row=3, column=0, pady=(12, 0))
        ttk.Button(frame, text="取消", command=window.destroy).grid(row=3, column=1, pady=(12, 0))

    def on_reset(self):
        username = self.get_selected_username()
        if username is None:
            return

        answer = messagebox.askyesno("确认", username + " 的密码重置成 123456？", parent=self)
        if answer is False:
            return

        self.dao.reset_password(username, "123456")
        self.info.config(text="密码已重置成 123456")

    def on_delete(self):
        username = self.get_selected_username()
        if username is None:
            return

        if username == "admin":
            messagebox.showwarning("不能删", "admin 是管理员账号，不能删", parent=self)
            return

        answer = messagebox.askyesno("确认", "确定删除账号 " + username + " 吗？", parent=self)
        if answer is False:
            return

        self.dao.delete(username)
        self.load_data()
        self.info.config(text="已删除")
