"""Сравнение двух директорий, DiffResult и DiffStatus."""

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Optional

from .scanner import FileEntry, scan_directory, compute_file_checksum


class DiffStatus(Enum):
    ONLY_LEFT = "only_left"       # только в источнике
    ONLY_RIGHT = "only_right"     # только в приёмнике
    MODIFIED = "modified"         # в обоих, но изменён
    SAME = "same"                 # одинаковый
    CONFLICT = "conflict"         # конфликт (разное содержимое)


@dataclass
class DiffItem:
    """Один элемент в результате сравнения."""
    relative_path: str
    status: DiffStatus
    left: Optional[FileEntry] = None
    right: Optional[FileEntry] = None


@dataclass
class DiffResult:
    """Результат сравнения двух директорий."""
    only_left: list[DiffItem] = field(default_factory=list)
    only_right: list[DiffItem] = field(default_factory=list)
    modified: list[DiffItem] = field(default_factory=list)
    conflicting: list[DiffItem] = field(default_factory=list)
    same: list[DiffItem] = field(default_factory=list)
    all_items: list[DiffItem] = field(default_factory=list)

    def has_conflicts(self) -> bool:
        return len(self.conflicting) > 0


def compare_directories(
    left_root: Path,
    right_root: Path,
    *,
    use_checksum: bool = False,
    checksum_algo: str = "md5",
) -> DiffResult:
    """
    Сравнивает две директории. left = источник, right = приёмник.
    При use_checksum=True хэш вычисляется только для общих файлов с одинаковым размером.
    """
    left_root = Path(left_root).resolve()
    right_root = Path(right_root).resolve()
    left_entries = scan_directory(left_root, compute_checksum=False)
    right_entries = scan_directory(right_root, compute_checksum=False)

    if use_checksum:
        common = set(left_entries) & set(right_entries)
        for rel in common:
            le, re = left_entries[rel], right_entries[rel]
            if le.is_dir or re.is_dir or le.size != re.size:
                continue
            left_path = left_root / rel
            right_path = right_root / rel
            if not left_path.is_file() or not right_path.is_file():
                continue
            try:
                left_cs = compute_file_checksum(left_path, checksum_algo)
                right_cs = compute_file_checksum(right_path, checksum_algo)
                left_entries[rel] = FileEntry(
                    le.relative_path, le.name, le.size, le.is_dir, checksum=left_cs, mtime=le.mtime
                )
                right_entries[rel] = FileEntry(
                    re.relative_path, re.name, re.size, re.is_dir, checksum=right_cs, mtime=re.mtime
                )
            except OSError:
                pass

    left_paths = set(left_entries)
    right_paths = set(right_entries)
    only_in_left = left_paths - right_paths
    only_in_right = right_paths - left_paths
    common = left_paths & right_paths

    result = DiffResult()

    for rel in sorted(only_in_left):
        e = left_entries[rel]
        item = DiffItem(relative_path=rel, status=DiffStatus.ONLY_LEFT, left=e)
        result.only_left.append(item)
        result.all_items.append(item)

    for rel in sorted(only_in_right):
        e = right_entries[rel]
        item = DiffItem(relative_path=rel, status=DiffStatus.ONLY_RIGHT, right=e)
        result.only_right.append(item)
        result.all_items.append(item)

    for rel in sorted(common):
        left_e = left_entries[rel]
        right_e = right_entries[rel]
        if left_e.is_dir and right_e.is_dir:
            result.same.append(DiffItem(rel, DiffStatus.SAME, left_e, right_e))
            result.all_items.append(result.same[-1])
            continue
        if left_e.is_dir or right_e.is_dir:
            item = DiffItem(rel, DiffStatus.CONFLICT, left_e, right_e)
            result.conflicting.append(item)
            result.all_items.append(item)
            continue
        if left_e.size != right_e.size:
            if use_checksum and left_e.checksum and right_e.checksum:
                if left_e.checksum != right_e.checksum:
                    item = DiffItem(rel, DiffStatus.MODIFIED, left_e, right_e)
                    result.modified.append(item)
                    result.all_items.append(item)
                else:
                    item = DiffItem(rel, DiffStatus.SAME, left_e, right_e)
                    result.same.append(item)
                    result.all_items.append(item)
            else:
                item = DiffItem(rel, DiffStatus.MODIFIED, left_e, right_e)
                result.modified.append(item)
                result.all_items.append(item)
            continue
        if use_checksum and left_e.checksum is not None and right_e.checksum is not None:
            if left_e.checksum != right_e.checksum:
                item = DiffItem(rel, DiffStatus.MODIFIED, left_e, right_e)
                result.modified.append(item)
                result.all_items.append(item)
            else:
                item = DiffItem(rel, DiffStatus.SAME, left_e, right_e)
                result.same.append(item)
                result.all_items.append(item)
        else:
            item = DiffItem(rel, DiffStatus.SAME, left_e, right_e)
            result.same.append(item)
            result.all_items.append(item)

    return result
