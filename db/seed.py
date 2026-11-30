"""生成 X6 的演示数据。

用法（在 grade-system 目录下）：
    python db/seed.py

会**删掉 db/app.db 重建**（因为表结构变了，旧的库没有新字段），
然后生成：100 名学生 / 5 门课程 / 选课记录 / 成绩 / 考勤 / 学籍异动 / 公告 / 4 个账号。

random.seed(2025) 固定了随机种子，所以每个人生成的演示数据完全一样 ——
这点很重要：5 个人看到的分数、考勤完全相同，联调时才不会"我这儿 1600 条你那儿 1502 条"。
"""

from __future__ import annotations

import random
import sys
from datetime import date, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from dao.db import DB_PATH, close_conn, get_conn, init_db  # noqa: E402

random.seed(2025)

TERM = "2026-2027-1"
TERM_MONDAY = date(2026, 9, 7)        # 教学第 1 周的周一
ATTEND_ANCHOR = date(2026, 11, 2)     # 考勤从这一周开始往回数 4 周
ATTEND_WEEKS = 4                      # 只给最近 4 周生成考勤，数据量刚好

CLASSES = [
    ("软件2501", "移动软件"),
    ("软件2502", "移动软件"),
    ("软件2503", "移动软件"),
]
SURNAMES = "赵钱孙李周吴郑王冯陈褚卫蒋沈韩杨朱秦尤许何吕施张孔曹严华金魏陶姜"
GIVEN = "伟芳娜敏静丽强磊洋艳勇军杰娟涛明超秀霞平刚桂英华玉兰"

# (课程号, 课程名, 学分, 教师, 教室, 星期, 节次, 容量)
# 容量合计 380，够 100 人每人选 3 门（300）还留一点余量，
# 这样演示选课时既能遇到"已满"，也能正常选上课。
COURSES = [
    ("C001", "Python程序设计", 4.0, "朱会东", "教2-301", 1, "1-2节", 80),
    ("C002", "高等数学", 5.0, "金松河", "教1-105", 2, "3-4节", 90),
    ("C003", "大学英语", 3.0, "王治国", "外语楼-202", 3, "1-2节", 70),
    ("C004", "数据结构", 4.0, "王捷", "教2-405", 4, "5-6节", 75),
    ("C005", "数据库原理", 3.5, "王泽宇", "实验楼-301", 5, "3-4节", 65),
]

NOTICES = [
    ("2026-2027 学年第一学期选课通知", "本轮选课截止第 14 周周五 17:00，逾期不再补选。退课请在截止前完成。", "教务处", "2026-11-02", True),
    ("关于开展期中学风检查的通知", "本周起对各班到课情况进行抽查，缺勤累计 3 次以上将约谈。", "学生处", "2026-11-09", False),
    ("实训周安排（13~14 周）", "第 13、14 周为《面向对象程序设计实训》，按小组提交可运行程序、实训日志与报告。", "计算机与人工智能学院", "2026-11-16", True),
    ("图书馆延长开放时间", "考试周前，图书馆自习区开放至 23:00。", "图书馆", "2026-11-20", False),
    ("奖学金评定结果公示", "2025-2026 学年奖学金评定结果已公示，如有异议请在 5 个工作日内反馈。", "学生处", "2026-11-25", False),
]


# ---------------------------------------------------------------- 工具
def reset_db():
    """删掉旧库重建，保证表结构是最新的。"""
    close_conn()
    if DB_PATH.exists():
        DB_PATH.unlink()
    init_db()
    return get_conn()


def rand_name() -> str:
    return random.choice(SURNAMES) + "".join(
        random.choice(GIVEN) for _ in range(random.choice((1, 2)))
    )


# ---------------------------------------------------------------- 各表
def make_students(conn) -> list[dict]:
    students = []
    for i in range(1, 101):
        class_name, major = CLASSES[(i - 1) % len(CLASSES)]
        sno = f"2025{i:04d}"
        # 最后 3 个人设成休学，用来演示"学籍状态筛选"
        status = "休学" if i > 97 else "在读"
        conn.execute(
            "INSERT INTO student(sno, name, gender, class_name, major, status, enroll_year) "
            "VALUES (?, ?, ?, ?, ?, ?, 2025)",
            (sno, rand_name(), random.choice(("男", "女")), class_name, major, status),
        )
        students.append({"id": conn.execute("SELECT last_insert_rowid()").fetchone()[0],
                         "sno": sno, "class_name": class_name, "status": status})
    conn.commit()
    return students


