"""
TUI Dashboard for Security Scanner Setup.
Requires: pip install textual
"""

import os
import sys

from textual.app import App, ComposeResult
from textual.screen import Screen
from textual.binding import Binding
from textual.widgets import Header, Footer, Button, Static
from textual.containers import Horizontal, Vertical

from ..colors import log
from ..utils import detect_distro, is_installed, run_cmd
from ..config import (
    EMAIL_RECIPIENT, LOG_DIR, CLAMAV_DB_DIR,
    RKHUNTER_PROPUPD, AIDE_DB, AIDE_DB_NEW,
)
from ..reader import SettingsReader
from ..backup import BackupManager

from .screens.dashboard import DashboardScreen
from .screens.editor import EditorScreen
from .screens.logs import LogViewerScreen
from .screens.backups import BackupScreen
from .screens.reports import ReportsScreen


class SecurityDashboard(App):
    TITLE = "Security Scanner Dashboard"
    SUB_TITLE = f"Manage ClamAV, RKHunter & AIDE"
    CSS = """
    Screen {
        background: $surface;
    }

    #sidebar {
        width: 22;
        dock: left;
        background: $panel;
        border-right: solid $primary;
        padding: 1;
    }

    #sidebar-title {
        text-style: bold;
        padding: 0 1;
        margin-bottom: 1;
        color: $primary;
    }

    .nav-button {
        width: 100%;
        margin: 0 0 1 0;
    }

    #main-content {
        height: 100%;
    }

    .status-card {
        height: 7;
        border: solid $primary;
        margin: 1;
        padding: 1;
    }

    .status-card.green {
        border: solid $success;
    }

    .status-card.yellow {
        border: solid $warning;
    }

    .status-card.red {
        border: solid $error;
    }

    .card-title {
        text-style: bold;
        padding: 0;
    }

    .card-status {
        padding: 0;
    }

    .card-action {
        margin: 0 1 0 0;
    }

    Grid {
        grid-size: 3;
        grid-gutter: 1;
    }

    Button {
        margin: 0;
    }

    #cron-table {
        height: auto;
        max-height: 12;
        border: solid $primary;
        margin: 1;
        padding: 1;
    }

    #logs-view {
        height: 100%;
        border: solid $primary;
        margin: 1;
        padding: 1;
    }

    .label {
        color: $text-muted;
    }

    Select {
        width: 50;
        margin-bottom: 1;
    }
    """

    BINDINGS = [
        Binding("q", "quit", "Quit", show=True),
        Binding("d", "switch_screen('dashboard')", "Dashboard", show=True),
        Binding("e", "switch_screen('editor')", "Editor", show=True),
        Binding("l", "switch_screen('logs')", "Logs", show=True),
        Binding("r", "switch_screen('reports')", "Reports", show=True),
        Binding("b", "switch_screen('backups')", "Backups", show=True),
    ]

    SCREENS = {
        "dashboard": DashboardScreen,
        "editor": EditorScreen,
        "logs": LogViewerScreen,
        "reports": ReportsScreen,
        "backups": BackupScreen,
    }

    def on_mount(self):
        self.push_screen("dashboard")

    def action_switch_screen(self, screen_name):
        if screen_name in self.SCREENS:
            self.switch_screen(screen_name)


def run_dashboard():
    app = SecurityDashboard()
    app.run()
