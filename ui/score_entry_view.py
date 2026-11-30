"""成绩录入（P1 组长）—— 全组第二个样板页。

【这一页教了三个技巧，答辩可以直接讲】

1. **只列出"选了这门课"的学生**（`EnrollmentDAO.list_by_course`），
   而不是全校 100 个人。业务上就该这样：没选课的人不该出现在录分名单里。
   这是"按业务关系查数据"，不是"把整张表拉出来再过滤"。

2. **表格内直接编辑**：双击"本次录入"格子，把一个 `ttk.Entry` 浮在格子上，
   回车把文本写回单元格。为什么不用"每个学生弹一次对话框"？
   因为一次要录几十个人，弹 60 次窗口会疯掉。

3. **批量提交先全量校验，再用 `add_many` 一次事务写入**：
   要么全成功、要么全回滚，绝不会出现"录了一半"的脏数据。
   注意顺序 —— 先校验再写库，才知道"成功 N 条、失败 M 条"分别是谁。

【状态存在哪？】
   不额外维护 `self.pending` 字典，直接把"本次录入"的文本存在 Treeview 的单元格里。
   提交时从单元格读。好处只有一个：**只有一个数据源，不会出现"字典和表格不同步"**。
"""

from __future__ import annotations

import sqlite3
import tkinter as tk
from datetime import date
from tkinter import messagebox, ttk

from dao.course_dao import CourseDAO
from dao.enrollment_dao import EnrollmentDAO
from dao.score_dao import ScoreDAO
from dao.student_dao import StudentDAO
from models.course import Course

ALL_CLASSES = "全部班级"


