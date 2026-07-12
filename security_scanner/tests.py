from .colors import log
from .utils import run_cmd, is_installed
from .config import NOTIFY_SCRIPT


def test_configuration():
    log("=== Testing Configuration ===", "INFO")

    tests = [
        ("clamscan", ["clamscan", "--version"]),
        ("freshclam", ["freshclam", "--version"]),
        ("rkhunter", ["rkhunter", "--versioncheck"]),
        ("aide", ["aide", "--version"]),
    ]

    for name, cmd in tests:
        try:
            result = run_cmd(cmd, check=False)
            if result.returncode in [0, 1]:
                log(f"{name}: OK", "OK")
            else:
                log(f"{name}: may need attention", "WARN")
        except Exception as e:
            log(f"{name}: test failed - {e}", "WARN")

    try:
        result = run_cmd(["python3", "-m", "py_compile", NOTIFY_SCRIPT], check=False)
        if result.returncode == 0:
            log("Notification script syntax: OK", "OK")
        else:
            log("Notification script has syntax errors", "ERROR")
    except Exception as e:
        log(f"Notification script check failed: {e}", "WARN")

    log("Test complete", "INFO")
