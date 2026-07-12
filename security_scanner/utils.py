import os
import sys
import subprocess
import shutil
import time
import threading
import itertools

from .colors import log
from .config import DRY_RUN


def run_cmd(cmd, shell=False, check=True, capture=True, sudo=False, timeout=None):
    if isinstance(cmd, str) and not shell:
        cmd = cmd.split()
    if sudo and os.geteuid() != 0:
        if isinstance(cmd, list):
            cmd = ["sudo"] + cmd
        else:
            cmd = f"sudo {cmd}"
    log(f"Running: {' '.join(cmd) if isinstance(cmd, list) else cmd}", "INFO")
    if DRY_RUN:
        log(f"[DRY-RUN] Would execute: {' '.join(cmd) if isinstance(cmd, list) else cmd}", "WARN")
        return subprocess.CompletedProcess(cmd, 0, "", "") if capture else None
    try:
        if capture:
            result = subprocess.run(cmd, shell=shell, check=check, capture_output=True, text=True, timeout=timeout)
            return result
        else:
            subprocess.run(cmd, shell=shell, check=check, timeout=timeout)
            return None
    except subprocess.TimeoutExpired as e:
        log(f"Command timed out after {timeout}s: {e}", "ERROR")
        if check:
            raise
        return subprocess.CompletedProcess(cmd, -1, "", str(e))
    except subprocess.CalledProcessError as e:
        if check:
            log(f"Command failed: {e}", "ERROR")
            if e.stderr:
                log(f"Stderr: {e.stderr.strip()}", "ERROR")
        raise


def run_with_progress(cmd, description, timeout=None, progress_callback=None):
    if DRY_RUN:
        log(f"[DRY-RUN] Would run: {' '.join(cmd) if isinstance(cmd, list) else cmd}", "WARN")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    log(description, "INFO")
    spinner = itertools.cycle(["|", "/", "-", "\\"]) if not progress_callback else None

    def spin():
        if spinner:
            while getattr(spin, "running", True):
                sys.stdout.write(f"\r  {next(spinner)} {description}...")
                sys.stdout.flush()
                time.sleep(0.2)

    if spinner:
        spin.running = True
        t = threading.Thread(target=spin, daemon=True)
        t.start()

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as e:
        if spinner:
            spin.running = False
        log(f"Timed out after {timeout}s", "ERROR")
        return subprocess.CompletedProcess(cmd, -1, "", str(e))
    except subprocess.CalledProcessError as e:
        if spinner:
            spin.running = False
        raise e

    if spinner:
        spin.running = False
        sys.stdout.write("\r" + " " * 60 + "\r")
        sys.stdout.flush()

    if result.returncode != 0:
        log(f"Failed (exit {result.returncode}): {result.stderr.strip()}", "WARN")
    else:
        log(f"Done", "OK")
    return result


def detect_distro():
    if os.path.exists("/etc/os-release"):
        fields = {}
        with open("/etc/os-release") as f:
            for line in f:
                line = line.strip()
                if "=" in line:
                    k, v = line.split("=", 1)
                    fields[k] = v.strip('"').strip("'")
        id_val = fields.get("ID", "").lower()
        id_like = fields.get("ID_LIKE", "").lower()
        return _map_id(id_val, id_like)

    if shutil.which("apt"):
        return "debian"
    elif shutil.which("dnf") or shutil.which("yum"):
        return "redhat"
    elif shutil.which("pacman"):
        return "arch"
    elif shutil.which("zypper"):
        return "suse"
    elif shutil.which("apk"):
        return "alpine"
    return "unknown"


def _map_id(id_val, id_like):
    debian_ids = {"debian", "ubuntu", "mint", "kali", "pop", "elementary", "zorin"}
    redhat_ids = {"fedora", "rhel", "centos", "rocky", "alma", "ol"}
    arch_ids = {"arch", "manjaro", "endeavouros", "garuda"}
    suse_ids = {"opensuse", "suse", "sles"}
    alpine_ids = {"alpine"}

    combined = {id_val, *id_like.split()}
    if combined & debian_ids:
        return "debian"
    if combined & redhat_ids:
        return "redhat"
    if combined & arch_ids:
        return "arch"
    if combined & suse_ids:
        return "suse"
    if combined & alpine_ids:
        return "alpine"
    return "unknown"


