"""Виджет колонки: путь к папке, фильтр, список файлов со статусом, размером и датой изменения."""

import tkinter as tk
from tkinter import ttk, filedialog
from pathlib import Path
from datetime import datetime
from typing import Optional, Literal

from src.core.comparator import DiffResult, DiffStatus
from src.core.scanner import scan_directory


def _format_mtime(mtime: Optional[float]) -> str:
    """Форматирует timestamp в строку даты изменения."""
    if mtime is None:
        return ""
    try:
        return datetime.fromtimestamp(mtime).strftime("%d.%m.%Y %H:%M")
    except (OSError, ValueError):
        return ""


# Цвета по статусу (одинаковые — зелёный, остальные как раньше)
STATUS_COLORS = {
    DiffStatus.ONLY_LEFT: "#e3f2fd",
    DiffStatus.ONLY_RIGHT: "#fff3e0",
    DiffStatus.MODIFIED: "#fff8e1",
    DiffStatus.CONFLICT: "#ffebee",
    DiffStatus.SAME: "#e8f5e9",  # светло-зелёный для одинаковых
}

STATUS_LABELS = {
    DiffStatus.ONLY_LEFT: "Только здесь",
    DiffStatus.ONLY_RIGHT: "Только здесь",
    DiffStatus.MODIFIED: "Изменён",
    DiffStatus.SAME: "Одинаковый",
    DiffStatus.CONFLICT: "Конфликт",
}


class ColumnFileList(ttk.Frame):
    """
    Один столбец: выбор папки, фильтр, дерево файлов (путь, статус, размер).
    side="left" для источника, "right" для приёмника.
    """

    def __init__(self, parent, title: str, path_var: tk.StringVar, side: Literal["left", "right"], **kwargs):
        super().__init__(parent, **kwargs)
        self.title_text = title
        self.path_var = path_var
        self.side = side
        self._all_rows: list[tuple[str, str, str, str, tuple]] = []  # path, status, size, mtime_str, tags
        self._build_ui()

    def _build_ui(self):
        # Заголовок и путь
        header = ttk.Label(self, text=self.title_text, font=("", 10, "bold"))
        header.pack(anchor=tk.W, padx=4, pady=2)

        frame_path = ttk.Frame(self)
        frame_path.pack(fill=tk.X, pady=2)
        self.entry_path = ttk.Entry(frame_path, textvariable=self.path_var, width=45)
        self.entry_path.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
        self.entry_path.bind("<Return>", lambda e: self.load_directory())
        ttk.Button(frame_path, text="Обзор…", command=self._on_browse, width=8).pack(side=tk.RIGHT)

        # Фильтр по имени/пути
        frame_filter = ttk.Frame(self)
        frame_filter.pack(fill=tk.X, pady=2)
        ttk.Label(frame_filter, text="По имени:").pack(side=tk.LEFT, padx=(0, 4))
        self.filter_var = tk.StringVar()
        self.entry_filter = ttk.Entry(
            frame_filter, textvariable=self.filter_var, width=22
        )
        self.entry_filter.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)
        self.filter_var.trace_add("write", lambda *a: self._apply_filter())

        # Фильтр по статусу
        ttk.Label(frame_filter, text="По статусу:").pack(side=tk.LEFT, padx=(8, 4))
        self.status_filter_var = tk.StringVar(value="Все статусы")
        self.status_combo = ttk.Combobox(
            frame_filter,
            textvariable=self.status_filter_var,
            values=("Все статусы", "Одинаковый", "Только здесь", "Изменён", "Конфликт"),
            state="readonly",
            width=14,
        )
        self.status_combo.pack(side=tk.LEFT, padx=2)
        self.status_filter_var.trace_add("write", lambda *a: self._apply_filter())

        # Дерево: путь, статус, размер, дата изменения
        frame_tree = ttk.Frame(self)
        frame_tree.pack(fill=tk.BOTH, expand=True, pady=4)
        columns = ("path", "status", "size", "mtime")
        self.tree = ttk.Treeview(
            frame_tree, columns=columns, show="headings", height=18, selectmode="extended"
        )
        self.tree.heading("path", text="Путь / имя файла")
        self.tree.heading("status", text="Статус")
        self.tree.heading("size", text="Размер")
        self.tree.heading("mtime", text="Дата изменения")
        self.tree.column("path", width=200, minwidth=80)
        self.tree.column("status", width=90, minwidth=70)
        self.tree.column("size", width=65, minwidth=50)
        self.tree.column("mtime", width=120, minwidth=90)

        scroll_y = ttk.Scrollbar(frame_tree, orient=tk.VERTICAL, command=self.tree.yview)
        scroll_x = ttk.Scrollbar(frame_tree, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        scroll_x.pack(fill=tk.X)

        for status, color in STATUS_COLORS.items():
            self.tree.tag_configure(status.value, background=color)

    def _on_browse(self):
        path = filedialog.askdirectory(title=f"Выберите папку: {self.title_text}")
        if path:
            self.path_var.set(path)
            self.load_directory(Path(path))

    def load_directory(self, folder_path: Optional[Path] = None):
        """Показать список файлов в папке (без статуса). Вызывать при смене пути или до сравнения."""
        if folder_path is None:
            p = self.path_var.get().strip()
            folder_path = Path(p) if p else None
        self._all_rows.clear()
        for item in self.tree.get_children():
            self.tree.delete(item)
        if not folder_path or not folder_path.is_dir():
            return
        try:
            entries = scan_directory(folder_path, compute_checksum=False)
            for rel, entry in sorted(entries.items()):
                size_str = "(папка)" if entry.is_dir else str(entry.size)
                mtime_str = _format_mtime(entry.mtime)
                self._all_rows.append((rel, "—", size_str, mtime_str, ()))
            self._apply_filter()
        except OSError:
            pass

    def set_diff_result(self, result: Optional[DiffResult]):
        """Заполняет список файлами для этой стороны (left или right) с учётом статуса."""
        self._all_rows.clear()
        for item in self.tree.get_children():
            self.tree.delete(item)

        if not result:
            return

        if self.side == "left":
            items_with_side = [
                item for item in result.all_items
                if item.left is not None
            ]
        else:
            items_with_side = [
                item for item in result.all_items
                if item.right is not None
            ]

        for item in items_with_side:
            entry = item.left if self.side == "left" else item.right
            status_text = STATUS_LABELS.get(item.status, item.status.value)
            size_str = "(папка)" if entry.is_dir else str(entry.size)
            mtime_str = _format_mtime(entry.mtime)
            tag = (item.status.value,) if STATUS_COLORS.get(item.status) else ()
            self._all_rows.append((item.relative_path, status_text, size_str, mtime_str, tag))

        self._apply_filter()

    def _apply_filter(self):
        """Показывает строки по фильтру имени и по выбранному статусу."""
        for item in self.tree.get_children():
            self.tree.delete(item)
        q = self.filter_var.get().strip().lower()
        status_filter = self.status_filter_var.get().strip()
        for path, status, size, mtime_str, tag in self._all_rows:
            if q and q not in path.lower():
                continue
            if status_filter and status_filter != "Все статусы" and status != status_filter:
                continue
            self.tree.insert("", tk.END, values=(path, status, size, mtime_str), tags=tag)
