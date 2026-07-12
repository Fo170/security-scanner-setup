import os

from .colors import log
from .config import (
    EMAIL_RECIPIENT, EMAIL_SENDER, SMTP_SERVER, SMTP_PORT,
    SMTP_USER, SMTP_PASSWORD, ENABLE_EMAIL_NOTIFICATIONS,
    ENABLE_DESKTOP_NOTIFICATIONS, LOG_DIR, NOTIFY_SCRIPT,
)


def create_notification_script():
    log("=== Creating Notification Script ===", "INFO")

    notify_script = f"""#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Auto-generated security notification script

import os
import sys
import subprocess
import smtplib
from email.mime.text import MIMEText
from datetime import datetime

EMAIL_RECIPIENT = "{EMAIL_RECIPIENT}"
EMAIL_SENDER = "{EMAIL_SENDER}"
SMTP_SERVER = "{SMTP_SERVER}"
SMTP_PORT = {SMTP_PORT}
SMTP_USER = "{SMTP_USER}"
SMTP_PASSWORD = "{SMTP_PASSWORD}"
ENABLE_EMAIL = {str(ENABLE_EMAIL_NOTIFICATIONS).lower()}
ENABLE_DESKTOP = {str(ENABLE_DESKTOP_NOTIFICATIONS).lower()}
LOG_DIR = "{LOG_DIR}"


def get_host():
    return os.uname()[1]


def get_date():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def send_email(subject, body):
    if not ENABLE_EMAIL:
        return
    try:
        msg = MIMEText(body, "plain", "utf-8")
        msg["Subject"] = subject
        msg["From"] = EMAIL_SENDER
        msg["To"] = EMAIL_RECIPIENT

        if SMTP_USER and SMTP_PASSWORD:
            with smtplib.SMTP(SMTP_SERVER, SMTP_PORT, timeout=10) as s:
                s.starttls()
                s.login(SMTP_USER, SMTP_PASSWORD)
                s.send_message(msg)
        else:
            with smtplib.SMTP(SMTP_SERVER, SMTP_PORT, timeout=10) as s:
                s.send_message(msg)
        print(f"Email sent to {{EMAIL_RECIPIENT}}")
    except Exception as e:
        print(f"Failed to send email: {{e}}")


def desktop_notify(title, message):
    if not ENABLE_DESKTOP:
        return
    try:
        users = subprocess.run(["who"], capture_output=True, text=True).stdout
        for line in users.strip().split("\\n"):
            parts = line.split()
            if len(parts) >= 2:
                user = parts[0]
                result = subprocess.run(
                    ["pgrep", "-u", user, "-x", "dbus-daemon"],
                    capture_output=True, text=True
                )
                if result.stdout.strip():
                    uid = subprocess.run(["id", "-u", user], capture_output=True, text=True).stdout.strip()
                    dbus = f"unix:path=/run/user/{{uid}}/bus"
                    env = os.environ.copy()
                    env["DBUS_SESSION_BUS_ADDRESS"] = dbus
                    env["DISPLAY"] = ":0"
                    subprocess.run(
                        ["sudo", "-u", user, "notify-send", "-u", "critical", title, message],
                        env=env, check=False
                    )
                    break
    except Exception as e:
        print(f"Desktop notification failed: {{e}}")


def check_log(log_file, keyword=None):
    if os.path.exists(log_file) and os.path.getsize(log_file) > 0:
        with open(log_file, "r") as f:
            content = f.read()
        if keyword and keyword in content:
            return content
        elif not keyword:
            return content
    return None


def main():
    alerts = []
    HOST = get_host()
    DATE = get_date()

    clam_log = f"{{LOG_DIR}}/clamscan.log"
    if os.path.exists(clam_log):
        with open(clam_log) as f:
            content = f.read()
        if "Infected files: 0" not in content and "Infected files:" in content:
            infected = [l for l in content.split("\\n") if "Infected files:" in l]
            alerts.append(("ClamAV Alert", f"Infected files detected on {{HOST}} at {{DATE}}\\n{{infected[0] if infected else 'See log'}}"))

    rkh_log = f"{{LOG_DIR}}/rkhunter.log"
    rkh_content = check_log(rkh_log)
    if rkh_content and ("Warning" in rkh_content or "warning" in rkh_content):
            alerts.append(("RKHunter Alert", f"Warnings found on {{HOST}} at {{DATE}}\\n{{rkh_content[:2000]}}"))

    aide_log = f"{{LOG_DIR}}/aide.log"
    aide_content = check_log(aide_log)
    if aide_content and ("found differences" in aide_content or "Changed" in aide_content):
            alerts.append(("AIDE Alert", f"File integrity changes on {{HOST}} at {{DATE}}\\n{{aide_content[:2000]}}"))

    for subject, body in alerts:
        print(f"ALERT: {{subject}}")
        send_email(f"{{subject}} - {{HOST}}", body)
        desktop_notify(subject, body[:200])

    if not alerts:
        print(f"No security alerts at {{DATE}}")


if __name__ == "__main__":
    main()
"""

    from .config import DRY_RUN
    if DRY_RUN:
        log(f"[DRY-RUN] Would create: {NOTIFY_SCRIPT}", "WARN")
        return NOTIFY_SCRIPT

    with open(NOTIFY_SCRIPT, "w") as f:
        f.write(notify_script)

    os.chmod(NOTIFY_SCRIPT, 0o755)
    log(f"Notification script created: {NOTIFY_SCRIPT}", "OK")
    return NOTIFY_SCRIPT
