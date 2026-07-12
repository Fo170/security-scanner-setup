import os
import re

from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Header, Footer, Static, Button, Label, RichLog
from textual.containers import Horizontal, Vertical, Container

from ...config import LOG_DIR


def parse_clamav_log(log_path):
    result = {"scanned": 0, "infected": 0, "found": [], "errors": 0}
    if not os.path.exists(log_path):
        return result
    with open(log_path) as f:
        content = f.read()
    for m in re.finditer(r"Scanned files:\s*(\d+)", content):
        result["scanned"] = int(m.group(1))
    for m in re.finditer(r"Infected files:\s*(\d+)", content):
        result["infected"] = int(m.group(1))
    for line in content.split("\n"):
        if " FOUND" in line.upper():
            result["found"].append(line.strip())
    return result


def parse_clamav_system_log(log_path):
    result = {"scanned": 0, "infected": 0, "found": [], "errors": 0}
    if not os.path.exists(log_path):
        return result
    with open(log_path) as f:
        content = f.read()
    for m in re.finditer(r"Scanned files:\s*(\d+)", content):
        result["scanned"] = int(m.group(1))
    for m in re.finditer(r"Infected files:\s*(\d+)", content):
        result["infected"] = int(m.group(1))
    for line in content.split("\n"):
        if " FOUND" in line.upper():
            result["found"].append(line.strip())
    return result


def parse_freshclam_log(log_path):
    result = {"updated": None, "version": None, "errors": []}
    if not os.path.exists(log_path):
        return result
    with open(log_path) as f:
        content = f.read()
    for line in content.split("\n"):
        m = re.search(r"Database updated.*version:\s*(\S+)", line, re.I)
        if m:
            result["version"] = m.group(1)
        m = re.search(r"Database updated.*\((\d+)\)", line, re.I)
        if m:
            result["version"] = m.group(1)
        if "updated" in line.lower() and "database" in line.lower():
            result["updated"] = line.strip()
        if "error" in line.lower() or "failed" in line.lower():
            result["errors"].append(line.strip())
    return result


def parse_rkhunter_log(log_path):
    result = {"warnings": [], "checks": 0, "scanned_files": 0}
    if not os.path.exists(log_path):
        return result
    with open(log_path) as f:
        content = f.read()
    for line in content.split("\n"):
        if "Warning" in line or "warning" in line:
            result["warnings"].append(line.strip())
        if "System checks summary" in line:
            result["checks"] += 1
    return result


def parse_aide_log(log_path):
    result = {"differences": False, "changed": [], "added": [], "removed": []}
    if not os.path.exists(log_path):
        return result
    with open(log_path) as f:
        content = f.read()
    result["differences"] = "found differences" in content.lower()
    current_section = None
    for line in content.split("\n"):
        stripped = line.strip()
        if stripped.startswith("Changed entries"):
            current_section = "changed"
        elif stripped.startswith("Added entries"):
            current_section = "added"
        elif stripped.startswith("Removed entries"):
            current_section = "removed"
        elif stripped and not stripped.startswith(("#", "--", "=")):
            if stripped.startswith("/"):
                if current_section == "changed":
                    result["changed"].append(stripped)
                elif current_section == "added":
                    result["added"].append(stripped)
                elif current_section == "removed":
                    result["removed"].append(stripped)
    return result


LOG_PARSERS = [
    ("ClamAV - Scan r\u00e9cent", parse_clamav_log, f"{LOG_DIR}/clamscan.log", "green"),
    ("ClamAV - Scan syst\u00e8me", parse_clamav_system_log, "/var/log/clamav/clamav.log", "green"),
    ("Freshclam - Mises \u00e0 jour", parse_freshclam_log, "/var/log/clamav/freshclam.log", "blue"),
    ("Freshclam - Projet", parse_freshclam_log, f"{LOG_DIR}/freshclam.log", "blue"),
    ("RKHunter - V\u00e9rifications", parse_rkhunter_log, "/var/log/rkhunter.log", "yellow"),
    ("AIDE - Int\u00e9grit\u00e9", parse_aide_log, "/var/log/aide/aide.log", "magenta"),
    ("AIDE - Projet", parse_aide_log, f"{LOG_DIR}/aide.log", "magenta"),
]


