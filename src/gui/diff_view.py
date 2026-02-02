"""Вид различий: дерево (Treeview) с колонками и раскраской по статусу."""

import tkinter as tk
from tkinter import ttk
from pathlib import Path
from typing import Optional

from src.core.comparator import DiffResult, DiffItem, DiffStatus


# Цвета по статусу (читаемые на светлом фоне)
STATUS_COLORS = {
    DiffStatus.ONLY_LEFT: "#e3f2fd",    # только в источнике — голубой
    DiffStatus.ONLY_RIGHT: "#fff3e0",   # только в приёмнике — оранжевый
    DiffStatus.MODIFIED: "#fff8e1",     # изменён — жёлтый
    DiffStatus.CONFLICT: "#ffebee",     # конфликт — красноватый
    DiffStatus.SAME: "#e8f5e9",         # одинаковый — светло-зелёный
}


class DiffView(ttk.Frame):
    """Виджет дерева различий: путь, статус, размер, хэш."""

    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self.diff_result: Optional[DiffResult] = None
        self._build_tree()

    def _build_tree(self):
        columns = ("path", "status", "size", "checksum")
        self.tree = ttk.Treeview(self, columns=columns, show="headings", height=20, selectmode="extended")
        self.tree.heading("path", text="Путь")
        self.tree.heading("status", text="Статус")
        self.tree.heading("size", text="Размер")
        self.tree.heading("checksum", text="Контрольная сумма")

        self.tree.column("path", width=350, minwidth=100)
        self.tree.column("status", width=120, minwidth=80)
        self.tree.column("size", width=100, minwidth=60)
        self.tree.column("checksum", width=120, minwidth=80)

        scroll_y = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.tree.yview)
        scroll_x = ttk.Scrollbar(self, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")
        scroll_x.grid(row=1, column=0, sticky="ew")
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._status_labels = {
            DiffStatus.ONLY_LEFT: "Только в источнике",
            DiffStatus.ONLY_RIGHT: "Только в приёмнике",
            DiffStatus.MODIFIED: "Изменён",
            DiffStatus.SAME: "Одинаковый",
            DiffStatus.CONFLICT: "Конфликт",
        }

        # Настраиваем теги для раскраски (ttk.Treeview поддерживает tags)
        for status, color in STATUS_COLORS.items():
            if color:
                self.tree.tag_configure(status.value, background=color)

    def set_diff_result(self, result: DiffResult):
        """Заполняет дерево данными из DiffResult."""
        self.diff_result = result
        for item in self.tree.get_children():
            self.tree.delete(item)

        for item in result.all_items:
            status_text = self._status_labels.get(item.status, item.status.value)
            size_str = ""
            checksum_str = ""
            if item.left:
                size_str = str(item.left.size) if not item.left.is_dir else "(папка)"
                checksum_str = (item.left.checksum or "")[:16]
            elif item.right:
                size_str = str(item.right.size) if not item.right.is_dir else "(папка)"
                checksum_str = (item.right.checksum or "")[:16]

            tag = (item.status.value,) if STATUS_COLORS.get(item.status) else ()
            self.tree.insert(
                "",
                tk.END,
                values=(item.relative_path, status_text, size_str, checksum_str),
                tags=tag,
            )
