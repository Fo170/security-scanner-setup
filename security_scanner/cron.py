import os
from datetime import datetime

from .colors import log
from .utils import run_cmd, is_installed, get_cron_services
from .config import (
    EMAIL_RECIPIENT, LOG_DIR, CLAM_LOG, RKH_LOG, AIDE_LOG,
    DEFAULT_CLAMSCAN_PATHS, CRON_FRESHCLAM, CRON_CLAMSCAN,
    CRON_RKHUNTER, CRON_AIDE, CRON_FILE, USE_SYSTEMD_TIMER,
    SYSTEMD_TIMER_DIR,
)


def _read_existing_schedules(existing_crons):
    freshclam_cron = CRON_FRESHCLAM
    clamscan_cron = CRON_CLAMSCAN
    rkhunter_cron = CRON_RKHUNTER
    aide_cron = CRON_AIDE

    seen_files = set()
    for cron_type, cron_file_path in existing_crons.items():
        if cron_file_path and os.path.exists(cron_file_path) and cron_file_path not in seen_files:
            seen_files.add(cron_file_path)
            try:
                with open(cron_file_path, "r") as f:
                    content = f.read()
                for line in content.split("\n"):
                    if line.strip().startswith("#") or not line.strip():
                        continue
                    parts = line.strip().split()
                    if len(parts) >= 6:
                        schedule = " ".join(parts[:5])
                        if "freshclam" in line and cron_type == "freshclam":
                            freshclam_cron = schedule
                        elif "clamscan" in line and cron_type == "clamscan":
                            clamscan_cron = schedule
                        elif "rkhunter" in line and cron_type == "rkhunter":
                            rkhunter_cron = schedule
                        elif "aide" in line and cron_type == "aide":
                            aide_cron = schedule
            except Exception:
                pass

    return freshclam_cron, clamscan_cron, rkhunter_cron, aide_cron


def _setup_systemd_timers(clam_settings, rkh_settings, aide_settings, notify_script):
    log("=== Setting up Systemd Timers ===", "INFO")

    scan_paths = clam_settings.get("scan_paths", [])
    clam_paths = " ".join(scan_paths) if scan_paths else DEFAULT_CLAMSCAN_PATHS

    quarantine = clam_settings.get("quarantine_dir", "/var/quarantine")
    quarantine_opt = f"--move={quarantine}" if os.path.exists(quarantine) else ""
    scan_opts = " ".join(clam_settings.get("scan_options", ["-r"]))

    timers = {
        "security-freshclam": {
            "timer": "[Unit]\nDescription=Daily Freshclam update\n\n[Timer]\nOnCalendar=daily\nPersistent=true\n\n[Install]\nWantedBy=timers.target\n",
            "service": f"[Unit]\nDescription=Freshclam virus database update\n\n[Service]\nType=oneshot\nExecStart=/usr/bin/freshclam --quiet >> {LOG_DIR}/freshclam.log 2>&1\n",
        },
        "security-clamscan": {
            "timer": "[Unit]\nDescription=Weekly ClamAV scan\n\n[Timer]\nOnCalendar=weekly\nPersistent=true\n\n[Install]\nWantedBy=timers.target\n",
            "service": f"[Unit]\nDescription=ClamAV weekly scan\n\n[Service]\nType=oneshot\nExecStart=/usr/bin/clamscan {scan_opts} --infected {quarantine_opt} --log={CLAM_LOG} {clam_paths} 2>/dev/null\nExecStartPost={notify_script}\n",
        },
        "security-rkhunter": {
            "timer": "[Unit]\nDescription=Weekly RKHunter check\n\n[Timer]\nOnCalendar=weekly\nPersistent=true\n\n[Install]\nWantedBy=timers.target\n",
            "service": f"[Unit]\nDescription=RKHunter weekly check\n\n[Service]\nType=oneshot\nExecStart=/usr/bin/rkhunter --check --sk --rwo > {RKH_LOG} 2>&1\nExecStartPost={notify_script}\n",
        },
        "security-aide": {
            "timer": "[Unit]\nDescription=Weekly AIDE check\n\n[Timer]\nOnCalendar=weekly\nPersistent=true\n\n[Install]\nWantedBy=timers.target\n",
            "service": f"[Unit]\nDescription=AIDE weekly check\n\n[Service]\nType=oneshot\nExecStart=/usr/bin/aide --check > {AIDE_LOG} 2>&1\nExecStartPost={notify_script}\n",
        },
    }

    for name, files in timers.items():
        for ext, content in files.items():
            path = f"{SYSTEMD_TIMER_DIR}/{name}.{ext}"
            with open(path, "w") as f:
                f.write(content)
            log(f"Created systemd unit: {path}", "OK")

    run_cmd(["systemctl", "daemon-reload"], check=False)
    for name in timers:
        run_cmd(["systemctl", "enable", "--now", f"{name}.timer"], check=False)

    log("Systemd timer setup complete", "OK")


