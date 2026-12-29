"""大模型个性化督促文案链路验证（成员 A 两周交付物）。

链路：模拟学生三平台进度 -> 计算落后项 -> 拼 prompt -> 调大模型 -> 输出督促文案。
用法：
    GEMINI_API_KEY=你的key python3 llm_reminder_demo.py
没有 key 时自动退回模板文案，方便组员先跑通流程；正式演示请带 key。
"""
import json
import os
import urllib.request

# 模拟数据：某学生「人工智能」课第 9 周进度（雨课堂/头歌/学习通）
STUDENT = {
    "name": "示例学生",
    "course": "人工智能",
    "week": 9,
    "platforms": [
        {"platform": "雨课堂", "metric": "视频学习时长", "done": 6.5, "target": 12, "unit": "学时"},
        {"platform": "头歌", "metric": "实验完成数", "done": 3, "target": 8, "unit": "个"},
        {"platform": "学习通", "metric": "章节测验", "done": 5, "target": 6, "unit": "次"},
    ],
}


def lagging_items(student):
    """落后判定：完成率低于 80% 的平台项，按完成率从低到高排序。"""
    items = []
    for p in student["platforms"]:
        rate = p["done"] / p["target"]
        if rate < 0.8:
            items.append({**p, "rate": rate, "gap": p["target"] - p["done"]})
    return sorted(items, key=lambda x: x["rate"])


def build_prompt(student, lagging):
    lines = [
        f"- {i['platform']}「{i['metric']}」：已完成 {i['done']}{i['unit']} / "
        f"目标 {i['target']}{i['unit']}（{i['rate']:.0%}，还差 {i['gap']:g}{i['unit']}）"
        for i in lagging
    ]
    return (
        f"你是学习提醒助手。学生正在修「{student['course']}」课，当前第 {student['week']} 周，"
        f"以下进度落后于计划：\n" + "\n".join(lines) + "\n"
        "请写一条 80 字以内的督促提醒：语气友好不说教，点明最落后的一项，"
        "给出本周可执行的小目标（拆到每天），不要编造上面没有的数据。"
    )


def call_gemini(prompt, api_key):
    url = ("https://generativelanguage.googleapis.com/v1beta/models/"
           "gemini-2.5-flash:generateContent")
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode()
    req = urllib.request.Request(
        url, data=body,
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key})
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.load(resp)
    return data["candidates"][0]["content"]["parts"][0]["text"].strip()


def template_reminder(student, lagging):
    worst = lagging[0]
    return (f"提醒：你的{worst['platform']}「{worst['metric']}」只完成 {worst['rate']:.0%}，"
            f"还差 {worst['gap']:g}{worst['unit']}，本周先补上这一项吧。")


if __name__ == "__main__":
    lagging = lagging_items(STUDENT)
    prompt = build_prompt(STUDENT, lagging)
    print("=== 输入：落后判定结果 ===")
    for i in lagging:
        print(f"{i['platform']} {i['metric']}：{i['done']}/{i['target']}{i['unit']}（{i['rate']:.0%}）")
    print("\n=== 输出：个性化督促文案 ===")
    key = os.environ.get("GEMINI_API_KEY", "")
    if key:
        try:
            print(call_gemini(prompt, key))
        except Exception as e:  # 网络/额度问题时不让演示中断
            print(f"（大模型调用失败：{e}，退回模板文案）")
            print(template_reminder(STUDENT, lagging))
    else:
        print("（未设置 GEMINI_API_KEY，使用模板文案）")
        print(template_reminder(STUDENT, lagging))
