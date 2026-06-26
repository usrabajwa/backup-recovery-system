"""
recovery_manager.py
---------------------
Handles Recovery Management requirements:
- Restore files from previous backups
- Restore specific backup versions
- Preview available backups
- Verify backup integrity before restoration
"""

import os
import shutil
from datetime import datetime

import database
from backup_manager import compute_checksum, format_size
from logger_setup import get_logger

logger = get_logger("RecoveryManager")


def generate_recovery_id():
    return "REC-" + datetime.now().strftime("%Y%m%d%H%M%S")


def preview_backups():
    """
    Returns a list of available backups with key info, so the user can
    pick which one to restore before actually doing it.
    """
    backups = database.get_all_backups()
    preview = []
    for b in backups:
        preview.append({
            "backup_id": b["backup_id"],
            "date": b["backup_date"],
            "status": b["status"],
            "size": format_size(b["size_bytes"] or 0),
            "type": b["backup_type"],
            "source": b["source"]
        })
    return preview


def verify_integrity(backup_id):
    """
    Recomputes the checksum of the stored backup folder and compares it
    against the checksum stored at backup time.
    """
    backup = database.get_backup_by_id(backup_id)
    if not backup:
        return False, "Backup ID not found."

    if not os.path.exists(backup["destination"]):
        return False, "Backup folder is missing from disk."

    current_checksum = compute_checksum(backup["destination"])
    stored_checksum = backup["checksum"]

    if current_checksum == stored_checksum:
        return True, "Integrity verified. Backup is intact."
    else:
        return False, "Integrity check FAILED. Backup data may be corrupted or modified."


def restore_backup(backup_id, restore_to):
    """
    Restores a specific backup version to the given target directory,
    after verifying integrity. Logs the recovery event either way.
    """
    backup = database.get_backup_by_id(backup_id)

    if not backup:
        msg = f"Restore failed: backup ID {backup_id} not found."
        logger.error(msg)
        database.insert_log(datetime.now().isoformat(), "ERROR", msg)
        return {"status": "FAILED", "message": msg}

    is_valid, integrity_msg = verify_integrity(backup_id)
    logger.info(f"Integrity check for {backup_id}: {integrity_msg}")

    if not is_valid:
        recovery_id = generate_recovery_id()
        database.insert_recovery(
            recovery_id=recovery_id,
            backup_id=backup_id,
            recovery_date=datetime.now().isoformat(),
            restored_files="",
            recovery_status="FAILED",
            recovery_path=restore_to
        )
        database.insert_log(datetime.now().isoformat(), "RECOVERY",
                             f"Recovery {recovery_id} aborted - {integrity_msg}")
        return {"status": "FAILED", "message": integrity_msg}

    os.makedirs(restore_to, exist_ok=True)
    restored_files = []
    failed = False

    try:
        for item in os.listdir(backup["destination"]):
            src_item = os.path.join(backup["destination"], item)
            dst_item = os.path.join(restore_to, item)

            if os.path.isdir(src_item):
                if os.path.exists(dst_item):
                    shutil.rmtree(dst_item)
                shutil.copytree(src_item, dst_item)
            else:
                shutil.copy2(src_item, dst_item)

            restored_files.append(item)
    except Exception as e:
        failed = True
        logger.error(f"Error during restore of {backup_id}: {e}")

    recovery_id = generate_recovery_id()
    status = "FAILED" if failed else "SUCCESS"

    database.insert_recovery(
        recovery_id=recovery_id,
        backup_id=backup_id,
        recovery_date=datetime.now().isoformat(),
        restored_files=";".join(restored_files),
        recovery_status=status,
        recovery_path=restore_to
    )

    log_msg = f"Recovery {recovery_id} from backup {backup_id} -> {status}"
    logger.info(log_msg)
    database.insert_log(datetime.now().isoformat(), "RECOVERY", log_msg)

    return {
        "recovery_id": recovery_id,
        "status": status,
        "restored_files": restored_files,
        "restore_path": restore_to
    }