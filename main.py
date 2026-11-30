"""程序入口：初始化数据库 → 登录 → 主窗口。

启动方式（在 grade-system 目录下）：
    python main.py
"""

from __future__ import annotations

import sys
import tkinter as tk
import tkinter.font as tkfont
import traceback
from pathlib import Path
from tkinter import messagebox, ttk

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from dao.db import init_db  # noqa: E402
from dao.user_dao import UserDAO  # noqa: E402
from ui.login_view import LoginView  # noqa: E402
from ui.main_window import MainWindow  # noqa: E402

APP_TITLE = "学生信息管理系统"


class App(tk.Tk):
    """整个程序只有一个 Tk 根窗口，登录页和主窗口都是它里面的 Frame。

    为什么不是"登录开一个窗、成功再开一个窗"：Tk 里多个 Tk() 实例会
    互相干扰（事件循环、焦点、销毁顺序都容易出问题）。用 Frame 切换
    才是标准做法，答辩被问"你怎么做页面跳转"就答这个。
    """

    def __init__(self) -> None:
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1060x680")
        self.minsize(920, 580)

        self.current_user = None
        self._frame: ttk.Frame | None = None

        self._setup_style()
        self.show_login()

    # ---------------- 外观 ----------------
    def _setup_style(self) -> None:
        for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont"):
            try:
                tkfont.nametofont(name).configure(family="Microsoft YaHei", size=10)
            except tk.TclError:
                pass
        try:
            ttk.Style().theme_use("vista")   # Windows 原生观感
        except tk.TclError:
            try:
                ttk.Style().theme_use("clam")
            except tk.TclError:
                pass

    # ---------------- 页面切换 ----------------
    def _swap(self, frame: ttk.Frame) -> None:
        if self._frame is not None:
            self._frame.destroy()
        self._frame = frame
        frame.pack(fill="both", expand=True)

    def show_login(self) -> None:
        self.current_user = None
        self._swap(LoginView(self, on_success=self.on_login))

    def on_login(self, user) -> None:
        self.current_user = user
        self._swap(MainWindow(self, user=user, on_logout=self.show_login))

    # ---------------- 兜底：界面回调里抛异常不要静默死掉 ----------------
    def report_callback_exception(self, exc, val, tb) -> None:  # noqa: D102
        traceback.print_exception(exc, val, tb)
        messagebox.showerror(
            "程序出错",
            f"{val}\n\n"
            "详细堆栈已打印到控制台（运行 python main.py 的那个窗口）。\n"
            "把控制台里的红字截图发到群里，比只说'报错了'有用一百倍。",
        )


def main() -> None:
    init_db()

    if UserDAO().count() == 0:
        root = tk.Tk()
        root.withdraw()
        messagebox.showwarning(
            "还没有初始数据",
            "数据库里没有任何账号。\n\n"
            "请先在 grade-system 目录下执行：\n\n"
            "    python db/seed.py\n\n"
            "然后重新运行 python main.py。",
        )
        root.destroy()
        return

    App().mainloop()


if __name__ == "__main__":
    main()
