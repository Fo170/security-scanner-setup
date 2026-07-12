import sys


class Colors:
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    BLUE = "\033[94m"
    CYAN = "\033[96m"
    MAGENTA = "\033[95m"
    RESET = "\033[0m"
    BOLD = "\033[1m"


_LOG_FILE = None


def set_log_file(path):
    global _LOG_FILE
    _LOG_FILE = path


def log(msg, level="INFO"):
    color_map = {
        "INFO": Colors.BLUE,
        "OK": Colors.GREEN,
        "WARN": Colors.YELLOW,
        "ERROR": Colors.RED,
        "CONFIG": Colors.CYAN,
        "RESTORE": Colors.MAGENTA,
        "FORCE": Colors.RED,
    }
    color = color_map.get(level, Colors.RESET)
    prefix = f"[{level}]"
    line = f"{color}{prefix:8}{Colors.RESET} {msg}"
    print(line)
    if _LOG_FILE:
        try:
            with open(_LOG_FILE, "a") as f:
                f.write(f"[{level}] {msg}\n")
        except Exception:
            pass
