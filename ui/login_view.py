"""登录页（P1 负责）。

界面刻意做简单：实训的分数在"能不能讲清设计"，不在动画特效。
但登录页是老师看到的第一屏，所以标题和留白还是要注意。
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from dao.user_dao import UserDAO
from models.user import User


class LoginView(ttk.Frame):
    def __init__(self, master, on_success) -> None:
        super().__init__(master)
        self.on_success = on_success
        self.dao = UserDAO()
        self._build()

    def _build(self) -> None:
        box = ttk.Frame(self)
        box.place(relx=0.5, rely=0.44, anchor="center")

        ttk.Label(
            box, text="学生信息管理系统",
            font=("Microsoft YaHei", 19, "bold"),
        ).pack(pady=(0, 6))
        # ttk.Label(
        #     box, text="《面向对象程序设计实训》 · 移动软件 25 级 · 第 13~14 周",
        #     foreground="#888",
        # ).pack(pady=(0, 26))

        form = ttk.Frame(box)
        form.pack()
        ttk.Label(form, text="用户名").grid(row=0, column=0, sticky="e", pady=7)
        self.user_var = tk.StringVar(value="admin")
        ttk.Entry(form, textvariable=self.user_var, width=24).grid(
            row=0, column=1, padx=(10, 0), pady=7
        )

        ttk.Label(form, text="密　码").grid(row=1, column=0, sticky="e", pady=7)
        self.pwd_var = tk.StringVar()
        pwd_entry = ttk.Entry(form, textvariable=self.pwd_var, show="*", width=24)
        pwd_entry.grid(row=1, column=1, padx=(10, 0), pady=7)
        pwd_entry.bind("<Return>", lambda _e: self._login())

        ttk.Button(box, text="登 录", command=self._login, width=18).pack(pady=18)
        self.tip = ttk.Label(
            box,
            text="admin / admin123（教务）　teacher / 123456（教师）　20250001 / 123456（学生）",
            foreground="#999",
        )
        self.tip.pack()

        pwd_entry.focus_set()

    def _login(self) -> None:
        user = self.dao.authenticate(self.user_var.get(), self.pwd_var.get())
        if user is None:
            self.tip.config(text="用户名或密码错误", foreground="#dc2626")
            self.pwd_var.set("")
            return
        self._enter(user)

    def _enter(self, user: User) -> None:
        self.on_success(user)
