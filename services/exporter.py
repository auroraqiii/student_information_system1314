"""导出服务（P4 负责）。

CSV 已给出示例实现（标准库，不装任何东西就能跑）；
Excel 用 openpyxl，import 写在函数内部 —— 这样没装库的电脑上
程序依然能启动，只是点"导出 Excel"时才提示，不会一开就崩。
"""

from __future__ import annotations

import csv
from pathlib import Path

from dao.enrollment_dao import EnrollmentDAO
from dao.score_dao import ScoreDAO
from models.course import WEEKDAYS


def export_scores_csv(path: str | Path, class_name: str = "", course_id: int | None = None) -> int:
    """导出成绩为 CSV，返回导出的行数。

    encoding="utf-8-sig" 是关键：不加 BOM，Excel 打开中文会乱码。
    """
    rows = ScoreDAO().search(keyword="", class_name=class_name, course_id=course_id)
    with open(path, "w", newline="", encoding="utf-8-sig") as fp:
        writer = csv.writer(fp)
        writer.writerow(["学号", "姓名", "班级", "课程", "成绩", "考试日期"])
        for r in rows:
            writer.writerow([r["sno"], r["name"], r["class_name"], r["cname"], r["score"], r["exam_date"] or ""])
    return len(rows)


def export_scores_excel(path: str | Path, class_name: str = "", course_id: int | None = None) -> int:
    """TODO(P4): 用 openpyxl 导出 Excel。

    要求：
      1. 第一行表头加粗、居中，冻结首行
      2. 列宽自适应（估算：中文按 2 个字符宽）
      3. 不及格的行标红，或给成绩列加条件格式
      4. 没装 openpyxl 时抛出一个中文提示的 RuntimeError，界面接住后提示用户
    """
    raise NotImplementedError("TODO(P4): 实现 Excel 导出")


def export_timetable_csv(path: str | Path, student_id: int, term: str) -> int:
    """导出个人课表为 CSV（P4 的选课页调用）。

    星期要转成"周一…周五"，直接输出 1~7 老师看不懂；
    编码用 utf-8-sig，否则 Excel 打开中文乱码。
    """
    rows = EnrollmentDAO().timetable(student_id, term)
    with open(path, "w", newline="", encoding="utf-8-sig") as fp:
        writer = csv.writer(fp)
        writer.writerow(["星期", "节次", "课程号", "课程名称", "教师", "教室", "学分"])
        for r in rows:
            writer.writerow([
                WEEKDAYS.get(int(r["weekday"]), str(r["weekday"])),
                r["period"], r["cno"], r["cname"], r["teacher"], r["classroom"], r["credit"],
            ])
    return len(rows)


def export_analysis_html(path: str | Path, class_name: str) -> int:
    """TODO(P4): 导出静态 HTML 学业分析报表（拓展选做，答辩加分项）。

    纯字符串拼 HTML，不启服务器：把 analysis.class_warning() 的结果
    渲染成表格 + 进度条，双击用浏览器打开即可。零依赖、零端口。
    """
    raise NotImplementedError("TODO(P4): 实现 HTML 分析报表导出")
