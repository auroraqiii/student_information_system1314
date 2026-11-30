# 学生信息管理系统（X6）

《面向对象程序设计实训》小组项目（移动软件 25 级，第 13~14 周）
技术栈：Python 3.11 + tkinter/ttk + sqlite3（全部标准库）

---

## 一、5 分钟跑起来

```bash
python db/seed.py     # 重建数据库并生成演示数据（表结构变了必须重跑）
python main.py        # 启动
```

登录账号：

| 用户名 | 密码 | 角色 | 说明 |
|---|---|---|---|
| admin | admin123 | 教务管理员 | 全部功能 |
| teacher | 123456 | 教师 | 教学相关 |
| 20250001 | 123456 | 学生 | 用户名就是学号 |

`db/seed.py` 会**删掉旧库重建**，生成：100 名学生（4 名休学）、5 门课程、
365 条选课、308 条成绩、1420 条考勤、9 条学籍异动（6 条待审批）、5 条公告。

随机种子固定为 2025，所以 **5 个人生成的演示数据完全一样**，联调不会对不上数。

---

## 二、任务书六条要求 → 十个页签（答辩直接照这张表讲）

| 任务书要求 | 对应页签 | 负责人 |
|---|---|---|
| 1. 用户与权限管理 | 用户与权限 | P1 |
| 2. 学生信息与学籍管理 | 学生档案（✅ 已完成）+ 学籍异动 | P1 / P5 |
| 3. 课程与教学管理 | 课程管理 + 选课与课表 | P5 / P4 |
| 4. 成绩与学业管理 | 成绩录入 + 成绩查询 + 统计分析 | P1 / P2 |
| 5. 考勤与日常事务 | 考勤管理 | P3 |
| 6. 通知公告 | 通知公告 | P4 |

**答辩技巧**：老师问"任务书要求都做了吗"，就照着这张表从左念到右，每一项对应一个页签。

---

## 三、目录结构

```text
grade-system/
├── main.py                  程序入口：建库 → 登录 → 主窗口
├── images/                  ★ 程序 logo
│   ├── logo_src.png         源图（想换 logo 就覆盖它，再跑 tools/make_logo.py）
│   ├── logo.png             处理后的原尺寸（白底已抠成透明）
│   ├── logo_120.png         登录页用
│   └── logo_32.png          标题栏和窗口图标用
├── db/
│   ├── schema.sql           建表语句（8 张表，唯一数据来源，只有组长能改）
│   ├── seed.py              重建数据库 + 生成演示数据
│   └── app.db               运行后生成，不进 git
├── models/                  实体类：只描述数据 + 自身校验，不碰 SQL 和界面
│   ├── student.py  course.py  score.py  user.py
│   └── enrollment.py  attendance.py  change_request.py  notice.py   ← X6 新增
├── dao/                     数据访问：只写 SQL
│   ├── db.py                连接与建库
│   ├── base_dao.py          通用 CRUD 基类（继承 + 模板方法，答辩考点）
│   └── *_dao.py             学生 / 课程 / 成绩 / 用户 / 选课 / 考勤 / 异动 / 公告
├── services/                业务逻辑：只做计算，不碰 SQL 和界面
│   ├── stats.py             统计与排名
│   ├── analysis.py          学业预警（拓展选做）
│   └── exporter.py          导出 CSV / Excel / HTML / 课表
├── ui/                      界面：只画界面、调 service 和 dao
│   ├── login_view.py        登录页
│   ├── main_window.py       主窗口 + 十个页签
│   ├── student_view.py      ★ 学生档案（已完整实现，全组样板）
│   └── placeholder.py       未完成模块的占位页
├── tools/db_peek.py         不写 SQL 也能看库里的数据
├── tests/                   单元测试
└── docs/
    ├── 组长手册.md          组长专用：分工、10 天、读码路线、集成日、答辩稿
    ├── 任务卡.md            组员每人一张
    ├── screenshots/         报告"系统实现"章用的截图
    └── log/                 实训日志，每人每天一个 md
```

**分层规矩**：`ui → services → dao → db`，只能单向依赖。
界面里不许出现 SQL，DAO 里不许出现 tkinter。

> **`__init__.py` 是空文件，不要删。** `dao/`、`models/`、`services/`、`ui/`、`tests/` 里各有一个 0 字节的
> `__init__.py`，它的作用是告诉 Python「这个文件夹是一个包」，这样 `from ui.student_view import StudentView`
> 才能正常工作。删掉在 Python 3 下通常还能跑（命名空间包兜底），但打包成 exe、换机器、或者有同名目录时
> 就会出现莫名其妙的 ImportError —— 留着不占空间，也省得排查。

---

## 四、分工与工作量

| 角色 | 模块 | 主要文件 | 工作量 |
|---|---|---|---|
| **P1 组长** | 框架、登录、学生档案、成绩录入、成绩查询、用户与权限、集成、打包 | `main.py`、`ui/login_view.py`、`ui/main_window.py`、`ui/student_view.py`、`ui/score_*_view.py`、`ui/user_view.py` | ≈56% |
| **P2** | 统计分析 + 学业排名 | `services/stats.py`、`ui/stats_view.py`、`tests/test_stats.py` | ≈12% |
| **P3** | 考勤管理 | `ui/attendance_view.py`（DAO 已给） | ≈12% |
| **P4** | 选课与课表 + 通知公告 | `ui/enroll_view.py`、`ui/notice_view.py`、`services/exporter.py` | ≈10% |
| **P5** | 课程管理 + 学籍异动审批 | `ui/course_view.py`、`ui/change_view.py` | ≈10% |

