"""
backup_manager.py
-------------------
Handles creation of backups (manual + scheduled), copying files/folders,
maintaining versions (timestamped folders), computing size + checksum,
and storing metadata in the database.
"""

import os
import shutil
import hashlib
from datetime import datetime

import config
import database
from logger_setup import get_logger

logger = get_logger("BackupManager")


def generate_backup_id():
    return "BKP-" + datetime.now().strftime("%Y%m%d%H%M%S")


def get_path_size(path):
    """Return total size in bytes of a file or folder."""
    if os.path.isfile(path):
        return os.path.getsize(path)

    total = 0
    for root, _, files in os.walk(path):
        for f in files:
            fp = os.path.join(root, f)
            if os.path.exists(fp):
                total += os.path.getsize(fp)
    return total


def compute_checksum(path):
    """
    Compute a combined SHA-256 checksum representing the contents of a
    file or an entire folder tree. Used later to verify backup integrity
    before restoration.
    """
    sha = hashlib.sha256()

    if os.path.isfile(path):
        files = [path]
    else:
        files = []
        for root, _, filenames in os.walk(path):
            for f in sorted(filenames):
                files.append(os.path.join(root, f))
        files.sort()

    for filepath in files:
        try:
            with open(filepath, "rb") as f:
                while True:
                    chunk = f.read(8192)
                    if not chunk:
                        break
                    sha.update(chunk)
        except (FileNotFoundError, PermissionError) as e:
            logger.warning(f"Could not read {filepath} while computing checksum: {e}")

    return sha.hexdigest()


def format_size(size_bytes):
    """Human readable size for display purposes."""
    for unit in ["B", "KB", "MB", "GB"]:
        if size_bytes < 1024:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.2f} TB"


def create_backup(backup_type="MANUAL"):
    """
    Creates a new backup of all configured source paths into a new
    timestamped version folder under the destination root.
    Returns a dict with the result.
    """
    cfg = config.load_config()
    sources = cfg.get("sources", [])
    destination_root = cfg.get("destination")

    if not sources:
        msg = "No source paths configured. Add a source before creating a backup."
        logger.error(msg)
        database.insert_log(datetime.now().isoformat(), "ERROR", msg)
        return {"status": "FAILED", "message": msg}

    backup_id = generate_backup_id()
    backup_date = datetime.now().isoformat()
    version_folder = os.path.join(destination_root, backup_id)

    os.makedirs(version_folder, exist_ok=True)

    copied_sources = []
    failed_sources = []

    for src in sources:
        if not os.path.exists(src):
            failed_sources.append(src)
            logger.warning(f"Source path not found, skipped: {src}")
            continue

        target_name = os.path.basename(os.path.normpath(src))
        target_path = os.path.join(version_folder, target_name)

        try:
            if os.path.isdir(src):
                shutil.copytree(src, target_path)
            else:
                shutil.copy2(src, target_path)
            copied_sources.append(src)
        except Exception as e:
            failed_sources.append(src)
            logger.error(f"Failed to copy {src}: {e}")

    if not copied_sources:
        status = "FAILED"
        size_bytes = 0
        checksum = ""
    else:
        status = "SUCCESS" if not failed_sources else "PARTIAL"
        size_bytes = get_path_size(version_folder)
        checksum = compute_checksum(version_folder)

    database.insert_backup(
        backup_id=backup_id,
        backup_date=backup_date,
        source=";".join(sources),
        destination=version_folder,
        size_bytes=size_bytes,
        status=status,
        checksum=checksum,
        backup_type=backup_type
    )

    log_msg = (f"Backup {backup_id} completed with status {status}. "
               f"Copied: {len(copied_sources)}, Failed: {len(failed_sources)}")
    logger.info(log_msg)
    database.insert_log(datetime.now().isoformat(), "BACKUP", log_msg)

    return {
        "backup_id": backup_id,
        "status": status,
        "size": format_size(size_bytes),
        "copied": copied_sources,
        "failed": failed_sources,
        "path": version_folder
    }