def make_courses(conn) -> list[dict]:
    courses = []
    for cno, cname, credit, teacher, room, weekday, period, cap in COURSES:
        conn.execute(
            "INSERT INTO course(cno, cname, credit, teacher, classroom, weekday, period, "
            "capacity, term) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (cno, cname, credit, teacher, room, weekday, period, cap, TERM),
        )
        courses.append({"id": conn.execute("SELECT last_insert_rowid()").fetchone()[0],
                        "cno": cno, "cname": cname, "weekday": weekday,
                        "credit": credit, "capacity": cap})
    conn.commit()
    return courses


def make_enrollments(conn, students, courses) -> list[tuple[int, int]]:
    """每人选 3~5 门，**受容量限制** —— 真实系统必须校验容量，演示数据也不能例外。

    否则会出现"容量 60 人、实际选了 81 人"的假数据，
    答辩时老师一眼就看出容量校验没生效。返回 (student_id, course_id) 供成绩和考勤复用。
    """
    active = [s for s in students if s["status"] == "在读"]
    taken: dict[int, set[int]] = {s["id"]: set() for s in active}
    room = {c["id"]: c["capacity"] for c in courses}
    picks: list[tuple[int, int]] = []

    for stu in active:
        want = random.randint(3, 5)
        candidates = [c for c in courses if c["id"] not in taken[stu["id"]]]
        random.shuffle(candidates)
        chosen: list[dict] = []
        for course in candidates:
            if len(chosen) >= want:
                break
            if room[course["id"]] <= 0:
                continue
            room[course["id"]] -= 1
            taken[stu["id"]].add(course["id"])
            chosen.append(course)
            conn.execute(
                "INSERT INTO enrollment(student_id, course_id, term, status, created_at) "
                "VALUES (?, ?, ?, '已选', ?)",
                (stu["id"], course["id"], TERM, "2026-09-08"),
            )
            picks.append((stu["id"], course["id"]))

        # 约 10% 的人退过一门课，用来演示"已退"状态与历史记录
        if chosen and random.random() < 0.1 and len(chosen) >= 3:
            dropped = chosen[-1]
            conn.execute(
                "UPDATE enrollment SET status = '已退' WHERE student_id = ? AND course_id = ?",
                (stu["id"], dropped["id"]),
            )
            picks.remove((stu["id"], dropped["id"]))
    conn.commit()
    return picks


def make_scores(conn, students, picks) -> None:
    """给 85% 的选课记录生成成绩；最后 8 名学生故意考差，用于学业预警演示。"""
    by_id = {s["id"]: s for s in students}
    idx_of = {s["id"]: i for i, s in enumerate(students)}
    lowest = sorted(idx_of.values())[-8:]

    for student_id, course_id in picks:
        if random.random() > 0.85:
            continue
        low = idx_of[student_id] in lowest
        base = 47 if low else 73
        value = max(0.0, min(100.0, random.gauss(base, 12)))
        conn.execute(
            "INSERT INTO score(student_id, course_id, score, exam_date) VALUES (?, ?, ?, ?)",
            (student_id, course_id, round(value, 1), "2026-11-18"),
        )
    conn.commit()


def make_attendance(conn, picks, courses) -> None:
    """最近 4 周、按每门课的上课日生成考勤。

    出勤占绝大多数，异常是少数 —— 这样"出勤率"才不是满屏 100%，
    也才能演示"按出勤率倒序找缺勤多的学生"。
    """
    weekday_of = {c["id"]: c["weekday"] for c in courses}
    weights = ["出勤"] * 84 + ["迟到"] * 6 + ["早退"] * 3 + ["缺勤"] * 5 + ["请假"] * 2
    anchor = ATTEND_ANCHOR - timedelta(days=ATTEND_ANCHOR.weekday())   # 对齐到周一

    records = []
    for student_id, course_id in picks:
        offset = weekday_of[course_id] - 1          # 周一=0 … 周五=4
        for w in range(ATTEND_WEEKS):
            day = anchor + timedelta(days=w * 7 + offset)
            records.append((student_id, course_id, day.isoformat(),
                            random.choice(weights), None))

    conn.executemany(
        "INSERT INTO attendance(student_id, course_id, date, status, remark) "
        "VALUES (?, ?, ?, ?, ?)",
        records,
    )
    conn.commit()


