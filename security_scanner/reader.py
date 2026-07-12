import os
import re
import glob

from .colors import log
from .utils import get_clamav_paths
from .config import AIDE_DB, AIDE_DB_NEW


class SettingsReader:
    @staticmethod
    def read_clamtk_settings():
        settings = {
            "scan_paths": [],
            "quarantine_dir": "/var/quarantine",
            "scan_options": ["-r"],
            "scheduled_scan": None,
        }

        clamtk_configs = []
        for user_dir in glob.glob("/home/*"):
            config_path = os.path.join(user_dir, ".clamtk", "prefs")
            if os.path.exists(config_path):
                clamtk_configs.append(config_path)

        root_config = "/root/.clamtk/prefs"
        if os.path.exists(root_config):
            clamtk_configs.append(root_config)

        if not clamtk_configs:
            log("No ClamTK config found, will use defaults", "CONFIG")
            return settings

        log(f"Found ClamTK config(s): {clamtk_configs}", "CONFIG")
        clamtk_configs.sort(key=lambda x: os.path.getmtime(x), reverse=True)
        config_file = clamtk_configs[0]

        try:
            with open(config_file, "r") as f:
                for line in f:
                    line = line.strip()
                    if line.startswith("SCAN_PATHS="):
                        paths = line.split("=", 1)[1].strip().strip('"')
                        if ";" in paths:
                            settings["scan_paths"] = [p.strip() for p in paths.split(";") if p.strip()]
                        elif paths:
                            settings["scan_paths"] = [paths]
                    elif line.startswith("QUARANTINE_DIR="):
                        settings["quarantine_dir"] = line.split("=", 1)[1].strip().strip('"')
                    elif line.startswith("SCAN_RECURSIVE=") and "true" in line.lower():
                        if "-r" not in settings["scan_options"]:
                            settings["scan_options"].append("-r")
                    elif line.startswith("SCAN_SCHEDULE="):
                        settings["scheduled_scan"] = line.split("=", 1)[1].strip()
        except Exception as e:
            log(f"Error reading ClamTK config: {e}", "WARN")

        clamui_configs = []
        for user_dir in glob.glob("/home/*"):
            for config_name in [".clamui", ".config/clamui", ".config/ClamUI"]:
                config_path = os.path.join(user_dir, config_name)
                if os.path.exists(config_path):
                    clamui_configs.append(config_path)

        if clamui_configs:
            log(f"Found ClamUI config(s), merging settings", "CONFIG")
            for config_dir in clamui_configs:
                for ext in ["*.ini", "*.conf", "*.json", "settings*"]:
                    for file in glob.glob(os.path.join(config_dir, ext)):
                        try:
                            with open(file, "r") as f:
                                content = f.read()
                            for match in re.finditer(r'["\']?(/?[\w/]+)["\']?', content):
                                path = match.group(1)
                                if path.startswith("/") and path not in settings["scan_paths"]:
                                    settings["scan_paths"].append(path)
                        except Exception:
                            pass

        if settings["scan_paths"]:
            log(f"ClamAV scan paths from config: {settings['scan_paths']}", "CONFIG")
        else:
            log("No scan paths in ClamTK config, using defaults", "CONFIG")

        return settings

    @staticmethod
    def read_rkhunter_settings():
        settings = {
            "config_file": "/etc/rkhunter.conf",
            "cron_daily": False,
            "cron_weekly": True,
            "mail_on_warning": True,
            "mail_recipient": "root",
            "custom_options": [],
        }

        rkhunter_conf = "/etc/rkhunter.conf"
        if not os.path.exists(rkhunter_conf):
            for alt in ["/etc/rkhunter/rkhunter.conf", "/usr/local/etc/rkhunter.conf"]:
                if os.path.exists(alt):
                    rkhunter_conf = alt
                    settings["config_file"] = alt
                    break

        if not os.path.exists(rkhunter_conf):
            log("No RKHunter config found, will create defaults", "CONFIG")
            return settings

        log(f"Reading RKHunter config: {rkhunter_conf}", "CONFIG")

        try:
            with open(rkhunter_conf, "r") as f:
                for line in f:
                    line = line.strip()
                    if line.startswith("#") or not line:
                        continue
                    if "CRON_DAILY_RUN" in line and "=yes" in line.replace(" ", ""):
                        settings["cron_daily"] = True
                    if "CRON_WEEKLY_RUN" in line and "=yes" in line.replace(" ", ""):
                        settings["cron_weekly"] = True
                    if "MAIL-ON-WARNING" in line:
                        match = re.search(r'MAIL-ON-WARNING[=\s]+(.+)', line)
                        if match:
                            settings["mail_recipient"] = match.group(1).strip().strip('"')
                    if any(x in line for x in ["ALLOWHIDDENDIR", "ALLOWHIDDENFILE", "ALLOWDEVFILE", "PKGMGR"]):
                        settings["custom_options"].append(line)
        except Exception as e:
            log(f"Error reading RKHunter config: {e}", "WARN")

        log(f"RKHunter mail recipient: {settings['mail_recipient']}", "CONFIG")
        return settings

    @staticmethod
    def read_aide_settings():
        settings = {
            "config_file": "/etc/aide/aide.conf",
            "database": AIDE_DB,
            "database_out": AIDE_DB_NEW,
            "rules": [],
            "custom_paths": [],
        }

        aide_conf = "/etc/aide/aide.conf"
        if not os.path.exists(aide_conf):
            for alt in ["/etc/aide.conf", "/usr/local/etc/aide.conf"]:
                if os.path.exists(alt):
                    aide_conf = alt
                    settings["config_file"] = alt
                    break

        if not os.path.exists(aide_conf):
            log("No AIDE config found, will create defaults", "CONFIG")
            return settings

        log(f"Reading AIDE config: {aide_conf}", "CONFIG")

        try:
            with open(aide_conf, "r") as f:
                for line in f:
                    line = line.strip()
                    if line.startswith("#") or not line:
                        continue
                    if line.startswith("database="):
                        settings["database"] = line.split("=", 1)[1].strip().strip('"')
                    elif line.startswith("database_out="):
                        settings["database_out"] = line.split("=", 1)[1].strip().strip('"')
                    elif line.startswith("/") and not line.startswith("/@@"):
                        settings["rules"].append(line)
                        path = line.split()[0] if " " in line else line
                        if path not in settings["custom_paths"]:
                            settings["custom_paths"].append(path)
        except Exception as e:
            log(f"Error reading AIDE config: {e}", "WARN")

        if settings["rules"]:
            log(f"AIDE monitoring {len(settings['rules'])} rules", "CONFIG")
        return settings

    @staticmethod
    def read_existing_cron():
        existing_crons = {
            "freshclam": None,
            "clamscan": None,
            "rkhunter": None,
            "aide": None,
        }

        cron_locations = [
            "/etc/crontab",
            "/etc/cron.d/clamav",
            "/etc/cron.d/clamav-freshclam",
            "/etc/cron.d/rkhunter",
            "/etc/cron.d/aide",
            "/etc/cron.d/security-scanner",
            "/etc/cron.daily/clamav",
            "/etc/cron.daily/rkhunter",
            "/etc/cron.weekly/aide",
        ]

        for cron_file in cron_locations:
            if os.path.exists(cron_file):
                try:
                    with open(cron_file, "r") as f:
                        content = f.read()
                    if "freshclam" in content:
                        existing_crons["freshclam"] = cron_file
                    if "clamscan" in content or "clamdscan" in content:
                        existing_crons["clamscan"] = cron_file
                    if "rkhunter" in content:
                        existing_crons["rkhunter"] = cron_file
                    if "aide" in content:
                        existing_crons["aide"] = cron_file
                    log(f"Found existing cron: {cron_file}", "CONFIG")
                except Exception:
                    pass

        return existing_crons

    @staticmethod
    def read_systemd_timers():
        timers = {
            "freshclam": None,
            "clamscan": None,
            "rkhunter": None,
            "aide": None,
        }
        timer_map = {
            "freshclam": "security-freshclam",
            "clamscan": "security-clamscan",
            "rkhunter": "security-rkhunter",
            "aide": "security-aide",
        }
        for key, name in timer_map.items():
            path = f"/etc/systemd/system/{name}.timer"
            if os.path.exists(path):
                timers[key] = path
                log(f"Found existing systemd timer: {path}", "CONFIG")
        return timers
