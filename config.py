"""
config.py
---------
Handles loading and saving of system configuration (source paths,
destination folder, schedule settings) stored in config.json.
"""

import json
import os

CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")

DEFAULT_CONFIG = {
    "sources": [],
    "destination": os.path.join("data", "backups"),
    "schedule": {
        "enabled": False,
        "interval": "daily",   # daily / hourly
        "time": "02:00"        # used only for daily interval, 24hr format HH:MM
    }
}


def load_config():
    """Load config.json, create it with defaults if it doesn't exist."""
    if not os.path.exists(CONFIG_FILE):
        save_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG.copy()

    with open(CONFIG_FILE, "r") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            save_config(DEFAULT_CONFIG)
            return DEFAULT_CONFIG.copy()


def save_config(config):
    """Persist config dict to config.json."""
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=4)


def add_source(path):
    config = load_config()
    if path not in config["sources"]:
        config["sources"].append(path)
        save_config(config)
        return True
    return False


def remove_source(path):
    config = load_config()
    if path in config["sources"]:
        config["sources"].remove(path)
        save_config(config)
        return True
    return False


def set_destination(path):
    config = load_config()
    config["destination"] = path
    save_config(config)


def set_schedule(enabled, interval, time_str):
    config = load_config()
    config["schedule"] = {
        "enabled": enabled,
        "interval": interval,
        "time": time_str
    }
    save_config(config)