class ScoreEntryView(ttk.Frame):
    COLUMNS = (
        ("sno", "学号", 110),
        ("name", "姓名", 90),
        ("class_name", "班级", 110),
        ("existing", "已有成绩", 90),
        ("new", "本次录入", 90),
    )
    # Treeview 用 "#1" "#2" … 表示第几列，这里第 5 列就是"本次录入"
    COL_NEW = "#5"

    def __init__(self, master) -> None:
        super().__init__(master, padding=12)
        self.course_dao = CourseDAO()
        self.enroll_dao = EnrollmentDAO()
        self.score_dao = ScoreDAO()
        self.student_dao = StudentDAO()

        self.courses: list[Course] = []
        self.kw_var = tk.StringVar()
        self.class_var = tk.StringVar(value=ALL_CLASSES)
        self.course_var = tk.StringVar()
        self.score_var = tk.StringVar()

        # 正在编辑的输入框与它所在的行。用 None 表示"当前没有在编辑"。
        self._editor: ttk.Entry | None = None
        self._editing_iid: str | None = None

        self._build()
        self.reload_courses()

    # ================================================================ 界面
    def _build(self) -> None:
        # ---------- 第一段：筛选区 ----------
        top = ttk.Frame(self)
        top.pack(fill="x", pady=(0, 8))

        ttk.Label(top, text="课程").pack(side="left")
        self.course_combo = ttk.Combobox(
            top, textvariable=self.course_var, state="readonly", width=24
        )
        self.course_combo.pack(side="left", padx=(6, 14))
        # 换课程就重新拉名单（只绑这一个事件，不要在每个按钮里都写一遍）
        self.course_combo.bind("<<ComboboxSelected>>", lambda _e: self.reload_students())

        ttk.Label(top, text="班级").pack(side="left")
        self.class_combo = ttk.Combobox(
            top, textvariable=self.class_var, state="readonly", width=12
        )
        self.class_combo.pack(side="left", padx=(6, 14))
        self.class_combo.bind("<<ComboboxSelected>>", lambda _e: self.reload_students())

        ttk.Label(top, text="学号/姓名").pack(side="left")
        kw_entry = ttk.Entry(top, textvariable=self.kw_var, width=14)
        kw_entry.pack(side="left", padx=(6, 10))
        kw_entry.bind("<Return>", lambda _e: self.reload_students())

        ttk.Button(top, text="筛选", command=self.reload_students).pack(side="left")
        ttk.Button(top, text="重置", command=self.on_reset).pack(side="left", padx=8)

        # ---------- 第二段：名单表格 ----------
        wrap = ttk.Frame(self)
        wrap.pack(fill="both", expand=True)

        columns = [c[0] for c in self.COLUMNS] + ["_filler"]
        self.tree = ttk.Treeview(
            wrap, columns=columns, show="headings", selectmode="browse"
        )
        for key, text, width in self.COLUMNS:
            self.tree.heading(key, text=text)
            self.tree.column(key, width=width, anchor="center", stretch=False)
        self.tree.heading("_filler", text="")
        self.tree.column("_filler", width=20, stretch=True)

        # 已有成绩的行用灰色显示 —— 一眼看出"这个人已经录过了"
        self.tree.tag_configure("has", foreground="#999999")

        vsb = ttk.Scrollbar(wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        # 双击 → 在格子上开输入框
        self.tree.bind("<Double-1>", self.on_double_click)

        # ---------- 第三段：操作区 ----------
        bottom = ttk.Frame(self)
        bottom.pack(fill="x", pady=(10, 0))

        ttk.Label(bottom, text="分数").pack(side="left")
        score_entry = ttk.Entry(bottom, textvariable=self.score_var, width=8)
        score_entry.pack(side="left", padx=(6, 10))
        score_entry.bind("<Return>", lambda _e: self.on_fill_selected())

        ttk.Button(bottom, text="填到选中行", command=self.on_fill_selected).pack(side="left")
        ttk.Button(bottom, text="清空本页", command=self.on_clear).pack(side="left", padx=8)
        ttk.Button(bottom, text="提交本页", command=self.on_submit).pack(side="left")

        self.status = ttk.Label(bottom, text="", foreground="#555")
        self.status.pack(side="right")

        # ---------- 第四段：提示 ----------
        ttk.Label(
            self,
            text="用法：双击「本次录入」格子直接输入，回车确认；也可在下面填分数再点「填到选中行」。已有成绩的人灰色显示、不能再录。",
            foreground="#8a8a8a",
        ).pack(anchor="w", pady=(8, 0))

    # ================================================================ 数据
    def reload_courses(self) -> None:
        """加载课程下拉框。第一次进来时默认选第一门。"""
        self.courses = self.course_dao.list_all()
        self.course_combo["values"] = [c.label for c in self.courses]
        if self.courses and self.course_var.get() not in self.course_combo["values"]:
            self.course_var.set(self.courses[0].label)

        classes = [ALL_CLASSES, *self.student_dao.list_classes()]
        self.class_combo["values"] = classes
        if self.class_var.get() not in classes:
            self.class_var.set(ALL_CLASSES)

        self.reload_students()

    def current_course(self) -> Course | None:
        """当前选中的课程对象。下拉框的索引和 self.courses 一一对应。"""
        index = self.course_combo.current()
        if 0 <= index < len(self.courses):
            return self.courses[index]
        return None

    def reload_students(self) -> None:
        """按"当前课程 + 班级 + 关键字"重新拉名单。

        名单来源是**选课表**，不是学生表 —— 这是本页最关键的一个决定。
        """
        course = self.current_course()
        self.tree.delete(*self.tree.get_children())

        if course is None:
            self.status.config(text="还没有课程，先去「课程管理」加一门")
            return

        rows = self.enroll_dao.list_by_course(course.id, course.term)
        existing = self.score_dao.map_by_course(course.id)   # {student_id: 分数}

        kw = self.kw_var.get().strip()
        class_name = self.class_var.get()
        if class_name == ALL_CLASSES:
            class_name = ""

        shown = 0
        for row in rows:
            if class_name and row["class_name"] != class_name:
                continue
            if kw and kw not in row["sno"] and kw not in row["name"]:
                continue

            student_id = int(row["student_id"])
            score = existing.get(student_id)
            # iid 直接存 student_id：提交时 int(iid) 就能拿到，不用另建字典
            self.tree.insert(
                "",
                "end",
                iid=str(student_id),
                values=(
                    row["sno"],
                    row["name"],
                    row["class_name"],
                    f"{score:.1f}" if score is not None else "",
                    "",
                ),
                tags=("has",) if score is not None else (),
            )
            shown += 1

        done = sum(1 for iid in self.tree.get_children() if self.tree.set(iid, "existing"))
        self.status.config(text=f"{course.cname}：{shown} 人选课，已录 {done} 人")

    # ================================================================ 表格内编辑
    def on_double_click(self, event) -> None:
        """双击单元格 → 在格子上浮一个输入框。

        Treeview 本身不支持编辑，社区通用做法就是这样"贴一个 Entry 上去"。
        答辩被问"表格怎么支持编辑"，答案就是这三行 identify。
        """
        if self.tree.identify("region", event.x, event.y) != "cell":
            return
        if self.tree.identify_column(event.x) != self.COL_NEW:
            return
        iid = self.tree.identify_row(event.y)
        if not iid:
            return
        if self.tree.set(iid, "existing"):
            messagebox.showinfo(
                "已有成绩",
                "这个学生这门课已经录过成绩了。\n\n"
                "要改分数请到「成绩查询」页修改 —— 那里有唯一约束兜底，不会重复插入。",
                parent=self,
            )
            return
        self._open_editor(iid)

    def _open_editor(self, iid: str) -> None:
        """在 (iid, 本次录入) 这个格子上放一个输入框。"""
        if self._editor is not None:          # 上一格还没关，先收掉
            self._commit_editor(apply=True)

        bbox = self.tree.bbox(iid, self.COL_NEW)
        if not bbox:                          # 行被滚出可视区，拿不到坐标
            return
        x, y, width, height = bbox

        entry = ttk.Entry(self.tree, justify="center")
        entry.insert(0, self.tree.set(iid, "new"))
        entry.select_range(0, "end")
        entry.place(x=x, y=y, width=width, height=height)
        entry.focus_set()

        # 回车提交、Esc 取消、点到别处也提交（不然输入框会一直挂着）
        entry.bind("<Return>", lambda _e: self._commit_editor(apply=True))
        entry.bind("<Escape>", lambda _e: self._commit_editor(apply=False))
        entry.bind("<FocusOut>", lambda _e: self._commit_editor(apply=True))

        self._editor = entry
        self._editing_iid = iid

    def _commit_editor(self, apply: bool) -> None:
        """把输入框里的文本写回单元格，然后销毁输入框。

        注意顺序：**先把 self._editor 置空，再 destroy**。
        否则 destroy 会触发 FocusOut，FocusOut 又回来调本函数 —— 死循环。
        """
        if self._editor is None:
            return

        entry = self._editor
        iid = self._editing_iid
        self._editor = None
        self._editing_iid = None

        text = entry.get().strip()
        entry.destroy()

        if apply and iid and text:
            self.tree.set(iid, "new", text)    # 只存文本，校验留到提交时统一做
        self._refresh_status()

    def _refresh_status(self) -> None:
        filled = sum(1 for iid in self.tree.get_children() if self.tree.set(iid, "new").strip())
        total = len(self.tree.get_children())
        self.status.config(text=f"共 {total} 人，本次已填 {filled} 人")

    # ================================================================ 操作
    def on_reset(self) -> None:
        self.kw_var.set("")
        self.class_var.set(ALL_CLASSES)
        self.reload_students()

    def on_fill_selected(self) -> None:
        """把下面输入框里的分数填到选中的那一行（适合只录一两个人）。"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("提示", "请先在表格里选中一行", parent=self)
            return
        iid = selection[0]
        if self.tree.set(iid, "existing"):
            messagebox.showinfo("提示", "这个人已经录过了，请到「成绩查询」修改", parent=self)
            return

        text = self.score_var.get().strip()
        if not text:
            messagebox.showinfo("提示", "先在「分数」框里输入一个数字", parent=self)
            return

        self.tree.set(iid, "new", text)
        self.score_var.set("")
        self._refresh_status()

    def on_clear(self) -> None:
        """清空本页所有"本次录入"（不动已有成绩）。"""
        for iid in self.tree.get_children():
            if not self.tree.set(iid, "existing"):
                self.tree.set(iid, "new", "")
        self._refresh_status()

    def on_submit(self) -> None:
        """提交本页：先校验，再一次性事务写入。"""
        course = self.current_course()
        if course is None:
            return
        if self._editor is not None:          # 还有格子开着，先把里面的数收进来
            self._commit_editor(apply=True)

        today = date.today().isoformat()
        records: list[tuple[int, int, float, str]] = []
        errors: list[str] = []

        for iid in self.tree.get_children():
            if self.tree.set(iid, "existing"):     # 已录过的跳过，不重复插
                continue
            text = self.tree.set(iid, "new").strip()
            if not text:
                continue

            sno = self.tree.set(iid, "sno")
            try:
                value = float(text)
            except ValueError:
                errors.append(f"{sno}：{text} 不是数字")
                continue
            if not 0 <= value <= 100:
                errors.append(f"{sno}：{value} 超出 0~100")
                continue

            records.append((int(iid), course.id, round(value, 1), today))

        if not records:
            messagebox.showinfo(
                "没有可提交的分数",
                "还没填任何分数。\n\n双击「本次录入」格子输入，填完再点提交。",
                parent=self,
            )
            return

        if not messagebox.askyesno(
            "确认提交", f"确认把 {len(records)} 条成绩写入数据库？", parent=self
        ):
            return

        try:
            saved = self.score_dao.add_many(records)
        except sqlite3.IntegrityError as exc:
            # add_many 内部已经 rollback 了，这里只要告诉用户"一条都没写进去"
            messagebox.showerror(
                "提交失败（已整体回滚）",
                f"数据库拒绝了这次写入：{exc}\n\n"
                "整批已回滚，不会出现「只写了一半」的情况。\n"
                "常见原因：别人刚给同一个学生录了同一门课，刷新后重试即可。",
                parent=self,
            )
            self.reload_students()
            return

        self.reload_students()
        message = f"成功写入 {saved} 条"
        if errors:
            message += f"，跳过 {len(errors)} 条（格式不对）"
        self.status.config(text=message)

        if errors:
            detail = "\n".join(errors[:10])
            if len(errors) > 10:
                detail += f"\n……还有 {len(errors) - 10} 条"
            messagebox.showwarning(
                "部分行被跳过",
                f"以下行没写进数据库，请改正后重新提交：\n\n{detail}",
                parent=self,
            )
