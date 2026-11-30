"""未实现模块的占位页。

把"谁负责、要做什么、已约定的接口"直接写在界面上，
组员打开程序就知道自己该填哪个坑，不用翻文档。

排版说明：清单和外接口都用「一个 Label 装多行」，不用循环 pack 多个 Label。
多行 Label 的行距由字体决定，比每个 Label 加 pady 紧得多，
窗口只有 680 高时也不会被挤掉最后几行。
"""

from __future__ import annotations

from tkinter import ttk


class PlaceholderView(ttk.Frame):
    def __init__(
        self,
        master,
        title: str,
        owner: str,
        tasks: list[str],
        interfaces: list[str] | None = None,
        view_file: str = "",
    ) -> None:
        super().__init__(master, padding=18)

        ttk.Label(self, text=title, font=("Microsoft YaHei", 15, "bold")).pack(anchor="w")
        ttk.Label(
            self,
            text=f"负责人：{owner}" + (f"    实现文件：{view_file}" if view_file else ""),
            foreground="#b45309",
        ).pack(anchor="w", pady=(2, 12))

        box = ttk.LabelFrame(self, text=" 待实现清单 ", padding=10)
        box.pack(fill="x")
        ttk.Label(
            box,
            text="\n".join(f"{i}. {t}" for i, t in enumerate(tasks, 1)),
            justify="left",
        ).pack(anchor="w")

        if interfaces:
            box2 = ttk.LabelFrame(self, text=" 已约定的接口（签名已定，直接实现，不要改） ", padding=10)
            box2.pack(fill="x", pady=10)
            ttk.Label(
                box2,
                text="\n".join(interfaces),
                foreground="#1d4ed8",
                justify="left",
                font=("Consolas", 9),
            ).pack(anchor="w")

        ttk.Label(
            self,
            text="开工提示：复制 ui/student_view.py 改个名，DAO 换成自己的，界面骨架就现成了。",
            foreground="#8a8a8a",
        ).pack(anchor="w", pady=(8, 0))