> 组长先读 `docs/组长手册.md`；组员各领一张 `docs/任务卡.md`。

---

## 五、数据层已经写好了什么（组员不用写 SQL）

| DAO | 已实现的方法 |
|---|---|
| `StudentDAO` | `add / update / delete / get / get_by_sno / search(keyword, class, status) / list_classes / sno_exists / count_by_class / count_by_status / update_status` |
| `CourseDAO` | `add / update / get / get_by_cno / list_all / list_by_term / labels / cno_exists / terms` |
| `ScoreDAO` | `add / add_many / update_value / delete / get / fetch_course_scores / fetch_all_scores / fetch_student_detail / fetch_class_detail / search / total_by_class / has_score` |
| `EnrollmentDAO` | `enroll / drop / has_enrolled / count_active / can_enroll / list_by_student / timetable / list_by_course / credits_of / terms` |
| `AttendanceDAO` | `add / add_many / delete / list_by_student / list_by_date / list_by_class / summary_by_student / summary_by_class / dates` |
| `ChangeRequestDAO` | `apply / approve / reject / list_by_status / list_by_student / count_pending / get` |
| `NoticeDAO` | `add / update / delete / get / list_all / latest` |
| `UserDAO` | `authenticate / add / change_password / reset_password / set_role / delete / get_by_username / list_all / username_exists` |

组员**只写界面和业务判断**，数据读写全部调这些方法。签名不许改。

---

## 六、已经能跑的功能（10 个页签全部实现）

| 页签 | 能做什么 |
|---|---|
| 学生档案 | 增删改查、学号/姓名模糊查、班级与学籍筛选、新生注册；删有成绩的人会被外键拦住 |
| 课程管理 | 增删改查；删有选课或成绩的课程被拦住 |
| 选课与课表 | 选课（查容量、查重复）、退课（软删除）、个人课表、导出 CSV |
| 成绩录入 | 只列出选了这门课的学生；双击格子填分；批量提交走事务；已录过的人灰色不可再录 |
| 成绩查询 | 关键字 + 班级 + 课程 + 及格与否 四个条件组合；不及格标红；双击改分；删除 |
| 统计分析 | 人数/平均/最高/最低/及格率、分数段柱状图、班级排名（并列名次 RANK 语义） |
| 考勤管理 | 按日期登记、班级汇总（按出勤率倒序）、个人考勤流水 |
| 学籍异动 | 提交申请、审批通过时联动改学籍、驳回；重复审批被拦住 |
| 通知公告 | 增删改、置顶、双击看全文 |
| 用户与权限 | 账号列表、新增账号、重置密码、删除账号 |

### 界面截图（`docs/screenshots/`，报告"系统实现"章可直接引用）

| 文件 | 内容 |
|---|---|
| `架构图.png` | 分层架构 + 一次提交的链路（报告"功能设计"章、答辩 PPT 直接用） |
| `01-登录页.png` | 登录界面 |
| `02-学生档案.png` | 学生列表 + 学籍筛选 |
| `03-选课与课表.png` | 选课、课程容量、课表 |
| `04-学籍异动.png` | 学籍异动审批 |
| `05-成绩录入.png` | 成绩录入：选课名单 + 表格内填分 |
| `06-选课与课表.png` | 选课页（1240 宽） |
| `07-统计分析.png` | 统计分析：五项指标 + 分数段图 + 排名 |
| `08-成绩查询.png` | 成绩查询：四条件筛选 + 不及格标红 |
| `09-用户与权限.png` | 账号列表与管理 |

每完成一个模块，按 1060×680 截一张补进去，编号往后排。

---

## 七、已知简化（答辩时主动说，比被问出来好）

| 简化点 | 现在是怎么做的 | 生产环境应该怎么做 |
|---|---|---|
| 密码 | 明文存在 `user` 表 | `hashlib.pbkdf2_hmac` 加随机盐存哈希 |
| 学生查看数据 | 学生登录后只显示 3 个页签，但成绩查询里能看到别人的成绩 | 按登录学号过滤，只查自己 |
| 选课冲突 | 只校验了容量和重复选课 | 再加"同一时间段不能选两门课"的时间冲突检测 |
| Excel 导出 | `services/exporter.py` 里还是 TODO | 用 openpyxl 写表头、冻结首行、不及格标红 |
| 权限粒度 | 按角色隐藏页签 | 按角色 + 按数据行（教师只看自己班） |

---

## 八、常见问题

**Q：`no such column: status` / `no such table: enrollment`**
A：表结构变了，旧库没这些字段。执行 `python db/seed.py`（它会重建库）。

**Q：`ModuleNotFoundError: No module named 'dao'`**
A：在 `grade-system` 目录下运行 `python main.py`，不要进 `ui/` 里运行。

**Q：数据被我改乱了想重来**
A：`python db/seed.py`，一秒重置。

**Q：点了"导出 Excel"报缺少 openpyxl**
A：`pip install openpyxl`。演示机没网就先交 CSV，CSV 是标准库实现的。

**Q：想看库里数据但不会写 SQL**
A：`python tools/db_peek.py`
