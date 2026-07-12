import os
import shutil
import json
from datetime import datetime

from .colors import Colors, log
from .config import BACKUP_DIR


class BackupManager:
    BACKUP_DIR = BACKUP_DIR
    BACKUP_MANIFEST = f"{BACKUP_DIR}/manifest.json"

    @classmethod
    def ensure_backup_dir(cls):
        os.makedirs(cls.BACKUP_DIR, exist_ok=True)

    @classmethod
    def create_backup(cls, filepath, description=""):
        if not os.path.exists(filepath):
            return None

        cls.ensure_backup_dir()
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = os.path.basename(filepath)
        backup_name = f"{filename}.backup.{timestamp}"
        backup_path = os.path.join(cls.BACKUP_DIR, backup_name)

        try:
            shutil.copy2(filepath, backup_path)
            manifest = cls.read_manifest()
            manifest[backup_name] = {
                "original": filepath,
                "backup_path": backup_path,
                "timestamp": timestamp,
                "description": description,
                "size": os.path.getsize(filepath),
            }
            cls.write_manifest(manifest)
            log(f"Backup created: {backup_path}", "OK")
            return backup_path
        except Exception as e:
            log(f"Failed to backup {filepath}: {e}", "ERROR")
            return None

    @classmethod
    def read_manifest(cls):
        if os.path.exists(cls.BACKUP_MANIFEST):
            try:
                with open(cls.BACKUP_MANIFEST, "r") as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    @classmethod
    def write_manifest(cls, manifest):
        with open(cls.BACKUP_MANIFEST, "w") as f:
            json.dump(manifest, f, indent=2)

    @classmethod
    def list_backups(cls, original_file=None):
        manifest = cls.read_manifest()
        backups = []
        for name, info in manifest.items():
            if original_file is None or info["original"] == original_file:
                backups.append((name, info))
        backups.sort(key=lambda x: x[1]["timestamp"], reverse=True)
        return backups

    @classmethod
    def restore_backup(cls, backup_name=None, original_file=None, interactive=False):
        manifest = cls.read_manifest()

        if backup_name and backup_name in manifest:
            info = manifest[backup_name]
        elif original_file:
            backups = cls.list_backups(original_file)
            if not backups:
                log(f"No backups found for {original_file}", "ERROR")
                return False
            if interactive:
                print(f"\n{Colors.BOLD}Available backups for {original_file}:{Colors.RESET}")
                for i, (name, info) in enumerate(backups, 1):
                    print(f"  {i}. {name} ({info['timestamp']}) - {info['size']} bytes")
                try:
                    choice = int(input("Select backup to restore (number): ")) - 1
                    if 0 <= choice < len(backups):
                        backup_name = backups[choice][0]
                        info = manifest[backup_name]
                    else:
                        log("Invalid selection", "ERROR")
                        return False
                except (ValueError, IndexError, EOFError):
                    log("Invalid selection", "ERROR")
                    return False
            else:
                backup_name = backups[0][0]
                info = manifest[backup_name]
        else:
            log("Must specify backup_name or original_file", "ERROR")
            return False

        backup_path = info["backup_path"]
        original_path = info["original"]

        if not os.path.exists(backup_path):
            log(f"Backup file not found: {backup_path}", "ERROR")
            return False

        try:
            if os.path.exists(original_path):
                safety = f"{original_path}.pre-restore.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                shutil.copy2(original_path, safety)
                log(f"Safety backup created: {safety}", "OK")
            shutil.copy2(backup_path, original_path)
            log(f"Restored {original_path} from {backup_name}", "RESTORE")
            return True
        except Exception as e:
            log(f"Restore failed: {e}", "ERROR")
            return False

    @classmethod
    def restore_all(cls, interactive=False):
        manifest = cls.read_manifest()
        restored = []
        failed = []

        by_original = {}
        for name, info in manifest.items():
            orig = info["original"]
            if orig not in by_original:
                by_original[orig] = []
            by_original[orig].append((name, info))

        for original, backups in by_original.items():
            backups.sort(key=lambda x: x[1]["timestamp"], reverse=True)
            latest = backups[0][0]
            if cls.restore_backup(backup_name=latest):
                restored.append(original)
            else:
                failed.append(original)

        return restored, failed

    @classmethod
    def cleanup_old_backups(cls, keep=10):
        manifest = cls.read_manifest()
        by_original = {}

        for name, info in manifest.items():
            orig = info["original"]
            if orig not in by_original:
                by_original[orig] = []
            by_original[orig].append((name, info))

        removed = 0
        for original, backups in by_original.items():
            backups.sort(key=lambda x: x[1]["timestamp"], reverse=True)
            for name, info in backups[keep:]:
                try:
                    os.remove(info["backup_path"])
                    del manifest[name]
                    removed += 1
                except Exception:
                    pass

        cls.write_manifest(manifest)
        if removed > 0:
            log(f"Cleaned up {removed} old backups", "OK")
