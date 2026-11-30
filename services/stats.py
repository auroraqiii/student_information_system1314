"""统计服务（P2 负责）。

【分层原则】services 只做业务计算：不进 SQL、不碰 tkinter。
数据从 DAO 拿，结果交给界面显示或导出。

course_stats() 是给 P4 的**实现示例**，其余两个函数是空壳，
签名已定死，直接填实现即可，不要改参数和返回值。
"""

from __future__ import annotations

from dao.score_dao import ScoreDAO   #用来从数据库中拿成绩数据

#定义一个函数，输入一个课程编号（类型是：int），返回一个字典dict（优势：方便调用与读取）
def course_stats(course_id: int) -> dict:
    #调用DAO层的方法，取出这门课中所有的成绩列表赋给values
    values = ScoreDAO().fetch_course_scores(course_id)
    #进行判断，如果拿到的列表是空的，那就直接返回全部为零的统计字典，以防报错
    if not values:
        return {"count": 0, "avg": 0.0, "max": 0.0, "min": 0.0, "pass_rate": 0.0}
    #成绩的总个数
    count = len(values)
    #用来数及格的分数有多少个
    passed = sum(1 for v in values if v >= 60)
    #sum（values）是所有成绩的总和
    return {
        "count": count,#成绩个数
        "avg": round(sum(values) / count, 2),#平均成绩
        "max": round(max(values), 1),#最高分
        "min": round(min(values), 1),#最低分
        "pass_rate": round(passed / count, 4),#及格率
    }

#定义一个函数，输入一个班级名称，返回列表，该列表是由元组组成，元组里有四个位置
def rank_by_total(class_name: str) -> list[tuple[str, str, float, int]]:

    #调用DAO，拿到该班级每个学生的总分成绩，SQL已经降序排列好了
    rows = ScoreDAO().total_by_class(class_name)

    #先将结果列表初始化
    result: list[tuple[str, str, float, int]] = []
    #先将上一位同学的总分以及名次储存在last_total和last_rank之中，由于最开始还没有，所以先初始化
    last_total: float | None = None
    last_rank = 0

    #采用枚举函数，给每位同学的总分进行编号
    for position, row in enumerate(rows, start=1):
        # 统一保留两位再比较，避免浮点bug。
        total = round(float(row["total"]), 2)

        if last_total is None or total != last_total:
            last_rank = position      # rank的特点：成绩和上一位同学不是并列时：名次就是当前序号（会跳号）
            last_total = total

        result.append((row["sno"], row["name"], total, last_rank))#返回：[(学号，姓名，总分，名次)]

    return result


def score_distribution(course_id: int) -> dict:
    """分数段分布，用于画柱状图。

    返回 {"0-59": n, "60-69": n, "70-79": n, "80-89": n, "90-100": n}
    注意边界：60 分算及格段，"0-59" 含 59.5 这种小数。
    所以判断用 `< 60 / < 70 ...`，不能写成 `<= 59`，否则 59.5 无处可去。
    """
    #从DAO中调取该课程的全部成绩
    values = ScoreDAO().fetch_course_scores(course_id)
    result = {"0-59": 0, "60-69": 0, "70-79": 0, "80-89": 0, "90-100": 0}

    for value in values:
        if value < 60:
            result["0-59"] += 1
        elif value < 70:
            result["60-69"] += 1
        elif value < 80:
            result["70-79"] += 1
        elif value < 90:
            result["80-89"] += 1
        else:
            result["90-100"] += 1

    return result


def overall_pass_rate() -> float:
    """全库总及格率，用于首页概览卡片。返回 0~1 的小数。

    分母是"全库有成绩记录的条数"，不是学生总数：
    有人没选课、有人缺考，用学生总数当分母会把及格率算低。
    """
    values = ScoreDAO().fetch_all_scores()
    if not values:
        return 0.0                      # 空库不能除零
    return round(sum(1 for v in values if v >= 60) / len(values), 4)
