"""通知公告（P4 负责）。

X6 要求"发布学校通知、活动公告"：
    列表按「置顶 → 发布日期倒序」排（排序在 DAO 的 SQL 里做，界面不自己排），
    新增/编辑用弹窗（正文是多行 Text），双击看全文，置顶用 Checkbutton。

【答辩要点】发布人默认取当前登录账号 —— 公告是要能追溯到人的；
置顶不靠"插到列表最前面"，而是数据库里 pinned=1 + ORDER BY pinned DESC，
这样新增/编辑之后顺序永远是对的，不会出现"置顶的跑到第二条"。
"""

from __future__ import annotations

import tkinter as tk
from datetime import date
from tkinter import messagebox, scrolledtext, ttk

from dao.notice_dao import NoticeDAO
from models.notice import Notice


class NoticeView(ttk.Frame):
    COLUMNS = (
        ("pinned", "置顶", 74),
        ("title", "标题", 340),
        ("publisher", "发布人", 190),
        ("publish_date", "发布日期", 116),
    )

    def __init__(self, master, publisher: str = "") -> None:
        super().__init__(master, padding=12)
        self.dao = NoticeDAO()
        self.default_publisher = publisher.strip() or "教务处"
        self._notices: list[Notice] = []
        self.kw_var = tk.StringVar()
        self._build()
        self.reload()

    # ---------------- 界面 ----------------
    def _build(self) -> None:
        top = ttk.Frame(self)
        top.pack(fill="x", pady=(0, 10))

        ttk.Label(top, text="关键字").pack(side="left")
        kw_entry = ttk.Entry(top, textvariable=self.kw_var, width=22)
        kw_entry.pack(side="left", padx=(6, 10))
        kw_entry.bind("<Return>", lambda _e: self.reload())
        ttk.Button(top, text="筛选", command=self.reload).pack(side="left")
        ttk.Button(top, text="重置", command=self.on_reset).pack(side="left", padx=6)

        self.count_label = ttk.Label(top, text="", foreground="#555")
        self.count_label.pack(side="right")

        wrap = ttk.Frame(self)
        wrap.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(
            wrap,
            columns=[c[0] for c in self.COLUMNS],
            show="headings",
            selectmode="browse",
        )
        for key, text, width in self.COLUMNS:
            self.tree.heading(key, text=text)
            self.tree.column(
                key, width=width,
                anchor="w" if key == "title" else "center",
                stretch=(key == "title"),
            )
        self.tree.tag_configure("pinned", foreground="#b45309")
        vsb = ttk.Scrollbar(wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", lambda _e: self.on_view())

        bottom = ttk.Frame(self)
        bottom.pack(fill="x", pady=(10, 0))
        ttk.Button(bottom, text="新增", command=self.on_add).pack(side="left")
        ttk.Button(bottom, text="编辑", command=self.on_edit).pack(side="left", padx=8)
        ttk.Button(bottom, text="删除", command=self.on_delete).pack(side="left")
        ttk.Button(bottom, text="查看全文", command=self.on_view).pack(side="left", padx=8)
        self.status = ttk.Label(bottom, text="", foreground="#555")
        self.status.pack(side="right")

    # ---------------- 数据 ----------------
    def reload(self) -> None:
        self._notices = self.dao.list_all(limit=200)
        keyword = self.kw_var.get().strip()
        self.tree.delete(*self.tree.get_children())

        shown = 0
        for notice in self._notices:
            if keyword and keyword not in notice.title and keyword not in notice.content:
                continue
            self.tree.insert(
                "", "end", iid=str(notice.id),
                values=("★ 置顶" if notice.pinned else "", notice.title,
                        notice.publisher, notice.publish_date),
                tags=("pinned",) if notice.pinned else (),
            )
            shown += 1

        self.count_label.config(text=f"共 {shown} 条（置顶 {sum(1 for n in self._notices if n.pinned)} 条）")
        if shown == 0:
            self.status.config(text="没有符合条件的公告，点「新增」发一条")

    def _selected(self) -> Notice | None:
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("提示", "请先在列表里选中一条公告", parent=self)
            return None
        notice = self.dao.get(int(selection[0]))
        if notice is None:
            messagebox.showwarning("提示", "这条公告已经被删除了，请刷新", parent=self)
            self.reload()
        return notice

    # ---------------- 事件 ----------------
    def on_reset(self) -> None:
        self.kw_var.set("")
        self.reload()

    def on_add(self) -> None:
        dialog = NoticeDialog(self, self.dao, publisher=self.default_publisher)
        if dialog.result is not None:
            self.reload()
            self.status.config(text="公告已发布")
            if self.tree.exists(str(dialog.result)):
                self.tree.selection_set(str(dialog.result))
                self.tree.see(str(dialog.result))

    def on_edit(self) -> None:
        notice = self._selected()
        if notice is None:
            return
        dialog = NoticeDialog(self, self.dao, notice=notice, publisher=self.default_publisher)
        if dialog.result is not None:
            self.reload()
            self.status.config(text="公告已保存")

    def on_delete(self) -> None:
        notice = self._selected()
        if notice is None:
            return
        if not messagebox.askyesno(
            "确认删除", f"确定删除公告「{notice.title}」吗？此操作不可撤销。", parent=self
        ):
            return
        self.dao.delete(notice.id)
        self.reload()
        self.status.config(text="公告已删除")

    def on_view(self) -> None:
        notice = self._selected()
        if notice is None:
            return
        NoticeDetail(self, notice)


class NoticeDialog(tk.Toplevel):
    """新增 / 编辑公告的模态弹窗。校验不过不关窗，把错误一次列出来。"""

    def __init__(self, master, dao: NoticeDAO, notice: Notice | None = None,
                 publisher: str = "") -> None:
        super().__init__(master)
        self.dao = dao
        self.origin = notice
        self.result: int | None = None

        self.title("编辑公告" if notice else "发布公告")
        self.resizable(False, False)

        self.title_var = tk.StringVar(value=notice.title if notice else "")
        self.publisher_var = tk.StringVar(
            value=notice.publisher if notice and notice.publisher else publisher
        )
        self.date_var = tk.StringVar(
            value=notice.publish_date if notice and notice.publish_date else date.today().isoformat()
        )
        self.pinned_var = tk.BooleanVar(value=bool(notice.pinned) if notice else False)

        self._build()
        self._center(master)
        self.transient(master)
        self.grab_set()
        self.wait_window(self)

    def _build(self) -> None:
        body = ttk.Frame(self, padding=18)
        body.pack(fill="both", expand=True)

        ttk.Label(body, text="标题 *").grid(row=0, column=0, sticky="ne", pady=6, padx=(0, 10))
        title_entry = ttk.Entry(body, textvariable=self.title_var, width=48)
        title_entry.grid(row=0, column=1, sticky="w", pady=6)

        ttk.Label(body, text="发布人").grid(row=1, column=0, sticky="e", pady=6, padx=(0, 10))
        ttk.Entry(body, textvariable=self.publisher_var, width=24).grid(row=1, column=1, sticky="w", pady=6)

        ttk.Label(body, text="发布日期").grid(row=2, column=0, sticky="e", pady=6, padx=(0, 10))
        ttk.Entry(body, textvariable=self.date_var, width=24).grid(row=2, column=1, sticky="w", pady=6)

        ttk.Checkbutton(body, text="置顶（列表最前面显示）", variable=self.pinned_var).grid(
            row=3, column=1, sticky="w", pady=(0, 6)
        )

        ttk.Label(body, text="正文 *").grid(row=4, column=0, sticky="ne", pady=6, padx=(0, 10))
        self.content_text = scrolledtext.ScrolledText(
            body, width=52, height=10, wrap="word",
            font=("Microsoft YaHei", 10),
        )
        self.content_text.grid(row=4, column=1, sticky="nsew", pady=6)
        if self.origin is not None:
            self.content_text.insert("1.0", self.origin.content)

        buttons = ttk.Frame(body)
        buttons.grid(row=5, column=0, columnspan=2, pady=(12, 0))
        ttk.Button(buttons, text="保存", command=self.on_save).pack(side="left", padx=6)
        ttk.Button(buttons, text="取消", command=self.destroy).pack(side="left", padx=6)

        self.bind("<Escape>", lambda _e: self.destroy())
        title_entry.focus_set()

    def _center(self, master) -> None:
        self.update_idletasks()
        width, height = self.winfo_width(), self.winfo_height()
        x = master.winfo_rootx() + (master.winfo_width() - width) // 2
        y = master.winfo_rooty() + (master.winfo_height() - height) // 3
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")

    def on_save(self) -> None:
        notice = Notice(
            title=self.title_var.get().strip(),
            content=self.content_text.get("1.0", "end-1c").strip(),
            publisher=self.publisher_var.get().strip(),
            publish_date=self.date_var.get().strip() or date.today().isoformat(),
            pinned=self.pinned_var.get(),
            id=self.origin.id if self.origin else None,
        )

        errors = notice.validate()
        if errors:
            messagebox.showerror("校验未通过", "\n".join(f"· {e}" for e in errors), parent=self)
            return

        try:
            if notice.id is None:
                notice.id = self.dao.add(notice)
            else:
                self.dao.update(notice)
        except Exception as exc:       # 公告没有外键，这里主要是兜底异常（例如磁盘只读）
            messagebox.showerror("保存失败", f"数据库拒绝了这次保存：\n{exc}", parent=self)
            return

        self.result = notice.id
        self.destroy()


class NoticeDetail(tk.Toplevel):
    """只读的公告全文弹窗（双击列表也能打开）。"""

    def __init__(self, master, notice: Notice) -> None:
        super().__init__(master)
        self.title(notice.title)
        self.geometry("560x420")
        self.minsize(420, 300)

        head = ttk.Frame(self, padding=(16, 14, 16, 6))
        head.pack(fill="x")
        ttk.Label(
            head, text=notice.title, font=("Microsoft YaHei", 13, "bold"),
            wraplength=500, justify="left",
        ).pack(anchor="w")
        ttk.Label(
            head,
            text=f"发布人：{notice.publisher or '—'}    发布日期：{notice.publish_date or '—'}"
                 + ("    已置顶" if notice.pinned else ""),
            foreground="#8a8a8a",
        ).pack(anchor="w", pady=(4, 0))

        ttk.Separator(self).pack(fill="x", padx=16)

        body = ttk.Frame(self, padding=(16, 10))
        body.pack(fill="both", expand=True)
        text = scrolledtext.ScrolledText(
            body, wrap="word", font=("Microsoft YaHei", 10), relief="flat", borderwidth=0,
        )
        text.insert("1.0", notice.content or "（正文为空）")
        text.configure(state="disabled")
        text.pack(fill="both", expand=True)

        ttk.Button(self, text="关闭", command=self.destroy, width=12).pack(pady=(0, 14))

        self.bind("<Escape>", lambda _e: self.destroy())
        self.transient(master)
        self.grab_set()
