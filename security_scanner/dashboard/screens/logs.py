import os

from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Header, Footer, Static, Button, Label, Select, RichLog
from textual.containers import Horizontal, Vertical

from ...config import LOG_DIR

SYSTEM_LOG_PATHS = [
    ("ClamAV (scan)", "/var/log/clamav/clamav.log"),
    ("ClamAV (freshclam)", "/var/log/clamav/freshclam.log"),
    ("ClamAV (scanlog)", f"{LOG_DIR}/clamscan.log"),
    ("RKHunter", "/var/log/rkhunter.log"),
    ("RKHunter (project)", f"{LOG_DIR}/rkhunter.log"),
    ("AIDE", "/var/log/aide/aide.log"),
    ("AIDE (project)", f"{LOG_DIR}/aide.log"),
    ("Freshclam (project)", f"{LOG_DIR}/freshclam.log"),
    ("ClamD (project)", f"{LOG_DIR}/clamd.log"),
    ("Cron (security)", "/var/log/security-scanner-cron.log"),
]


class LogViewerScreen(Screen):
    def compose(self):
        yield Header(show_clock=True)
        with Horizontal():
            with Vertical(id="sidebar"):
                yield Static("[bold]Navigation[/]", id="sidebar-title")
                yield Button("📊  Dashboard", id="btn-dash", variant="primary")
                yield Button("⚙  Editor", id="btn-editor")
                yield Button("📋  Logs", id="btn-logs")
                yield Button("📄  Reports", id="btn-reports")
                yield Button("💾  Backups", id="btn-backups")

            with Vertical(id="main-content"):
                yield Static("[bold]Log Viewer[/]", id="page-title")

                with Horizontal():
                    yield Label("Select log:")
                    yield Select(
                        self._get_log_options(),
                        id="log-select",
                        value=self._first_available_log(),
                    )
                    yield Button("🔄  Refresh", id="btn-refresh", variant="primary")
                    yield Button("🧹  Clear View", id="btn-clear")

                yield RichLog(id="log-content", highlight=True, wrap=True, max_lines=1000)

        yield Footer()

    def on_mount(self):
        self._load_log()

    def on_button_pressed(self, event):
        if event.button.id == "btn-refresh":
            self._load_log()
        elif event.button.id == "btn-clear":
            self.query_one("#log-content", RichLog).clear()
        elif event.button.id in ("btn-dash", "btn-editor", "btn-logs", "btn-reports", "btn-backups"):
            mapping = {"btn-dash": "dashboard", "btn-editor": "editor", "btn-logs": "logs", "btn-reports": "reports", "btn-backups": "backups"}
            screen = mapping.get(event.button.id)
            if screen:
                self.app.switch_screen(screen)

    def on_select_changed(self, event):
        if event.select.id == "log-select":
            self._load_log()

    def _get_log_options(self):
        options = []
        for name, path in SYSTEM_LOG_PATHS:
            label = f"{'[exists]' if os.path.exists(path) else '      '} {name}"
            options.append((label, path))
        return options

    def _first_available_log(self):
        for _, path in SYSTEM_LOG_PATHS:
            if os.path.exists(path):
                return path
        return SYSTEM_LOG_PATHS[0][1]

    def _load_log(self):
        log_widget = self.query_one("#log-content", RichLog)
        log_widget.clear()

        path = self.query_one("#log-select").value
        if not os.path.exists(path):
            log_widget.write(f"[yellow]Log file not found: {path}[/]")
            return

        try:
            with open(path) as f:
                content = f.read()
            if not content.strip():
                log_widget.write("[dim]Log file is empty[/]")
                return

            lines = content.split("\n")
            # Show last 200 lines
            for line in lines[-200:]:
                color = "white"
                if any(w in line.lower() for w in ["error", "failed", "critical"]):
                    color = "red"
                elif any(w in line.lower() for w in ["warning", "warn"]):
                    color = "yellow"
                elif any(w in line.lower() for w in ["ok", "success", "complete"]):
                    color = "green"
                log_widget.write(f"[{color}]{line}[/]")
        except Exception as e:
            log_widget.write(f"[red]Error reading log: {e}[/]")
