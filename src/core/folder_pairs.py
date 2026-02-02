"""Поиск пар папок с разными именами (регистр, формат даты) при сравнении двух директорий."""

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from .comparator import DiffResult
from .folder_name_utils import normalize_path_for_matching, get_folder_name


@dataclass
class FolderRenameCandidate:
    """Кандидат на переименование: сторона, путь, целевое имя (последний сегмент)."""
    side: Literal["source", "target"]
    relative_path: str
    target_name: str  # новое имя папки (только последний сегмент)


def find_folder_rename_candidates(diff_result: DiffResult) -> list[FolderRenameCandidate]:
    """
    Строит список папок для приведения имён:
    - Пары: папка только в источнике и папка только в приёмнике с «эквивалентным»
      путём (одинаковый после нормализации регистра и дат) — целевое имя = имя с другой стороны.
    - Одиночные: папки только в одной стороне без пары — целевое имя = текущее (можно менять действиями).
    """
    left_dirs = [
        item for item in diff_result.only_left
        if item.left is not None and item.left.is_dir
    ]
    right_dirs = [
        item for item in diff_result.only_right
        if item.right is not None and item.right.is_dir
    ]

    left_by_norm: dict[str, str] = {}
    for item in left_dirs:
        rel = item.relative_path
        left_by_norm[normalize_path_for_matching(rel)] = rel

    right_by_norm: dict[str, str] = {}
    for item in right_dirs:
        rel = item.relative_path
        right_by_norm[normalize_path_for_matching(rel)] = rel

    common_keys = set(left_by_norm) & set(right_by_norm)
    paired_left = set()
    paired_right = set()
    candidates: list[FolderRenameCandidate] = []

    for key in sorted(common_keys):
        left_rel = left_by_norm[key]
        right_rel = right_by_norm[key]
        if left_rel == right_rel:
            continue
        left_name = get_folder_name(left_rel)
        right_name = get_folder_name(right_rel)
        paired_left.add(left_rel)
        paired_right.add(right_rel)
        candidates.append(FolderRenameCandidate("source", left_rel, right_name))
        candidates.append(FolderRenameCandidate("target", right_rel, left_name))

    # Одиночные папки (без пары) — тоже показываем, чтобы можно было применить формат даты/регистр
    for item in left_dirs:
        rel = item.relative_path
        if rel not in paired_left:
            candidates.append(
                FolderRenameCandidate("source", rel, get_folder_name(rel))
            )
    for item in right_dirs:
        rel = item.relative_path
        if rel not in paired_right:
            candidates.append(
                FolderRenameCandidate("target", rel, get_folder_name(rel))
            )

    return candidates
