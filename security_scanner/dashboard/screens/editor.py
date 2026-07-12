import os

from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Header, Footer, Static, Button, Input, Label, Select, TextArea, Switch
from textual.containers import Horizontal, Vertical, Container, ScrollableContainer
from textual.binding import Binding

from ...config import (
    EMAIL_RECIPIENT, EMAIL_SENDER, SMTP_SERVER, SMTP_PORT,
    SMTP_USER, SMTP_PASSWORD,
    CRON_FRESHCLAM, CRON_CLAMSCAN, CRON_RKHUNTER, CRON_AIDE,
    ENABLE_DESKTOP_NOTIFICATIONS, ENABLE_EMAIL_NOTIFICATIONS,
    DEFAULT_CLAMSCAN_PATHS, USE_SYSTEMD_TIMER,
)
from ...utils import validate_email, validate_cron_schedule
from ...colors import log

CRON_PRESETS = {
    "freshclam": [
        ("Tous les jours \u00e0 3:00", "0 3 * * *"),
        ("Tous les jours \u00e0 minuit", "0 0 * * *"),
        ("Toutes les 6 heures", "0 */6 * * *"),
        ("Toutes les heures", "0 * * * *"),
        ("2x/jour (6:00, 18:00)", "0 6,18 * * *"),
    ],
    "clamscan": [
        ("Tous les dimanches \u00e0 4:00", "0 4 * * 0"),
        ("Tous les jours \u00e0 4:00", "0 4 * * *"),
        ("Tous les samedis \u00e0 4:00", "0 4 * * 6"),
        ("1er du mois \u00e0 4:00", "0 4 1 * *"),
        ("Toutes les heures", "0 * * * *"),
    ],
    "rkhunter": [
        ("Tous les lundis \u00e0 5:00", "0 5 * * 1"),
        ("Tous les jours \u00e0 5:00", "0 5 * * *"),
        ("1er du mois \u00e0 5:00", "0 5 1 * *"),
        ("Tous les dimanches \u00e0 5:00", "0 5 * * 0"),
        ("Toutes les 12 heures", "0 */12 * * *"),
    ],
    "aide": [
        ("Tous les lundis \u00e0 6:00", "0 6 * * 1"),
        ("Tous les jours \u00e0 6:00", "0 6 * * *"),
        ("1er du mois \u00e0 6:00", "0 6 1 * *"),
        ("Tous les dimanches \u00e0 6:00", "0 6 * * 0"),
        ("Toutes les 12 heures", "0 */12 * * *"),
    ],
}

CRON_PREFIXES = {
    "freshclam": "fc",
    "clamscan": "cs",
    "rkhunter": "rk",
    "aide": "ai",
}


