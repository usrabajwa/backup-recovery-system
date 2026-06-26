"""
monitor.py
-----------
Backup Monitoring requirements:
- Track backup status
- Record backup timestamps
- Monitor backup success or failure
- Display backup history
"""

import database
from backup_manager import format_size


def get_backup_history():
    """Returns all backups formatted as simple rows for display."""
    backups = database.get_all_backups()
    history = []
    for b in backups:
        history.append({
            "backup_id": b["backup_id"],
            "date": b["backup_date"],
            "type": b["backup_type"],
            "status": b["status"],
            "size": format_size(b["size_bytes"] or 0),
            "source": b["source"]
        })
    return history


def get_latest_status():
    """Quick dashboard view: status of the most recent backup."""
    backups = database.get_all_backups()
    if not backups:
        return None
    latest = backups[0]
    return {
        "backup_id": latest["backup_id"],
        "date": latest["backup_date"],
        "status": latest["status"],
        "size": format_size(latest["size_bytes"] or 0)
    }


def get_success_failure_counts():
    backups = database.get_all_backups()
    counts = {"SUCCESS": 0, "FAILED": 0, "PARTIAL": 0}
    for b in backups:
        counts[b["status"]] = counts.get(b["status"], 0) + 1
    return counts