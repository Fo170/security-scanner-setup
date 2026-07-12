import os
import shutil

from .colors import log, Colors
from .config import (
    LOG_DIR, CRON_FILE, NOTIFY_SCRIPT, LOGROTATE_FILE,
    BACKUP_DIR, AIDE_DB_DIR,
)
from .utils import run_cmd


def uninstall(purge_logs=False):
    log("=== Uninstalling Security Scanner Setup ===", "INFO")

    removed = []
    errors = []

    paths_to_remove = [
        CRON_FILE,
        NOTIFY_SCRIPT,
        LOGROTATE_FILE,
    ]

    for path in paths_to_remove:
        if os.path.exists(path):
            try:
                os.remove(path)
                log(f"Removed: {path}", "OK")
                removed.append(path)
            except Exception as e:
                log(f"Failed to remove {path}: {e}", "ERROR")
                errors.append(path)

    # Re-enable conflicting crons
    for ext in [".disabled"]:
        for base in ["/etc/cron.d/clamav", "/etc/cron.d/clamav-freshclam",
                      "/etc/cron.d/rkhunter", "/etc/cron.d/aide"]:
            disabled = f"{base}{ext}"
            if os.path.exists(disabled):
                try:
                    os.rename(disabled, base)
                    log(f"Re-enabled: {base}", "RESTORE")
                except Exception as e:
                    log(f"Failed to re-enable {base}: {e}", "ERROR")

    # Remove systemd timers
    timer_names = ["security-freshclam", "security-clamscan", "security-rkhunter", "security-aide"]
    for name in timer_names:
        for ext in [".timer", ".service"]:
            path = f"/etc/systemd/system/{name}{ext}"
            if os.path.exists(path):
                try:
                    run_cmd(["systemctl", "disable", f"{name}{ext}"], check=False)
                    os.remove(path)
                    log(f"Removed systemd unit: {path}", "OK")
                except Exception as e:
                    log(f"Failed to remove {path}: {e}", "ERROR")

    if purge_logs and os.path.exists(LOG_DIR):
        try:
            shutil.rmtree(LOG_DIR)
            log(f"Removed log directory: {LOG_DIR}", "OK")
        except Exception as e:
            log(f"Failed to remove log directory: {e}", "ERROR")

    if purge_logs and os.path.exists(BACKUP_DIR):
        try:
            shutil.rmtree(BACKUP_DIR)
            log(f"Removed backup directory: {BACKUP_DIR}", "OK")
        except Exception as e:
            log(f"Failed to remove backup directory: {e}", "ERROR")

    log(f"Uninstall complete. Removed {len(removed)} items.", "OK")
    return removed, errors
