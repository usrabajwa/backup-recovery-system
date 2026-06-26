"""
main.py
--------
CLI entry point for the Automated Data Backup & Recovery Management
System. Ties together config, backup_manager, recovery_manager,
monitor, reports and scheduler.
"""

import os
from datetime import datetime

import config
import database
import backup_manager
import recovery_manager
import monitor
import reports
import scheduler
from logger_setup import get_logger

logger = get_logger("MainCLI")


def pause():
    input("\nPress Enter to continue...")


def print_header(title):
    print("\n" + "=" * 50)
    print(title)
    print("=" * 50)


# ---------------- Configuration ----------------

def menu_configure():
    while True:
        cfg = config.load_config()
        print_header("Configure Backup Settings")
        print(f"Sources    : {cfg['sources'] if cfg['sources'] else '(none)'}")
        print(f"Destination: {cfg['destination']}")
        print(f"Schedule   : {cfg['schedule']}")
        print("\n1. Add source path")
        print("2. Remove source path")
        print("3. Set destination path")
        print("4. Configure schedule")
        print("0. Back to main menu")

        choice = input("Choice: ").strip()

        if choice == "1":
            path = input("Enter full path of file/folder to back up: ").strip()
            if os.path.exists(path):
                config.add_source(path)
                database.insert_log(datetime.now().isoformat(), "USER_ACTION", f"Added source: {path}")
                print("Source added.")
            else:
                print("Path does not exist on disk.")

        elif choice == "2":
            path = input("Enter source path to remove: ").strip()
            if config.remove_source(path):
                database.insert_log(datetime.now().isoformat(), "USER_ACTION", f"Removed source: {path}")
                print("Source removed.")
            else:
                print("Source not found in config.")

        elif choice == "3":
            path = input("Enter destination folder path: ").strip()
            os.makedirs(path, exist_ok=True)
            config.set_destination(path)
            database.insert_log(datetime.now().isoformat(), "USER_ACTION", f"Destination set: {path}")
            print("Destination updated.")

        elif choice == "4":
            enabled = input("Enable scheduling? (y/n): ").strip().lower() == "y"
            interval = input("Interval (daily/hourly): ").strip().lower() or "daily"
            time_str = "02:00"
            if interval == "daily":
                time_str = input("Time for daily backup (HH:MM, 24hr): ").strip() or "02:00"
            config.set_schedule(enabled, interval, time_str)
            database.insert_log(datetime.now().isoformat(), "USER_ACTION", "Schedule configuration updated")
            print("Schedule configuration saved.")

        elif choice == "0":
            break
        else:
            print("Invalid choice.")

        pause()


# ---------------- Backup ----------------

def menu_create_backup():
    print_header("Create Manual Backup")
    cfg = config.load_config()
    if not cfg["sources"]:
        print("No source paths configured. Go to 'Configure Backup Settings' first.")
        pause()
        return

    print(f"Backing up: {cfg['sources']}")
    print(f"Destination: {cfg['destination']}")
    confirm = input("Proceed with backup? (y/n): ").strip().lower()
    if confirm != "y":
        print("Backup cancelled.")
        pause()
        return

    result = backup_manager.create_backup(backup_type="MANUAL")

    if result.get("status") == "FAILED" and "backup_id" not in result:
        print(f"\nBackup failed: {result['message']}")
    else:
        print(f"\nBackup ID   : {result['backup_id']}")
        print(f"Status      : {result['status']}")
        print(f"Size        : {result['size']}")
        print(f"Copied      : {len(result['copied'])} item(s)")
        if result["failed"]:
            print(f"Failed paths: {result['failed']}")

    pause()


def menu_start_scheduler():
    print_header("Start Scheduler")
    cfg = config.load_config()
    if not cfg["schedule"].get("enabled"):
        print("Scheduling is currently disabled. Enable it via 'Configure Backup Settings' first.")
        pause()
        return

    scheduler.run_scheduler()
    pause()


# ---------------- Monitoring ----------------

def menu_view_history():
    print_header("Backup History")
    history = monitor.get_backup_history()
    if not history:
        print("No backups found yet.")
    else:
        for h in history:
            print(f"[{h['backup_id']}] {h['date']} | {h['type']} | {h['status']} | {h['size']}")
            print(f"    Source: {h['source']}")
    pause()


