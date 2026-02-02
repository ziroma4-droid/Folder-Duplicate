"""Движок синхронизации: копирование и удаление по DiffResult."""

from pathlib import Path
from typing import Optional

from .comparator import DiffResult, DiffItem, DiffStatus
from .logger import AppLogger


ConflictResolution = str  # "keep" | "replace" | "skip"


class SyncEngine:
    """Синхронизация источник <-> приёмник с учётом конфликтов и dry-run."""

    def __init__(
        self,
        source: Path,
        target: Path,
        diff_result: DiffResult,
        logger: AppLogger,
        *,
        delete_extra_in_target: bool = False,
        conflict_resolutions: Optional[dict[str, ConflictResolution]] = None,
        reverse: bool = False,
    ):
        self.source = Path(source).resolve()
        self.target = Path(target).resolve()
        self.diff_result = diff_result
        self.logger = logger
        self.delete_extra_in_target = delete_extra_in_target
        self.conflict_resolutions = conflict_resolutions or {}
        self.reverse = reverse  # True = копировать из приёмника в источник

    def run(self, dry_run: bool = False) -> list[str]:
        """
        Выполняет синхронизацию. При reverse=True копирует из приёмника в источник.
        """
        import shutil

        messages: list[str] = []
        prefix = "[DRY-RUN] " if dry_run else ""

        if self.reverse:
            # Приёмник → Источник: сначала создаём в источнике ту же структуру папок, что в приёмнике
            to_copy: list[DiffItem] = []
            to_copy.extend(self.diff_result.only_right)
            to_copy.extend(self.diff_result.modified)
            for item in self.diff_result.conflicting:
                res = self.conflict_resolutions.get(item.relative_path, "skip")
                if res == "replace":
                    to_copy.append(item)

            dirs_to_create: set[str] = set()
            for item in to_copy:
                rel = item.relative_path.replace("\\", "/")
                if item.right and item.right.is_dir:
                    dirs_to_create.add(rel)
                else:
                    parts = rel.split("/")
                    for i in range(1, len(parts)):
                        dirs_to_create.add("/".join(parts[:i]))
            for rel in sorted(dirs_to_create, key=lambda p: (p.count("/"), p)):
                dst_dir = self.source / rel
                if not dry_run:
                    dst_dir.mkdir(parents=True, exist_ok=True)
                self.logger.log("mkdir", rel, target=str(dst_dir), dry_run=dry_run)
                messages.append(f"{prefix}mkdir {rel}")

            for item in to_copy:
                src_path = self.target / item.relative_path
                dst_path = self.source / item.relative_path
                if not src_path.exists():
                    continue
                if src_path.is_dir():
                    if not dry_run:
                        dst_path.mkdir(parents=True, exist_ok=True)
                else:
                    if not dry_run:
                        dst_path.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(src_path, dst_path)
                    self.logger.log(
                        "copy", item.relative_path, target=str(dst_path), result="success", dry_run=dry_run
                    )
                    messages.append(f"{prefix}copy {src_path} -> {dst_path}")

            if self.delete_extra_in_target:
                for item in self.diff_result.only_left:
                    p = self.source / item.relative_path
                    if not p.exists():
                        continue
                    if not dry_run:
                        if p.is_dir():
                            shutil.rmtree(p)
                        else:
                            p.unlink()
                    self.logger.log("delete", item.relative_path, result="success", dry_run=dry_run)
                    messages.append(f"{prefix}delete {p}")
        else:
            # Источник → Приёмник: сначала создаём в приёмнике ту же структуру папок, что в источнике
            to_copy = []
            to_copy.extend(self.diff_result.only_left)
            to_copy.extend(self.diff_result.modified)
            for item in self.diff_result.conflicting:
                res = self.conflict_resolutions.get(item.relative_path, "skip")
                if res == "replace":
                    to_copy.append(item)

            # Сначала создаём в приёмнике ту же структуру папок, что в источнике (родители перед детьми)
            dirs_to_create: set[str] = set()
            for item in to_copy:
                rel = item.relative_path.replace("\\", "/")
                if item.left and item.left.is_dir:
                    dirs_to_create.add(rel)
                else:
                    for i in range(1, len(rel.split("/"))):
                        dirs_to_create.add("/".join(rel.split("/")[:i]))
            for rel in sorted(dirs_to_create, key=lambda p: (p.count("/"), p)):
                dst_dir = self.target / rel
                if not dry_run:
                    dst_dir.mkdir(parents=True, exist_ok=True)
                self.logger.log("mkdir", rel, target=str(dst_dir), dry_run=dry_run)
                messages.append(f"{prefix}mkdir {rel}")

            for item in to_copy:
                src_path = self.source / item.relative_path
                dst_path = self.target / item.relative_path
                if not src_path.exists():
                    continue
                if src_path.is_dir():
                    # папки уже созданы на шаге dirs_to_create
                    if not dry_run:
                        dst_path.mkdir(parents=True, exist_ok=True)
                else:
                    if not dry_run:
                        dst_path.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(src_path, dst_path)
                    self.logger.log(
                        "copy", item.relative_path, target=str(dst_path), result="success", dry_run=dry_run
                    )
                    messages.append(f"{prefix}copy {src_path} -> {dst_path}")

            if self.delete_extra_in_target:
                for item in self.diff_result.only_right:
                    t_path = self.target / item.relative_path
                    if not t_path.exists():
                        continue
                    if not dry_run:
                        if t_path.is_dir():
                            shutil.rmtree(t_path)
                        else:
                            t_path.unlink()
                    self.logger.log("delete", item.relative_path, result="success", dry_run=dry_run)
                    messages.append(f"{prefix}delete {t_path}")

        return messages
