"""统计服务（P2 负责）。

【分层原则】services 只做业务计算：不进 SQL、不碰 tkinter。
数据从 DAO 拿，结果交给界面显示或导出。

course_stats() 是给 P4 的**实现示例**，其余两个函数是空壳，
签名已定死，直接填实现即可，不要改参数和返回值。
"""

from __future__ import annotations

from dao.score_dao import ScoreDAO


def course_stats(course_id: int) -> dict:
    """单门课程的成绩统计（示例实现，可直接用）。

    返回 {"count", "avg", "max", "min", "pass_rate"}；
    无数据时 count=0，其余为 0，界面不要因此崩溃。
    """
    values = ScoreDAO().fetch_course_scores(course_id)
    if not values:
        return {"count": 0, "avg": 0.0, "max": 0.0, "min": 0.0, "pass_rate": 0.0}

    count = len(values)
    passed = sum(1 for v in values if v >= 60)
    return {
        "count": count,
        "avg": round(sum(values) / count, 2),
        "max": round(max(values), 1),
        "min": round(min(values), 1),
        "pass_rate": round(passed / count, 4),
    }


def rank_by_total(class_name: str) -> list[tuple[str, str, float, int]]:
    """TODO(P2): 班级总分排名。

    返回 [(学号, 姓名, 总分, 名次)]，按总分降序。
    名次口径（答辩会问）：并列同名次，下一名跳号 —— 即 RANK() 语义，
    例如 90、90、85 的名次是 1、1、3。
    可用 ScoreDAO().total_by_class(class_name) 拿原始数据。
    """
    raise NotImplementedError("TODO(P2): 实现班级总分排名")


def score_distribution(course_id: int) -> dict:
    """TODO(P2): 分数段分布，用于画柱状图。

    返回 {"0-59": n, "60-69": n, "70-79": n, "80-89": n, "90-100": n}
    注意边界：60 分算及格段，"0-59" 含 59.5 这种小数。
    """
    raise NotImplementedError("TODO(P2): 实现分数段分布")


def overall_pass_rate() -> float:
    """TODO(P2): 全库总及格率，用于首页概览卡片。返回 0~1 的小数。"""
    raise NotImplementedError("TODO(P2): 实现总及格率")
