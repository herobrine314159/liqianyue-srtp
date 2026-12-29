# 多平台模拟数据集与学情清洗合并模块（成员 B）

本目录存放 **成员 B** 面向「人工智能」单门课的阶段交付成果：三平台字段标准、30 人模拟数据集生成脚本、Pandas 数据清洗合并与班级学情汇总表导出脚本。

## 目录结构

```text
data/
├── 三平台字段对照表.md                  # 雨课堂/头歌/学习通字段标准、清洗规则、落后判定与后端表映射
├── requirements.txt                    # Python 依赖（pandas, openpyxl）
├── generate_mock_data.py               # 30 人「人工智能」多平台模拟数据生成脚本
├── clean_and_merge.py                  # Pandas 清洗、按学号合并与班级汇总表导出脚本
├── raw/                                # 原始模拟数据集（由 generate_mock_data.py 生成）
│   ├── course_schedule_and_plan.xlsx   # 课程与课表 + 16 周进度计划 + 30 人标准花名册
│   ├── yuketang_ai_30.xlsx             # 雨课堂模拟导出表（含脏数据测试样例）
│   ├── educoder_ai_30.xlsx             # 头歌 EduCoder 模拟导出表（含异构表头与缺失样例）
│   └── chaoxing_ai_30.csv              # 学习通模拟导出表（UTF-8-SIG 编码）
└── output/                             # 清洗合并产物（由 clean_and_merge.py 生成）
    └── 人工智能_班级学情汇总表.xlsx      # 含 4 张工作表的班级学情报告样例
```

## 环境安装与运行步骤

```bash
# 1. 安装依赖
pip install -r data/requirements.txt

# 2. 生成 30 人「人工智能」多平台模拟数据集
python data/generate_mock_data.py

# 3. 执行 Pandas 清洗合并，导出班级学情汇总表 Excel
python data/clean_and_merge.py
```

如需按其他周次的目标重新计算达成率与落后名单，可传入 `--week` 参数（1~16）：

```bash
python data/clean_and_merge.py --week 8
```

## 导出 Excel 说明（`data/output/人工智能_班级学情汇总表.xlsx`）

| 工作表 | 内容说明 | 主要对接成员 |
|---|---|---|
| `班级学情汇总` | 30 名学生三平台指标明细、达成率、加权综合完成率、学情等级与落后原因明细 | 全体成员 / 教师端导出样例 |
| `落后预警名单` | 筛选出「严重落后（重点督促）」与「轻度落后（预警）」学生并按紧急程度排序 | 成员 A（大模型个性化督促文案） |
| `班级统计概览` | 班级整体平均完成率、各平台均值、各等级人数及占比 | 成员 C（教师端 ECharts 可视化看板） |
| `标准进度明细_入库用` | 长表格式（`student_no, platform, course, metric, value, target`），与 `backend/schema.sql` 的 `learning_progress` 表对齐 | 成员 A（SQLite 数据入库） |

## 模拟数据中的清洗验证设计

为了验证清洗脚本在真实教务导出表格上的鲁棒性，`generate_mock_data.py` 刻意注入了 4 类常见“脏数据”：

1. **学号前后空格**：雨课堂（`2024010103`）与学习通（`2024010112`）包含多余空白字符；
2. **Excel 浮点后缀**：头歌中 `2024010105` 为 `2024010105.0`，且学号列名为异构表头 `学号/工号`；
3. **同人重复快照**：雨课堂中 `2024010107` 含一条较早时间的重复记录，清洗脚本按 `最近学习时间` 保留最新行；
4. **单平台缺失记录**：头歌中缺少 `2024010129`（模拟未加入实训的学生），通过以花名册为主表的 `LEFT JOIN` 完整保留并标记为「严重落后（重点督促）」。