def menu_monitor_status():
    print_header("Backup Status Dashboard")
    latest = monitor.get_latest_status()
    counts = monitor.get_success_failure_counts()

    if latest:
        print(f"Latest Backup : {latest['backup_id']}")
        print(f"Date          : {latest['date']}")
        print(f"Status        : {latest['status']}")
        print(f"Size          : {latest['size']}")
    else:
        print("No backups created yet.")

    print(f"\nTotals -> Success: {counts.get('SUCCESS', 0)}  "
          f"Partial: {counts.get('PARTIAL', 0)}  Failed: {counts.get('FAILED', 0)}")
    pause()


# ---------------- Recovery ----------------

def menu_restore():
    print_header("Restore Files")
    backups = recovery_manager.preview_backups()

    if not backups:
        print("No backups available to restore.")
        pause()
        return

    print("Available backups:")
    for b in backups:
        print(f"[{b['backup_id']}] {b['date']} | {b['status']} | {b['size']}")

    backup_id = input("\nEnter Backup ID to restore: ").strip()

    print("Verifying integrity...")
    is_valid, msg = recovery_manager.verify_integrity(backup_id)
    print(msg)

    if not is_valid:
        pause()
        return

    restore_to = input("Enter folder path to restore files into: ").strip()
    confirm = input(f"Restore backup {backup_id} into '{restore_to}'? (y/n): ").strip().lower()
    if confirm != "y":
        print("Restore cancelled.")
        pause()
        return

    result = recovery_manager.restore_backup(backup_id, restore_to)
    print(f"\nRecovery Status: {result['status']}")
    if result["status"] == "SUCCESS":
        print(f"Restored items: {result['restored_files']}")
        print(f"Restored to   : {result['restore_path']}")
    else:
        print(f"Message: {result.get('message', 'Restore failed.')}")

    pause()


# ---------------- Reports ----------------

def menu_reports():
    while True:
        print_header("Reports")
        print("1. Backup Summary Report")
        print("2. Storage Utilization Report")
        print("3. Recovery Activity Log")
        print("4. Success/Failure Statistics")
        print("0. Back to main menu")

        choice = input("Choice: ").strip()

        if choice == "1":
            r = reports.backup_summary_report()
            print(f"\nTotal Backups: {r['total_backups']}")
            print(f"Success: {r['success']}  Partial: {r['partial']}  Failed: {r['failed']}")
            print(f"Total Size: {r['total_size']}")

        elif choice == "2":
            r = reports.storage_utilization_report()
            print(f"\nDestination: {r['destination']}")
            print(f"Total Used : {r['total_used']}")
            for item in r["per_backup"]:
                print(f"  {item['backup_id']}: {item['size']}")

        elif choice == "3":
            r = reports.recovery_activity_report()
            if not r:
                print("\nNo recovery activity yet.")
            for item in r:
                print(f"[{item['recovery_id']}] from {item['backup_id']} | "
                      f"{item['date']} | {item['status']} -> {item['restore_path']}")

        elif choice == "4":
            r = reports.success_failure_statistics()
            print(f"\nBackups : {r['backups']}")
            print(f"Recovery: {r['recoveries']}")

        elif choice == "0":
            break
        else:
            print("Invalid choice.")

        pause()


def menu_view_logs():
    print_header("System Logs (latest 50)")
    logs = database.get_all_logs(limit=50)
    if not logs:
        print("No logs yet.")
    for log in logs:
        print(f"[{log['timestamp']}] {log['event_type']}: {log['message']}")
    pause()


# ---------------- Main Menu ----------------

def main_menu():
    database.init_db()
    database.insert_log(datetime.now().isoformat(), "USER_ACTION", "Application started")

    menu_actions = {
        "1": menu_configure,
        "2": menu_create_backup,
        "3": menu_start_scheduler,
        "4": menu_view_history,
        "5": menu_monitor_status,
        "6": menu_restore,
        "7": menu_reports,
        "8": menu_view_logs,
    }

    while True:
        print_header("Automated Data Backup & Recovery Management System")
        print("1. Configure Backup Settings")
        print("2. Create Manual Backup")
        print("3. Start Scheduler (Automated Backups)")
        print("4. View Backup History")
        print("5. Monitor Backup Status")
        print("6. Restore Files")
        print("7. Reports")
        print("8. View System Logs")
        print("0. Exit")

        choice = input("Choice: ").strip()

        if choice == "0":
            database.insert_log(datetime.now().isoformat(), "USER_ACTION", "Application exited")
            print("Goodbye!")
            break

        action = menu_actions.get(choice)
        if action:
            try:
                action()
            except Exception as e:
                logger.error(f"Unhandled error in menu action: {e}")
                print(f"An error occurred: {e}")
                pause()
        else:
            print("Invalid choice.")


if __name__ == "__main__":
    main_menu()