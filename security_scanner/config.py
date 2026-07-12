import os
import json
import re
from datetime import datetime

# --- Default email settings ---
EMAIL_RECIPIENT = "votre@email.fr"
EMAIL_SENDER = "security@localhost"
SMTP_SERVER = "localhost"
SMTP_PORT = 25
SMTP_USER = ""
SMTP_PASSWORD = ""

# --- Cron schedules ---
CRON_FRESHCLAM = "0 3 * * *"
CRON_CLAMSCAN = "0 4 * * 0"
CRON_RKHUNTER = "0 5 * * 1"
CRON_AIDE = "0 6 * * 1"

# --- ClamAV ---
DEFAULT_CLAMSCAN_PATHS = "/home /media /mnt /tmp"
CLAMAV_FRESHCLAM_CONF = "/etc/clamav/freshclam.conf"
CLAMAV_CLAMD_CONF = "/etc/clamav/clamd.conf"
CLAMD_LOCAL_SOCKET = "/var/run/clamav/clamd.ctl"
CLAMAV_DB_DIR = "/var/lib/clamav"
MAIN_CVD = f"{CLAMAV_DB_DIR}/main.cvd"
MAIN_CLD = f"{CLAMAV_DB_DIR}/main.cld"

# --- Notifications ---
ENABLE_DESKTOP_NOTIFICATIONS = True
ENABLE_EMAIL_NOTIFICATIONS = True

# --- Log paths ---
LOG_DIR = "/var/log/security-scanner"
CLAM_LOG = f"{LOG_DIR}/clamscan.log"
RKH_LOG = f"{LOG_DIR}/rkhunter.log"
AIDE_LOG = f"{LOG_DIR}/aide.log"

# --- AIDE ---
AIDE_DB = "/var/lib/aide/aide.db"
AIDE_DB_NEW = "/var/lib/aide/aide.db.new"
AIDE_CONF_THRESHOLD = 100

# --- Backup ---
BACKUP_DIR = "/var/backups/security-scanner"

# --- Paths ---
NOTIFY_SCRIPT = "/usr/local/bin/security-notify.py"
CRON_FILE = "/etc/cron.d/security-scanner"
LOGROTATE_FILE = "/etc/logrotate.d/security-scanner"
AIDE_DB_DIR = "/var/lib/aide"
QUARANTINE_DIR = "/var/quarantine"
RKHUNTER_PROPUPD = "/var/lib/rkhunter/db/rkhunter.dat"

# --- Systemd timer defaults ---
SYSTEMD_TIMER_DIR = "/etc/systemd/system"
USE_SYSTEMD_TIMER = False

# --- Dry run ---
DRY_RUN = False

# --- Distro paths mapping ---
DISTRO_CLAMAV_PATHS = {
    "debian": {
        "freshclam_conf": "/etc/clamav/freshclam.conf",
        "clamd_conf": "/etc/clamav/clamd.conf",
        "services": ["clamav-daemon", "clamav-freshclam"],
    },
    "redhat": {
        "freshclam_conf": "/etc/clamav.d/freshclam.conf",
        "clamd_conf": "/etc/clamav.d/clamd.conf",
        "services": ["clamd"],
    },
    "arch": {
        "freshclam_conf": "/etc/clamav/freshclam.conf",
        "clamd_conf": "/etc/clamav/clamd.conf",
        "services": ["clamav-daemon", "clamav-freshclam"],
    },
    "suse": {
        "freshclam_conf": "/etc/clamav/freshclam.conf",
        "clamd_conf": "/etc/clamav/clamd.conf",
        "services": ["clamd"],
    },
    "alpine": {
        "freshclam_conf": "/etc/clamav/freshclam.conf",
        "clamd_conf": "/etc/clamav/clamd.conf",
        "services": ["clamav-daemon", "clamav-freshclam"],
    },
}

DISTRO_CRON_SERVICES = {
    "debian": ["cron"],
    "redhat": ["crond"],
    "arch": ["cronie", "crond"],
    "suse": ["cron"],
    "alpine": ["crond"],
}


class Config:
    def __init__(self):
        self.load_defaults()

    def load_defaults(self):
        global EMAIL_RECIPIENT, EMAIL_SENDER, SMTP_SERVER, SMTP_PORT
        global SMTP_USER, SMTP_PASSWORD
        global CRON_FRESHCLAM, CRON_CLAMSCAN, CRON_RKHUNTER, CRON_AIDE
        global ENABLE_DESKTOP_NOTIFICATIONS, ENABLE_EMAIL_NOTIFICATIONS
        global DEFAULT_CLAMSCAN_PATHS, DRY_RUN
        global USE_SYSTEMD_TIMER

    @staticmethod
    def load_from_file(path):
        if not os.path.exists(path):
            return False
        try:
            with open(path) as f:
                raw = f.read()
            data = json.loads(raw)
            Config._apply_dict(data)
            return True
        except (json.JSONDecodeError, Exception):
            try:
                import yaml
                data = yaml.safe_load(raw)
                Config._apply_dict(data)
                return True
            except ImportError:
                pass
            except Exception:
                pass
        return False

    @staticmethod
    def _apply_dict(data):
        if not isinstance(data, dict):
            return
        mapping = {
            "email_recipient": "EMAIL_RECIPIENT",
            "email_sender": "EMAIL_SENDER",
            "smtp_server": "SMTP_SERVER",
            "smtp_port": "SMTP_PORT",
            "smtp_user": "SMTP_USER",
            "smtp_password": "SMTP_PASSWORD",
            "cron_freshclam": "CRON_FRESHCLAM",
            "cron_clamscan": "CRON_CLAMSCAN",
            "cron_rkhunter": "CRON_RKHUNTER",
            "cron_aide": "CRON_AIDE",
            "enable_desktop_notifications": "ENABLE_DESKTOP_NOTIFICATIONS",
            "enable_email_notifications": "ENABLE_EMAIL_NOTIFICATIONS",
            "default_clamscan_paths": "DEFAULT_CLAMSCAN_PATHS",
            "use_systemd_timer": "USE_SYSTEMD_TIMER",
        }
        for key, attr in mapping.items():
            if key in data:
                globals()[attr] = data[key]

    @staticmethod
    def generate_config_template():
        return {
            "email_recipient": EMAIL_RECIPIENT,
            "email_sender": EMAIL_SENDER,
            "smtp_server": SMTP_SERVER,
            "smtp_port": SMTP_PORT,
            "cron_freshclam": CRON_FRESHCLAM,
            "cron_clamscan": CRON_CLAMSCAN,
            "cron_rkhunter": CRON_RKHUNTER,
            "cron_aide": CRON_AIDE,
            "enable_desktop_notifications": ENABLE_DESKTOP_NOTIFICATIONS,
            "enable_email_notifications": ENABLE_EMAIL_NOTIFICATIONS,
            "default_clamscan_paths": DEFAULT_CLAMSCAN_PATHS,
            "use_systemd_timer": USE_SYSTEMD_TIMER,
        }

    @staticmethod
    def write_config_template(path):
        data = Config.generate_config_template()
        if path.endswith((".yml", ".yaml")):
            try:
                import yaml
                with open(path, "w") as f:
                    yaml.dump(data, f, default_flow_style=False, sort_keys=False)
            except ImportError:
                with open(path, "w") as f:
                    json.dump(data, f, indent=2)
        else:
            with open(path, "w") as f:
                json.dump(data, f, indent=2)
        return path
