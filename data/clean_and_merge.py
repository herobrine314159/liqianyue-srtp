"""
SRTP 成员 B — 多平台学情数据清洗、按学号合并与班级汇总表导出脚本

核心流程：
1. 读取课表与周进度计划表（获取标准 30 人花名册与当前周三平台目标值）
2. 读取雨课堂 (.xlsx)、头歌 EduCoder (.xlsx)、学习通 (.csv) 三张原始导出表
3. 执行标准化清洗：
   - 统一主键列名为 student_no（适配头歌「学号/工号」等异构表头）
   - 去除学号首尾空格及 Excel 常见的 ".0" 浮点后缀
   - 按最近学习/提交时间去重（保留最新记录）
   - 清洗带 "%" 的百分比字段并转为浮点数值
4. 以花名册为左表按学号 LEFT JOIN 合并三平台数据，保留平台缺失学生并标记缺失原因
5. 计算三平台达成率、加权综合完成率、学情等级与落后原因明细
6. 导出带样式的 Excel 学情报告（data/output/人工智能_班级学情汇总表.xlsx），包含：
   - 班级学情汇总（30 人完整宽表）
   - 落后预警名单（按风险严重程度排序，供教师与大模型督促）
   - 班级统计概览（供前端 ECharts 看板直接参考）
   - 标准进度明细_入库用（长表格式，字段对齐 backend/schema.sql 的 learning_progress 表）

运行方式：
    python data/clean_and_merge.py
    python data/clean_and_merge.py --week 10
"""

from __future__ import annotations

import argparse
import pathlib
import re
from typing import Any

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

COURSE_NAME = "人工智能"

# 加权综合完成率权重
WEIGHT_YKT = 0.35
WEIGHT_EDU = 0.35
WEIGHT_CX = 0.30

# 学情等级排序优先级（数字越小越紧急）
LEVEL_PRIORITY = {
    "严重落后（重点督促）": 1,
    "轻度落后（预警）": 2,
    "正常": 3,
    "优秀": 4,
}


def normalize_student_no(series: pd.Series) -> pd.Series:
    """将学号统一清洗为纯字符串，去除前后空白及末尾 .0。"""
    cleaned = series.astype(str).str.strip()
    cleaned = cleaned.str.replace(r"\.0$", "", regex=True)
    cleaned = cleaned.replace({"": pd.NA, "nan": pd.NA, "None": pd.NA})
    return cleaned


def parse_percent(series: pd.Series) -> pd.Series:
    """去除百分号并转为浮点数。"""
    return pd.to_numeric(
        series.astype(str).str.strip().str.rstrip("%"),
        errors="coerce",
    )


def standardize_id_column(df: pd.DataFrame, candidates: list[str], platform_label: str) -> pd.DataFrame:
    """识别并重命名各平台异构学号列为标准 student_no。"""
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    matched = next((col for col in candidates if col in df.columns), None)
    if matched is None:
        raise ValueError(f"[{platform_label}] 未找到学号列，候选列名：{candidates}，实际列名：{list(df.columns)}")
    if matched != "student_no":
        df = df.rename(columns={matched: "student_no"})
    df["student_no"] = normalize_student_no(df["student_no"])
    return df


