"""Нормализация имён папок: даты (ДД_ММ_ГГГГ, ГГГГ-ММ-ДД → ГГГГ_ММ_ДД), регистр."""

import re
from pathlib import Path
from typing import Optional


# Паттерны дат в именах
# ДД_ММ_ГГГГ или ДД-ММ-ГГГГ (1-31, 1-12, 4 цифры года)
RE_DD_MM_YYYY = re.compile(
    r"\b(0?[1-9]|[12][0-9]|3[01])[_\-](0?[1-9]|1[0-2])[_\-](\d{4})\b"
)
# ГГГГ_ММ_ДД или ГГГГ-ММ-ДД
RE_YYYY_MM_DD = re.compile(
    r"\b(\d{4})[_\-](0?[1-9]|1[0-2])[_\-](0?[1-9]|[12][0-9]|3[01])\b"
)


def normalize_name_part(part: str) -> str:
    """Нормализует одну часть пути для сравнения: нижний регистр + дата в YYYY_MM_DD."""
    part_lower = part.lower()
    # Приводим даты к единому виду YYYY_MM_DD для сопоставления
    part_lower = _normalize_dates_in_string(part_lower)
    return part_lower


def _normalize_dates_in_string(s: str) -> str:
    """Все даты в строке приводятся к виду yyyy_mm_dd (нижний регистр, подчёркивания)."""
    # Сначала ДД_ММ_ГГГГ -> ГГГГ_ММ_ДД
    s = RE_DD_MM_YYYY.sub(r"\3_\2_\1", s)
    # ГГГГ-ММ-ДД -> ГГГГ_ММ_ДД
    s = RE_YYYY_MM_DD.sub(r"\1_\2_\3", s)
    return s


def normalize_path_for_matching(relative_path: str) -> str:
    """
    Нормализует относительный путь для сопоставления пар папок:
    каждая часть в нижнем регистре, даты в формате yyyy_mm_dd.
    """
    parts = Path(relative_path).parts
    normalized = [normalize_name_part(p) for p in parts]
    return str(Path(*normalized)).replace("\\", "/")


def get_folder_name(relative_path: str) -> str:
    """Возвращает последний сегмент пути (имя папки/файла)."""
    return Path(relative_path).name


def convert_date_dd_mm_yyyy_to_yyyy_mm_dd(name: str) -> Optional[str]:
    """
    Преобразует дату в имени из ДД_ММ_ГГГГ (или ДД-ММ-ГГГГ) в ГГГГ_ММ_ДД.
    Возвращает новое имя или None, если паттерн не найден.
    """
    m = RE_DD_MM_YYYY.search(name)
    if not m:
        return None
    dd, mm, yyyy = m.group(1), m.group(2), m.group(3)
    new_date = f"{yyyy}_{mm}_{dd}"
    return RE_DD_MM_YYYY.sub(new_date, name, count=1)


def convert_date_yyyy_mm_dd_dashes_to_underscores(name: str) -> Optional[str]:
    """
    Заменяет в имени даты формата ГГГГ-ММ-ДД на ГГГГ_ММ_ДД.
    Возвращает новое имя или None, если такого паттерна нет.
    """
    if "-" not in name:
        return None
    m = RE_YYYY_MM_DD.search(name)
    if not m:
        return None
    yyyy, mm, dd = m.group(1), m.group(2), m.group(3)
    new_date = f"{yyyy}_{mm}_{dd}"
    return RE_YYYY_MM_DD.sub(new_date, name, count=1)


def apply_case_to_match(name: str, reference: str) -> str:
    """
    Приводит регистр символов в name к регистру в reference (посимвольно).
    Если reference короче, остаток name не меняется.
    """
    result = []
    for i, c in enumerate(name):
        if i < len(reference):
            ref_c = reference[i]
            if ref_c.isupper():
                result.append(c.upper())
            else:
                result.append(c.lower())
        else:
            result.append(c)
    return "".join(result)


def set_case_lower(name: str) -> str:
    """Всё имя в нижний регистр."""
    return name.lower()


def set_case_upper(name: str) -> str:
    """Всё имя в верхний регистр."""
    return name.upper()
