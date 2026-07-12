import os
import subprocess
from datetime import datetime

from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Header, Footer, Static, Button, Label, RichLog, DataTable
from textual.containers import Horizontal, Vertical, Grid, Container
from textual.reactive import reactive

from ...colors import log as backend_log
from ...utils import detect_distro, is_installed, run_cmd, get_clamav_paths
from ...config import (
    EMAIL_RECIPIENT, LOG_DIR, CLAMAV_DB_DIR, MAIN_CVD, MAIN_CLD,
    RKHUNTER_PROPUPD, AIDE_DB, AIDE_DB_NEW, CRON_FILE,
    CRON_FRESHCLAM, CRON_CLAMSCAN, CRON_RKHUNTER, CRON_AIDE,
    DEFAULT_CLAMSCAN_PATHS,
)
from ...reader import SettingsReader


STATUS_CLAMAV = "unknown"
STATUS_RKHUNTER = "unknown"
STATUS_AIDE = "unknown"
DISTRO = "unknown"


def _check_clamav():
    if not is_installed("clamscan", "clamav", DISTRO):
        return "not installed", "red"
    db_ok = os.path.exists(MAIN_CVD) or os.path.exists(MAIN_CLD)
    if not db_ok:
        return "no database", "yellow"
    try:
        result = run_cmd(["clamscan", "--version"], check=False, capture=True)
        if result.returncode == 0:
            ver = result.stdout.strip().split("\n")[0][:50]
            service_ok = any(
                run_cmd(["systemctl", "is-active", s], check=False, capture=True).returncode == 0
                for s in get_clamav_paths(DISTRO)["services"]
            )
            if service_ok:
                return f"active - {ver}", "green"
            return f"installed - {ver} (service down)", "yellow"
        return "error", "red"
    except Exception:
        return "error checking", "red"


def _check_rkhunter():
    if not is_installed("rkhunter", "rkhunter", DISTRO):
        return "not installed", "red"
    db_ok = os.path.exists(RKHUNTER_PROPUPD)
    if not db_ok:
        return "no database", "yellow"
    try:
        result = run_cmd(["rkhunter", "--versioncheck"], check=False, capture=True)
        if result.returncode in [0, 1]:
            return "installed & updated", "green"
        return "installed", "yellow"
    except Exception:
        return "error", "red"


def _check_aide():
    if not is_installed("aide", "aide", DISTRO):
        return "not installed", "red"
    db_ok = os.path.exists(AIDE_DB) or os.path.exists(AIDE_DB_NEW)
    if not db_ok:
        return "no database", "yellow"
    try:
        result = run_cmd(["aide", "--version"], check=False, capture=True)
        if result.returncode == 0:
            return "database initialized", "green"
        return "installed", "yellow"
    except Exception:
        return "error", "red"


class StatusCard(Static):
    def __init__(self, title, status_func, action_callback=None, **kwargs):
        super().__init__(**kwargs)
        self._card_title = title
        self._status_func = status_func
        self._action_callback = action_callback
        self._status_text = "checking..."
        self._status_color = "yellow"

    def on_mount(self):
        self.refresh_status()
        self.set_interval(30, self.refresh_status)

    def refresh_status(self):
        try:
            text, color = self._status_func()
            self._status_text = text
            self._status_color = color
        except Exception:
            self._status_text = "error"
            self._status_color = "red"
        self.update(self._render_card())

    def _render_card(self):
        color_class = {
            "green": "status-card green",
            "yellow": "status-card yellow",
            "red": "status-card red",
        }.get(self._status_color, "status-card")

        emoji = {"green": "[bold green]✓[/]", "yellow": "[bold yellow]⚠[/]", "red": "[bold red]✗[/]"}.get(
            self._status_color, "[bold]?[/]"
        )

        lines = [
            f"[bold]{self._card_title}[/]",
            f"{emoji} {self._status_text}",
        ]
        return "\n".join(lines)


class DashboardScreen(Screen):
    def compose(self):
        global DISTRO
        DISTRO = detect_distro()

        yield Header(show_clock=True)
        with Horizontal():
            with Vertical(id="sidebar"):
                yield Static("[bold]Navigation[/]", id="sidebar-title")
                yield Button("📊  Dashboard", id="btn-dash", variant="primary")
                yield Button("⚙  Editor", id="btn-editor")
                yield Button("📋  Logs", id="btn-logs")
                yield Button("📄  Reports", id="btn-reports")
                yield Button("💾  Backups", id="btn-backups")
                yield Button("❌  Quit", id="btn-quit", variant="error")

            with Vertical(id="main-content"):
                yield Static(f"[bold]Security Scanner Dashboard[/]  |  Distribution: {DISTRO}", id="header-info")

                with Grid():
                    yield StatusCard("🛡  ClamAV", _check_clamav, id="card-clamav")
                    yield StatusCard("🔍  RKHunter", _check_rkhunter, id="card-rkhunter")
                    yield StatusCard("📁  AIDE", _check_aide, id="card-aide")

                yield Static("[bold]Cron Schedule[/]", id="cron-title")
                yield Static(_format_cron_table(), id="cron-table")

                yield Static("[bold]Recent Logs[/]", id="logs-title")
                yield RichLog(id="log-preview", highlight=True, max_lines=8)

        yield Footer()

    def on_mount(self):
        self.refresh_logs()
        self.set_interval(60, self.refresh_logs)

    def refresh_logs(self):
        log_widget = self.query_one("#log-preview", RichLog)
        log_widget.clear()
        log_files = [
            ("ClamAV", f"{LOG_DIR}/clamscan.log"),
            ("RKHunter", f"{LOG_DIR}/rkhunter.log"),
            ("AIDE", f"{LOG_DIR}/aide.log"),
        ]
        for name, path in log_files:
            if os.path.exists(path):
                try:
                    with open(path) as f:
                        lines = f.readlines()[-3:]
                    for line in lines:
                        log_widget.write(f"[dim]{name}[/] {line.strip()}")
                except Exception:
                    log_widget.write(f"[dim]{name}[/] [red]unreadable[/]")
            else:
                log_widget.write(f"[dim]{name}[/] [yellow]no log yet[/]")

    def on_button_pressed(self, event):
        btn_id = event.button.id
        mappings = {
            "btn-dash": "dashboard",
            "btn-editor": "editor",
            "btn-logs": "logs",
            "btn-reports": "reports",
            "btn-backups": "backups",
            "btn-quit": None,
        }
        screen_name = mappings.get(btn_id)
        if screen_name is None:
            self.app.exit()
        elif screen_name:
            self.app.switch_screen(screen_name)


def _format_cron_table():
    cron_file = CRON_FILE
    if os.path.exists(cron_file):
        try:
            with open(cron_file) as f:
                lines = [l.strip() for l in f if l.strip() and not l.startswith("#")]
            return "\n".join(f"  {l}" for l in lines[:8])
        except Exception:
            pass
    return f"""  {CRON_FRESHCLAM}  freshclam --quiet  (default)
  {CRON_CLAMSCAN}  clamscan --infected  (default)
  {CRON_RKHUNTER}  rkhunter --check  (default)
  {CRON_AIDE}  aide --check  (default)"""
