-- ============================================================
--  X6 学生信息管理系统   数据库定义
--  这是全组唯一的数据来源：每个人的本地库都由这个文件生成。
--
--  【修改约定】表结构一旦定稿就不许私自改。
--   需要加字段时：群里说明 → 组长改这个文件 → 通知全员执行
--   python db/seed.py（它会重建 app.db）
--
--  注意：只用 CREATE TABLE IF NOT EXISTS，
--   因为 main.py 每次启动都会执行本文件（幂等），不能 DROP 掉已有数据。
-- ============================================================

-- 账号表：登录用。三种角色对应 X6 要求的"学生 / 教师 / 教务管理员"
--   学生账号的用户名直接用学号（例如 20250001），密码由管理员重置
CREATE TABLE IF NOT EXISTS user (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password TEXT NOT NULL,           -- 实训阶段存明文；报告里要写明生产环境应加盐哈希
    role     TEXT NOT NULL DEFAULT 'admin'
             CHECK (role IN ('admin', 'teacher', 'student'))
);

-- 学生表：sno（学号）唯一，是业务上的"身份证"
--   status 支撑 X6 的"学籍异动"：审批通过后改这里的值
CREATE TABLE IF NOT EXISTS student (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    sno         TEXT NOT NULL UNIQUE,
    name        TEXT NOT NULL,
    gender      TEXT NOT NULL DEFAULT '男'
                CHECK (gender IN ('男', '女')),
    class_name  TEXT NOT NULL,
    major       TEXT,
    status      TEXT NOT NULL DEFAULT '在读'
                CHECK (status IN ('在读', '休学', '退学')),
    enroll_year INTEGER NOT NULL DEFAULT 2025
);

-- 课程表
--   teacher / classroom / weekday / period 支撑 X6 的"课表查看与导出"
--   capacity 支撑选课时的容量校验
CREATE TABLE IF NOT EXISTS course (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    cno       TEXT NOT NULL UNIQUE,
    cname     TEXT NOT NULL,
    credit    REAL NOT NULL DEFAULT 2.0 CHECK (credit > 0),
    teacher   TEXT NOT NULL DEFAULT '',
    classroom TEXT NOT NULL DEFAULT '',
    weekday   INTEGER NOT NULL DEFAULT 1 CHECK (weekday BETWEEN 1 AND 7),
    period    TEXT NOT NULL DEFAULT '1-2节',
    capacity  INTEGER NOT NULL DEFAULT 60 CHECK (capacity > 0),
    term      TEXT NOT NULL DEFAULT '2026-2027-1'
);

-- 成绩表：核心业务表
--   UNIQUE(student_id, course_id) —— 同一学生同一门课只能有一条成绩，
--   由数据库兜住重复录入，不能只靠界面判断（答辩会问这一点）
CREATE TABLE IF NOT EXISTS score (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL REFERENCES student(id),
    course_id  INTEGER NOT NULL REFERENCES course(id),
    score      REAL NOT NULL CHECK (score >= 0 AND score <= 100),
    exam_date  TEXT,
    UNIQUE (student_id, course_id)
);

-- 选课表：X6 的"在线自主选课、退课"
--   退课不删行，改成 status='已退'，这样能查到选课历史（答辩可讲"软删除"）
CREATE TABLE IF NOT EXISTS enrollment (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL REFERENCES student(id),
    course_id  INTEGER NOT NULL REFERENCES course(id),
    term       TEXT NOT NULL DEFAULT '2026-2027-1',
    status     TEXT NOT NULL DEFAULT '已选'
               CHECK (status IN ('已选', '已退')),
    created_at TEXT,
    UNIQUE (student_id, course_id, term)
);

-- 考勤表：X6 的"迟到、早退、缺勤"
--   只记异常也会漏掉统计口径，所以正常出勤也记一行（出勤）
CREATE TABLE IF NOT EXISTS attendance (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL REFERENCES student(id),
    course_id  INTEGER REFERENCES course(id),
    date       TEXT NOT NULL,
    status     TEXT NOT NULL DEFAULT '出勤'
               CHECK (status IN ('出勤', '迟到', '早退', '缺勤', '请假')),
    remark     TEXT
);

-- 学籍异动申请表：X6 的"学籍异动的在线申请与审批"
--   状态流转：待审批 → 已通过 / 已驳回
CREATE TABLE IF NOT EXISTS change_request (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id  INTEGER NOT NULL REFERENCES student(id),
    type        TEXT NOT NULL
                CHECK (type IN ('转专业', '休学', '复学', '退学')),
    reason      TEXT NOT NULL DEFAULT '',
    status      TEXT NOT NULL DEFAULT '待审批'
                CHECK (status IN ('待审批', '已通过', '已驳回')),
    apply_date  TEXT,
    review_date TEXT,
    reviewer    TEXT
);

-- 通知公告：X6 的"发布学校通知、活动公告"
CREATE TABLE IF NOT EXISTS notice (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    title        TEXT NOT NULL,
    content      TEXT NOT NULL DEFAULT '',
    publisher    TEXT NOT NULL DEFAULT '',
    publish_date TEXT,
    pinned       INTEGER NOT NULL DEFAULT 0        -- 1 = 置顶
);

-- 查询加速
CREATE INDEX IF NOT EXISTS idx_score_course    ON score(course_id);
CREATE INDEX IF NOT EXISTS idx_score_student   ON score(student_id);
CREATE INDEX IF NOT EXISTS idx_student_class   ON student(class_name);
CREATE INDEX IF NOT EXISTS idx_enroll_student  ON enrollment(student_id);
CREATE INDEX IF NOT EXISTS idx_enroll_course   ON enrollment(course_id);
CREATE INDEX IF NOT EXISTS idx_attend_student  ON attendance(student_id);
CREATE INDEX IF NOT EXISTS idx_attend_date     ON attendance(date);
CREATE INDEX IF NOT EXISTS idx_change_status   ON change_request(status);
