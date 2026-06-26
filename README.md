# Automated Data Backup & Recovery Management System

**Teyzix Core Internship — Task ID: PY-2 (June Batch)**

A Python CLI-based system that automates file/folder backups, tracks
backup versions and health, and restores data on demand — with
integrity verification before every restore.

## Features

**Backup Management**
- Manual backups (on-demand from CLI)
- Scheduled backups (daily or hourly, configurable)
- Backs up files and folders
- Maintains backup versions (each backup = its own timestamped folder)
- Stores backup metadata in SQLite (`data/metadata.db`)

**Backup Monitoring**
- Tracks status of every backup (SUCCESS / PARTIAL / FAILED)
- Records timestamps for every backup
- Displays full backup history
- Live status dashboard (latest backup + success/failure totals)

**Recovery Management**
- Preview all available backups before restoring
- Restore a specific backup version to any target folder
- Verifies backup integrity (SHA-256 checksum) before restoring

**Reporting**
- Backup summary report
- Storage utilization report (per backup + total)
- Recovery activity log
- Success/failure statistics

**General**
- Modular code (one responsibility per file)
- Centralized error handling + logging (`logs/system.log`)
- JSON-based configuration (`config.json`)
- No third-party dependencies — pure Python standard library

## Project Structure