class ReportsScreen(Screen):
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
                yield Static("[bold]Rapports d'analyse[/]", id="page-title")
                yield Static("Derni\u00e8res donn\u00e9es disponibles dans les logs :", classes="subtitle")

                with Container(id="reports-container"):
                    yield RichLog(id="reports-content", highlight=True, wrap=True)

                with Horizontal():
                    yield Button("🔄  Refresh All", id="btn-refresh", variant="primary")

        yield Footer()

    def on_mount(self):
        self._refresh_all()

    def on_button_pressed(self, event):
        btn_id = event.button.id
        mapping = {"btn-dash": "dashboard", "btn-editor": "editor", "btn-logs": "logs", "btn-reports": "reports", "btn-backups": "backups"}
        screen = mapping.get(btn_id)
        if screen:
            self.app.switch_screen(screen)
        elif btn_id == "btn-refresh":
            self._refresh_all()

    def _refresh_all(self):
        log_widget = self.query_one("#reports-content", RichLog)
        log_widget.clear()

        for name, parser, path, color in LOG_PARSERS:
            log_widget.write(f"\n[bold {color}]=== {name} ===[/]")
            if not os.path.exists(path):
                log_widget.write(f"  [dim]Aucun log trouv\u00e9 : {path}[/]")
                continue

            data = parser(path)
            self._format_report(log_widget, name, data, color)

    def _format_report(self, log_widget, name, data, color):
        if name.startswith("ClamAV") and "Scan" in name:
            log_widget.write(f"  Fichiers scann\u00e9s : [bold]{data['scanned']}[/]")
            log_widget.write(f"  Fichiers infect\u00e9s : [bold {'red' if data['infected'] > 0 else 'green'}]{data['infected']}[/]")
            if data["found"]:
                log_widget.write(f"  [red bold]{len(data['found'])} menace(s) trouv\u00e9e(s) :[/]")
                for f in data["found"][:20]:
                    log_widget.write(f"    [red]{f[:100]}[/]")
                if len(data["found"]) > 20:
                    log_widget.write(f"    [dim]... et {len(data['found']) - 20} autre(s)[/]")
            else:
                log_widget.write("  [green]Aucune menace d\u00e9tect\u00e9e[/]")

        elif name.startswith("Freshclam"):
            if data["version"]:
                log_widget.write(f"  Derni\u00e8re version : [bold]{data['version']}[/]")
            if data["updated"]:
                log_widget.write(f"  Derni\u00e8re mise \u00e0 jour : {data['updated']}")
            if data["errors"]:
                log_widget.write(f"  [red]{len(data['errors'])} erreur(s)[/]")
                for e in data["errors"][:5]:
                    log_widget.write(f"    [red]{e[:80]}[/]")
            else:
                log_widget.write("  [green]Base de donn\u00e9es \u00e0 jour[/]")

        elif name.startswith("RKHunter"):
            log_widget.write(f"  Avertissements : [bold {'red' if len(data['warnings']) > 0 else 'green'}]{len(data['warnings'])}[/]")
            if data["warnings"]:
                log_widget.write(f"  [yellow]Derniers avertissements :[/]")
                for w in data["warnings"][:15]:
                    log_widget.write(f"    [yellow]{w[:100]}[/]")
                if len(data["warnings"]) > 15:
                    log_widget.write(f"    [dim]... et {len(data['warnings']) - 15} autre(s)[/]")

        elif name.startswith("AIDE"):
            if data["differences"]:
                log_widget.write(f"  [red bold]Des diff\u00e9rences ont \u00e9t\u00e9 d\u00e9tect\u00e9es ![/]")
            else:
                log_widget.write(f"  [green]Aucune diff\u00e9rence[/]")
            if data["changed"]:
                log_widget.write(f"  Fichiers modifi\u00e9s : [bold yellow]{len(data['changed'])}[/]")
                for f in data["changed"][:10]:
                    log_widget.write(f"    [yellow]{f[:90]}[/]")
            if data["added"]:
                log_widget.write(f"  Fichiers ajout\u00e9s : [bold green]{len(data['added'])}[/]")
                for f in data["added"][:10]:
                    log_widget.write(f"    [green]{f[:90]}[/]")
            if data["removed"]:
                log_widget.write(f"  Fichiers supprim\u00e9s : [bold red]{len(data['removed'])}[/]")
                for f in data["removed"][:10]:
                    log_widget.write(f"    [red]{f[:90]}[/]")
