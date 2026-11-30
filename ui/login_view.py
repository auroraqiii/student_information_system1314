"""登录页面

输入用户名和密码，去 user 表里查一下，能查到就进主窗口。
"""

import tkinter as tk
from pathlib import Path
from tkinter import ttk

from dao.user_dao import UserDAO

# 程序 logo 的路径
LOGO_PATH = Path(__file__).resolve().parent.parent / "images" / "logo_120.png"


class LoginView(ttk.Frame):
    def __init__(self, master, on_success):
        super().__init__(master)

        self.on_success = on_success
        self.dao = UserDAO()
        self.username_var = tk.StringVar(value="admin")
        self.password_var = tk.StringVar()

        self.build_ui()

    def build_ui(self):
        box = ttk.Frame(self)
        box.place(relx=0.5, rely=0.44, anchor="center")

        # 先放 logo
        try:
            logo = tk.PhotoImage(file=str(LOGO_PATH))
            logo_label = ttk.Label(box, image=logo)
            logo_label.image = logo     # 必须留个引用，否则图片会被回收掉不显示
            logo_label.pack(pady=(0, 8))
        except Exception:
            pass

        ttk.Label(box, text="学生信息管理系统",
                  font=("Microsoft YaHei", 19, "bold")).pack(pady=(0, 6))

        form = ttk.Frame(box)
        form.pack()

        ttk.Label(form, text="用户名").grid(row=0, column=0, sticky="e", pady=7)
        ttk.Entry(form, textvariable=self.username_var, width=24).grid(
            row=0, column=1, padx=(10, 0), pady=7)

        ttk.Label(form, text="密　码").grid(row=1, column=0, sticky="e", pady=7)
        password_box = ttk.Entry(form, textvariable=self.password_var,
                                 show="*", width=24)
        password_box.grid(row=1, column=1, padx=(10, 0), pady=7)
        # 在密码框里按回车也能登录
        password_box.bind("<Return>", lambda e: self.do_login())
        password_box.focus_set()

        ttk.Button(box, text="登 录", command=self.do_login, width=18).pack(pady=18)

        self.tip = ttk.Label(box,
                             text="admin / admin123（教务）　teacher / 123456（教师）　20250001 / 123456（学生）",
                             foreground="#999")
        self.tip.pack()

    def do_login(self):
        username = self.username_var.get()
        password = self.password_var.get()

        user = self.dao.authenticate(username, password)
        if user is None:
            self.tip.config(text="用户名或密码错了", foreground="red")
            self.password_var.set("")
            return

        self.on_success(user)
