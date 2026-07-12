import os

from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Header, Footer, Static, Button, Label, DataTable
from textual.containers import Horizontal, Vertical

from ...backup import BackupManager
from ...colors import log


class BackupScreen(Screen):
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
                yield Static("[bold]Backup Manager[/]", id="page-title")

                with Horizontal():
                    yield Button("🔄  Refresh List", id="btn-refresh", variant="primary")
                    yield Button("🗑  Cleanup Old", id="btn-cleanup", variant="warning")
                    yield Button("🔄  Restore All", id="btn-restore-all", variant="error")

                yield DataTable(id="backup-table")

                yield Static(id="backup-status", classes="status")

        yield Footer()

    def on_mount(self):
        self._load_backups()

    def on_button_pressed(self, event):
        btn_id = event.button.id
        if btn_id == "btn-refresh":
            self._load_backups()
        elif btn_id == "btn-cleanup":
            BackupManager.cleanup_old_backups(keep=10)
            self._load_backups()
            self.query_one("#backup-status", Static).update("[green]Cleaned up old backups[/]")
        elif btn_id == "btn-restore-all":
            restored, failed = BackupManager.restore_all()
            msg = f"[yellow]Restored: {', '.join(restored) if restored else 'none'}[/]"
            if failed:
                msg += f"\n[red]Failed: {', '.join(failed)}[/]"
            self.query_one("#backup-status", Static).update(msg)
            self._load_backups()
        elif btn_id in ("btn-dash", "btn-editor", "btn-logs", "btn-reports", "btn-backups"):
            mapping = {"btn-dash": "dashboard", "btn-editor": "editor", "btn-logs": "logs", "btn-reports": "reports", "btn-backups": "backups"}
            screen = mapping.get(btn_id)
            if screen:
                self.app.switch_screen(screen)

    def _load_backups(self):
        table = self.query_one("#backup-table", DataTable)
        table.clear()
        table.columns.clear()
        table.add_columns("File", "Backup Name", "Date", "Size", "Description")

        backups = BackupManager.list_backups()
        if not backups:
            table.add_row("[dim]No backups found[/]", "", "", "", "")
            return

        for name, info in backups:
            table.add_row(
                info["original"],
                name,
                info["timestamp"],
                f"{info['size']} bytes",
                info.get("description", ""),
            )
