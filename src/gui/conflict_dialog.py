"""Диалог разрешения конфликтов: оставить / заменить / пропустить."""

import tkinter as tk
from tkinter import ttk
from typing import Callable, Optional

from src.core.comparator import DiffItem


RESOLVE_KEEP = "keep"
RESOLVE_REPLACE = "replace"
RESOLVE_SKIP = "skip"


class ConflictDialog(tk.Toplevel):
    """Модальный диалог выбора разрешения для каждого конфликта."""

    def __init__(
        self,
        parent,
        conflicts: list[DiffItem],
        on_apply: Callable[[dict[str, str]], None],
        **kwargs,
    ):
        super().__init__(parent, **kwargs)
        self.conflicts = conflicts
        self.on_apply = on_apply
        self.resolutions: dict[str, str] = {}  # relative_path -> keep|replace|skip
        self.title("Разрешение конфликтов")
        self.geometry("700x400")
        self.transient(parent)
        self.grab_set()
        self._build_ui()
        self._fill_defaults()

    def _build_ui(self):
        ttk.Label(
            self,
            text="Выберите действие для каждого конфликта: оставить в приёмнике, заменить из источника или пропустить.",
            wraplength=650,
        ).pack(anchor=tk.W, padx=8, pady=8)

        frame_tree = ttk.Frame(self)
        frame_tree.pack(fill=tk.BOTH, expand=True, padx=8, pady=4)
        columns = ("path", "action")
        self.tree = ttk.Treeview(frame_tree, columns=columns, show="headings", height=12)
        self.tree.heading("path", text="Путь")
        self.tree.heading("action", text="Действие")
        self.tree.column("path", width=450)
        self.tree.column("action", width=180)
        scroll_y = ttk.Scrollbar(frame_tree, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll_y.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)

        self.action_var = tk.StringVar(value=RESOLVE_SKIP)
        frame_actions = ttk.LabelFrame(self, text="Выбранный элемент", padding=8)
        frame_actions.pack(fill=tk.X, padx=8, pady=8)
        ttk.Radiobutton(
            frame_actions,
            text="Оставить в приёмнике",
            variable=self.action_var,
            value=RESOLVE_KEEP,
            command=self._on_choice,
        ).pack(anchor=tk.W)
        ttk.Radiobutton(
            frame_actions,
            text="Заменить из источника",
            variable=self.action_var,
            value=RESOLVE_REPLACE,
            command=self._on_choice,
        ).pack(anchor=tk.W)
        ttk.Radiobutton(
            frame_actions,
            text="Пропустить",
            variable=self.action_var,
            value=RESOLVE_SKIP,
            command=self._on_choice,
        ).pack(anchor=tk.W)

        frame_buttons = ttk.Frame(self)
        frame_buttons.pack(fill=tk.X, padx=8, pady=8)
        ttk.Button(frame_buttons, text="Применить все «Пропустить»", command=self._set_all_skip).pack(
            side=tk.LEFT, padx=4
        )
        ttk.Button(frame_buttons, text="Применить все «Заменить»", command=self._set_all_replace).pack(
            side=tk.LEFT, padx=4
        )
        ttk.Button(frame_buttons, text="OK", command=self._on_ok).pack(side=tk.RIGHT, padx=4)
        ttk.Button(frame_buttons, text="Отмена", command=self.destroy).pack(side=tk.RIGHT, padx=4)

        self.tree.bind("<<TreeviewSelect>>", self._on_select)

    def _fill_defaults(self):
        for item in self.conflicts:
            self.resolutions[item.relative_path] = RESOLVE_SKIP
            action_label = "Пропустить"
            self.tree.insert("", tk.END, values=(item.relative_path, action_label))

    def _action_label(self, action: str) -> str:
        if action == RESOLVE_KEEP:
            return "Оставить в приёмнике"
        if action == RESOLVE_REPLACE:
            return "Заменить из источника"
        return "Пропустить"

    def _on_choice(self):
        sel = self.tree.selection()
        if not sel:
            return
        item_id = sel[0]
        values = self.tree.item(item_id, "values")
        path = values[0] if values else ""
        if not path:
            return
        action = self.action_var.get()
        self.resolutions[path] = action
        self.tree.set(item_id, "action", self._action_label(action))

    def _on_select(self, event):
        sel = self.tree.selection()
        if not sel:
            return
        item_id = sel[0]
        idx = self.tree.index(item_id)
        if 0 <= idx < len(self.conflicts):
            action = self.resolutions.get(self.conflicts[idx].relative_path, RESOLVE_SKIP)
            self.action_var.set(action)

    def _set_all_skip(self):
        for i, item in enumerate(self.conflicts):
            self.resolutions[item.relative_path] = RESOLVE_SKIP
        for i, cid in enumerate(self.tree.get_children()):
            self.tree.set(cid, "action", "Пропустить")

    def _set_all_replace(self):
        for i, item in enumerate(self.conflicts):
            self.resolutions[item.relative_path] = RESOLVE_REPLACE
        for i, cid in enumerate(self.tree.get_children()):
            self.tree.set(cid, "action", "Заменить из источника")

    def _on_ok(self):
        resolutions = {}
        for i, item in enumerate(self.conflicts):
            rel = item.relative_path
            resolutions[rel] = self.resolutions.get(rel, RESOLVE_SKIP)
        self.on_apply(resolutions)
        self.destroy()


def ask_conflict_resolutions(parent, conflicts: list[DiffItem]) -> Optional[dict[str, str]]:
    """
    Показывает диалог разрешения конфликтов. Возвращает dict relative_path -> keep|replace|skip
    или None при отмене.
    """
    result: Optional[dict[str, str]] = None

    def on_apply(res: dict[str, str]):
        nonlocal result
        result = res

    dlg = ConflictDialog(parent, conflicts, on_apply)
    dlg.wait_window()
    return result
