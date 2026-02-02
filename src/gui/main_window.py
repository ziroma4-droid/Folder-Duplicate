"""Главное окно: два столбца (Источник / Приёмник), панель сверху, лог и папки (имена) снизу."""

import shutil
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path

from src.core.comparator import compare_directories, DiffResult
from src.core.sync_engine import SyncEngine
from src.core.logger import AppLogger
from src.gui.toolbar_panel import ToolbarPanel
from src.gui.column_file_list import ColumnFileList
from src.gui.log_view import LogView
from src.gui.conflict_dialog import ask_conflict_resolutions
from src.gui.folder_rename_panel import FolderRenamePanel


class MainWindow:
    """Два столбца со списками файлов, над ними — настройки и кнопки."""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Folder Duplicate — сравнение и синхронизация каталогов")
        self.root.minsize(900, 650)
        self.root.geometry("1100x900")

        self.source_path = tk.StringVar()
        self.target_path = tk.StringVar()
        self.diff_result: DiffResult | None = None
        self.conflict_resolutions: dict[str, str] = {}

        self._build_ui()

    def _build_ui(self):
        # Верхняя панель: чекбоксы и кнопки
        self.toolbar = ToolbarPanel(self.root, padding=6)
        self.toolbar.pack(fill=tk.X, padx=6, pady=4)
        self.toolbar.btn_compare.configure(command=self._on_compare)
        self.toolbar.btn_sync.configure(command=self._on_sync)

        legend = ttk.Label(
            self.root,
            text="Цвета: одинаковые = зелёный | только здесь = голубой/оранжевый | изменён = жёлтый | конфликт = красный \nDry-run — симуляция: в лог пишется, что было бы сделано",
            font=("", 8),
        )
        legend.pack(anchor=tk.W, padx=10, pady=0)

        # Два столбца: Источник и Приёмник
        frame_columns = ttk.Frame(self.root, padding=6)
        frame_columns.pack(fill=tk.BOTH, expand=True)

        self.column_source = ColumnFileList(
            frame_columns,
            title="Источник",
            path_var=self.source_path,
            side="left",
        )
        self.column_source.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 2))

        # Стрелки копирования (как в Total Commander)
        frame_arrows = ttk.Frame(frame_columns)
        frame_arrows.pack(side=tk.LEFT, fill=tk.Y, padx=4)
        ttk.Button(
            frame_arrows,
            text="→→→\nCopy",
            width=14,
            command=self._copy_left_to_right,
        ).pack(pady=8)
        ttk.Button(
            frame_arrows,
            text="←←←\nCopy",
            width=14,
            command=self._copy_right_to_left,
        ).pack(pady=8)

        self.column_target = ColumnFileList(
            frame_columns,
            title="Приёмник",
            path_var=self.target_path,
            side="right",
        )
        self.column_target.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(2, 0))

        # Снизу: вкладки Лог и Папки (имена)
        self.notebook_bottom = ttk.Notebook(self.root)
        self.notebook_bottom.pack(fill=tk.BOTH, expand=False, padx=6, pady=6)
        frame_log = ttk.Frame(self.notebook_bottom, padding=4)
        self.notebook_bottom.add(frame_log, text="Лог операций")
        self.log_view = LogView(frame_log, height=5)
        self.log_view.pack(fill=tk.BOTH, expand=True)
        self.folder_rename_panel = FolderRenamePanel(self.notebook_bottom, padding=8)
        self.notebook_bottom.add(self.folder_rename_panel, text="Папки (имена)")
        self.folder_rename_panel.set_path_vars(self.source_path, self.target_path)
        self.folder_rename_panel.set_on_rename(self._on_folder_rename_one)

    def _copy_left_to_right(self):
        """Копирует выбранные в левом списке файлы/папки в Приёмник с сохранением пути."""
        self._copy_between(
            from_tree=self.column_source.tree,
            from_dir_var=self.source_path,
            to_dir_var=self.target_path,
            direction="→ Приёмник",
        )

    def _copy_right_to_left(self):
        """Копирует выбранные в правом списке файлы/папки в Источник с сохранением пути."""
        self._copy_between(
            from_tree=self.column_target.tree,
            from_dir_var=self.target_path,
            to_dir_var=self.source_path,
            direction="→ Источник",
        )

    def _copy_between(self, from_tree, from_dir_var, to_dir_var, direction: str):
        from_dir = Path(from_dir_var.get().strip())
        to_dir = Path(to_dir_var.get().strip())
        if not from_dir.is_dir():
            messagebox.showerror("Ошибка", "Папка-источник не найдена.")
            return
        if not to_dir.is_dir():
            messagebox.showerror("Ошибка", "Папка-назначение не найдена.")
            return
        sel = from_tree.selection()
        if not sel:
            messagebox.showwarning("Внимание", "Выберите файлы или папки для копирования.")
            return
        rel_paths = []
        for iid in sel:
            vals = from_tree.item(iid, "values")
            if vals:
                rel_paths.append(vals[0])
        if not rel_paths:
            return
        # Сортируем так, чтобы вложенные пути шли после родительских (для папок)
        rel_paths.sort(key=lambda p: (len(Path(p).parts), p))
        copied = 0
        errors = []
        for rel in rel_paths:
            src = from_dir / rel
            dst = to_dir / rel
            if not src.exists():
                errors.append(f"Не найден: {rel}")
                continue
            try:
                if src.is_dir():
                    shutil.copytree(src, dst, dirs_exist_ok=True)
                else:
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, dst)
                copied += 1
                self.log_view.append_line(f"Копирование {direction}: {rel}")
            except Exception as e:
                errors.append(f"{rel}: {e}")
        if errors:
            messagebox.showwarning("Копирование", "Ошибки:\n" + "\n".join(errors[:10]))
        messagebox.showinfo("Копирование", f"Скопировано элементов: {copied}. См. лог.")

    def _on_compare(self):
        src = self.source_path.get().strip()
        tgt = self.target_path.get().strip()
        if not src or not tgt:
            messagebox.showwarning("Внимание", "Укажите обе папки (Источник и Приёмник).")
            return
        src_path = Path(src)
        tgt_path = Path(tgt)
        if not src_path.is_dir():
            messagebox.showerror("Ошибка", f"Папка не найдена: {src}")
            return
        if not tgt_path.is_dir():
            messagebox.showerror("Ошибка", f"Папка не найдена: {tgt}")
            return
        try:
            use_checksum = self.toolbar.get_use_checksum()
            checksum_algo = self.toolbar.get_checksum_algo()
            self.diff_result = compare_directories(
                src_path, tgt_path, use_checksum=use_checksum, checksum_algo=checksum_algo
            )
            self.column_source.set_diff_result(self.diff_result)
            self.column_target.set_diff_result(self.diff_result)
            messagebox.showinfo(
                "Сравнение",
                f"Готово. Только в источнике: {len(self.diff_result.only_left)}, "
                f"только в приёмнике: {len(self.diff_result.only_right)}, "
                f"изменённые: {len(self.diff_result.modified)}, "
                f"одинаковые: {len(self.diff_result.same)}, "
                f"конфликты: {len(self.diff_result.conflicting)}.",
            )
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def _on_sync(self):
        if self.diff_result is None:
            messagebox.showwarning("Внимание", "Сначала нажмите «Сравнить».")
            return
        src = self.source_path.get().strip()
        tgt = self.target_path.get().strip()
        if not src or not tgt:
            messagebox.showwarning("Внимание", "Укажите обе папки.")
            return
        src_path = Path(src)
        tgt_path = Path(tgt)
        if not src_path.is_dir() or not tgt_path.is_dir():
            messagebox.showerror("Ошибка", "Папки не найдены.")
            return
        if self.diff_result.has_conflicts():
            res = ask_conflict_resolutions(self.root, self.diff_result.conflicting)
            if res is not None:
                self.conflict_resolutions = res
        log_dir = Path(__file__).resolve().parents[2] / "logs"
        logger = AppLogger(log_dir, on_log_line=self.log_view.append_line)
        dry_run = self.toolbar.get_dry_run()
        delete_extra = self.toolbar.get_delete_extra()
        reverse = self.toolbar.get_sync_reverse()
        engine = SyncEngine(
            src_path,
            tgt_path,
            self.diff_result,
            logger,
            delete_extra_in_target=delete_extra,
            conflict_resolutions=self.conflict_resolutions,
            reverse=reverse,
        )
        try:
            messages = engine.run(dry_run=dry_run)
            mode = " (dry-run)" if dry_run else ""
            messagebox.showinfo(
                "Синхронизация",
                f"Выполнено{mode}: {len(messages)} операций. См. вкладку «Лог операций».",
            )
        except Exception as e:
            messagebox.showerror("Ошибка синхронизации", str(e))
            logger.log("error", str(e), result="error")

    def _on_folder_rename_one(self, full_path: str, new_name: str):
        """Переименовать одну папку по полному пути; логировать операцию."""
        path = Path(full_path)
        if not path.exists() or not path.is_dir():
            messagebox.showerror("Ошибка", f"Папка не найдена: {full_path}")
            return
        parent = path.parent
        new_path = parent / new_name
        if new_path == path:
            return
        if new_path.exists():
            messagebox.showerror(
                "Ошибка",
                f"Папка или файл с именем «{new_name}» уже существует.",
            )
            return
        log_dir = Path(__file__).resolve().parents[2] / "logs"
        logger = AppLogger(log_dir, on_log_line=self.log_view.append_line)
        dry_run = self.toolbar.get_dry_run()
        try:
            if not dry_run:
                path.rename(new_path)
            logger.log(
                "rename",
                str(path),
                target=str(new_path),
                result="success",
                dry_run=dry_run,
            )
            self.log_view.append_line(
                f"{'[DRY-RUN] ' if dry_run else ''}Переименовано: {path} → {new_path}"
            )
            messagebox.showinfo(
                "Переименование",
                f"Папка переименована{' (dry-run)' if dry_run else ''}.",
            )
        except OSError as e:
            messagebox.showerror("Ошибка переименования", str(e))
            logger.log("error", str(e), result="error")

    def run(self):
        self.root.mainloop()
