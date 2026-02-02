"""Панель переименования папок: список папок с путём на диске, ручное переименование во всплывающем окне."""

import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
from typing import Callable, Optional

from src.core.scanner import scan_directory


class FolderRenamePanel(ttk.LabelFrame):
    """
    Панель: список папок (сторона + путь на диске), кнопка «Переименовать» —
    открывает окно с текущим путём и полем для нового имени папки.
    """

    def __init__(self, parent, **kwargs):
        super().__init__(parent, text="Переименование папок", **kwargs)
        self._source_path_var: Optional[tk.StringVar] = None
        self._target_path_var: Optional[tk.StringVar] = None
        self._folders: list[tuple[str, str]] = []  # (side, full_path)
        self._on_rename: Optional[Callable[[str, str], None]] = None
        self._build_ui()

    def set_path_vars(self, source_var: tk.StringVar, target_var: tk.StringVar):
        """Передать переменные путей Источника и Приёмника для построения списка."""
        self._source_path_var = source_var
        self._target_path_var = target_var

    def _build_ui(self):
        hint = ttk.Label(
            self,
            text="Укажите папки выше, нажмите «Обновить список» — выберите папку и нажмите «Переименовать».",
            font=("", 8),
        )
        hint.pack(anchor=tk.W, padx=4, pady=2)

        frame_btns = ttk.Frame(self)
        frame_btns.pack(fill=tk.X, pady=4)
        ttk.Button(
            frame_btns,
            text="Обновить список",
            command=self._refresh_list,
        ).pack(side=tk.LEFT, padx=2)
        ttk.Button(
            frame_btns,
            text="Переименовать",
            command=self._on_rename_click,
        ).pack(side=tk.LEFT, padx=2)

        frame_tree = ttk.Frame(self)
        frame_tree.pack(fill=tk.BOTH, expand=True, pady=4)
        columns = ("side", "path")
        self.tree = ttk.Treeview(
            frame_tree,
            columns=columns,
            show="headings",
            height=12,
            selectmode="browse",
        )
        self.tree.heading("side", text="Сторона")
        self.tree.heading("path", text="Путь на диске")
        self.tree.column("side", width=90)
        self.tree.column("path", width=500)
        scroll_y = ttk.Scrollbar(frame_tree, orient=tk.VERTICAL, command=self.tree.yview)
        scroll_x = ttk.Scrollbar(frame_tree, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        scroll_x.pack(fill=tk.X)

    def _refresh_list(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        self._folders.clear()
        if not self._source_path_var or not self._target_path_var:
            return
        src = self._source_path_var.get().strip()
        tgt = self._target_path_var.get().strip()
        if not src or not tgt:
            return
        src_path = Path(src)
        tgt_path = Path(tgt)
        if not src_path.is_dir():
            messagebox.showwarning("Внимание", "Папка «Источник» не найдена.")
            return
        if not tgt_path.is_dir():
            messagebox.showwarning("Внимание", "Папка «Приёмник» не найдена.")
            return
        side_label = {"source": "Источник", "target": "Приёмник"}
        for base_path, side in [(src_path, "source"), (tgt_path, "target")]:
            try:
                entries = scan_directory(base_path, compute_checksum=False)
                for rel, entry in sorted(entries.items()):
                    if not entry.is_dir:
                        continue
                    full = (base_path / rel).resolve()
                    self._folders.append((side, str(full)))
                    self.tree.insert(
                        "",
                        tk.END,
                        values=(side_label[side], str(full)),
                    )
            except OSError:
                pass

    def _get_selected_path(self) -> Optional[tuple[str, str]]:
        """Возвращает (side, full_path) для выбранной строки или None."""
        sel = self.tree.selection()
        if not sel:
            return None
        iid = sel[0]
        idx = self.tree.index(iid)
        if idx < 0 or idx >= len(self._folders):
            return None
        return self._folders[idx]

    def _on_rename_click(self):
        selected = self._get_selected_path()
        if not selected:
            messagebox.showwarning("Внимание", "Выберите папку в списке.")
            return
        side, full_path = selected
        path = Path(full_path)
        if not path.exists() or not path.is_dir():
            messagebox.showerror("Ошибка", f"Папка не найдена: {full_path}")
            return
        current_name = path.name
        self._show_rename_dialog(full_path, current_name)

    def _show_rename_dialog(self, full_path: str, current_name: str):
        dlg = tk.Toplevel(self)
        dlg.title("Переименовать папку")
        dlg.transient(self.winfo_toplevel())
        dlg.grab_set()
        ttk.Label(dlg, text="Путь на диске:").pack(anchor=tk.W, padx=8, pady=4)
        ttk.Label(dlg, text=full_path, wraplength=500).pack(
            anchor=tk.W, padx=8, pady=2
        )
        ttk.Label(dlg, text="Новое имя папки:").pack(anchor=tk.W, padx=8, pady=4)
        new_name_var = tk.StringVar(value=current_name)
        entry = ttk.Entry(dlg, textvariable=new_name_var, width=50)
        entry.pack(fill=tk.X, padx=8, pady=4)
        entry.select_range(0, tk.END)
        entry.focus_set()

        def ok():
            new_name = new_name_var.get().strip()
            if not new_name:
                messagebox.showwarning("Внимание", "Введите новое имя.", parent=dlg)
                return
            if new_name == current_name:
                dlg.destroy()
                return
            dlg.destroy()
            if self._on_rename:
                self._on_rename(full_path, new_name)
            self._refresh_list()

        def cancel():
            dlg.destroy()

        f_btn = ttk.Frame(dlg)
        f_btn.pack(fill=tk.X, padx=8, pady=8)
        ttk.Button(f_btn, text="OK", command=ok).pack(side=tk.RIGHT, padx=4)
        ttk.Button(f_btn, text="Отмена", command=cancel).pack(side=tk.RIGHT)
        dlg.bind("<Return>", lambda e: ok())
        dlg.bind("<Escape>", lambda e: cancel())

    def set_on_rename(self, callback: Callable[[str, str], None]):
        """Вызывается при подтверждении переименования: callback(full_path, new_name)."""
        self._on_rename = callback
