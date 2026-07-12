from .colors import Colors, log
from .config import (
    EMAIL_RECIPIENT, LOG_DIR, DEFAULT_CLAMSCAN_PATHS,
    CRON_FRESHCLAM, CRON_CLAMSCAN, CRON_RKHUNTER, CRON_AIDE,
    AIDE_DB, NOTIFY_SCRIPT,
)


def print_summary(clam_settings, rkh_settings, aide_settings, distro):
    print()
    print(f"{Colors.BOLD}{'='*70}{Colors.RESET}")
    print(f"{Colors.GREEN}{Colors.BOLD}  SECURITY SCANNER SETUP COMPLETE{Colors.RESET}")
    print(f"{Colors.BOLD}{'='*70}{Colors.RESET}")
    print()
    print(f"  Distribution detected : {Colors.YELLOW}{distro}{Colors.RESET}")
    print(f"  Email notifications   : {Colors.YELLOW}{EMAIL_RECIPIENT}{Colors.RESET}")
    print(f"  Log directory         : {Colors.YELLOW}{LOG_DIR}{Colors.RESET}")
    print()

    scan_paths = clam_settings.get("scan_paths", [])
    if scan_paths:
        paths_str = ", ".join(scan_paths)
    else:
        paths_str = DEFAULT_CLAMSCAN_PATHS

    print(f"  {Colors.BOLD}ClamAV settings (from config):{Colors.RESET}")
    print(f"    - Scan paths        : {Colors.CYAN}{paths_str}{Colors.RESET}")
    print(f"    - Quarantine        : {Colors.CYAN}{clam_settings.get('quarantine_dir', '/var/quarantine')}{Colors.RESET}")
    print(f"    - Options           : {Colors.CYAN}{' '.join(clam_settings.get('scan_options', ['-r']))}{Colors.RESET}")
    print()

    print(f"  {Colors.BOLD}RKHunter settings (from config):{Colors.RESET}")
    print(f"    - Config file       : {Colors.CYAN}{rkh_settings.get('config_file', '/etc/rkhunter.conf')}{Colors.RESET}")
    print(f"    - Mail recipient    : {Colors.CYAN}{rkh_settings.get('mail_recipient', EMAIL_RECIPIENT)}{Colors.RESET}")
    print()

    print(f"  {Colors.BOLD}AIDE settings (from config):{Colors.RESET}")
    print(f"    - Config file       : {Colors.CYAN}{aide_settings.get('config_file', '/etc/aide/aide.conf')}{Colors.RESET}")
    print(f"    - Database          : {Colors.CYAN}{aide_settings.get('database', AIDE_DB)}{Colors.RESET}")
    print(f"    - Monitored rules   : {Colors.CYAN}{len(aide_settings.get('rules', []))}{Colors.RESET}")
    print()

    print(f"  {Colors.BOLD}Cron schedule:{Colors.RESET}")
    print(f"    - Freshclam update  : {Colors.YELLOW}{CRON_FRESHCLAM}{Colors.RESET}")
    print(f"    - ClamAV scan       : {Colors.YELLOW}{CRON_CLAMSCAN}{Colors.RESET}")
    print(f"    - RKHunter check    : {Colors.YELLOW}{CRON_RKHUNTER}{Colors.RESET}")
    print(f"    - AIDE check        : {Colors.YELLOW}{CRON_AIDE}{Colors.RESET}")
    print()

    print(f"  {Colors.BOLD}Useful commands:{Colors.RESET}")
    print(f"    sudo clamscan -r /home                    # Manual scan")
    print(f"    sudo rkhunter --check --sk                # Manual RKHunter")
    print(f"    sudo aide --check                         # Manual AIDE check")
    print(f"    sudo cat {LOG_DIR}/*.log     # View logs")
    print(f"    sudo python3 {NOTIFY_SCRIPT}  # Test notifications")
    print()

    print(f"  {Colors.BOLD}Backup management:{Colors.RESET}")
    print(f"    sudo python3 security-scanner-setup.py --restore        # Interactive restore")
    print(f"    sudo python3 security-scanner-setup.py --restore-all    # Restore all latest")
    print(f"    sudo python3 security-scanner-setup.py --list-backups   # List backups")
    print(f"    sudo python3 security-scanner-setup.py --cleanup        # Clean old backups")
    print()

    print(f"{Colors.YELLOW}  NOTE: For email notifications, ensure your system can send mail{Colors.RESET}")
    print(f"{Colors.YELLOW}  (postfix, nullmailer, or configure SMTP_SERVER in the script).{Colors.RESET}")
    print()
    print(f"{Colors.BOLD}{'='*70}{Colors.RESET}")