def get_pkg_manager(distro):
    managers = {
        "debian": {"install": ["apt", "install", "-y"], "update": ["apt", "update"], "search": ["dpkg", "-l"]},
        "redhat": {"install": ["dnf", "install", "-y"], "update": ["dnf", "makecache"], "search": ["rpm", "-q"]},
        "arch": {"install": ["pacman", "-S", "--noconfirm"], "update": ["pacman", "-Sy"], "search": ["pacman", "-Q"]},
        "suse": {"install": ["zypper", "install", "-y"], "update": ["zypper", "refresh"], "search": ["rpm", "-q"]},
        "alpine": {"install": ["apk", "add"], "update": ["apk", "update"], "search": ["apk", "info", "-e"]},
    }
    return managers.get(distro, managers["debian"])


def check_root():
    if os.geteuid() != 0:
        log("This script must be run as root (use sudo)", "ERROR")
        sys.exit(1)


def is_installed(binary=None, package=None, distro=None):
    if binary and shutil.which(binary):
        return True
    if package and distro:
        pkg_mgr = get_pkg_manager(distro)
        try:
            result = subprocess.run(pkg_mgr["search"] + [package], capture_output=True, text=True)
            return result.returncode == 0
        except Exception:
            pass
    return False


def install_packages(packages, distro):
    pkg_mgr = get_pkg_manager(distro)
    log(f"Updating package cache...", "INFO")
    try:
        run_cmd(pkg_mgr["update"], check=False, timeout=120)
    except Exception:
        pass
    install_cmd = pkg_mgr["install"] + packages
    log(f"Installing: {', '.join(packages)}", "INFO")
    run_cmd(install_cmd, timeout=300)
    log("Installation complete", "OK")


def get_clam_packages(distro):
    packages = {
        "debian": ["clamav", "clamav-daemon", "clamav-freshclam", "clamtk"],
        "redhat": ["clamav", "clamav-update", "clamav-data", "clamtk"],
        "arch": ["clamav", "clamtk"],
        "suse": ["clamav", "clamav-database", "clamtk"],
        "alpine": ["clamav", "clamav-clamdscan", "clamav-daemon"],
    }
    return packages.get(distro, packages["debian"])


def get_rkhunter_packages(distro):
    packages = {
        "debian": ["rkhunter", "unhide"],
        "redhat": ["rkhunter", "unhide"],
        "arch": ["rkhunter", "unhide"],
        "suse": ["rkhunter"],
        "alpine": ["rkhunter"],
    }
    return packages.get(distro, packages["debian"])


def get_aide_packages(distro):
    packages = {
        "debian": ["aide", "aide-common"],
        "redhat": ["aide"],
        "arch": ["aide"],
        "suse": ["aide"],
        "alpine": ["aide"],
    }
    return packages.get(distro, packages["debian"])


def get_clamav_paths(distro):
    from .config import DISTRO_CLAMAV_PATHS
    return DISTRO_CLAMAV_PATHS.get(distro, DISTRO_CLAMAV_PATHS["debian"])


def get_cron_services(distro):
    from .config import DISTRO_CRON_SERVICES
    return DISTRO_CRON_SERVICES.get(distro, DISTRO_CRON_SERVICES["debian"])


def validate_email(email):
    import re
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def validate_cron_schedule(schedule):
    parts = schedule.strip().split()
    if len(parts) != 5:
        return False
    for i, part in enumerate(parts):
        if part == "*":
            continue
        if "/" in part:
            parts2 = part.split("/")
            if len(parts2) != 2:
                return False
            for p in parts2:
                if p != "*" and not p.isdigit():
                    return False
            continue
        if "," in part:
            for sub in part.split(","):
                if sub != "*" and not sub.isdigit():
                    return False
            continue
        if "-" in part:
            subs = part.split("-")
            if len(subs) != 2:
                return False
            if not subs[0].isdigit() or not subs[1].isdigit():
                return False
            continue
        if not part.isdigit():
            return False
        val = int(part)
        ranges = [(0, 59), (0, 23), (1, 31), (1, 12), (0, 7)]
        if not (ranges[i][0] <= val <= ranges[i][1]):
            return False
    return True


import itertools
