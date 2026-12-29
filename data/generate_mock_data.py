"""
SRTP 成员 B — 30 人「人工智能」单门课多平台模拟数据集生成脚本

生成文件（输出至 data/raw/）：
1. course_schedule_and_plan.xlsx : 课程与课表 + 16周进度计划表 + 30人标准花名册
2. yuketang_ai_30.xlsx           : 雨课堂模拟导出表（含少量空格/重复行/百分号脏数据用于验证清洗）
3. educoder_ai_30.xlsx           : 头歌 EduCoder 模拟导出表（含异构列名「学号/工号」、浮点后缀及1人缺失记录）
4. chaoxing_ai_30.csv            : 学习通模拟导出表（UTF-8-SIG，含空格、百分号与空值样例）

运行方式：
    python data/generate_mock_data.py
"""

from __future__ import annotations

import pathlib
import random
from datetime import datetime, timedelta

import pandas as pd

SEED = 20261229
COURSE_NAME = "人工智能"
COURSE_CODE = "AI10101"
CLASS_NAME = "人工智能通识1班"
CURRENT_WEEK = 10  # 当前统计基准周次（第10周）

# 30 名模拟学生姓名（虚构测试数据）
STUDENT_NAMES = [
    "陈思远", "林嘉禾", "周明轩", "吴雨桐", "郑子墨",
    "王梓涵", "李浩然", "张欣怡", "刘宇航", "黄诗涵",
    "赵俊杰", "杨若溪", "徐泽宇", "孙佳宁", "马文博",
    "朱婉清", "胡志远", "郭语嫣", "何景行", "高云舒",
    "罗启航", "梁知夏", "宋承泽", "唐锦程", "许安然",
    "韩书瑶", "冯奕辰", "邓清欢", "曹天佑", "彭星辰",
]

MAJORS = [
    "计算机科学与技术",
    "软件工程",
    "人工智能",
    "数据科学与大数据技术",
    "信息安全",
]

# 第 1~16 周进度计划（累计目标）
WEEKLY_PLAN_ROWS = [
    (1,  "人工智能导论与课程平台配置",      30,  2,  4, 0),
    (2,  "问题求解与状态空间搜索",          60,  4,  7, 1),
    (3,  "启发式搜索与博弈树",              90,  6, 11, 1),
    (4,  "知识表示与逻辑推理",             120,  8, 14, 2),
    (5,  "不确定性推理与贝叶斯网络",       150, 10, 18, 2),
    (6,  "机器学习基础与数据预处理",       180, 12, 22, 3),
    (7,  "线性回归与逻辑回归",             210, 14, 25, 3),
    (8,  "决策树与集成学习",               240, 16, 29, 4),
    (9,  "神经网络基础与反向传播",         270, 18, 32, 4),
    (10, "深度学习与卷积神经网络（CNN）",  300, 20, 36, 5),
    (11, "序列建模与循环神经网络（RNN）",  330, 22, 40, 5),
    (12, "注意力机制与 Transformer",       360, 24, 43, 6),
    (13, "大语言模型原理与提示工程",       390, 26, 47, 6),
    (14, "计算机视觉与多模态应用",         420, 28, 50, 7),
    (15, "人工智能伦理、安全与治理",       450, 30, 53, 7),
    (16, "课程综合项目汇报与期末复习",     480, 32, 56, 8),
]


def random_timestamp(rng: random.Random, days_ago_min: int, days_ago_max: int) -> str:
    base = datetime(2026, 11, 15, 22, 0, 0)
    delta_days = rng.randint(days_ago_min, days_ago_max)
    delta_mins = rng.randint(0, 720)
    dt = base - timedelta(days=delta_days, minutes=delta_mins)
    return dt.strftime("%Y-%m-%d %H:%M")


def build_roster(rng: random.Random) -> pd.DataFrame:
    rows = []
    for idx, name in enumerate(STUDENT_NAMES, start=1):
        student_no = f"20240101{idx:02d}"
        major = MAJORS[(idx - 1) % len(MAJORS)]
        rows.append(
            {
                "学号": student_no,
                "姓名": name,
                "班级": CLASS_NAME,
                "专业": major,
                "邮箱": f"{student_no}@stu.cqu.edu.cn",
            }
        )
    return pd.DataFrame(rows)


