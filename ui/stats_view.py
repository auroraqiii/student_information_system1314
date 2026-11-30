"""统计分析（P2）—— 对应 X6 任务书第 4 条"成绩与学业管理"的统计与排名。

一页里放三块东西：
    1. 顶部：选课程 + 选班级（课程管左边统计，班级管右边排名）
    2. 左半：五个数字卡片 + 分数段柱状图（tkinter.Canvas 手画，不装 matplotlib）
    3. 右半：班级总分排名表（学号、姓名、总分、学分、名次）

分工约定：所有算法都在 services/stats.py，本页只负责"取数 → 摆到界面上"，
不在界面里写公式，否则统计页和成绩页的口径迟早会对不上。
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from dao.course_dao import CourseDAO
from dao.enrollment_dao import EnrollmentDAO
from dao.student_dao import StudentDAO
from models.course import Course
from services import stats

# 分数段顺序就是柱状图从左到右的顺序
BUCKETS = ("0-59", "60-69", "70-79", "80-89", "90-100")
BAR_COLORS = ("#dc2626", "#f59e0b", "#eab308", "#22c55e", "#2563eb")

CARD_DEFS = (
    ("count", "人数"),
    ("avg", "平均分"),
    ("max", "最高分"),
    ("min", "最低分"),
    ("pass_rate", "及格率"),
)


class StatsView(ttk.Frame):
    def __init__(self, master, user=None) -> None:
        super().__init__(master, padding=12)
        self.user = user
        self.course_dao = CourseDAO()
        self.student_dao = StudentDAO()
        self.enroll_dao = EnrollmentDAO()

        self.courses: list[Course] = []
        self.term = (self.enroll_dao.terms() or ["2026-2027-1"])[0]

        self.course_var = tk.StringVar()
        self.class_var = tk.StringVar()
        self.overall_var = tk.StringVar(value="全库及格率：--")

        self._cards: dict[str, ttk.Label] = {}
        self._last_dist = {bucket: 0 for bucket in BUCKETS}

        self._build()
        self.reload_courses()

    # ---------------- 界面 ----------------
    def _build(self) -> None:
        top = ttk.Frame(self)
        top.pack(fill="x", pady=(0, 10))

        ttk.Label(top, text="课程").pack(side="left")
        self.course_combo = ttk.Combobox(
            top, textvariable=self.course_var, state="readonly", width=22
        )
        self.course_combo.pack(side="left", padx=(6, 14))
        self.course_combo.bind("<<ComboboxSelected>>", lambda _e: self.reload_course_part())

        ttk.Label(top, text="班级").pack(side="left")
        self.class_combo = ttk.Combobox(
            top, textvariable=self.class_var, state="readonly", width=14
        )
        self.class_combo.pack(side="left", padx=(6, 14))
        self.class_combo.bind("<<ComboboxSelected>>", lambda _e: self.reload_rank_part())

        ttk.Button(top, text="刷新", command=self.reload_all).pack(side="left")
        ttk.Label(top, text=f"学期 {self.term}", foreground="#888").pack(side="left", padx=14)
        ttk.Label(top, textvariable=self.overall_var, foreground="#555").pack(side="right")

        # 五个数字卡片：等宽排一行
        cards = ttk.Frame(self)
        cards.pack(fill="x")
        for index, (key, title) in enumerate(CARD_DEFS):
            cards.columnconfigure(index, weight=1)
            card = ttk.LabelFrame(cards, text=f" {title} ", padding=(8, 6))
            card.grid(row=0, column=index, sticky="nsew", padx=(0 if index == 0 else 8, 0))
            value = ttk.Label(card, text="--", font=("Microsoft YaHei", 16, "bold"))
            value.pack(anchor="center")
            self._cards[key] = value

        # 下半区：左边柱状图，右边排名表
        body = ttk.Frame(self)
        body.pack(fill="both", expand=True, pady=(10, 0))
        body.columnconfigure(0, weight=0)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        chart_box = ttk.LabelFrame(body, text=" 分数段分布 ", padding=8)
        chart_box.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self.canvas = tk.Canvas(
            chart_box, width=390, height=250, bg="white", highlightthickness=0
        )
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda _e: self._draw_distribution())

        rank_box = ttk.LabelFrame(body, text=" 班级总分排名 ", padding=8)
        rank_box.grid(row=0, column=1, sticky="nsew")

        columns = ("sno", "name", "total", "credit", "rank")
        self.tree = ttk.Treeview(
            rank_box, columns=columns, show="headings", selectmode="browse"
        )
        for key, text, width, anchor in (
            ("sno", "学号", 112, "center"),
            ("name", "姓名", 84, "center"),
            ("total", "总分", 84, "e"),
            ("credit", "学分", 68, "e"),
            ("rank", "名次", 56, "center"),
        ):
            self.tree.heading(key, text=text)
            self.tree.column(key, width=width, anchor=anchor, stretch=False)

        self.tree.tag_configure("top3", foreground="#b45309")
        self.tree.tag_configure("fail", foreground="#dc2626")

        vsb = ttk.Scrollbar(rank_box, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        self.rank_tip = ttk.Label(self, text="", foreground="#555")
        self.rank_tip.pack(anchor="w", pady=(8, 0))

    # ---------------- 数据加载 ----------------
    def reload_courses(self) -> None:
        self.courses = self.course_dao.list_all()
        labels = [course.label for course in self.courses]
        self.course_combo["values"] = labels

        if labels:
            if self.course_var.get() not in labels:
                self.course_var.set(labels[0])
        else:
            self.course_var.set("")

        classes = self.student_dao.list_classes()
        self.class_combo["values"] = classes
        if classes and self.class_var.get() not in classes:
            self.class_var.set(classes[0])
        elif not classes:
            self.class_var.set("")

        self.reload_all()

    def _selected_course(self) -> Course | None:
        label = self.course_var.get()
        for course in self.courses:
            if course.label == label:
                return course
        return None

    def reload_all(self) -> None:
        self.overall_var.set(f"全库及格率：{_percent(stats.overall_pass_rate())}")
        self.reload_course_part()
        self.reload_rank_part()

    def reload_course_part(self) -> None:
        course = self._selected_course()
        if course is None or course.id is None:
            data = {"count": 0, "avg": 0.0, "max": 0.0, "min": 0.0, "pass_rate": 0.0}
            self._last_dist = {bucket: 0 for bucket in BUCKETS}
        else:
            data = stats.course_stats(course.id)
            self._last_dist = stats.score_distribution(course.id)

        for key in ("count",):
            self._cards[key].config(text=str(data[key]))
        for key in ("avg", "max", "min"):
            self._cards[key].config(text=f"{data[key]:g}")
        self._cards["pass_rate"].config(text=_percent(data["pass_rate"]))

        self._draw_distribution()

    def reload_rank_part(self) -> None:
        class_name = self.class_var.get()
        self.tree.delete(*self.tree.get_children())

        if not class_name:
            self.rank_tip.config(text="请先选择班级")
            return

        rows = stats.rank_by_total(class_name)
        for sno, name, total, rank in rows:
            student = self.student_dao.get_by_sno(sno)
            credit = (
                self.enroll_dao.credits_of(student.id, self.term)
                if student and student.id is not None
                else 0.0
            )
            tags = ()
            if rank == 1:
                tags = ("top3",)
            self.tree.insert(
                "", "end", iid=sno,
                values=(sno, name, f"{total:g}", f"{credit:g}", rank),
                tags=tags,
            )

        if rows:
            self.rank_tip.config(text=f"{class_name}：{len(rows)} 人有成绩，按总分降序")
        else:
            self.rank_tip.config(text=f"{class_name} 还没有成绩记录")

    # ---------------- 柱状图 ----------------
    def _draw_distribution(self) -> None:
        canvas = self.canvas
        canvas.delete("all")

        width = max(canvas.winfo_width(), 320)
        height = max(canvas.winfo_height(), 200)
        left, right, top, bottom = 32, 12, 22, 30
        plot_w = width - left - right
        plot_h = height - top - bottom

        dist = self._last_dist
        max_count = max(dist.values()) if dist else 0

        if max_count == 0:
            canvas.create_text(
                width / 2, height / 2,
                text="该课程还没有成绩数据", fill="#999",
                font=("Microsoft YaHei", 10),
            )
            canvas.create_line(left, top + plot_h, width - right, top + plot_h, fill="#ddd")
            return

        gap = 14
        bar_w = max((plot_w - gap * (len(BUCKETS) + 1)) / len(BUCKETS), 8)

        # 横向参考线（画在柱子后面，避免压住柱子）
        for step in range(1, 4):
            y = top + plot_h * (1 - step / 4)
            canvas.create_line(left, y, width - right, y, fill="#f0f0f0")

        for index, bucket in enumerate(BUCKETS):
            count = dist.get(bucket, 0)
            bar_h = plot_h * count / max_count
            x0 = left + gap + index * (bar_w + gap)
            y0 = top + plot_h - bar_h
            canvas.create_rectangle(
                x0, y0, x0 + bar_w, top + plot_h,
                fill=BAR_COLORS[index], outline="white",
            )
            canvas.create_text(
                x0 + bar_w / 2, y0 - 9,
                text=str(count), fill="#333", font=("Microsoft YaHei", 9),
            )
            canvas.create_text(
                x0 + bar_w / 2, top + plot_h + 13,
                text=bucket, fill="#555", font=("Microsoft YaHei", 8),
            )

        canvas.create_line(left, top + plot_h, width - right, top + plot_h, fill="#999")


def _percent(rate: float) -> str:
    """0.8125 → "81.25%"，整数时不带小数点（75.0% 显示成 75% 更干净）。"""
    value = round(float(rate) * 100, 2)
    return f"{value:g}%"
