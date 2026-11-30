"""services/stats.py 的单元测试（P2）。

为什么不在界面上点两下了事：
    统计算法是纯函数，可以脱离 tkinter 和真实数据库跑；
    用 unittest.mock 把 ScoreDAO 换成假数据，就能精确构造"59.5 分""并列第一"
    这类界面上很难碰到的边界，改代码后跑一遍也不怕回归。

运行方式（在项目根目录）：
    python -m unittest discover -s tests -t . -v
"""

from __future__ import annotations

import unittest
from unittest.mock import patch

from services import stats


class ScoreDistributionTest(unittest.TestCase):
    def test_boundaries_go_to_correct_bucket(self):
        """59.5 属于 0-59，60 属于 60-69，90 和 100 都属于 90-100。"""
        values = [45.0, 59.5, 60.0, 69.9, 70.0, 79.9, 80.0, 89.9, 90.0, 100.0]
        with patch("services.stats.ScoreDAO") as dao_cls:
            dao_cls.return_value.fetch_course_scores.return_value = values
            result = stats.score_distribution(1)

        self.assertEqual(result, {"0-59": 2, "60-69": 2, "70-79": 2, "80-89": 2, "90-100": 2})
        self.assertEqual(sum(result.values()), len(values))

    def test_empty_course_returns_zero_buckets(self):
        """没成绩的课返回全 0，界面才能画"暂无数据"而不是崩。"""
        with patch("services.stats.ScoreDAO") as dao_cls:
            dao_cls.return_value.fetch_course_scores.return_value = []
            result = stats.score_distribution(999)

        self.assertEqual(result, {"0-59": 0, "60-69": 0, "70-79": 0, "80-89": 0, "90-100": 0})


class OverallPassRateTest(unittest.TestCase):
    def test_half_pass(self):
        with patch("services.stats.ScoreDAO") as dao_cls:
            dao_cls.return_value.fetch_all_scores.return_value = [60.0, 59.5, 100.0, 0.0]
            self.assertEqual(stats.overall_pass_rate(), 0.5)

    def test_empty_database_does_not_divide_by_zero(self):
        with patch("services.stats.ScoreDAO") as dao_cls:
            dao_cls.return_value.fetch_all_scores.return_value = []
            self.assertEqual(stats.overall_pass_rate(), 0.0)


class RankByTotalTest(unittest.TestCase):
    def test_rank_semantics_ties_skip(self):
        """RANK 语义：290、290、285、280 → 1、1、3、4。"""
        rows = [
            {"sno": "20250001", "name": "甲", "total": 290.0},
            {"sno": "20250002", "name": "乙", "total": 290.0},
            {"sno": "20250003", "name": "丙", "total": 285.0},
            {"sno": "20250004", "name": "丁", "total": 280.0},
        ]
        with patch("services.stats.ScoreDAO") as dao_cls:
            dao_cls.return_value.total_by_class.return_value = rows
            result = stats.rank_by_total("软件2501")

        self.assertEqual(result, [
            ("20250001", "甲", 290.0, 1),
            ("20250002", "乙", 290.0, 1),
            ("20250003", "丙", 285.0, 3),
            ("20250004", "丁", 280.0, 4),
        ])

    def test_zero_records_returns_empty_list(self):
        with patch("services.stats.ScoreDAO") as dao_cls:
            dao_cls.return_value.total_by_class.return_value = []
            self.assertEqual(stats.rank_by_total("没有这个班"), [])

    def test_float_noise_is_treated_as_tie(self):
        """SUM(REAL) 可能带浮点误差，四舍五入到两位后仍应判为并列。"""
        rows = [
            {"sno": "20250001", "name": "甲", "total": 289.9999999},
            {"sno": "20250002", "name": "乙", "total": 290.0000001},
            {"sno": "20250003", "name": "丙", "total": 280.0},
        ]
        with patch("services.stats.ScoreDAO") as dao_cls:
            dao_cls.return_value.total_by_class.return_value = rows
            ranks = [item[3] for item in stats.rank_by_total("软件2501")]

        self.assertEqual(ranks, [1, 1, 3])


class CourseStatsTest(unittest.TestCase):
    """course_stats 是项目给的示例实现，这里锁住它的口径，防止别人改坏。"""

    def test_pass_line_is_60(self):
        with patch("services.stats.ScoreDAO") as dao_cls:
            dao_cls.return_value.fetch_course_scores.return_value = [60.0, 59.0]
            result = stats.course_stats(1)

        self.assertEqual(result["count"], 2)
        self.assertEqual(result["pass_rate"], 0.5)

    def test_empty_returns_zeros(self):
        with patch("services.stats.ScoreDAO") as dao_cls:
            dao_cls.return_value.fetch_course_scores.return_value = []
            result = stats.course_stats(1)

        self.assertEqual(result, {"count": 0, "avg": 0.0, "max": 0.0, "min": 0.0, "pass_rate": 0.0})


if __name__ == "__main__":
    unittest.main()
