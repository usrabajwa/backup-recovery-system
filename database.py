"""
database.py
------------
SQLite database layer. Stores backup metadata, recovery records,
and system logs (Core Functionalities section of the task doc).
"""

import sqlite3
import os

DB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
DB_FILE = os.path.join(DB_DIR, "metadata.db")

os.makedirs(DB_DIR, exist_ok=True)


def get_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they don't already exist."""
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS backups (
            backup_id TEXT PRIMARY KEY,
            backup_date TEXT NOT NULL,
            source TEXT NOT NULL,
            destination TEXT NOT NULL,
            size_bytes INTEGER,
            status TEXT,
            checksum TEXT,
            backup_type TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS recovery (
            recovery_id TEXT PRIMARY KEY,
            backup_id TEXT NOT NULL,
            recovery_date TEXT NOT NULL,
            restored_files TEXT,
            recovery_status TEXT,
            recovery_path TEXT,
            FOREIGN KEY (backup_id) REFERENCES backups (backup_id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS system_logs (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            event_type TEXT NOT NULL,
            message TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


# ---------------- Backups ----------------

def insert_backup(backup_id, backup_date, source, destination,
                   size_bytes, status, checksum, backup_type):
    conn = get_connection()
    conn.execute(
        """INSERT INTO backups
           (backup_id, backup_date, source, destination, size_bytes, status, checksum, backup_type)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (backup_id, backup_date, source, destination, size_bytes, status, checksum, backup_type)
    )
    conn.commit()
    conn.close()


def get_all_backups():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM backups ORDER BY backup_date DESC").fetchall()
    conn.close()
    return rows


def get_backup_by_id(backup_id):
    conn = get_connection()
    row = conn.execute("SELECT * FROM backups WHERE backup_id = ?", (backup_id,)).fetchone()
    conn.close()
    return row


# ---------------- Recovery ----------------

def insert_recovery(recovery_id, backup_id, recovery_date,
                     restored_files, recovery_status, recovery_path):
    conn = get_connection()
    conn.execute(
        """INSERT INTO recovery
           (recovery_id, backup_id, recovery_date, restored_files, recovery_status, recovery_path)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (recovery_id, backup_id, recovery_date, restored_files, recovery_status, recovery_path)
    )
    conn.commit()
    conn.close()


def get_all_recoveries():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM recovery ORDER BY recovery_date DESC").fetchall()
    conn.close()
    return rows


# ---------------- System Logs ----------------

def insert_log(timestamp, event_type, message):
    conn = get_connection()
    conn.execute(
        "INSERT INTO system_logs (timestamp, event_type, message) VALUES (?, ?, ?)",
        (timestamp, event_type, message)
    )
    conn.commit()
    conn.close()


def get_all_logs(limit=100):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM system_logs ORDER BY log_id DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return rows