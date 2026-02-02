"""Обход директорий и модель FileEntry."""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class FileEntry:
    """Элемент файловой системы: путь относительно корня, имя, размер, опционально хэш и дата изменения."""
    relative_path: str
    name: str
    size: int
    is_dir: bool
    checksum: Optional[str] = None
    mtime: Optional[float] = None  # время изменения (timestamp)

    def __hash__(self):
        return hash(self.relative_path)

    def __eq__(self, other):
        if not isinstance(other, FileEntry):
            return False
        return self.relative_path == other.relative_path


def scan_directory(
    root: Path,
    *,
    compute_checksum: bool = False,
    checksum_algo: str = "md5",
) -> dict[str, FileEntry]:
    """
    Рекурсивный обход директории.
    Возвращает словарь relative_path -> FileEntry.
    """
    entries: dict[str, FileEntry] = {}
    root = Path(root).resolve()
    if not root.is_dir():
        return entries

    for path in root.rglob("*"):
        try:
            rel = path.relative_to(root)
            rel_str = str(rel).replace("\\", "/")
            st = path.stat()
            if path.is_dir():
                size = 0
                checksum = None
            else:
                size = st.st_size
                checksum = None
                if compute_checksum:
                    checksum = _file_checksum(path, checksum_algo)
            entries[rel_str] = FileEntry(
                relative_path=rel_str,
                name=path.name,
                size=size,
                is_dir=path.is_dir(),
                checksum=checksum,
                mtime=st.st_mtime,
            )
        except (OSError, ValueError):
            continue
    return entries


def _file_checksum(path: Path, algo: str) -> str:
    import hashlib
    h = hashlib.md5() if algo.lower() == "md5" else hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def compute_file_checksum(path: Path, algo: str = "md5") -> str:
    """Вычисляет контрольную сумму одного файла (для оптимизации компаратора)."""
    return _file_checksum(Path(path), algo)
