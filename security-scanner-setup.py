#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Security Setup Script for Linux - v1.0.0
Automates installation and configuration of ClamAV/ClamUI, RKHunter, and AIDE.
Reads existing application settings and synchronizes them with cron.
Supports backup restore, force overwrite, and TUI dashboard modes.

Author: Auto-generated
License: GPL-3.0
"""

import sys
import os
import platform

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from security_scanner.colors import Colors, log, set_log_file
from security_scanner.config import Config, DRY_RUN, LOG_DIR, BACKUP_DIR, AIDE_DB_DIR
from security_scanner.utils import detect_distro, check_root
from security_scanner.reader import SettingsReader
from security_scanner.setup import setup_clamav, setup_rkhunter, setup_aide
from security_scanner.notify import create_notification_script
from security_scanner.cron import setup_cron
from security_scanner.logrotate import setup_logrotate
from security_scanner.tests import test_configuration
from security_scanner.summary import print_summary
from security_scanner.backup import BackupManager
from security_scanner.uninstall import uninstall
from security_scanner.config import EMAIL_RECIPIENT


def ensure_textual():
    """Installe textual automatiquement si la librairie est manquante."""
    try:
        import textual  # noqa: F401
        return
    except ImportError:
        pass
    log("'textual' n'est pas installé. Installation en cours...", "INFO")
    import subprocess
    candidates = [
        [sys.executable, "-m", "pip", "install", "textual", "--break-system-packages", "--ignore-installed"],
        [sys.executable, "-m", "pip", "install", "textual", "--user", "--ignore-installed"],
        ["pip3", "install", "textual", "--break-system-packages", "--ignore-installed"],
        ["pip", "install", "textual", "--break-system-packages", "--ignore-installed"],
    ]
    for cmd in candidates:
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            if r.returncode == 0:
                log("'textual' installé avec succès.", "OK")
                return
        except (subprocess.TimeoutExpired, FileNotFoundError):
            continue
    # Dernière tentative : afficher l'erreur pour diagnostic
    r = subprocess.run(candidates[0], capture_output=True, text=True, timeout=60)
    log(f"Échec de l'installation de 'textual'.\n{r.stderr.strip()}", "ERROR")
    log("Installez-le manuellement : pip install textual", "ERROR")
    sys.exit(1)


def handle_restore(args):
    print(f"{Colors.BOLD}Backup Restore Manager{Colors.RESET}")
    print()

    if args.list_backups:
        backups = BackupManager.list_backups()
        if not backups:
            log("No backups found", "WARN")
            return

        print(f"{Colors.BOLD}Available backups:{Colors.RESET}")
        current_file = None
        for name, info in backups:
            if info["original"] != current_file:
                current_file = info["original"]
                print(f"\n  {Colors.CYAN}{current_file}:{Colors.RESET}")
            print(f"    - {name} ({info['timestamp']}) - {info['size']} bytes")
        return

    if args.restore_all:
        log("Restoring all configurations from latest backups...", "RESTORE")
        restored, failed = BackupManager.restore_all(interactive=args.interactive)
        if restored:
            log(f"Restored: {', '.join(restored)}", "OK")
        if failed:
            log(f"Failed: {', '.join(failed)}", "ERROR")
        return

    if args.restore_file:
        log(f"Restoring {args.restore_file}...", "RESTORE")
        if BackupManager.restore_backup(original_file=args.restore_file, interactive=args.interactive):
            log("Restore successful", "OK")
        else:
            log("Restore failed", "ERROR")
        return

    if args.restore_backup:
        log(f"Restoring backup {args.restore_backup}...", "RESTORE")
        if BackupManager.restore_backup(backup_name=args.restore_backup):
            log("Restore successful", "OK")
        else:
            log("Restore failed", "ERROR")
        return

    if args.cleanup:
        keep = args.keep or 10
        BackupManager.cleanup_old_backups(keep=keep)
        return


def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="Linux Security Scanner Setup v1.0.0 - Reads existing configs and synchronizes cron",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  sudo python3 %(prog)s                                # Normal setup
  sudo python3 %(prog)s --force                        # Force overwrite
  sudo python3 %(prog)s --dry-run                      # Show what would be done
  sudo python3 %(prog)s --dashboard                    # Launch TUI dashboard
  sudo python3 %(prog)s --restore --interactive        # Interactive restore
  sudo python3 %(prog)s --uninstall                    # Remove all configs
  sudo python3 %(prog)s --generate-config              # Generate config template
        """
    )

    # Setup options
    parser.add_argument("--dry-run", action="store_true", help="Show what would be done without making changes")
    parser.add_argument("--test", action="store_true", help="Run tests only (skip installation)")
    parser.add_argument("--force", action="store_true", help="Force overwrite existing configurations")

    # Dashboard
    parser.add_argument("--dashboard", action="store_true", help="Launch interactive TUI dashboard")

    # Config file
    parser.add_argument("--config", metavar="FILE", help="Load configuration from JSON/YAML file")
    parser.add_argument("--generate-config", metavar="FILE", nargs="?", const="security-scanner-config.json",
                        help="Generate a configuration template file")

    # Restore options
    parser.add_argument("--restore", action="store_true", help="Enter restore mode")
    parser.add_argument("--restore-all", action="store_true", help="Restore all configs from latest backups")
    parser.add_argument("--restore-file", metavar="PATH", help="Restore specific file from its latest backup")
    parser.add_argument("--restore-backup", metavar="NAME", help="Restore specific backup by name")
    parser.add_argument("--interactive", action="store_true", help="Interactive mode for restore")
    parser.add_argument("--list-backups", action="store_true", help="List all available backups")
    parser.add_argument("--cleanup", action="store_true", help="Clean up old backups")
    parser.add_argument("--keep", type=int, metavar="N", help="Keep N backups per file (default: 10)")

    # Uninstall
    parser.add_argument("--uninstall", action="store_true", help="Remove all configurations and files")
    parser.add_argument("--purge-logs", action="store_true", help="Also remove logs and backups (use with --uninstall)")

    # Log file
    parser.add_argument("--log-file", metavar="FILE", help="Write log output to file")

    args = parser.parse_args()

    # Set log file if requested
    if args.log_file:
        set_log_file(args.log_file)

    # Load external config if provided
    if args.config:
        if not Config.load_from_file(args.config):
            log(f"Could not load config file: {args.config}", "WARN")
        else:
            log(f"Loaded configuration from {args.config}", "CONFIG")

    # Generate config template
    if args.generate_config:
        path = Config.write_config_template(args.generate_config)
        log(f"Configuration template written to {path}", "OK")
        return

    # Handle uninstall
    if args.uninstall:
        check_root()
        uninstall(purge_logs=args.purge_logs)
        return

    # Handle restore operations
    if any([args.restore, args.restore_all, args.restore_file, args.restore_backup, args.list_backups, args.cleanup]):
        handle_restore(args)
        return

    # Launch TUI dashboard
    if args.dashboard:
        ensure_textual()
        from security_scanner.dashboard.app import run_dashboard
        run_dashboard()
        return

    # ===================== Normal CLI mode =====================
    print(f"{Colors.BOLD}Linux Security Scanner Setup v1.0.0{Colors.RESET}")
    print(f"Platform: {platform.system()} {platform.release()}")

    if args.dry_run:
        print(f"{Colors.YELLOW}{Colors.BOLD}DRY RUN MODE - No changes will be made{Colors.RESET}")
        import security_scanner.config as cfg
        cfg.DRY_RUN = True

    if args.force:
        print(f"{Colors.RED}{Colors.BOLD}FORCE MODE: Existing configurations will be overwritten!{Colors.RESET}")
    print()

    check_root()

    distro = detect_distro()
    log(f"Detected distribution family: {distro}", "INFO")

    if distro == "unknown":
        log("Unknown distribution, defaulting to Debian-style commands", "WARN")

    os.makedirs(LOG_DIR, exist_ok=True)
    os.makedirs(AIDE_DB_DIR, exist_ok=True)
    os.makedirs(BACKUP_DIR, exist_ok=True)

    # Read existing settings
    log("Reading existing application settings...", "INFO")
    reader = SettingsReader()
    clam_settings = reader.read_clamtk_settings()
    rkh_settings = reader.read_rkhunter_settings()
    aide_settings = reader.read_aide_settings()
    existing_crons = reader.read_existing_cron()

    print()

    if not args.test:
        setup_clamav(distro, clam_settings, force=args.force)
        setup_rkhunter(distro, rkh_settings, force=args.force)
        setup_aide(distro, aide_settings, force=args.force)

        notify_script = create_notification_script()
        setup_cron(clam_settings, rkh_settings, aide_settings, existing_crons, notify_script)
        setup_logrotate()

    test_configuration()
    print_summary(clam_settings, rkh_settings, aide_settings, distro)

    if args.dry_run:
        log("Dry run complete. No changes were made.", "INFO")


if __name__ == "__main__":
    main()
