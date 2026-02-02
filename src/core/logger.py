"""Логирование операций: текст и JSON, файл и буфер для GUI."""

import json
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Optional


class AppLogger:
    """Логгер: запись в текстовый и JSON файлы, плюс callback для GUI."""

    def __init__(
        self,
        log_dir: Optional[Path] = None,
        *,
        on_log_line: Optional[Callable[[str], None]] = None,
    ):
        self.log_dir = Path(log_dir) if log_dir else Path.cwd()
        self.on_log_line = on_log_line
        self._session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self._text_path: Optional[Path] = None
        self._json_path: Optional[Path] = None
        self._json_entries: list[dict[str, Any]] = []

    def _ensure_files(self):
        if self._text_path is None:
            self.log_dir.mkdir(parents=True, exist_ok=True)
            self._text_path = self.log_dir / f"folder_duplicate_{self._session_id}.log"
            self._json_path = self.log_dir / f"folder_duplicate_{self._session_id}.jsonl"

    def log(
        self,
        operation: str,
        path: str,
        *,
        target: Optional[str] = None,
        result: str = "success",
        dry_run: bool = False,
        extra: Optional[dict[str, Any]] = None,
    ):
        """Одна запись: операция, путь, результат."""
        ts = datetime.now().isoformat()
        dry_tag = " [DRY-RUN]" if dry_run else ""
        line = f"{ts}{dry_tag} | {operation} | {path}"
        if target:
            line += f" -> {target}"
        line += f" | {result}"
        if extra:
            line += " | " + " ".join(f"{k}={v}" for k, v in extra.items())

        self._ensure_files()
        with open(self._text_path, "a", encoding="utf-8") as f:
            f.write(line + "\n")

        entry = {
            "timestamp": ts,
            "operation": operation,
            "path": path,
            "result": result,
            "dry_run": dry_run,
        }
        if target is not None:
            entry["target"] = target
        if extra:
            entry["extra"] = extra
        self._json_entries.append(entry)
        with open(self._json_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

        if self.on_log_line:
            self.on_log_line(line)

    def get_recent_lines(self, n: int = 500) -> list[str]:
        """Последние n строк для отображения в GUI (из буфера или файла)."""
        if self._text_path and self._text_path.exists():
            with open(self._text_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
            return lines[-n:] if len(lines) > n else lines
        return []
