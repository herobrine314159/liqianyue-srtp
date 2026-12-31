#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""APScheduler 学习提醒最小演示。

运行：
    python apscheduler_demo.py

演示两种触发方式：
1. 指定时间点（date 触发器）：6 秒后提醒一次；
2. 固定间隔（interval 触发器）：从第 1 秒起每 2 秒提醒一次，共 4 次；
最后在 10 秒时自动关闭调度器。

真实项目里，把 remind() 里的 logger.info(...) 换成系统弹窗、企业微信/钉钉机器人或邮件发送即可。
"""

import logging
import sys
from datetime import datetime, timedelta

from apscheduler.schedulers.blocking import BlockingScheduler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger("study-reminder")


def remind(kind: str, job_id: str) -> None:
    """到点后执行的动作：这里只打印日志，接入时可替换为真正的通知。"""
    logger.info("【%s】人工智能课即将开始！（job=%s）", kind, job_id)


def main() -> None:
    scheduler = BlockingScheduler(timezone="Asia/Shanghai")
    now = datetime.now()

    # ① 指定时间点：6 秒后只触发一次
    scheduler.add_job(
        remind,
        trigger="date",
        run_date=now + timedelta(seconds=6),
        args=["指定时间点", "once"],
        id="once",
    )

    # ② 固定间隔：从第 1 秒开始，每 2 秒一次，共 4 次（1/3/5/7 秒）
    scheduler.add_job(
        remind,
        trigger="interval",
        seconds=2,
        start_date=now + timedelta(seconds=1),
        end_date=now + timedelta(seconds=8),
        args=["固定间隔", "every_2s"],
        id="every_2s",
        max_instances=1,
        coalesce=True,
    )

    def stop_demo() -> None:
        logger.info("演示结束，关闭调度器。")
        scheduler.shutdown(wait=False)

    # 10 秒后自动停止，便于命令行演示，不会一直运行
    scheduler.add_job(stop_demo, trigger="date",
                      run_date=now + timedelta(seconds=10), id="stop")

    logger.info("调度器启动：6 秒后单次提醒；第 1 秒起每 2 秒一次，共 4 次。")
    scheduler.start()


if __name__ == "__main__":
    main()
