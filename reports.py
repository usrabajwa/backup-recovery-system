"""
reports.py
-----------
Reporting requirements:
- Backup summary reports
- Storage utilization reports
- Recovery activity logs
- Backup success/failure statistics
"""

import os
from datetime import datetime

import database
from backup_manager import format_size
import config


def backup_summary_report():
    backups = database.get_all_backups()
    total = len(backups)
    success = sum(1 for b in backups if b["status"] == "SUCCESS")
    partial = sum(1 for b in backups if b["status"] == "PARTIAL")
    failed = sum(1 for b in backups if b["status"] == "FAILED")
    total_size = sum(b["size_bytes"] or 0 for b in backups)

    return {
        "total_backups": total,
        "success": success,
        "partial": partial,
        "failed": failed,
        "total_size": format_size(total_size)
    }


def storage_utilization_report():
    """
    Reports how much disk space the backup destination is currently
    using, plus a breakdown per backup version.
    """
    cfg = config.load_config()
    destination_root = cfg.get("destination")

    breakdown = []
    total_size = 0

    if os.path.exists(destination_root):
        for entry in os.listdir(destination_root):
            full_path = os.path.join(destination_root, entry)
            if os.path.isdir(full_path):
                size = sum(
                    os.path.getsize(os.path.join(root, f))
                    for root, _, files in os.walk(full_path)
                    for f in files
                )
                breakdown.append({"backup_id": entry, "size": format_size(size)})
                total_size += size

    return {
        "destination": destination_root,
        "total_used": format_size(total_size),
        "per_backup": breakdown
    }


def recovery_activity_report():
    recoveries = database.get_all_recoveries()
    activity = []
    for r in recoveries:
        activity.append({
            "recovery_id": r["recovery_id"],
            "backup_id": r["backup_id"],
            "date": r["recovery_date"],
            "status": r["recovery_status"],
            "restore_path": r["recovery_path"]
        })
    return activity


def success_failure_statistics():
    backups = database.get_all_backups()
    recoveries = database.get_all_recoveries()

    backup_stats = {"SUCCESS": 0, "PARTIAL": 0, "FAILED": 0}
    for b in backups:
        backup_stats[b["status"]] = backup_stats.get(b["status"], 0) + 1

    recovery_stats = {"SUCCESS": 0, "FAILED": 0}
    for r in recoveries:
        recovery_stats[r["recovery_status"]] = recovery_stats.get(r["recovery_status"], 0) + 1

    return {"backups": backup_stats, "recoveries": recovery_stats}