# AGENTS.md — Security Scanner Setup

## Project Overview

Python script that automates installation and configuration of ClamAV/ClamUI, RKHunter, and AIDE on Linux. Reads existing settings, syncs with cron, creates backups, and supports restore/force modes. Includes a TUI dashboard (Textual).

## Stack

- Language: Python 3.6+
- Dependencies (CLI): none outside stdlib
- Dependencies (Dashboard): `textual` (`pip install textual`)
- Target: Linux (Debian, RedHat, Arch, SUSE, Alpine)

## Key Files

| File | Purpose |
|------|---------|
| `security-scanner-setup.py` | Entry point (CLI + dashboard launcher) |
| `security_scanner/` | Package with refactored modules |
| `AGENTS.md` | This file |

## Architecture (Package: `security_scanner/`)

| Module | Responsibility |
|--------|---------------|
| `config.py` | Constants, Config class, YAML/JSON config loading |
| `colors.py` | Terminal colors, `log()` with optional file output |
| `utils.py` | `run_cmd()`, `detect_distro()`, package management, validation |
| `backup.py` | `BackupManager` — timestamped backups with JSON manifest |
| `reader.py` | `SettingsReader` — reads ClamTK, RKHunter, AIDE, cron configs |
| `writer.py` | `SettingsWriter` — writes/updates configs with backup + force mode |
| `setup.py` | `setup_clamav()`, `setup_rkhunter()`, `setup_aide()` |
| `cron.py` | Cron job setup + systemd timer alternative |
| `notify.py` | Generates `/usr/local/bin/security-notify.py` |
| `logrotate.py` | Writes `/etc/logrotate.d/security-scanner` |
| `tests.py` | Test/verification functions |
| `uninstall.py` | `--uninstall` with optional log/backup purge |
| `summary.py` | Post-install summary display |
| `dashboard/` | Textual TUI (screens, widgets) |

## Key Improvements over v3

1. **Real dry-run** — `DRY_RUN` global flag prevents all system modifications
2. **Command timeouts** — all `run_cmd()` calls support `timeout=` parameter
3. **EOFError handling** — `input()` catches `EOFError` on Ctrl+D
4. **Distro detection** — now parses `ID=` and `ID_LIKE=` properly instead of text search
5. **Per-distro paths** — ClamAV config paths and service names mapped per distro
6. **SMTP auth** — notification script supports `SMTP_USER`/`SMTP_PASSWORD` with STARTTLS
7. **Systemd timer** — `USE_SYSTEMD_TIMER` flag replaces cron with `.timer` units
8. **External config** — `--config file.json` loads settings from JSON/YAML
9. **Generate template** — `--generate-config` writes a config template
10. **Notification script** — `HOST` and `DATE` moved inside functions (not module-level)
11. **Uninstall** — `--uninstall` removes all configs, re-enables system crons
12. **Log to file** — `--log-file` option sends log output to a file
13. **Validation** — `validate_email()`, `validate_cron_schedule()` utility functions
14. **TUI dashboard** — `--dashboard` launches Textual interface
15. **Progress spinner** — `run_with_progress()` for long operations
16. **Auto-install textual** — `ensure_textual()` tries `--break-system-packages` then `--user`
16. **Auto-install textual** — `ensure_textual()` tries `--break-system-packages` then `--user` with `pip`
17. **Cron presets** — Editor screen: text input + préréglages dropdown instead of raw cron fields
18. **Smart log viewer** — Scans system + project paths, marks existing files with `[exists]`
19. **Reports screen** — Parsed analysis summaries (ClamAV infected, RKHunter warnings, AIDE changes)
20. **Consistent navigation** — All screens use `on_button_pressed` handler, same sidebar

## Coding Conventions

- Use f-strings for formatting
- Class methods for readers/writers/managers
- `run_cmd()` wrapper for all subprocess calls (supports timeout, dry-run)
- `log()` instead of `print()` for structured output
- `Colors` class for terminal formatting
- `check=False` on `run_cmd` when failure is acceptable
- `sudo` prefix added automatically when not root
- `DRY_RUN` from `config` module checked before all system modifications
- Use `from .module import Name` for intra-package imports

