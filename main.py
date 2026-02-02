#!/usr/bin/env python3
"""Точка входа: запуск GUI приложения Folder Duplicate."""

import sys
from pathlib import Path

# Добавляем корень проекта в путь для импорта src
project_root = Path(__file__).resolve().parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from src.gui.main_window import MainWindow


def main():
    app = MainWindow()
    app.run()


if __name__ == "__main__":
    main()
