"""程序入口

先建数据库表，然后显示登录窗口。登录成功后把登录页换成主窗口。
"""

import sys
import tkinter as tk
import tkinter.font as tkfont
import traceback
from pathlib import Path
from tkinter import messagebox, ttk

# 把项目根目录加到 sys.path，这样在任何地方运行都能 import dao、ui 这些包
BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from dao.db import init_db
from dao.user_dao import UserDAO
from ui.login_view import LoginView
from ui.main_window import MainWindow

APP_TITLE = "学生信息管理系统"


class App(tk.Tk):
    # 整个程序只有一个窗口，登录页和主窗口都是这个窗口里的 Frame
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1060x680")
        self.minsize(920, 580)

        self.current_user = None
        self.now_frame = None

        self.set_icon()
        self.set_style()
        self.show_login()

    def set_icon(self):
        # 设置窗口左上角那个小图标
        try:
            self.icon_photo = tk.PhotoImage(file=str(BASE_DIR / "images" / "logo_32.png"))
            self.iconphoto(True, self.icon_photo)
        except Exception:
            # 图片找不到或者格式不支持就算了，不影响程序运行
            pass

    def set_style(self):
        # 设置中文字体，不然界面上的字会很难看
        fonts = ("TkDefaultFont", "TkTextFont", "TkMenuFont")
        for name in fonts:
            try:
                tkfont.nametofont(name).configure(family="Microsoft YaHei", size=10)
            except tk.TclError:
                pass

        # windows 上用 vista 主题比较好看
        try:
            ttk.Style().theme_use("vista")
        except tk.TclError:
            ttk.Style().theme_use("clam")

    def swap_frame(self, frame):
        # 把旧的页面销毁，换成新的
        if self.now_frame is not None:
            self.now_frame.destroy()
        self.now_frame = frame
        frame.pack(fill="both", expand=True)

    def show_login(self):
        self.current_user = None
        self.swap_frame(LoginView(self, on_success=self.on_login))

    def on_login(self, user):
        self.current_user = user
        self.swap_frame(MainWindow(self, user=user, on_logout=self.show_login))

    def report_callback_exception(self, exc, val, tb):
        # 界面里出错时不要直接闪退，弹个框提示一下
        traceback.print_exception(exc, val, tb)
        messagebox.showerror("程序出错",
                             str(val) + "\n\n详细错误已经打印到控制台了")


def main():
    init_db()

    # 数据库里没有账号说明还没生成数据
    if UserDAO().count() == 0:
        root = tk.Tk()
        root.withdraw()
        messagebox.showwarning("还没有数据",
                               "数据库里没有账号。\n\n请先执行：\n\n    python db/seed.py")
        root.destroy()
        return

    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
