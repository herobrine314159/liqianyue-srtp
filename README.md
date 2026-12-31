# SRTP 学习提醒系统

面向雨课堂、头歌（EduCoder）、学习通三平台的学习进度提醒系统。先以「人工智能」单门课程跑通流程：学生端学习目标与任务提醒、在线课定时提醒；教师端课表名单导入、定时提醒、基础学情报告导出。

核心链路：三平台数据导入 → 进度合并 → 落后判定（完成率 <80%）→ 个性化督促文案 → 学生/教师端页面演示。

- 进度报表网站：https://liqianyue-srtp-progress-k3rz3u5s6a-ue.a.run.app/
- GitHub 仓库：https://github.com/herobrine314159/liqianyue-srtp

## 团队分工

| 成员 | 分工 |
| --- | --- |
| A 李乾阅（队长） | 统筹 + 后端骨架 + 大模型连通 + 对接老师 |
| B 蒋荣杰 | 多平台数据标准 + 模拟数据集 + Pandas 合并 |
| C 张恩哲 | 页面原型 + 前端骨架 + ECharts 可视化 |
| D 冉聃然 | 开源调研 + 定时任务验证 + 汇报统稿与经费台账 |

成员进度不在本仓库维护，见进度报表网站。

## 仓库结构

```text
liqianyue-srtp/
├── README.md                  # 项目说明、分工与结构（本文件）
├── backend/                   # 成员 A：后端骨架
│   ├── main.py                # FastAPI 入口（/health、/api/students）
│   ├── schema.sql             # SQLite 四表：students、learning_progress、study_goals、reminders
│   ├── init_db.py             # 建表脚本
│   ├── llm_reminder_demo.py   # 落后判定 → 大模型督促文案链路验证（无 key 时退回模板文案）
│   └── requirements.txt       # fastapi、uvicorn
├── data/                      # 成员 B：数据标准、模拟集与合并（详见 data/README.md）
│   ├── 三平台字段对照表.md      # 雨课堂/头歌/学习通字段标准、清洗规则与后端表映射
│   ├── generate_mock_data.py  # 30 人「人工智能」多平台模拟数据生成
│   ├── clean_and_merge.py     # Pandas 清洗、按学号合并、导出班级汇总表
│   ├── requirements.txt       # pandas、openpyxl
│   ├── raw/                   # 三平台原始模拟表 + 课表与进度计划
│   │   ├── course_schedule_and_plan.xlsx
│   │   ├── yuketang_ai_30.xlsx
│   │   ├── educoder_ai_30.xlsx
│   │   └── chaoxing_ai_30.csv
│   └── output/
│       └── 人工智能_班级学情汇总表.xlsx
├── frontend/                  # 成员 C：页面原型与前端骨架（详见 frontend/README.md）
└── docs/                      # 成员 D：汇报材料与经费台账（详见 docs/README.md）
    ├── 开源调研/               # 开源对比与试跑验证报告
    ├── 定时任务/               # APScheduler 演示脚本、日志与截图
    ├── 经费与环境/             # 经费台账与四人环境核对
    ├── 第17周汇报/             # 首次汇报统稿初稿（docx/pdf）
    └── 协作记录/               # 群消息与统稿清单
```

## 时间节点

- 第 17 周左右：首次进度汇报
- 寒假：**做出初步 Demo**（跑通上述核心链路）
- 2027 年 3 月初：中期报告
- 2027 年 5 月底 / 6 月初：完整作品
- 2027 年 6 月：结题答辩

## 运行

后端：

```bash
cd backend
pip install -r requirements.txt
python init_db.py
uvicorn main:app --reload
```

打开 http://127.0.0.1:8000/health 验证。

数据模块：

```bash
pip install -r data/requirements.txt
python data/generate_mock_data.py
python data/clean_and_merge.py
```

详见 [data/README.md](data/README.md)。
