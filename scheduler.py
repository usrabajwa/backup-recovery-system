"""
scheduler.py
-------------
Handles scheduled (automated) backups, based on settings stored in
config.json (interval: daily/hourly, time: HH:MM for daily).

No external dependency is used so this works with plain Python
standard library only.
"""

import time
from datetime import datetime, timedelta

import config
import database
from backup_manager import create_backup
from logger_setup import get_logger

logger = get_logger("Scheduler")


def _next_daily_run(time_str):
    now = datetime.now()
    hour, minute = map(int, time_str.split(":"))
    next_run = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if next_run <= now:
        next_run += timedelta(days=1)
    return next_run


def run_scheduler():
    """
    Blocking loop that checks config every minute and triggers a
    scheduled backup at the configured interval. Press Ctrl+C to stop.
    """
    print("Scheduler started. Press Ctrl+C to stop.\n")
    logger.info("Scheduler started.")
    database.insert_log(datetime.now().isoformat(), "USER_ACTION", "Scheduler started")

    try:
        while True:
            cfg = config.load_config()
            sched = cfg.get("schedule", {})

            if not sched.get("enabled"):
                print("Scheduling is disabled in config. Stopping scheduler.")
                break

            interval = sched.get("interval", "daily")

            if interval == "hourly":
                logger.info("Hourly scheduled backup triggered.")
                create_backup(backup_type="SCHEDULED")
                time.sleep(3600)

            else:  # daily
                next_run = _next_daily_run(sched.get("time", "02:00"))
                wait_seconds = (next_run - datetime.now()).total_seconds()
                print(f"Next scheduled backup at: {next_run.strftime('%Y-%m-%d %H:%M:%S')}")
                time.sleep(max(wait_seconds, 1))

                cfg = config.load_config()
                if cfg.get("schedule", {}).get("enabled"):
                    logger.info("Daily scheduled backup triggered.")
                    create_backup(backup_type="SCHEDULED")

    except KeyboardInterrupt:
        print("\nScheduler stopped by user.")
        logger.info("Scheduler stopped by user.")
        database.insert_log(datetime.now().isoformat(), "USER_ACTION", "Scheduler stopped by user")