"""Вид лога: текстовое поле с прокруткой для вывода операций."""

import tkinter as tk
from tkinter import ttk


class LogView(ttk.Frame):
    """Виджет для отображения лога операций."""

    def __init__(self, parent, height: int = 8, **kwargs):
        super().__init__(parent, **kwargs)
        self._height = height
        self._build_ui()

    def _build_ui(self):
        self.text = tk.Text(self, height=self._height, wrap=tk.WORD, state=tk.DISABLED)
        scroll_y = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.text.yview)
        scroll_x = ttk.Scrollbar(self, orient=tk.HORIZONTAL, command=self.text.xview)
        self.text.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

        self.text.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")
        scroll_x.grid(row=1, column=0, sticky="ew")
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

    def append_line(self, line: str):
        """Добавляет строку в конец лога (вызывать из главного потока)."""
        self.text.configure(state=tk.NORMAL)
        self.text.insert(tk.END, line.rstrip() + "\n")
        self.text.see(tk.END)
        self.text.configure(state=tk.DISABLED)

    def clear(self):
        """Очищает лог."""
        self.text.configure(state=tk.NORMAL)
        self.text.delete("1.0", tk.END)
        self.text.configure(state=tk.DISABLED)

    def get_all_text(self) -> str:
        return self.text.get("1.0", tk.END)