def make_change_requests(conn, students) -> None:
    """6 条待审批 + 2 条已通过（学籍已联动改掉）+ 1 条已驳回。"""
    pool = [s for s in students if s["status"] == "在读"][:9]

    pending = [
        ("休学", "因病需休学治疗一学期，附医院证明。"),
        ("转专业", "对人工智能方向更感兴趣，已通过转入学院面试。"),
        ("复学", "休学期满，申请复学。"),
        ("休学", "家庭原因需暂缓学业。"),
        ("转专业", "希望转入软件工程专业。"),
        ("退学", "已获得工作机会，申请退学。"),
    ]
    for (type_, reason), stu in zip(pending, pool):
        conn.execute(
            "INSERT INTO change_request(student_id, type, reason, status, apply_date) "
            "VALUES (?, ?, ?, '待审批', '2026-11-20')",
            (stu["id"], type_, reason),
        )

    # 已通过的两条：学生学籍要跟着变，否则数据不一致
    passed = [("休学", "因病休学。"), ("转专业", "转入计算机科学与技术专业。")]
    for (type_, reason), stu in zip(passed, students[20:22]):
        conn.execute(
            "INSERT INTO change_request(student_id, type, reason, status, apply_date, "
            "review_date, reviewer) VALUES (?, ?, ?, '已通过', '2026-11-05', '2026-11-07', 'admin')",
            (stu["id"], type_, reason),
        )
        if type_ == "休学":
            conn.execute("UPDATE student SET status = '休学' WHERE id = ?", (stu["id"],))

    conn.execute(
        "INSERT INTO change_request(student_id, type, reason, status, apply_date, "
        "review_date, reviewer) VALUES (?, '退学', '个人原因。', '已驳回', '2026-11-03', "
        "'2026-11-06', 'admin')",
        (students[30]["id"],),
    )
    conn.commit()


def make_notices(conn) -> None:
    for title, content, publisher, day, pinned in NOTICES:
        conn.execute(
            "INSERT INTO notice(title, content, publisher, publish_date, pinned) "
            "VALUES (?, ?, ?, ?, ?)",
            (title, content, publisher, day, 1 if pinned else 0),
        )
    conn.commit()


def make_users(conn, students) -> None:
    rows = [
        ("admin", "admin123", "admin"),
        ("teacher", "123456", "teacher"),
    ]
    # 两个学生账号，用户名就是学号，用来演示"学生只能看自己"
    for stu in students[:2]:
        rows.append((stu["sno"], "123456", "student"))
    conn.executemany(
        "INSERT INTO user(username, password, role) VALUES (?, ?, ?)", rows
    )
    conn.commit()


def main() -> None:
    conn = reset_db()
    students = make_students(conn)
    courses = make_courses(conn)
    picks = make_enrollments(conn, students, courses)
    make_scores(conn, students, picks)
    make_attendance(conn, picks, courses)
    make_change_requests(conn, students)
    make_notices(conn)
    make_users(conn, students)

    def count(sql: str, *params) -> int:
        return conn.execute(sql, params).fetchone()[0]

    n_stu = count("SELECT COUNT(*) FROM student")
    n_rest = count("SELECT COUNT(*) FROM student WHERE status = '休学'")
    n_course = count("SELECT COUNT(*) FROM course")
    n_enroll = count("SELECT COUNT(*) FROM enrollment")
    n_score = count("SELECT COUNT(*) FROM score")
    n_attend = count("SELECT COUNT(*) FROM attendance")
    n_change = count("SELECT COUNT(*) FROM change_request")
    n_pending = count("SELECT COUNT(*) FROM change_request WHERE status = '待审批'")
    n_notice = count("SELECT COUNT(*) FROM notice")

    print("演示数据已生成：")
    print(f"  学生 {n_stu} 名（休学 {n_rest}）")
    print(f"  课程 {n_course} 门")
    print(f"  选课 {n_enroll} 条")
    print(f"  成绩 {n_score} 条")
    print(f"  考勤 {n_attend} 条")
    print(f"  学籍异动 {n_change} 条（待审批 {n_pending}）")
    print(f"  公告 {n_notice} 条")
    print("登录账号：admin / admin123（教务管理员）、teacher / 123456（教师）")
    print("          20250001 / 123456、20250002 / 123456（学生，用户名即学号）")


if __name__ == "__main__":
    main()