class EditorScreen(Screen):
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

            with ScrollableContainer(id="main-content"):
                yield Static("[bold]Configuration Editor[/]", id="page-title")
                yield Static("Edit settings below and click Save to persist.", classes="subtitle")

                # Email section
                yield Static("[bold underline]Email Settings[/]", classes="section-title")
                yield Label("Recipient Email:")
                yield Input(value=EMAIL_RECIPIENT, id="input-email-recipient", placeholder="your@email.com")
                yield Label("Sender Email:")
                yield Input(value=EMAIL_SENDER, id="input-email-sender", placeholder="security@localhost")
                yield Label("SMTP Server:")
                yield Input(value=SMTP_SERVER, id="input-smtp-server", placeholder="localhost")
                yield Label("SMTP Port:")
                yield Input(value=str(SMTP_PORT), id="input-smtp-port", placeholder="25")
                yield Label("SMTP User (optional):")
                yield Input(value=SMTP_USER, id="input-smtp-user", placeholder="")
                yield Label("SMTP Password (optional):")
                yield Input(value=SMTP_PASSWORD, id="input-smtp-password", placeholder="", password=True)

                yield Static()

                # Cron section
                yield Static("[bold underline]Cron Schedules[/]", classes="section-title")
                for label_text, key, default in [
                    ("Freshclam", "freshclam", CRON_FRESHCLAM),
                    ("ClamAV scan", "clamscan", CRON_CLAMSCAN),
                    ("RKHunter", "rkhunter", CRON_RKHUNTER),
                    ("AIDE", "aide", CRON_AIDE),
                ]:
                    yield from self._make_cron_builder(label_text, key, default)

                yield Static()

                # Scan paths
                yield Static("[bold underline]Scan Settings[/]", classes="section-title")
                yield Label("Default scan paths (space-separated):")
                yield Input(value=DEFAULT_CLAMSCAN_PATHS, id="input-scan-paths", placeholder="/home /media /mnt /tmp")

                yield Static()

                # Toggles
                yield Static("[bold underline]Notifications[/]", classes="section-title")
                with Horizontal():
                    yield Label("Enable desktop notifications:")
                    yield Switch(value=ENABLE_DESKTOP_NOTIFICATIONS, id="switch-desktop-notif")
                with Horizontal():
                    yield Label("Enable email notifications:")
                    yield Switch(value=ENABLE_EMAIL_NOTIFICATIONS, id="switch-email-notif")

                yield Static()

                # Systemd timer toggle
                yield Static("[bold underline]Scheduling Engine[/]", classes="section-title")
                with Horizontal():
                    yield Label("Use systemd timers instead of cron:")
                    yield Switch(value=USE_SYSTEMD_TIMER, id="switch-systemd-timer")

                yield Static()

                # Actions
                with Horizontal():
                    yield Button("💾  Save Configuration", id="btn-save", variant="primary")
                    yield Button("↺  Reset to Defaults", id="btn-reset", variant="default")

                yield Static(id="save-status")

        yield Footer()

    def _make_cron_builder(self, label, key, default):
        presets = [("-- Choisir un pr\u00e9r\u00e9glage --", "__preset__")] + CRON_PRESETS.get(key, [])
        yield Label(f"{label} (ex: 0 3 * * * = minute heure jour mois jour_semaine):")
        yield Input(value=default, id=f"cron-{key}-input", placeholder="0 3 * * *")
        yield Label("Pr\u00e9r\u00e9glages :")
        yield Select(presets, value="__preset__", id=f"cron-{key}-preset", allow_blank=False)
        yield Label(id=f"cron-{key}-desc")

    def on_mount(self):
        pass

    def on_button_pressed(self, event):
        btn_id = event.button.id
        mapping = {"btn-dash": "dashboard", "btn-editor": "editor", "btn-logs": "logs", "btn-reports": "reports", "btn-backups": "backups"}
        screen = mapping.get(btn_id)
        if screen:
            self.app.switch_screen(screen)
        elif btn_id == "btn-save":
            self._save_config()
        elif btn_id == "btn-reset":
            self._reset_defaults()

    def on_select_changed(self, event):
        for key in CRON_PRESETS:
            sid = f"cron-{key}-preset"
            try:
                select = self.query_one(f"#{sid}")
                val = str(select.value)
                if val == "__preset__":
                    continue
                inp = self.query_one(f"#cron-{key}-input")
                inp.value = val
                select.value = "__preset__"
            except Exception:
                pass

    def _save_config(self):
        errors = []
        email = self.query_one("#input-email-recipient").value
        if not validate_email(email):
            errors.append("Invalid recipient email")

        for key in CRON_PRESETS:
            cron_expr = self.query_one(f"#cron-{key}-input").value.strip()
            if not validate_cron_schedule(cron_expr):
                errors.append(f"Invalid cron schedule for {key}")

        try:
            port = int(self.query_one("#input-smtp-port").value)
            if not (1 <= port <= 65535):
                errors.append("SMTP port must be 1-65535")
        except ValueError:
            errors.append("SMTP port must be a number")

        if errors:
            status = self.query_one("#save-status")
            status.update(f"[red]Errors: {', '.join(errors)}[/]")
            return

        import security_scanner.config as cfg
        cfg.EMAIL_RECIPIENT = email
        cfg.EMAIL_SENDER = self.query_one("#input-email-sender").value
        cfg.SMTP_SERVER = self.query_one("#input-smtp-server").value
        cfg.SMTP_PORT = int(self.query_one("#input-smtp-port").value)
        cfg.SMTP_USER = self.query_one("#input-smtp-user").value
        cfg.SMTP_PASSWORD = self.query_one("#input-smtp-password").value

        cfg_mapping = {"freshclam": "CRON_FRESHCLAM", "clamscan": "CRON_CLAMSCAN", "rkhunter": "CRON_RKHUNTER", "aide": "CRON_AIDE"}
        for key, attr in cfg_mapping.items():
            setattr(cfg, attr, self.query_one(f"#cron-{key}-input").value.strip())

        cfg.DEFAULT_CLAMSCAN_PATHS = self.query_one("#input-scan-paths").value
        cfg.ENABLE_DESKTOP_NOTIFICATIONS = self.query_one("#switch-desktop-notif").value
        cfg.ENABLE_EMAIL_NOTIFICATIONS = self.query_one("#switch-email-notif").value
        cfg.USE_SYSTEMD_TIMER = self.query_one("#switch-systemd-timer").value

        status = self.query_one("#save-status")
        status.update("[green]Configuration saved (memory). Run the script to persist to system.[/]")
        log("Configuration updated via TUI editor", "OK")

    def _reset_defaults(self):
        self.query_one("#input-email-recipient").value = "votre@email.fr"
        self.query_one("#input-email-sender").value = "security@localhost"
        self.query_one("#input-smtp-server").value = "localhost"
        self.query_one("#input-smtp-port").value = "25"
        self.query_one("#input-smtp-user").value = ""
        self.query_one("#input-smtp-password").value = ""
        self.query_one("#input-scan-paths").value = "/home /media /mnt /tmp"
        self.query_one("#switch-desktop-notif").value = True
        self.query_one("#switch-email-notif").value = True
        self.query_one("#switch-systemd-timer").value = False

        defaults = {
            "freshclam": "0 3 * * *",
            "clamscan": "0 4 * * 0",
            "rkhunter": "0 5 * * 1",
            "aide": "0 6 * * 1",
        }
        for key, expr in defaults.items():
            self.query_one(f"#cron-{key}-input").value = expr
            self.query_one(f"#cron-{key}-preset").value = "__preset__"
            try:
                self.query_one(f"#cron-{key}-desc").update("")
            except Exception:
                pass

        self.query_one("#save-status").update("[yellow]Reset to defaults (not saved)[/]")