def clean_yuketang(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    df = standardize_id_column(raw_df, ["学号", "student_no"], "雨课堂")
    before_rows = len(df)
    df = df.dropna(subset=["student_no"]).copy()

    # 按最近学习时间降序去重，保留最新一条
    if "最近学习时间" in df.columns:
        df["_sort_ts"] = pd.to_datetime(df["最近学习时间"], errors="coerce")
        df = df.sort_values("_sort_ts", ascending=False)
    df = df.drop_duplicates(subset=["student_no"], keep="first")
    dropped_dups = before_rows - len(df)

    out = pd.DataFrame(
        {
            "student_no": df["student_no"],
            "ykt_videos_done": pd.to_numeric(df["已学视频数"], errors="coerce"),
            "ykt_watch_minutes": pd.to_numeric(df["已观看时长(分钟)"], errors="coerce"),
            "ykt_courseware_pct": parse_percent(df["课件学习进度(%)"]),
            "ykt_checkin_done": pd.to_numeric(df["签到次数"], errors="coerce"),
            "ykt_checkin_total": pd.to_numeric(df["应签到次数"], errors="coerce"),
            "ykt_quiz_avg": pd.to_numeric(df["课堂测验平均分"], errors="coerce"),
            "ykt_last_active": df["最近学习时间"].astype(str).str.strip(),
            "has_ykt": True,
        }
    )
    return out, {"raw_rows": before_rows, "clean_rows": len(out), "dropped_dups": dropped_dups}


def clean_educoder(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    df = standardize_id_column(raw_df, ["学号/工号", "学号", "student_no"], "头歌")
    before_rows = len(df)
    df = df.dropna(subset=["student_no"]).copy()

    if "最近提交时间" in df.columns:
        df["_sort_ts"] = pd.to_datetime(df["最近提交时间"], errors="coerce")
        df = df.sort_values("_sort_ts", ascending=False)
    df = df.drop_duplicates(subset=["student_no"], keep="first")
    dropped_dups = before_rows - len(df)

    out = pd.DataFrame(
        {
            "student_no": df["student_no"],
            "edu_levels_done": pd.to_numeric(df["已完成关卡数"], errors="coerce"),
            "edu_levels_total": pd.to_numeric(df["总关卡数"], errors="coerce"),
            "edu_pass_rate": parse_percent(df["实训通过率(%)"]),
            "edu_score": pd.to_numeric(df["实训总得分"], errors="coerce"),
            "edu_submissions": pd.to_numeric(df["代码提交次数"], errors="coerce"),
            "edu_last_submit": df["最近提交时间"].astype(str).str.strip(),
            "has_edu": True,
        }
    )
    return out, {"raw_rows": before_rows, "clean_rows": len(out), "dropped_dups": dropped_dups}


def clean_chaoxing(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    df = standardize_id_column(raw_df, ["学号", "student_no"], "学习通")
    before_rows = len(df)
    df = df.dropna(subset=["student_no"]).copy()
    df = df.drop_duplicates(subset=["student_no"], keep="first")
    dropped_dups = before_rows - len(df)

    out = pd.DataFrame(
        {
            "student_no": df["student_no"],
            "cx_tasks_done": pd.to_numeric(df["已完成任务点数"], errors="coerce"),
            "cx_tasks_total": pd.to_numeric(df["任务点总数"], errors="coerce"),
            "cx_video_minutes": pd.to_numeric(df["视频观看时长(分钟)"], errors="coerce"),
            "cx_hw_done": pd.to_numeric(df["已交作业数"], errors="coerce"),
            "cx_hw_total": pd.to_numeric(df["应交作业数"], errors="coerce"),
            "cx_hw_avg": pd.to_numeric(df["作业平均分"], errors="coerce"),
            "cx_discussions": pd.to_numeric(df["讨论发帖数"], errors="coerce"),
            "cx_checkin_pct": parse_percent(df["签到率(%)"]),
            "has_cx": True,
        }
    )
    return out, {"raw_rows": before_rows, "clean_rows": len(out), "dropped_dups": dropped_dups}


def evaluate_row(row: pd.Series, hw_target: int) -> tuple[str, str, str]:
    """根据字段对照表标准判定学情等级、是否需督促与落后原因明细。"""
    reasons: list[str] = []
    missing_platform = False

    if not row["has_ykt"]:
        reasons.append("缺失雨课堂记录")
        missing_platform = True
    if not row["has_edu"]:
        reasons.append("缺失头歌记录")
        missing_platform = True
    if not row["has_cx"]:
        reasons.append("缺失学习通记录")
        missing_platform = True

    ykt_rate = row["雨课堂达成率(%)"]
    edu_rate = row["头歌达成率(%)"]
    cx_rate = row["学习通达成率(%)"]
    overall = row["综合完成率(%)"]
    hw_missed = max(0, int(hw_target - row["学习通已交作业数"]))
    checkin_rate = row["雨课堂签到率(%)"]

    if row["has_ykt"] and ykt_rate < 70.0:
        reasons.append(f"雨课堂时长不足({ykt_rate:.1f}%)")
    if row["has_edu"] and edu_rate < 70.0:
        reasons.append(f"头歌实验落后({edu_rate:.1f}%)")
    if row["has_cx"] and cx_rate < 70.0:
        reasons.append(f"学习通任务点落后({cx_rate:.1f}%)")
    if hw_missed > 0:
        reasons.append(f"缺交作业({hw_missed}次)")
    if checkin_rate < 80.0:
        reasons.append(f"签到率偏低({checkin_rate:.1f}%)")

    min_platform_rate = min(ykt_rate, edu_rate, cx_rate)

    if overall < 60.0 or min_platform_rate < 50.0 or missing_platform:
        level = "严重落后（重点督促）"
        need_remind = "是（重点督促）"
    elif overall < 80.0 or min_platform_rate < 70.0 or hw_missed >= 2:
        level = "轻度落后（预警）"
        need_remind = "是（常规提醒）"
    elif overall >= 95.0 and min_platform_rate >= 90.0 and hw_missed == 0:
        level = "优秀"
        need_remind = "否"
    else:
        level = "正常"
        need_remind = "否"

    reason_text = "；".join(reasons) if reasons else "各项指标正常"
    return level, need_remind, reason_text


def merge_and_evaluate(
    roster_df: pd.DataFrame,
    ykt_df: pd.DataFrame,
    edu_df: pd.DataFrame,
    cx_df: pd.DataFrame,
    plan_row: pd.Series,
) -> pd.DataFrame:
    roster = roster_df.copy()
    roster.columns = [str(c).strip() for c in roster.columns]
    roster = roster.rename(columns={"学号": "student_no", "姓名": "name", "班级": "class_name"})
    roster["student_no"] = normalize_student_no(roster["student_no"])
    roster["name"] = roster["name"].astype(str).str.strip()

    merged = (
        roster.merge(ykt_df, on="student_no", how="left")
        .merge(edu_df, on="student_no", how="left")
        .merge(cx_df, on="student_no", how="left")
    )

    for flag in ("has_ykt", "has_edu", "has_cx"):
        merged[flag] = merged[flag].fillna(False).astype(bool)

    zero_fill_cols = [
        "ykt_videos_done", "ykt_watch_minutes", "ykt_courseware_pct",
        "ykt_checkin_done", "ykt_quiz_avg",
        "edu_levels_done", "edu_pass_rate", "edu_score", "edu_submissions",
        "cx_tasks_done", "cx_video_minutes", "cx_hw_done", "cx_hw_avg",
        "cx_discussions", "cx_checkin_pct",
    ]
    for col in zero_fill_cols:
        merged[col] = merged[col].fillna(0)

    ykt_target = float(plan_row["雨课堂累计目标时长(分钟)"])
    edu_target = int(plan_row["头歌累计目标关卡数"])
    cx_target = int(plan_row["学习通累计目标任务点数"])
    hw_target = int(plan_row["累计应交作业数"])
    checkin_target = int(plan_row["周次"]) * 2

    merged["ykt_checkin_total"] = merged["ykt_checkin_total"].fillna(checkin_target)

    # 计算三平台目标达成率（封顶 100% 用于综合完成率）
    ykt_rate_capped = (merged["ykt_watch_minutes"] / ykt_target).clip(lower=0, upper=1.0) * 100.0
    edu_rate_capped = (merged["edu_levels_done"] / edu_target).clip(lower=0, upper=1.0) * 100.0
    cx_rate_capped = (merged["cx_tasks_done"] / cx_target).clip(lower=0, upper=1.0) * 100.0

    merged["雨课堂达成率(%)"] = ykt_rate_capped.round(1)
    merged["头歌达成率(%)"] = edu_rate_capped.round(1)
    merged["学习通达成率(%)"] = cx_rate_capped.round(1)
    merged["综合完成率(%)"] = (
        WEIGHT_YKT * ykt_rate_capped
        + WEIGHT_EDU * edu_rate_capped
        + WEIGHT_CX * cx_rate_capped
    ).round(1)
    merged["雨课堂签到率(%)"] = (
        (merged["ykt_checkin_done"] / merged["ykt_checkin_total"].replace(0, checkin_target))
        .clip(lower=0, upper=1.0)
        * 100.0
    ).round(1)
    merged["学习通已交作业数"] = merged["cx_hw_done"].astype(int)

    eval_results = merged.apply(lambda r: evaluate_row(r, hw_target), axis=1)
    merged["学情等级"] = [x[0] for x in eval_results]
    merged["是否需督促"] = [x[1] for x in eval_results]
    merged["落后原因明细"] = [x[2] for x in eval_results]

    summary_df = pd.DataFrame(
        {
            "学号": merged["student_no"],
            "姓名": merged["name"],
            "班级": merged["class_name"],
            "专业": merged["专业"],
            "雨课堂已看时长(分钟)": merged["ykt_watch_minutes"].round(1),
            f"雨课堂目标(分钟)": ykt_target,
            "雨课堂达成率(%)": merged["雨课堂达成率(%)"],
            "雨课堂签到率(%)": merged["雨课堂签到率(%)"],
            "雨课堂测验均分": merged["ykt_quiz_avg"].round(1),
            "头歌已完成关卡": merged["edu_levels_done"].astype(int),
            "头歌目标关卡": edu_target,
            "头歌达成率(%)": merged["头歌达成率(%)"],
            "头歌实训得分": merged["edu_score"].round(1),
            "学习通已完成任务点": merged["cx_tasks_done"].astype(int),
            "学习通目标任务点": cx_target,
            "学习通达成率(%)": merged["学习通达成率(%)"],
            "已交作业/应交": merged["cx_hw_done"].astype(int).astype(str) + "/" + str(hw_target),
            "学习通作业均分": merged["cx_hw_avg"].round(1),
            "综合完成率(%)": merged["综合完成率(%)"],
            "学情等级": merged["学情等级"],
            "是否需督促": merged["是否需督促"],
            "落后原因明细": merged["落后原因明细"],
        }
    )

    summary_df = summary_df.sort_values("学号").reset_index(drop=True)
    return summary_df


def build_alert_df(summary_df: pd.DataFrame) -> pd.DataFrame:
    alert = summary_df[summary_df["是否需督促"].str.startswith("是")].copy()
    alert["_prio"] = alert["学情等级"].map(LEVEL_PRIORITY)
    alert = (
        alert.sort_values(["_prio", "综合完成率(%)", "学号"])
        .drop(columns=["_prio"])
        .reset_index(drop=True)
    )
    cols = [
        "学号", "姓名", "班级",
        "雨课堂达成率(%)", "头歌达成率(%)", "学习通达成率(%)",
        "已交作业/应交", "综合完成率(%)", "学情等级", "是否需督促", "落后原因明细",
    ]
    return alert[cols]


def build_stats_df(summary_df: pd.DataFrame, plan_row: pd.Series) -> pd.DataFrame:
    total = len(summary_df)
    counts = summary_df["学情等级"].value_counts()

    def count_ratio(label: str) -> str:
        c = int(counts.get(label, 0))
        return f"{c} 人 ({c / total * 100:.1f}%)"

    need_remind_cnt = int(summary_df["是否需督促"].str.startswith("是").sum())
    rows = [
        ("课程名称", COURSE_NAME),
        ("教学班级", str(summary_df["班级"].iloc[0])),
        ("统计基准周次", f"第 {int(plan_row['周次'])} 周（{plan_row['教学主题']}）"),
        ("班级总人数", f"{total} 人"),
        ("全班平均综合完成率", f"{summary_df['综合完成率(%)'].mean():.1f}%"),
        ("雨课堂平均达成率", f"{summary_df['雨课堂达成率(%)'].mean():.1f}%（目标 {int(plan_row['雨课堂累计目标时长(分钟)'])} 分钟）"),
        ("头歌平均达成率", f"{summary_df['头歌达成率(%)'].mean():.1f}%（目标 {int(plan_row['头歌累计目标关卡数'])} 关）"),
        ("学习通平均达成率", f"{summary_df['学习通达成率(%)'].mean():.1f}%（目标 {int(plan_row['学习通累计目标任务点数'])} 个任务点）"),
        ("优秀人数及占比", count_ratio("优秀")),
        ("正常人数及占比", count_ratio("正常")),
        ("轻度落后（预警）人数及占比", count_ratio("轻度落后（预警）")),
        ("严重落后（重点督促）人数及占比", count_ratio("严重落后（重点督促）")),
        ("需发送督促提醒总人数", f"{need_remind_cnt} 人 ({need_remind_cnt / total * 100:.1f}%)"),
    ]
    return pd.DataFrame(rows, columns=["统计指标", "统计结果"])


def build_long_progress_df(summary_df: pd.DataFrame, plan_row: pd.Series) -> pd.DataFrame:
    """生成对齐 backend/schema.sql `learning_progress` 表的长表数据，便于直接入库。"""
    ykt_target = float(plan_row["雨课堂累计目标时长(分钟)"])
    edu_target = float(plan_row["头歌累计目标关卡数"])
    cx_target = float(plan_row["学习通累计目标任务点数"])
    hw_target = float(plan_row["累计应交作业数"])

    records: list[dict[str, Any]] = []
    for _, row in summary_df.iterrows():
        sno = row["学号"]
        hw_done = float(str(row["已交作业/应交"]).split("/")[0])
        records.extend(
            [
                {
                    "student_no": sno,
                    "platform": "yuketang",
                    "course": COURSE_NAME,
                    "metric": "watch_minutes",
                    "value": float(row["雨课堂已看时长(分钟)"]),
                    "target": ykt_target,
                },
                {
                    "student_no": sno,
                    "platform": "educoder",
                    "course": COURSE_NAME,
                    "metric": "completed_levels",
                    "value": float(row["头歌已完成关卡"]),
                    "target": edu_target,
                },
                {
                    "student_no": sno,
                    "platform": "chaoxing",
                    "course": COURSE_NAME,
                    "metric": "completed_tasks",
                    "value": float(row["学习通已完成任务点"]),
                    "target": cx_target,
                },
                {
                    "student_no": sno,
                    "platform": "chaoxing",
                    "course": COURSE_NAME,
                    "metric": "homework_submitted",
                    "value": hw_done,
                    "target": hw_target,
                },
            ]
        )
    return pd.DataFrame(records)


def display_width(text: str) -> int:
    """估算包含中文字符的 Excel 列显示宽度。"""
    width = 0
    for ch in text:
        width += 2 if re.match(r"[\u4e00-\u9fff（）【】：；，。、]", ch) else 1
    return width


def style_excel(path: pathlib.Path) -> None:
    wb = load_workbook(path)
    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(name="Microsoft YaHei", size=10, bold=True, color="FFFFFF")
    body_font = Font(name="Microsoft YaHei", size=10, color="1F2328")
    thin_side = Side(style="thin", color="D0D7DE")
    border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

    level_styles = {
        "优秀": (PatternFill(start_color="E8F5E9", end_color="E8F5E9", fill_type="solid"), Font(name="Microsoft YaHei", size=10, bold=True, color="1B5E20")),
        "正常": (PatternFill(start_color="E3F2FD", end_color="E3F2FD", fill_type="solid"), Font(name="Microsoft YaHei", size=10, bold=True, color="0D47A1")),
        "轻度落后（预警）": (PatternFill(start_color="FFF8E1", end_color="FFF8E1", fill_type="solid"), Font(name="Microsoft YaHei", size=10, bold=True, color="B26A00")),
        "严重落后（重点督促）": (PatternFill(start_color="FFEBEE", end_color="FFEBEE", fill_type="solid"), Font(name="Microsoft YaHei", size=10, bold=True, color="B71C1C")),
    }

    for ws in wb.worksheets:
        ws.freeze_panes = "A2"
        max_row = ws.max_row
        max_col = ws.max_column
        ws.auto_filter.ref = f"A1:{get_column_letter(max_col)}{max_row}"

        # 表头样式
        ws.row_dimensions[1].height = 24
        for col_idx in range(1, max_col + 1):
            cell = ws.cell(row=1, column=col_idx)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = border

        # 正文样式 + 落后等级高亮
        for row_idx in range(2, max_row + 1):
            ws.row_dimensions[row_idx].height = 20
            for col_idx in range(1, max_col + 1):
                cell = ws.cell(row=row_idx, column=col_idx)
                cell.font = body_font
                cell.border = border
                val_str = "" if cell.value is None else str(cell.value)
                if val_str in level_styles:
                    fill, font = level_styles[val_str]
                    cell.fill = fill
                    cell.font = font
                    cell.alignment = Alignment(horizontal="center", vertical="center")
                elif isinstance(cell.value, (int, float)):
                    cell.alignment = Alignment(horizontal="right", vertical="center")
                else:
                    align_h = "left" if col_idx == max_col and ws.title in ("班级学情汇总", "落后预警名单", "班级统计概览") else "center"
                    cell.alignment = Alignment(horizontal=align_h, vertical="center")

        # 自动列宽
        for col_idx in range(1, max_col + 1):
            col_letter = get_column_letter(col_idx)
            max_w = 0
            for row_idx in range(1, max_row + 1):
                val = ws.cell(row=row_idx, column=col_idx).value
                text = "" if val is None else str(val)
                max_w = max(max_w, display_width(text))
            ws.column_dimensions[col_letter].width = min(max(max_w + 4, 10), 46)

    wb.save(path)


def main() -> None:
    data_dir = pathlib.Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description="三平台学情数据清洗合并与班级汇总表导出")
    parser.add_argument("--raw-dir", type=pathlib.Path, default=data_dir / "raw", help="原始模拟数据目录")
    parser.add_argument(
        "--output",
        type=pathlib.Path,
        default=data_dir / "output" / "人工智能_班级学情汇总表.xlsx",
        help="导出的班级学情汇总 Excel 路径",
    )
    parser.add_argument("--week", type=int, default=None, help="可选：手动指定统计基准周次（默认读取课表中的当前统计周次）")
    args = parser.parse_args()

    plan_path = args.raw_dir / "course_schedule_and_plan.xlsx"
    ykt_path = args.raw_dir / "yuketang_ai_30.xlsx"
    edu_path = args.raw_dir / "educoder_ai_30.xlsx"
    cx_path = args.raw_dir / "chaoxing_ai_30.csv"

    schedule_df = pd.read_excel(plan_path, sheet_name="课程与课表")
    plan_df = pd.read_excel(plan_path, sheet_name="周进度计划")
    roster_df = pd.read_excel(plan_path, sheet_name="学生名单", dtype={"学号": str})

    target_week = args.week if args.week is not None else int(schedule_df["当前统计周次"].iloc[0])
    plan_matches = plan_df.loc[plan_df["周次"] == target_week]
    if plan_matches.empty:
        raise ValueError(f"周进度计划表中不存在第 {target_week} 周的目标配置")
    plan_row = plan_matches.iloc[0]

    # 读取并清洗三平台数据
    ykt_clean, ykt_log = clean_yuketang(pd.read_excel(ykt_path, dtype=str))
    edu_clean, edu_log = clean_educoder(pd.read_excel(edu_path, dtype=str))
    cx_clean, cx_log = clean_chaoxing(pd.read_csv(cx_path, dtype=str, encoding="utf-8-sig"))

    # 按学号合并并评估学情
    summary_df = merge_and_evaluate(roster_df, ykt_clean, edu_clean, cx_clean, plan_row)
    alert_df = build_alert_df(summary_df)
    stats_df = build_stats_df(summary_df, plan_row)
    long_df = build_long_progress_df(summary_df, plan_row)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(args.output, engine="openpyxl") as writer:
        summary_df.to_excel(writer, sheet_name="班级学情汇总", index=False)
        alert_df.to_excel(writer, sheet_name="落后预警名单", index=False)
        stats_df.to_excel(writer, sheet_name="班级统计概览", index=False)
        long_df.to_excel(writer, sheet_name="标准进度明细_入库用", index=False)

    style_excel(args.output)

    print("=== 多平台数据清洗与合并完成 ===")
    print(f"基准周次 : 第 {target_week} 周（{plan_row['教学主题']}）")
    print(f"雨课堂   : 原始 {ykt_log['raw_rows']} 行 -> 清洗后 {ykt_log['clean_rows']} 行（去重 {ykt_log['dropped_dups']} 行）")
    print(f"头歌     : 原始 {edu_log['raw_rows']} 行 -> 清洗后 {edu_log['clean_rows']} 行（去重 {edu_log['dropped_dups']} 行，缺失 {len(roster_df) - edu_log['clean_rows']} 人）")
    print(f"学习通   : 原始 {cx_log['raw_rows']} 行 -> 清洗后 {cx_log['clean_rows']} 行（去重 {cx_log['dropped_dups']} 行）")
    print("\n--- 班级学情分布 ---")
    for _, row in stats_df.iloc[4:].iterrows():
        print(f"  {row['统计指标']}: {row['统计结果']}")
    print(f"\n导出文件 : {args.output}")


if __name__ == "__main__":
    main()