def build_schedule_and_plan() -> tuple[pd.DataFrame, pd.DataFrame]:
    schedule_df = pd.DataFrame(
        [
            {
                "课程编号": COURSE_CODE,
                "课程名称": COURSE_NAME,
                "任课教师": "张明华",
                "教学班": CLASS_NAME,
                "上课周次": "第1-16周",
                "星期": "周二",
                "节次与时间": "第3-4节 (10:15-11:55)",
                "上课地点/在线链接": "虎溪校区 D1234 / 雨课堂同步直播",
                "当前统计周次": CURRENT_WEEK,
            },
            {
                "课程编号": COURSE_CODE,
                "课程名称": COURSE_NAME,
                "任课教师": "张明华",
                "教学班": CLASS_NAME,
                "上课周次": "第1-16周",
                "星期": "周四",
                "节次与时间": "第5-6节 (14:00-15:40)",
                "上课地点/在线链接": "虎溪校区 综合楼 DZ208 / 头歌实验同步",
                "当前统计周次": CURRENT_WEEK,
            },
        ]
    )

    plan_df = pd.DataFrame(
        WEEKLY_PLAN_ROWS,
        columns=[
            "周次",
            "教学主题",
            "雨课堂累计目标时长(分钟)",
            "头歌累计目标关卡数",
            "学习通累计目标任务点数",
            "累计应交作业数",
        ],
    )
    return schedule_df, plan_df


def assign_student_tiers() -> list[str]:
    """
    为 30 名学生分配分层画像，便于展示学情分布与落后预警效果：
    - 6 名优秀（索引 0~5）
    - 14 名正常（索引 6~19）
    - 6 名轻度落后/预警（索引 20~25，含偏科型落后）
    - 4 名严重落后/重点督促（索引 26~29，其中第 29 号学生缺失头歌记录）
    """
    return (
        ["excellent"] * 6
        + ["normal"] * 14
        + ["warning_ykt", "warning_edu", "warning_cx", "warning_mix", "warning_edu", "warning_hw"]
        + ["severe"] * 4
    )


