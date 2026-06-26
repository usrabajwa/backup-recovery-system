# System Architecture Overview

## High-Level Flow┌─────────────────┐
             │     main.py      │   (CLI Menu / Interface)
             └────────┬─────────┘
                      │## Component Responsibilities

| Module | Responsibility |
|---|---|
| `main.py` | CLI menu, user input, calls every other module |
| `config.py` | Reads/writes `config.json` (sources, destination, schedule) |
| `database.py` | SQLite schema + all CRUD for backups/recovery/logs |
| `backup_manager.py` | Copies sources into a new versioned folder, computes size + SHA-256 checksum, records metadata |
| `recovery_manager.py` | Lists backups, verifies checksum before restore, copies files back |
| `monitor.py` | Read-only views over `database.py` for status/history |
| `reports.py` | Aggregates DB + disk data into summary/storage/recovery/stat reports |
| `scheduler.py` | Blocking loop that triggers `backup_manager.create_backup()` on a timer |
| `logger_setup.py` | One shared logger config used by all modules |

## Data Model (SQLite)

**backups**
`backup_id (PK) | backup_date | source | destination | size_bytes | status | checksum | backup_type`

**recovery**
`recovery_id (PK) | backup_id (FK) | recovery_date | restored_files | recovery_status | recovery_path`

**system_logs**
`log_id (PK) | timestamp | event_type | message`

## Design Decisions

- **Versioning** is implemented as one folder per backup
  (`data/backups/BKP-<timestamp>/`), so every version is independently
  restorable and nothing is overwritten.
- **Integrity verification** uses a SHA-256 hash over all files in a
  backup folder, computed once at backup time and recomputed at
  restore time — this satisfies "verify backup integrity before
  restoration" without needing any third-party library.
- **No external dependencies**: scheduling, hashing, file ops, and the
  CLI all use only the Python standard library, which keeps setup and
  deployment trivial (`python main.py`, nothing to `pip install`).
- **Modular split**: each file maps 1:1 to a section of the task's
  requirements doc (Backup Management → `backup_manager.py`, Recovery
  Management → `recovery_manager.py`, etc.) so the code structure
  mirrors the spec directly.