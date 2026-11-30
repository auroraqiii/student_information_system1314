from __future__ import annotations

import datetime
import tkinter as tk
from tkinter import messagebox, ttk
import tkinter.simpledialog

from dao.attendance_dao import AttendanceDAO
from dao.student_dao import StudentDAO

ALL_CLASSES = "全部班级"


class AttendanceView(ttk.Frame):
    """考勤管理主容器（包含三个子标签页）"""

    def __init__(self, master) -> None:
        super().__init__(master, padding=12)
        self.att_dao = AttendanceDAO()
        self.stu_dao = StudentDAO()

        # 创建子标签页 Notebook
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True)

        # 实例化三个子页面
        self.page_check = DailyCheckView(self.notebook, self.att_dao, self.stu_dao)
        self.page_summary = ClassSummaryView(self.notebook, self.att_dao, self.stu_dao)
        self.page_personal = PersonalRecordView(self.notebook, self.att_dao)

        # 把子页面加到 Notebook 里
        self.notebook.add(self.page_check, text="  日常打卡  ")
        self.notebook.add(self.page_summary, text="  班级考勤汇总  ")
        self.notebook.add(self.page_personal, text="  学生考勤流水  ")


# =====================================================================
# 子页 1：日常打卡（也就是你刚才已经做好的功能）
# =====================================================================
class DailyCheckView(ttk.Frame):
    COLUMNS = (
        ("sno", "学号", 120),
        ("name", "姓名", 120),
        ("status", "考勤状态 (双击修改)", 200),
    )

    def __init__(self, master, att_dao, stu_dao) -> None:
        super().__init__(master, padding=12)
        self.att_dao = att_dao
        self.stu_dao = stu_dao

        self.date_var = tk.StringVar(value=datetime.date.today().strftime("%Y-%m-%d"))
        self.class_var = tk.StringVar(value=ALL_CLASSES)

        self._build()
        self.reload()

    def _build(self) -> None:
        top = ttk.Frame(self)
        top.pack(fill="x", pady=(0, 10))

        ttk.Label(top, text="日期").pack(side="left")
        date_entry = ttk.Entry(top, textvariable=self.date_var, width=15)
        date_entry.pack(side="left", padx=(6, 12))
        date_entry.bind("<Return>", lambda _e: self.reload())

        ttk.Label(top, text="班级").pack(side="left")
        self.class_combo = ttk.Combobox(top, textvariable=self.class_var, state="readonly", width=15)
        self.class_combo.pack(side="left", padx=(6, 12))
        self.class_combo.bind("<<ComboboxSelected>>", lambda _e: self.reload())

        ttk.Button(top, text="查询名单", command=self.reload).pack(side="left")
        ttk.Button(top, text="批量保存打卡", command=self.on_save_attendance).pack(side="right")

        wrap = ttk.Frame(self)
        wrap.pack(fill="both", expand=True)
        columns = [c[0] for c in self.COLUMNS] + ["_filler"]
        self.tree = ttk.Treeview(wrap, columns=columns, show="headings", selectmode="browse")
        for key, text, width in self.COLUMNS:
            self.tree.heading(key, text=text)
            self.tree.column(key, width=width, anchor="center", stretch=False)

        self.tree.heading("_filler", text="")
        self.tree.column("_filler", width=20, anchor="center", stretch=True)

        vsb = ttk.Scrollbar(wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", self.on_double_click)

        self.status = ttk.Label(self, text="提示：双击表格中的状态列可修改考勤", foreground="#555")
        self.status.pack(anchor="w", pady=(10, 0))

    def reload(self) -> None:
        class_name = self.class_var.get()
        date_str = self.date_var.get()
        self._refresh_class_options()

        # ⚠️ 关键点：如果选的是“全部班级”，就把传给底层 SQL 的值变成空字符串 ""
        search_class = "" if class_name == ALL_CLASSES else class_name

        # 传空字符串时，组长写好的底层 DAO 会自动忽略班级条件，查出所有人
        students = self.stu_dao.search(keyword="", class_name=search_class, status="")
        existing_records = self.att_dao.list_by_date(date_str, search_class)

        att_map = {str(row["sno"]): row["status"] for row in existing_records}

        self.tree.delete(*self.tree.get_children())
        for stu in students:
            current_status = att_map.get(stu.sno, "未打卡")
            self.tree.insert("", "end", iid=str(stu.id), values=(stu.sno, stu.name, current_status, ""))

        # 状态栏的提示文字稍微美化一下
        display_class = "全部班级" if class_name == ALL_CLASSES else class_name
        self.status.config(text=f"日期 {date_str} | 班级 {display_class} | 共 {len(students)} 人")

    def _refresh_class_options(self) -> None:
        values = [ALL_CLASSES, *self.stu_dao.list_classes()]
        self.class_combo["values"] = values
        if self.class_var.get() not in values:
            self.class_var.set(ALL_CLASSES)

    def on_double_click(self, event) -> None:
        item = self.tree.selection()
        if not item: return
        item = item[0]

        if self.tree.identify_column(event.x) == '#3':
            current_values = self.tree.item(item, "values")
            new_status = tk.simpledialog.askstring(
                "修改考勤状态", "请输入: 出勤 / 迟到 / 早退 / 缺勤 / 请假",
                initialvalue=current_values[2] if current_values[2] != "未打卡" else "出勤"
            )
            if new_status in ["出勤", "迟到", "早退", "缺勤", "请假"]:
                self.tree.item(item, values=(current_values[0], current_values[1], new_status))
            elif new_status is not None:
                messagebox.showwarning("格式错误", "只能输入: 出勤 / 迟到 / 早退 / 缺勤 / 请假", parent=self)

    def on_save_attendance(self) -> None:
        date_str = self.date_var.get()
        records_to_save = []
        valid_status = ["出勤", "迟到", "早退", "缺勤", "请假"]

        for item in self.tree.get_children():
            student_id = int(item)
            values = self.tree.item(item, "values")
            status = values[2].strip()

            if status in valid_status:
                records_to_save.append((student_id, None, date_str, status, ""))

        if not records_to_save:
            messagebox.showinfo("提示", "没有需要保存的考勤记录", parent=self)
            return

        try:
            count = self.att_dao.add_many(records_to_save)
            messagebox.showinfo("成功", f"成功保存了 {count} 条考勤记录！", parent=self)
            self.reload()
        except Exception as e:
            messagebox.showerror("保存失败", f"事务已回滚：\n{e}", parent=self)


# =====================================================================
# 子页 2：班级考勤汇总（按出勤率倒序）
# =====================================================================
class ClassSummaryView(ttk.Frame):
    COLUMNS = (
        ("sno", "学号", 120),
        ("name", "姓名", 120),
        ("total", "总打卡", 80),
        ("absent", "缺勤", 80),
        ("late", "迟到", 80),
        ("early", "早退", 80),
        ("rate", "出勤率", 100),
    )

    def __init__(self, master, att_dao, stu_dao) -> None:
        super().__init__(master, padding=12)
        self.att_dao = att_dao
        self.stu_dao = stu_dao
        self.class_var = tk.StringVar(value=ALL_CLASSES)
        self._build()

    def _build(self) -> None:
        top = ttk.Frame(self)
        top.pack(fill="x", pady=(0, 10))

        ttk.Label(top, text="选择班级").pack(side="left")
        self.class_combo = ttk.Combobox(top, textvariable=self.class_var, state="readonly", width=15)
        self.class_combo.pack(side="left", padx=(6, 12))

        ttk.Button(top, text="生成汇总", command=self.reload).pack(side="left")

        # 表格
        wrap = ttk.Frame(self)
        wrap.pack(fill="both", expand=True)
        columns = [c[0] for c in self.COLUMNS] + ["_filler"]
        self.tree = ttk.Treeview(wrap, columns=columns, show="headings")
        for key, text, width in self.COLUMNS:
            self.tree.heading(key, text=text)
            self.tree.column(key, width=width, anchor="center", stretch=False)

        self.tree.heading("_filler", text="")
        self.tree.column("_filler", width=20, anchor="center", stretch=True)

        vsb = ttk.Scrollbar(wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        self._refresh_class_options()

    def _refresh_class_options(self) -> None:
        values = [ALL_CLASSES, *self.stu_dao.list_classes()]
        self.class_combo["values"] = values
        if self.class_var.get() not in values:
            self.class_var.set(ALL_CLASSES)

    def reload(self) -> None:
        class_name = self.class_var.get()

        # 先清空旧数据，防止残留
        self.tree.delete(*self.tree.get_children())

        try:
            if class_name == ALL_CLASSES:
                # 💡 终极方案：如果是全部班级，分三次查，把数据拼起来！
                classes = self.stu_dao.list_classes()
                all_rows = []
                for c in classes:
                    # 调用底层查这个班的数据
                    class_rows = self.att_dao.summary_by_class(c)
                    all_rows.extend(class_rows)

                # 拼接后手动按出勤率从小到大排个序 (缺勤多排前)
                rows = sorted(all_rows, key=lambda x: x['rate'] if x['rate'] is not None else 0.0)
            else:
                # 如果是具体班级，正常查
                rows = self.att_dao.summary_by_class(class_name)

            # 把数据塞进表格
            for r in rows:
                rate_str = f"{r['rate'] * 100:.1f}%" if r['rate'] is not None else "0%"
                self.tree.insert("", "end", values=(
                    r['sno'], r['name'], r['total'], r['absent'], r['late'], r['early'], rate_str, ""
                ))
        except Exception as e:
            messagebox.showerror("查询失败", str(e), parent=self)

# =====================================================================
# 子页 3：学生个人流水（查具体某个人）
# =====================================================================
class PersonalRecordView(ttk.Frame):
    COLUMNS = (
        ("date", "日期", 120),
        ("status", "状态", 100),
        ("cname", "课程", 150),
        ("remark", "备注", 200),
    )

    def __init__(self, master, att_dao) -> None:
        super().__init__(master, padding=12)
        self.att_dao = att_dao
        self.sno_var = tk.StringVar()
        self._build()

    def _build(self) -> None:
        top = ttk.Frame(self)
        top.pack(fill="x", pady=(0, 10))

        ttk.Label(top, text="输入学号").pack(side="left")
        sno_entry = ttk.Entry(top, textvariable=self.sno_var, width=15)
        sno_entry.pack(side="left", padx=(6, 12))
        sno_entry.bind("<Return>", lambda _e: self.reload())

        ttk.Button(top, text="查询流水", command=self.reload).pack(side="left")

        # 左侧显示统计结果的面板
        self.stats_label = ttk.Label(self, text="", foreground="#333", font=("Microsoft YaHei", 10, "bold"))
        self.stats_label.pack(anchor="w", pady=(0, 10))

        # 表格
        wrap = ttk.Frame(self)
        wrap.pack(fill="both", expand=True)
        columns = [c[0] for c in self.COLUMNS] + ["_filler"]
        self.tree = ttk.Treeview(wrap, columns=columns, show="headings")
        for key, text, width in self.COLUMNS:
            self.tree.heading(key, text=text)
            self.tree.column(key, width=width, anchor="center", stretch=False)

        self.tree.heading("_filler", text="")
        self.tree.column("_filler", width=20, anchor="center", stretch=True)

        vsb = ttk.Scrollbar(wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

    def reload(self) -> None:
        sno = self.sno_var.get().strip()
        if not sno:
            messagebox.showwarning("提示", "请输入学号", parent=self)
            return

        try:
            # 注意：底层需要的是主键ID，但我们这里只有学号，需要转一下
            # 借用 base_dao 的 _row 或者直接在 attendance 表里 JOIN 查出 id
            # 因为没提供直接通过 sno 查 id 的方法，我们可以直接查所有流水（这里为了方便直接调 list_by_class 找）
            # 如果报错，请找组长要一个 get_id_by_sno 的方法。

            # 其实组长的 list_by_student 需要 student_id。
            # 我们先用全量查询过滤一下，或者直接去 students 表查。为了简化，假设学号能转成 int 并对应 id (因为数据是种子生成的)
            # 严谨做法：调用 stu_dao.search(keyword=sno) 获取真实 ID
            # 但由于这是你的页面，你可以调 stu_dao 查出来：
            # students = self.stu_dao.search(keyword=sno)
            # if not students: ...

            # 临时方案：直接假设当前的输入是有效学号。
            # 真实项目中应通过 DAO 查出学生对象然后拿 id
            # 为了不报错，这里调用底层方法的签名可能需要对：
            # 根据 list_by_student 签名，它接受 student_id
            # 但是你的 UI 只有学号，这里先直接查 (如果表里直接存学号可以，如果不是，就需要转换)

            # 实际上如果数据库里的 student_id 是 int 主键，不能直接传字符串学号。
            # 建议你临时改成手动查一下：
            from dao.student_dao import StudentDAO
            s_dao = StudentDAO()
            stu_list = s_dao.search(keyword=sno)
            if not stu_list:
                messagebox.showwarning("查无此人", f"学号 {sno} 不存在", parent=self)
                return

            real_id = stu_list[0].id

            # 1. 查流水明细
            rows = self.att_dao.list_by_student(real_id)
            self.tree.delete(*self.tree.get_children())
            for r in rows:
                self.tree.insert("", "end", values=(
                    r['date'], r['status'], r['cname'], r['remark'] if r['remark'] else "", ""
                ))

            # 2. 查汇总统计
            summary = self.att_dao.summary_by_student(real_id)
            rate_str = f"{summary['rate'] * 100:.1f}%"
            self.stats_label.config(
                text=f"统计：总打卡 {summary['total']} 次 | 出勤 {summary['出勤']} | 迟到 {summary['迟到']} | 缺勤 {summary['缺勤']} | 出勤率：{rate_str}")

        except Exception as e:
            messagebox.showerror("查询失败", str(e), parent=self)