def setup_cron(clam_settings, rkh_settings, aide_settings, existing_crons, notify_script):
    if USE_SYSTEMD_TIMER:
        _setup_systemd_timers(clam_settings, rkh_settings, aide_settings, notify_script)
        return

    log("=== Setting up Cron Jobs ===", "INFO")

    scan_paths = clam_settings.get("scan_paths", [])
    if scan_paths:
        clam_paths = " ".join(scan_paths)
    else:
        clam_paths = DEFAULT_CLAMSCAN_PATHS

    quarantine = clam_settings.get("quarantine_dir", "/var/quarantine")
    quarantine_opt = f"--move={quarantine}" if os.path.exists(quarantine) else ""

    scan_opts = " ".join(clam_settings.get("scan_options", ["-r"]))

    freshclam_cron, clamscan_cron, rkhunter_cron, aide_cron = _read_existing_schedules(existing_crons)

    cron_entries = f"""# Security Scanner Cron Jobs - Auto-generated on {datetime.now().strftime('%Y-%m-%d %H:%M')}
# This file is managed by security-scanner-setup.py
# Do not edit manually - your changes may be overwritten
SHELL=/bin/bash
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
MAILTO="{EMAIL_RECIPIENT}"

# Update ClamAV signatures
{freshclam_cron} /usr/bin/freshclam --quiet >> {LOG_DIR}/freshclam.log 2>&1

# Full ClamAV scan (paths: {clam_paths})
{clamscan_cron} /usr/bin/clamscan {scan_opts} --infected {quarantine_opt} --log={CLAM_LOG} {clam_paths} 2>/dev/null; {notify_script}

# RKHunter check
{rkhunter_cron} /usr/bin/rkhunter --check --sk --rwo > {RKH_LOG} 2>&1; {notify_script}

# AIDE check
{aide_cron} /usr/bin/aide --check > {AIDE_LOG} 2>&1; {notify_script}
"""

    with open(CRON_FILE, "w") as f:
        f.write(cron_entries)

    os.chmod(CRON_FILE, 0o644)
    log(f"Cron jobs written to {CRON_FILE}", "OK")

    conflicting_crons = [
        "/etc/cron.d/clamav",
        "/etc/cron.d/clamav-freshclam",
        "/etc/cron.d/rkhunter",
        "/etc/cron.d/aide",
    ]

    for conf_file in conflicting_crons:
        if os.path.exists(conf_file):
            log(f"Disabling conflicting cron: {conf_file} (renamed to .disabled)", "WARN")
            os.rename(conf_file, f"{conf_file}.disabled")

    if is_installed("systemctl"):
        cron_services = get_cron_services(None)
        for svc in cron_services:
            result = run_cmd(["systemctl", "is-active", svc], check=False)
            if result.returncode == 0:
                log(f"Cron service ({svc}) is active", "OK")
                break
        else:
            log("No standard cron service detected", "WARN")

    log("Cron setup complete", "OK")
