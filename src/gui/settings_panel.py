"""Панель настроек: контрольные суммы, удаление лишнего, dry-run."""

import tkinter as tk
from tkinter import ttk


class SettingsPanel(ttk.LabelFrame):
    """Настройки сравнения и синхронизации."""

    def __init__(self, parent, **kwargs):
        super().__init__(parent, text="Настройки", **kwargs)
        self._build_ui()

    def _build_ui(self):
        # Сравнение: контрольные суммы
        self.use_checksum = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            self, text="Использовать контрольные суммы при сравнении", variable=self.use_checksum
        ).grid(row=0, column=0, columnspan=2, sticky=tk.W, pady=2)

        self.checksum_algo = tk.StringVar(value="md5")
        frame_algo = ttk.Frame(self)
        frame_algo.grid(row=1, column=0, columnspan=2, sticky=tk.W, padx=20, pady=2)
        ttk.Label(frame_algo, text="Алгоритм:").pack(side=tk.LEFT, padx=(0, 8))
        ttk.Radiobutton(frame_algo, text="MD5", variable=self.checksum_algo, value="md5").pack(
            side=tk.LEFT, padx=4
        )
        ttk.Radiobutton(frame_algo, text="SHA-1", variable=self.checksum_algo, value="sha1").pack(
            side=tk.LEFT, padx=4
        )

        # Синхронизация: направление
        self.sync_reverse = tk.BooleanVar(value=False)
        frame_dir = ttk.Frame(self)
        frame_dir.grid(row=2, column=0, columnspan=2, sticky=tk.W, pady=4)
        ttk.Label(frame_dir, text="Направление:").pack(side=tk.LEFT, padx=(0, 8))
        ttk.Radiobutton(
            frame_dir,
            text="Источник → Приёмник",
            variable=self.sync_reverse,
            value=False,
        ).pack(side=tk.LEFT, padx=4)
        ttk.Radiobutton(
            frame_dir,
            text="Приёмник → Источник",
            variable=self.sync_reverse,
            value=True,
        ).pack(side=tk.LEFT, padx=4)

        # Синхронизация: удалять лишнее
        self.delete_extra = tk.BooleanVar(value=False)
        self._delete_extra_label = ttk.Checkbutton(
            self,
            text="Удалять лишние в приёмнике (нет в источнике)",
            variable=self.delete_extra,
        )
        self._delete_extra_label.grid(row=3, column=0, columnspan=2, sticky=tk.W, pady=4)
        self._update_delete_extra_label()
        self.sync_reverse.trace_add("write", lambda *a: self._update_delete_extra_label())

        self.dry_run = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            self,
            text="Только показать действия (dry-run), не выполнять",
            variable=self.dry_run,
        ).grid(row=4, column=0, columnspan=2, sticky=tk.W, pady=2)

    def _update_delete_extra_label(self):
        if self.sync_reverse.get():
            self._delete_extra_label.configure(
                text="Удалять лишние в источнике (нет в приёмнике)"
            )
        else:
            self._delete_extra_label.configure(
                text="Удалять лишние в приёмнике (нет в источнике)"
            )

    def get_use_checksum(self) -> bool:
        return self.use_checksum.get()

    def get_checksum_algo(self) -> str:
        return self.checksum_algo.get()

    def get_delete_extra(self) -> bool:
        return self.delete_extra.get()

    def get_sync_reverse(self) -> bool:
        """True = копировать из приёмника в источник (Приёмник → Источник)."""
        return self.sync_reverse.get()

    def get_dry_run(self) -> bool:
        return self.dry_run.get()
