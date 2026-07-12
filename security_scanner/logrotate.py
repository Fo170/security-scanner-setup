from .colors import log
from .config import LOG_DIR, LOGROTATE_FILE


def setup_logrotate():
    log("=== Setting up Logrotate ===", "INFO")

    logrotate_config = f"""{LOG_DIR}/*.log {{
    weekly
    rotate 4
    compress
    missingok
    notifempty
    create 0640 root root
}}
"""

    with open(LOGROTATE_FILE, "w") as f:
        f.write(logrotate_config)

    log(f"Logrotate config written to {LOGROTATE_FILE}", "OK")
