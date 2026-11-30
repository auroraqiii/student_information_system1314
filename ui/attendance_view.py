from __future__ import annotations

import datetime
import tkinter as tk
from tkinter import messagebox, ttk
import tkinter.simpledialog # 用于双击修改状态的弹窗

from dao.attendance_dao import AttendanceDAO
from dao.student_dao import StudentDAO # 需要借用学生DAO来查出班级里的学生

ALL_CLASSES = "全部班级"

class AttendanceView(ttk.Frame):
    # 考勤表格的列
    COLUMNS = (
        ("sno", "学号", 120),
        ("name", "姓名", 120),
        ("status", "考勤状态 (双击修改)", 200),
    )

    def __init__(self, master) -> None:
        super().__init__(master, padding=12)
        self.att_dao = AttendanceDAO()
        self.stu_dao = StudentDAO() # 用来查学生名单

        # 变量绑定
        self.date_var = tk.StringVar(value=datetime.date.today().strftime("%Y-%m-%d"))
        self.class_var = tk.StringVar(value=ALL_CLASSES)

        self._build()
        self.reload()

    # ---------------- 界面 ----------------
    def _build(self) -> None:
        top = ttk.Frame(self)
        top.pack(fill="x", pady=(0, 10))

        # 1. 日期选择
        ttk.Label(top, text="日期").pack(side="left")
        date_entry = ttk.Entry(top, textvariable=self.date_var, width=15)
        date_entry.pack(side="left", padx=(6, 12))
        date_entry.bind("<Return>", lambda _e: self.reload())

        # 2. 班级选择
        ttk.Label(top, text="班级").pack(side="left")
        self.class_combo = ttk.Combobox(
            top, textvariable=self.class_var, state="readonly", width=15
        )
        self.class_combo.pack(side="left", padx=(6, 12))
        self.class_combo.bind("<<ComboboxSelected>>", lambda _e: self.reload())

        ttk.Button(top, text="查询名单", command=self.reload).pack(side="left")

        # 批量保存按钮
        ttk.Button(top, text="批量保存打卡", command=self.on_save_attendance).pack(side="right")

        # 表格区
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
        self.tree.column("_filler", width=20, anchor="center", stretch=True)

        vsb = ttk.Scrollbar(wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        # 绑定双击事件
        self.tree.bind("<Double-1>", self.on_double_click)

        # 状态栏
        bottom = ttk.Frame(self)
        bottom.pack(fill="x", pady=(10, 0))
        self.status = ttk.Label(bottom, text="提示：双击表格中的状态列可修改考勤", foreground="#555")
        self.status.pack(side="left")

    # ---------------- 数据加载 ----------------
    def reload(self) -> None:
        class_name = self.class_var.get()
        date_str = self.date_var.get()

        # 1. 刷新下拉框里的班级列表
        self._refresh_class_options()
        if class_name == ALL_CLASSES:
            # 考勤一般按班级打，如果是"全部班级"就不查了，防卡死
            self.tree.delete(*self.tree.get_children())
            self.status.config(text="请先选择一个班级进行查询")
            return

        # 2. 查该班级的所有学生
        students = self.stu_dao.search(keyword="", class_name=class_name, status="")

        # 3. ⚠️新增：查出该日期、该班级已有的考勤记录
        existing_records = self.att_dao.list_by_date(date_str, class_name)
        # 制作一个字典，方便根据学号查状态，例如：{"20250002": "出勤", "20250005": "迟到"}
        att_map = {str(row["sno"]): row["status"] for row in existing_records}

        self.tree.delete(*self.tree.get_children())
        for stu in students:
            # 4. ⚠️修改：如果数据库里有记录，就显示真实状态；否则才显示"未打卡"
            current_status = att_map.get(stu.sno, "未打卡")

            self.tree.insert(
                "", "end", iid=str(stu.id),
                values=(stu.sno, stu.name, current_status, ""),
            )
        self.status.config(text=f"日期 {date_str} | 班级 {class_name} | 共 {len(students)} 人")

    # 下面的 _refresh_class_options 保持不变
    def _refresh_class_options(self) -> None:
        values = [ALL_CLASSES, *self.stu_dao.list_classes()]
        self.class_combo["values"] = values
        if self.class_var.get() not in values:
            self.class_var.set(ALL_CLASSES)

    # ---------------- 事件处理 ----------------
    def on_double_click(self, event) -> None:
        """双击表格修改状态"""
        item = self.tree.selection()
        if not item:
            return
        item = item[0]

        # 获取当前点击的列
        col = self.tree.identify_column(event.x)
        if col == '#3': # 如果点的是第三列（状态列）
            current_values = self.tree.item(item, "values")
            # 弹出输入框让用户选状态
            new_status = tk.simpledialog.askstring(
                "修改考勤状态",
                "请输入: 出勤 / 迟到 / 早退 / 缺勤 / 请假",
                initialvalue=current_values[2] if current_values[2] != "未打卡" else "出勤"
            )

            if new_status in ["出勤", "迟到", "早退", "缺勤", "请假"]:
                self.tree.item(item, values=(current_values[0], current_values[1], new_status))
            elif new_status is not None:
                messagebox.showwarning("格式错误", "只能输入: 出勤 / 迟到 / 早退 / 缺勤 / 请假", parent=self)

    def on_save_attendance(self) -> None:
        """批量保存考勤记录"""
        date_str = self.date_var.get()
        records_to_save = []

        # 数据库允许的标准状态
        valid_status = ["出勤", "迟到", "早退", "缺勤", "请假"]

        for item in self.tree.get_children():
            # 我们在 reload() 里写了 iid=str(stu.id)，所以这里的 item 就是学生的真实数据库主键 ID
            student_id = int(item)

            values = self.tree.item(item, "values")
            status = values[2].strip()  # 获取状态并去除可能的首尾空格

            # 只有修改过状态（不是"未打卡"），且在合法状态内的，才进行保存
            if status in valid_status:
                # 严格按照底层 add_many 的要求传参：(student_id, course_id, date, status, remark)
                # course_id 传 None，remark 传 ""
                records_to_save.append((student_id, None, date_str, status, ""))

        if not records_to_save:
            messagebox.showinfo("提示", "没有需要保存的考勤记录（请先双击修改状态）", parent=self)
            return

        try:
            # 调用组长的批量保存接口
            count = self.att_dao.add_many(records_to_save)
            messagebox.showinfo("成功", f"成功保存了 {count} 条考勤记录！", parent=self)
            self.reload()  # 保存后刷新列表
        except Exception as e:
            # 捕获异常（防止外键冲突等）
            messagebox.showerror("保存失败", f"事务已回滚：\n{e}", parent=self)

# 下面是临时测试代码，方便你单独运行看效果
#if __name__ == '__main__':
    # root = tk.Tk()
    # root.title("考勤管理-独立测试")
    # root.geometry("800x600")
    # # 实例化你的类，并填满整个窗口
    # app = AttendanceView(root)
    # app.pack(fill="both", expand=True)
    # root.mainloop()