def generate_platform_datasets(
    roster_df: pd.DataFrame, plan_df: pd.DataFrame, rng: random.Random
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    week_target = plan_df.loc[plan_df["周次"] == CURRENT_WEEK].iloc[0]
    ykt_target = float(week_target["雨课堂累计目标时长(分钟)"])   # 300
    edu_target = int(week_target["头歌累计目标关卡数"])            # 20
    cx_target = int(week_target["学习通累计目标任务点数"])          # 36
    hw_target = int(week_target["累计应交作业数"])                 # 5

    # 全课程总计（截至第16周）
    full_plan = plan_df.iloc[-1]
    ykt_total_course = float(full_plan["雨课堂累计目标时长(分钟)"])  # 480
    edu_total_course = int(full_plan["头歌累计目标关卡数"])          # 32
    cx_total_course = int(full_plan["学习通累计目标任务点数"])        # 56

    tiers = assign_student_tiers()
    ykt_rows, edu_rows, cx_rows = [], [], []

    for idx, student in roster_df.iterrows():
        sno = student["学号"]
        name = student["姓名"]
        cls = student["班级"]
        tier = tiers[idx]

        # 按画像设定三平台达成比例
        if tier == "excellent":
            r_ykt = rng.uniform(0.98, 1.12)
            r_edu = rng.uniform(0.95, 1.10)
            r_cx = rng.uniform(0.96, 1.08)
            hw_done = hw_target
            checkin_done = rng.choice([19, 20, 20])
            quiz_avg = round(rng.uniform(89.0, 98.5), 1)
            edu_score = round(rng.uniform(90.0, 99.0), 1)
            hw_avg = round(rng.uniform(90.0, 98.0), 1)
            cx_checkin = round(rng.uniform(95.0, 100.0), 1)
            active_range = (0, 2)
        elif tier == "normal":
            r_ykt = rng.uniform(0.80, 0.96)
            r_edu = rng.uniform(0.78, 0.96)
            r_cx = rng.uniform(0.80, 0.96)
            hw_done = hw_target if rng.random() > 0.15 else hw_target - 1
            checkin_done = rng.randint(17, 20)
            quiz_avg = round(rng.uniform(76.0, 89.5), 1)
            edu_score = round(rng.uniform(75.0, 91.0), 1)
            hw_avg = round(rng.uniform(78.0, 90.0), 1)
            cx_checkin = round(rng.uniform(85.0, 96.0), 1)
            active_range = (1, 5)
        elif tier == "warning_ykt":
            r_ykt = rng.uniform(0.55, 0.66)
            r_edu = rng.uniform(0.80, 0.92)
            r_cx = rng.uniform(0.78, 0.90)
            hw_done = hw_target
            checkin_done = rng.randint(15, 17)
            quiz_avg = round(rng.uniform(68.0, 78.0), 1)
            edu_score = round(rng.uniform(78.0, 86.0), 1)
            hw_avg = round(rng.uniform(75.0, 84.0), 1)
            cx_checkin = round(rng.uniform(80.0, 90.0), 1)
            active_range = (4, 8)
        elif tier == "warning_edu":
            r_ykt = rng.uniform(0.78, 0.92)
            r_edu = rng.uniform(0.54, 0.65)
            r_cx = rng.uniform(0.76, 0.88)
            hw_done = hw_target - 1
            checkin_done = rng.randint(16, 18)
            quiz_avg = round(rng.uniform(74.0, 83.0), 1)
            edu_score = round(rng.uniform(58.0, 70.0), 1)
            hw_avg = round(rng.uniform(72.0, 82.0), 1)
            cx_checkin = round(rng.uniform(82.0, 92.0), 1)
            active_range = (4, 9)
        elif tier == "warning_cx":
            r_ykt = rng.uniform(0.78, 0.88)
            r_edu = rng.uniform(0.76, 0.88)
            r_cx = rng.uniform(0.55, 0.66)
            hw_done = hw_target - 1
            checkin_done = rng.randint(16, 18)
            quiz_avg = round(rng.uniform(72.0, 82.0), 1)
            edu_score = round(rng.uniform(74.0, 84.0), 1)
            hw_avg = round(rng.uniform(66.0, 78.0), 1)
            cx_checkin = round(rng.uniform(72.0, 82.0), 1)
            active_range = (5, 10)
        elif tier == "warning_hw":
            r_ykt = rng.uniform(0.72, 0.80)
            r_edu = rng.uniform(0.70, 0.78)
            r_cx = rng.uniform(0.70, 0.78)
            hw_done = hw_target - 2
            checkin_done = rng.randint(14, 16)
            quiz_avg = round(rng.uniform(66.0, 75.0), 1)
            edu_score = round(rng.uniform(68.0, 78.0), 1)
            hw_avg = round(rng.uniform(65.0, 75.0), 1)
            cx_checkin = round(rng.uniform(74.0, 82.0), 1)
            active_range = (5, 11)
        elif tier == "warning_mix":
            r_ykt = rng.uniform(0.62, 0.72)
            r_edu = rng.uniform(0.60, 0.70)
            r_cx = rng.uniform(0.64, 0.75)
            hw_done = hw_target - 1
            checkin_done = rng.randint(14, 16)
            quiz_avg = round(rng.uniform(64.0, 74.0), 1)
            edu_score = round(rng.uniform(62.0, 73.0), 1)
            hw_avg = round(rng.uniform(68.0, 76.0), 1)
            cx_checkin = round(rng.uniform(75.0, 84.0), 1)
            active_range = (6, 12)
        else:  # severe
            r_ykt = rng.uniform(0.28, 0.52)
            r_edu = rng.uniform(0.20, 0.45)
            r_cx = rng.uniform(0.30, 0.55)
            hw_done = rng.randint(0, 2)
            checkin_done = rng.randint(9, 14)
            quiz_avg = round(rng.uniform(42.0, 62.0), 1)
            edu_score = round(rng.uniform(25.0, 52.0), 1)
            hw_avg = round(rng.uniform(45.0, 64.0), 1) if hw_done > 0 else None
            cx_checkin = round(rng.uniform(50.0, 72.0), 1)
            active_range = (10, 21)

        # ---- 雨课堂数据 ----
        ykt_watch = round(min(ykt_target * r_ykt, ykt_total_course), 1)
        ykt_videos = max(1, int(round(ykt_watch / 15.0)))
        ykt_cw_pct = round(min(100.0, (ykt_watch / ykt_target) * rng.uniform(88, 102)), 1)
        ykt_rows.append(
            {
                "学号": sno,
                "姓名": name,
                "班级": cls,
                "已学视频数": ykt_videos,
                "视频总时长(分钟)": ykt_total_course,
                "已观看时长(分钟)": ykt_watch,
                "课件学习进度(%)": f"{ykt_cw_pct}%",  # 模拟真实平台带百分号字符串
                "签到次数": checkin_done,
                "应签到次数": CURRENT_WEEK * 2,
                "课堂测验平均分": quiz_avg,
                "最近学习时间": random_timestamp(rng, *active_range),
            }
        )

        # ---- 头歌 EduCoder 数据（模拟第 29 号学生尚未加入实训/无记录）----
        if sno != "2024010129":
            edu_done = min(edu_total_course, max(1, int(round(edu_target * r_edu))))
            edu_pass = round(edu_done / edu_total_course * 100.0, 1)
            edu_rows.append(
                {
                    "学号/工号": sno,  # 模拟头歌真实导出的异构表头
                    "姓名": name,
                    "实训名称": "人工智能基础与深度学习编程实训",
                    "已完成关卡数": edu_done,
                    "总关卡数": edu_total_course,
                    "实训通过率(%)": f"{edu_pass}%",
                    "实训总得分": edu_score,
                    "代码提交次数": edu_done * rng.randint(2, 5) + rng.randint(0, 6),
                    "最近提交时间": random_timestamp(rng, *active_range),
                }
            )

        # ---- 学习通数据 ----
        cx_done = min(cx_total_course, max(2, int(round(cx_target * r_cx))))
        cx_video = round(cx_done * rng.uniform(4.2, 6.0), 1)
        cx_rows.append(
            {
                "学号": sno,
                "姓名": name,
                "班级": cls,
                "已完成任务点数": cx_done,
                "任务点总数": cx_total_course,
                "视频观看时长(分钟)": cx_video,
                "已交作业数": hw_done,
                "应交作业数": hw_target,
                "作业平均分": hw_avg,
                "讨论发帖数": rng.randint(5, 14) if tier in ("excellent", "normal") else rng.randint(0, 4),
                "签到率(%)": f"{cx_checkin}%",
            }
        )

    # ---- 注入少量贴近真实的“脏数据”以验证清洗脚本 ----
    # 1) 雨课堂：学号前后带空格 + 1 条旧时间重复记录
    ykt_rows[2]["学号"] = f"  {ykt_rows[2]['学号']}  "
    dup_ykt = dict(ykt_rows[6])
    dup_ykt["已观看时长(分钟)"] = max(30.0, round(dup_ykt["已观看时长(分钟)"] - 45.0, 1))
    dup_ykt["最近学习时间"] = "2026-11-01 14:20"  # 更早的旧快照，清洗时应被去重
    ykt_rows.append(dup_ykt)

    # 2) 头歌：1 条浮点后缀学号（模拟 Excel 数字列转字符串常见问题）
    edu_rows[4]["学号/工号"] = f"{edu_rows[4]['学号/工号']}.0"

    # 3) 学习通：1 条带空格学号与姓名
    cx_rows[11]["学号"] = f" {cx_rows[11]['学号']} "
    cx_rows[11]["姓名"] = f" {cx_rows[11]['姓名']}"

    return pd.DataFrame(ykt_rows), pd.DataFrame(edu_rows), pd.DataFrame(cx_rows)


def main() -> None:
    rng = random.Random(SEED)
    data_dir = pathlib.Path(__file__).resolve().parent
    raw_dir = data_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    roster_df = build_roster(rng)
    schedule_df, plan_df = build_schedule_and_plan()
    ykt_df, edu_df, cx_df = generate_platform_datasets(roster_df, plan_df, rng)

    # 1. 导出课表与周进度计划表（含学生花名册）
    plan_path = raw_dir / "course_schedule_and_plan.xlsx"
    with pd.ExcelWriter(plan_path, engine="openpyxl") as writer:
        schedule_df.to_excel(writer, sheet_name="课程与课表", index=False)
        plan_df.to_excel(writer, sheet_name="周进度计划", index=False)
        roster_df.to_excel(writer, sheet_name="学生名单", index=False)

    # 2. 导出三平台原始模拟表
    ykt_path = raw_dir / "yuketang_ai_30.xlsx"
    edu_path = raw_dir / "educoder_ai_30.xlsx"
    cx_path = raw_dir / "chaoxing_ai_30.csv"

    ykt_df.to_excel(ykt_path, sheet_name="雨课堂学习明细", index=False)
    edu_df.to_excel(edu_path, sheet_name="头歌实训统计", index=False)
    cx_df.to_csv(cx_path, index=False, encoding="utf-8-sig")

    print("=== 30 人「人工智能」多平台模拟数据集生成完成 ===")
    print(f"1. 课表与周进度计划 : {plan_path} (花名册 {len(roster_df)} 人, 计划 {len(plan_df)} 周, 基准第 {CURRENT_WEEK} 周)")
    print(f"2. 雨课堂模拟表     : {ykt_path} ({len(ykt_df)} 行，含 1 条旧重复行 + 1 条带空格学号)")
    print(f"3. 头歌模拟表       : {edu_path} ({len(edu_df)} 行，含异构主键「学号/工号」、1 条 .0 后缀、缺失 2024010129)")
    print(f"4. 学习通模拟表     : {cx_path} ({len(cx_df)} 行，UTF-8-SIG，含空格与空作业分样例)")


if __name__ == "__main__":
    main()
