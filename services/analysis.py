"""学业预警服务（P2，**拓展选做**，X6 基础功能里没有要求）。

X6 的"成绩与学业管理"只要求录入成绩、各科明细、学分、班级排名。
这块属于"做了加分、不做不扣分"，D7 之后再动，不要占用前 5 天。

【预警规则建议】（可增删，但要写进报告"功能设计"一节）
    1. 单科不及格（< 60）
    2. 不及格科目数 >= 2        → 红色预警
    3. 平均分 < 60              → 红色预警
    4. 平均分 60~70 且有一科不及格 → 黄色提醒
    5. 班级整体及格率 < 70%     → 班级级预警（附建议：该课程需辅导）

建议文案要结合具体原因生成，例如
    "Python程序设计 48.5；高等数学 52.0" → "两门核心课不及格，建议安排一对一辅导"
"""

from __future__ import annotations

# 阈值集中在这里，改一处全系统生效（避免魔法数字散落在代码里）
PASS_LINE = 60.0
WARN_FAIL_COUNT = 2
WARN_AVG = 60.0
ATTENTION_AVG = 70.0
WARN_CLASS_PASS_RATE = 0.70


def class_warning(class_name: str) -> list[dict]:
    """TODO(P3): 班级学情预警。

    返回 [{
        "sno": "20250001",
        "name": "张三",
        "level": "预警" | "关注",
        "reason": "2 门不及格（Python程序设计 48.5、高等数学 52.0）",
        "suggestion": "建议参加补考辅导，并联系班主任",
    }, ...]
    按 level 排序：预警在前。
    """
    raise NotImplementedError("TODO(P3): 实现班级学情预警")


def student_report(student_id: int) -> dict:
    """TODO(P3): 单个学生的学情画像（各科分数、平均分、相对班级位置、建议）。"""
    raise NotImplementedError("TODO(P3): 实现学生学情画像")


def class_overview(class_name: str) -> dict:
    """TODO(P3): 班级概览（人数、平均分、及格率、最高/最低、预警人数），首页卡片用。"""
    raise NotImplementedError("TODO(P3): 实现班级概览")
