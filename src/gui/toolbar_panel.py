"""Компактная панель сверху: чекбоксы, направление, кнопки Сравнить и Синхронизировать."""

import tkinter as tk
from tkinter import ttk


class ToolbarPanel(ttk.Frame):
    """Одна строка: настройки и основные кнопки."""

    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self._build_ui()

    def _build_ui(self):
        # Строка 1: чекбоксы и кнопки
        row0 = ttk.Frame(self)
        row0.pack(fill=tk.X, pady=4)

        self.use_checksum = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            row0, text="Контрольные суммы", variable=self.use_checksum, width=20
        ).pack(side=tk.LEFT, padx=4)
        self.checksum_algo = tk.StringVar(value="md5")
        ttk.Combobox(row0, textvariable=self.checksum_algo, values=("md5", "sha1"), width=6).pack(
            side=tk.LEFT, padx=2
        )

        self.sync_reverse = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            row0, text="Приёмник → Источник", variable=self.sync_reverse, width=22
        ).pack(side=tk.LEFT, padx=8)
        self.delete_extra = tk.BooleanVar(value=False)
        ttk.Checkbutton(row0, text="Удалять лишние", variable=self.delete_extra, width=16).pack(
            side=tk.LEFT, padx=4
        )
        self.dry_run = tk.BooleanVar(value=False)
        ttk.Checkbutton(row0, text="Dry-run", variable=self.dry_run, width=10).pack(
            side=tk.LEFT, padx=4
        )

        ttk.Separator(row0, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=8)
        self.btn_compare = ttk.Button(row0, text="Сравнить", width=12)
        self.btn_compare.pack(side=tk.LEFT, padx=4)
        self.btn_sync = ttk.Button(row0, text="Синхронизировать", width=16)
        self.btn_sync.pack(side=tk.LEFT, padx=4)

    def get_use_checksum(self) -> bool:
        return self.use_checksum.get()

    def get_checksum_algo(self) -> str:
        return self.checksum_algo.get().strip() or "md5"

    def get_delete_extra(self) -> bool:
        return self.delete_extra.get()

    def get_sync_reverse(self) -> bool:
        return self.sync_reverse.get()

    def get_dry_run(self) -> bool:
        return self.dry_run.get()
