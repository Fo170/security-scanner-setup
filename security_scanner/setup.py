import os
import shutil

from .colors import log
from .utils import run_cmd, is_installed, install_packages, get_clam_packages, get_rkhunter_packages, get_aide_packages, get_clamav_paths
from .writer import SettingsWriter
from .config import (
    EMAIL_RECIPIENT, CLAMAV_DB_DIR, MAIN_CVD, MAIN_CLD,
    LOG_DIR, AIDE_DB, AIDE_DB_NEW, AIDE_DB_DIR, RKHUNTER_PROPUPD,
)


def setup_clamav(distro, clam_settings, force=False):
    log("=== ClamAV / ClamUI Setup ===", "INFO")

    clamscan_bin = "clamscan"
    freshclam_bin = "freshclam"

    if not is_installed(clamscan_bin, "clamav", distro):
        log("ClamAV not found. Installing...", "WARN")
        install_packages(get_clam_packages(distro), distro)
    else:
        log("ClamAV is already installed", "OK")

    writer = SettingsWriter(force_overwrite=force)
    clamav_paths = get_clamav_paths(distro)
    quarantine = writer.ensure_clamav_config(clam_settings, clamav_paths)

    if not os.path.exists(MAIN_CVD) and not os.path.exists(MAIN_CLD):
        log("Updating virus database (first run)...", "INFO")
        run_cmd([freshclam_bin], check=False, timeout=300)
    else:
        log("Virus database already present", "OK")

    if is_installed("systemctl"):
        for service in clamav_paths["services"]:
            result = run_cmd(["systemctl", "is-enabled", service], check=False)
            if result.returncode in [0, 1]:
                log(f"Enabling/starting {service}...", "INFO")
                run_cmd(["systemctl", "enable", "--now", service], check=False)
                break

    log("ClamAV setup complete", "OK")
    return quarantine


def setup_rkhunter(distro, rkh_settings, force=False):
    log("=== RKHunter Setup ===", "INFO")

    rkhunter_bin = "rkhunter"

    if not is_installed(rkhunter_bin, "rkhunter", distro):
        log("RKHunter not found. Installing...", "WARN")
        install_packages(get_rkhunter_packages(distro), distro)
    else:
        log("RKHunter is already installed", "OK")

    writer = SettingsWriter(force_overwrite=force)
    writer.ensure_rkhunter_config(rkh_settings, EMAIL_RECIPIENT)

    if not os.path.exists(RKHUNTER_PROPUPD):
        log("Initializing RKHunter database (rkhunter --propupd)...", "INFO")
        run_cmd([rkhunter_bin, "--propupd"], check=False, timeout=120)
    else:
        log("RKHunter database already initialized", "OK")

    log("Updating RKHunter data files...", "INFO")
    run_cmd([rkhunter_bin, "--update"], check=False, timeout=120)

    log("RKHunter setup complete", "OK")


def setup_aide(distro, aide_settings, force=False):
    log("=== AIDE Setup ===", "INFO")

    aide_bin = "aide"

    if not is_installed(aide_bin, "aide", distro):
        log("AIDE not found. Installing...", "WARN")
        install_packages(get_aide_packages(distro), distro)
    else:
        log("AIDE is already installed", "OK")

    os.makedirs(AIDE_DB_DIR, exist_ok=True)
    os.makedirs(LOG_DIR, exist_ok=True)

    writer = SettingsWriter(force_overwrite=force)
    writer.ensure_aide_config(aide_settings)

    db_path = aide_settings.get("database", AIDE_DB)
    if not os.path.exists(db_path) and not os.path.exists(AIDE_DB_NEW):
        log("Initializing AIDE database (this may take a while)...", "INFO")
        run_cmd([aide_bin, "--init"], check=False, timeout=600)

        if os.path.exists(AIDE_DB_NEW):
            shutil.copy2(AIDE_DB_NEW, db_path if db_path else AIDE_DB)
            log("AIDE database initialized and activated", "OK")
    else:
        log("AIDE database already present", "OK")

    log("AIDE setup complete", "OK")
