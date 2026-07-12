# Security Scanner Setup for Linux v1.0.0

Script Python d'installation et de configuration automatique des outils de sécurité **ClamAV/ClamUI**, **RKHunter** et **AIDE** avec planification cron/systemd, notifications par email/bureau et **interface TUI interactive**.

## Fonctionnalités

- **Détection automatique** de la distribution Linux (Debian, RedHat, Arch, SUSE, Alpine)
- **Lecture des configurations existantes** de ClamUI/ClamTK, RKHunter et AIDE
- **Synchronisation** des réglages utilisateur avec cron ou systemd timers
- **Installation automatique** si les outils sont manquants
- **Mode simulation** (dry-run) — aucune modification réelle du système
- **Backups automatiques** avant chaque modification avec restauration interactive
- **TUI Dashboard** — interface texte interactive pour la gestion centralisée
- **Configuration externe** — fichier JSON/YAML pour personnaliser les réglages
- **Notifications** par email (SMTP avec STARTTLS) et bureau
- **Mode force** pour écraser les configurations existantes
- **Désinstallation complète** avec purge optionnelle des logs/backups
- **Timeouts** configurables sur toutes les opérations longues

## Prérequis

- Python 3.6+
- Accès root (sudo)
- Connexion Internet (pour l'installation initiale)
- Optionnel : `textual` pour le dashboard (auto-installé au premier lancement)

## Installation rapide

```bash
sudo python3 security-scanner-setup.py
```

## Utilisation

### Mode normal (préserve les configs existantes)

```bash
sudo python3 security-scanner-setup.py
```

### Mode simulation (dry-run)

```bash
sudo python3 security-scanner-setup.py --dry-run
```

Aucune modification système n'est effectuée.

### Mode test uniquement

```bash
sudo python3 security-scanner-setup.py --test
```

### Mode force (écrase les configs)

```bash
sudo python3 security-scanner-setup.py --force
```

**Attention** : Reconstruit les fichiers de configuration avec les valeurs par défaut. Les anciennes configs sont sauvegardées automatiquement.

### TUI Dashboard interactif

```bash
sudo python3 security-scanner-setup.py --dashboard
```

Textual s'installe automatiquement si nécessaire. Interface TUI avec 5 écrans :

| Écran | Raccourci | Description |
|-------|-----------|-------------|
| **Dashboard** | `d` | Status des outils (ClamAV, RKHunter, AIDE), cron, logs récents |
| **Editor** | `e` | Édition des paramètres (email, cron avec préréglages, chemins, toggles) |
| **Logs** | `l` | Visualisation des logs (chemins système + projet, marque `[exists]`) |
| **Reports** | `r` | Résultats d'analyse parsés (fichiers infectés, warnings, changements) |
| **Backups** | `b` | Gestion des backups (liste, restauration, nettoyage) |

Quitter : `q`

### Configuration externe

```bash
# Générer un template
sudo python3 security-scanner-setup.py --generate-config ma-config.json

# Éditer le fichier puis l'utiliser
sudo python3 security-scanner-setup.py --config ma-config.json
```

Formats supportés : JSON et YAML (si `pyyaml` installé).

### Désinstallation

```bash
# Supprime les configs, crons, scripts
sudo python3 security-scanner-setup.py --uninstall

# Supprime aussi les logs et backups
sudo python3 security-scanner-setup.py --uninstall --purge-logs
```

### Systemd timers (alternative à cron)

```json
{
    "use_systemd_timer": true
}
```

Crée des unités `.timer` et `.service` systemd au lieu du fichier cron.

### Log dans un fichier

```bash
sudo python3 security-scanner-setup.py --log-file /tmp/setup.log
```

### SMTP avec authentification

Support STARTTLS avec `SMTP_USER` et `SMTP_PASSWORD` configurés via le fichier de config externe.

## Gestion des backups

### Lister les backups

```bash
sudo python3 security-scanner-setup.py --list-backups
```

### Restaurer un fichier spécifique

```bash
# Mode interactif (choix du backup)
sudo python3 security-scanner-setup.py --restore-file /etc/rkhunter.conf --interactive

# Restaurer le dernier backup automatiquement
sudo python3 security-scanner-setup.py --restore-file /etc/aide/aide.conf
```

### Restaurer tous les fichiers

```bash
sudo python3 security-scanner-setup.py --restore-all
```

### Nettoyer les vieux backups

```bash
sudo python3 security-scanner-setup.py --cleanup --keep 5
```

## Architecture

### Chemins d'exécution

```
                     ┌──────────────────────────┐
                     │  security-scanner-       │
                     │  setup.py (CLI entry)    │
                     └──────────┬───────────────┘
                                │
                    ┌───────────┴───────────┐
                    │  security_scanner/    │
                    │  (package modulaire)  │
                    └───────────────────────┘
```

### Modules

| Module | Responsabilité |
|--------|---------------|
| `config.py` | Constantes, Config class, chargement JSON/YAML |
| `colors.py` | Couleurs terminal, `log()` avec sortie fichier |
| `utils.py` | `run_cmd()`, `detect_distro()`, gestion paquets, validation |
| `backup.py` | BackupManager — backups horodatés + manifeste JSON |
| `reader.py` | SettingsReader — lit configs ClamTK, RKHunter, AIDE, cron |
| `writer.py` | SettingsWriter — écrit/modifie les configs |
| `setup.py` | Setup des 3 outils (installation + configuration) |
| `cron.py` | Cron jobs + alternative systemd timer |
| `notify.py` | Génération du script de notification |
| `logrotate.py` | Rotation des logs |
| `tests.py` | Fonctions de vérification/test |
| `uninstall.py` | Désinstallation complète |
| `summary.py` | Résumé post-installation |
| `dashboard/` | Interface TUI Textual (5 écrans) |

### Flux d'exécution (mode CLI)

```
┌──────────────────────────────────────────────────────────────┐
│  1. LECTURE DES CONFIGS EXISTANTES                          │
│     ├── ClamUI/ClamTK  →  scan_paths, quarantaine          │
│     ├── RKHunter       →  rkhunter.conf                     │
│     ├── AIDE           →  aide.conf, règles                 │
│     └── Cron système   →  horaires existants               │
├──────────────────────────────────────────────────────────────┤
│  2. INSTALLATION (si manquant)                               │
│     └── Timeouts intégrés pour éviter les blocages          │
├──────────────────────────────────────────────────────────────┤
│  3. ÉCRITURE DES CONFIGS (fusion ou écrasement)             │
│     ├── Backup automatique avant modification               │
│     ├── ClamAV  →  freshclam.conf, clamd.conf              │
│     ├── RKHunter →  backup + mise à jour email              │
│     └── AIDE    →  backup + règles par défaut si vide      │
├──────────────────────────────────────────────────────────────┤
│  4. PLANIFICATION                                           │
│     ├── Cron (défaut) ou systemd timer                      │
│     └── Désactive les crons conflictuels système            │
├──────────────────────────────────────────────────────────────┤
│  5. NOTIFICATIONS                                           │
│     └── Script Python email (STARTTLS) + bureau             │
└──────────────────────────────────────────────────────────────┘
```

## Fichiers créés/modifiés

| Fichier | Description |
|---------|-------------|
| `/etc/cron.d/security-scanner` | Tâches cron planifiées |
| `/etc/systemd/system/security-*.{timer,service}` | Systemd timers (optionel) |
| `/usr/local/bin/security-notify.py` | Script de notification |
| `/etc/logrotate.d/security-scanner` | Rotation des logs |
| `/var/log/security-scanner/*.log` | Logs des scans |
| `/var/backups/security-scanner/` | Backups des configs |

## Commandes utiles après installation

```bash
# Scan manuel ClamAV
sudo clamscan -r /home

# Vérification RKHunter
sudo rkhunter --check --sk

# Vérification AIDE
sudo aide --check

# Test des notifications
sudo python3 /usr/local/bin/security-notify.py

# Voir les logs
sudo cat /var/log/security-scanner/*.log
```

## Dépannage

### Les emails ne partent pas

Vérifiez que votre système peut envoyer des emails :

```bash
# Test avec mailutils
echo "Test" | mail -s "Test" votre@email.fr

# Ou configurez un SMTP externe avec auth :
# Créez un fichier config.json :
# { "smtp_server": "smtp.gmail.com", "smtp_port": 587,
#   "smtp_user": "user@gmail.com", "smtp_password": "app-password",
#   "email_recipient": "vous@email.fr" }
sudo python3 security-scanner-setup.py --config config.json
```

### ClamAV ne démarre pas

```bash
sudo systemctl status clamav-daemon
sudo freshclam
sudo systemctl restart clamav-daemon
```

### RKHunter signale des faux positifs

Éditez `/etc/rkhunter.conf` et ajoutez :

```
ALLOWHIDDENDIR=/dev/.udev
ALLOWHIDDENFILE=/dev/.udev.db
```

Puis relancez :

```bash
sudo rkhunter --propupd
```

### Restaurer depuis un backup manuellement

```bash
ls -la /var/backups/security-scanner/
sudo cp /var/backups/security-scanner/rkhunter.conf.backup.20260711_093045 /etc/rkhunter.conf
```

### Timeout sur freshclam / aide --init

Les opérations longues ont un timeout intégré (300s pour freshclam, 600s pour aide --init). Si le timeout est atteint, relancez la commande manuellement.

## Licence

GPL-3.0

## Auteur

Olivier Fournet - olivier.fournet@free.fr