## Style Rules

- Keep lines under 100 chars
- Use 4-space indentation
- No semicolons in Python (except in generated scripts)
- Use descriptive variable names
- Comments in French (user preference) or English for code

## Common Patterns

```python
# Installing packages (with timeout)
install_packages(get_clam_packages(distro), distro)

# Reading config
settings = reader.read_clamtk_settings()

# Writing with backup
BackupManager.create_backup(config_path, "description")
writer.ensure_rkhunter_config(settings, email)

# Running commands with timeout
run_cmd(["clamscan", "--version"], check=False, timeout=30)

# Long-running with progress
run_with_progress([aide_bin, "--init"], "Initializing AIDE database", timeout=600)

# Dry-run safe modification
if not DRY_RUN:
    os.makedirs(path, exist_ok=True)

# Logging
log("Message", "INFO")  # Levels: INFO, OK, WARN, ERROR, CONFIG, RESTORE, FORCE
```

## Tests

No test framework. Test manually:
```bash
sudo python3 security-scanner-setup.py --dry-run
sudo python3 security-scanner-setup.py --test
sudo python3 security-scanner-setup.py --dashboard
```

## Configuration File

External config (JSON/YAML) keys:
```json
{
    "email_recipient": "votre@email.fr",
    "smtp_server": "localhost",
    "cron_freshclam": "0 3 * * *",
    "use_systemd_timer": false,
    "smtp_user": "",
    "smtp_password": ""
}
```
Generate a template: `sudo python3 security-scanner-setup.py --generate-config`
Load with: `sudo python3 security-scanner-setup.py --config my-config.json`
Log to file: `sudo python3 security-scanner-setup.py --log-file /tmp/setup.log`

## TUI Dashboard

Auto-installs Textual on first launch (`ensure_textual()` in `security-scanner-setup.py`).
Launch: `sudo python3 security-scanner-setup.py --dashboard`
Screens:

| Screen | Key | Description |
|--------|-----|-------------|
| Dashboard | `d` | Status cards (ClamAV, RKHunter, AIDE), cron table, recent logs |
| Editor | `e` | Config editor (email, cron with presets, scan paths, toggles) |
| Logs | `l` | Log viewer with system + project paths, `[exists]` markers |
| Reports | `r` | Parsed analysis results (infected files, warnings, changes) |
| Backups | `b` | Backup list, restore, cleanup |

Keyboard: `q` quit, `d` dashboard, `e` editor, `l` logs, `r` reports, `b` backups
Sidebar: click buttons to navigate. All screens use `on_button_pressed` handler.

### Editor — Cron Schedules

- Text input editable directly (format: `min heure jour mois semaine`)
- Presets dropdown next to each input (e.g. "Tous les jours à 3:00")
- Selecting a preset fills the input; resets to placeholder state after selection

### Log Viewer

Scans both project logs (`/var/log/security-scanner/*.log`) and system logs
(`/var/log/clamav/*.log`, `/var/log/rkhunter.log`, `/var/log/aide/aide.log`).
Options show `[exists]` prefix for available files.

### Reports Screen

Parses log files and displays structured summaries:

| Tool | Data shown |
|------|-----------|
| ClamAV | Scanned files, infected count, FOUND file list |
| Freshclam | DB version, last update, errors |
| RKHunter | Warning count, detailed warnings |
| AIDE | Changed/added/removed files with counts |

## Uninstall

```bash
sudo python3 security-scanner-setup.py --uninstall
sudo python3 security-scanner-setup.py --uninstall --purge-logs
```

Re-enables conflicting crons, removes all generated files.

## Known Issues

- SMTP auth uses STARTTLS only (no SSL)
- Textual dashboard now auto-installs (`--break-system-packages` then `--user`)
- Reports depend on log files existing; empty if no scans ran yet
