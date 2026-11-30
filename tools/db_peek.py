"""看一眼数据库里有什么 —— 不用写任何 SQL。

用法（在 grade-system 目录下）：
    python tools/db_peek.py

只读，不会修改数据。答辩前跑一遍，把 100 / 5 / 386 这几个数字记住，
老师问"你们有多少数据"能立刻答上来。
"""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "db" / "app.db"

# 给人看的表名和字段说明（不是代码的一部分，纯粹为了好读）
TABLES = {
    "student": ("学生", ["id", "sno", "name", "gender", "class_name", "major", "status"]),
    "course": ("课程", ["id", "cno", "cname", "credit", "teacher", "classroom", "weekday", "capacity"]),
    "enrollment": ("选课", ["id", "student_id", "course_id", "term", "status"]),
    "score": ("成绩", ["id", "student_id", "course_id", "score", "exam_date"]),
    "attendance": ("考勤", ["id", "student_id", "course_id", "date", "status"]),
    "change_request": ("学籍异动", ["id", "student_id", "type", "status", "apply_date"]),
    "notice": ("公告", ["id", "title", "publisher", "publish_date", "pinned"]),
    "user": ("账号", ["id", "username", "password", "role"]),
}


def main() -> int:
    if not DB_PATH.exists():
        print(f"找不到数据库：{DB_PATH}")
        print("先执行：python db/seed.py")
        return 1

    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row

    print(f"数据库：{DB_PATH}")
    print(f"大小：{DB_PATH.stat().st_size / 1024:.0f} KB\n")

    for table, (label, columns) in TABLES.items():
        try:
            count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        except sqlite3.OperationalError:
            print(f"【{label}】表 {table} 不存在，数据库可能没初始化\n")
            continue

        print(f"【{label}】表 {table} —— {count} 行")
        print(f"  字段：{'、'.join(columns)}")

        rows = conn.execute(f"SELECT * FROM {table} LIMIT 3").fetchall()
        for row in rows:
            cells = []
            for col in columns:
                value = row[col]
                if col == "password":
                    value = "***"          # 密码不打印，答辩投屏时不会尴尬
                cells.append(f"{col}={value}")
            print(f"  · {' | '.join(cells)}")
        print()

    conn.close()
    print("提示：这些数字答辩时用得上。数据被改乱了就重跑 python db/seed.py。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
