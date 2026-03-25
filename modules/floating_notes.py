"""
floating_notes.py — Плавающие стикеры для быстрых заметок
Floating sticky notes widget for quick notes with pin/unpin functionality
"""

import os
import sys
import json
from pathlib import Path
from typing import Dict, List, Optional


def _is_wayland() -> bool:
    """True, если запущено под нативным Wayland (не XWayland)"""
    if sys.platform != 'linux':
        return False
    return (
        os.environ.get('XDG_SESSION_TYPE', '').lower() == 'wayland'
        or bool(os.environ.get('WAYLAND_DISPLAY'))
    )

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QListWidget,
    QListWidgetItem, QFileDialog, QMessageBox, QMenu, QApplication,
    QSizePolicy, QScrollArea, QFrame, QSplitter, QTextEdit
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer, QSettings, QPoint, QSize, QRect, QPropertyAnimation
from PyQt6.QtGui import QIcon, QColor, QFont, QCursor, QPalette
from PyQt6.QtWidgets import QGraphicsOpacityEffect

try:
    from gui_modules.themes import THEMES
    THEMES_AVAILABLE = True
except ImportError:
    THEMES_AVAILABLE = False
    THEMES = {'dark': ""}


# ═════════════════════════════════════════════════════════════════
# Цветовые палитры для каждой темы
# ═════════════════════════════════════════════════════════════════

NOTES_THEME_COLORS = {
    'dark': {
        'bg': '#1e1e1e',
        'text': '#d4d4d4',
        'header_bg': '#2d2d30',
        'header_text': '#d4d4d4',
        'hover': '#3e3e42',
        'border': '#3e3e42',
        'list_bg': '#252526',
        'list_item_hover': '#3e3e42',
        'list_selected_bg': '#094771',
        'list_selected_text': '#e0e0e0',
        'scrollbar': '#424242',
        'scrollbar_hover': '#555555',
    },
    'light': {
        'bg': '#f0f0f0',
        'text': '#000000',
        'header_bg': '#e0e0e0',
        'header_text': '#333333',
        'hover': '#e5e5e5',
        'border': '#d0d0d0',
        'list_bg': '#ffffff',
        'list_item_hover': '#e5e5e5',
        'list_selected_bg': '#007acc',
        'list_selected_text': '#ffffff',
        'scrollbar': '#c1c1c1',
        'scrollbar_hover': '#a8a8a8',
    },
    'blue': {
        'bg': '#e6f3ff',
        'text': '#000000',
        'header_bg': '#add6ff',
        'header_text': '#0056b3',
        'hover': '#cce5ff',
        'border': '#add6ff',
        'list_bg': '#f0f8ff',
        'list_item_hover': '#cce5ff',
        'list_selected_bg': '#0056b3',
        'list_selected_text': '#ffffff',
        'scrollbar': '#7ab8e8',
        'scrollbar_hover': '#5a9cd0',
    },
    'green': {
        'bg': '#f0fff0',
        'text': '#000000',
        'header_bg': '#90ee90',
        'header_text': '#228b22',
        'hover': '#d0f0d0',
        'border': '#90ee90',
        'list_bg': '#f5fff5',
        'list_item_hover': '#d0f0d0',
        'list_selected_bg': '#228b22',
        'list_selected_text': '#ffffff',
        'scrollbar': '#80c080',
        'scrollbar_hover': '#5aab5a',
    },
    'high_contrast': {
        'bg': '#000000',
        'text': '#ffffff',
        'header_bg': '#333333',
        'header_text': '#f2cc60',
        'hover': '#333333',
        'border': '#f2cc60',
        'list_bg': '#000000',
        'list_item_hover': '#333333',
        'list_selected_bg': '#f2cc60',
        'list_selected_text': '#000000',
        'scrollbar': '#666666',
        'scrollbar_hover': '#999999',
    },
    'absolute_white': {
        'bg': '#ffffff',
        'text': '#000000',
        'header_bg': '#f0f0f0',
        'header_text': '#000000',
        'hover': '#e5e5e5',
        'border': '#e0e0e0',
        'list_bg': '#ffffff',
        'list_item_hover': '#f5f5f5',
        'list_selected_bg': '#007acc',
        'list_selected_text': '#ffffff',
        'scrollbar': '#d0d0d0',
        'scrollbar_hover': '#b0b0b0',
    },
    'absolute_black': {
        'bg': '#000000',
        'text': '#ffffff',
        'header_bg': '#0a0a0a',
        'header_text': '#ffffff',
        'hover': '#1a1a1a',
        'border': '#333333',
        'list_bg': '#000000',
        'list_item_hover': '#1a1a1a',
        'list_selected_bg': '#ffffff',
        'list_selected_text': '#000000',
        'scrollbar': '#404040',
        'scrollbar_hover': '#606060',
    },
    'github_light': {
        'bg': '#f6f8fa',
        'text': '#24292e',
        'header_bg': '#e1e4e8',
        'header_text': '#24292e',
        'hover': '#f1f3f5',
        'border': '#e1e4e8',
        'list_bg': '#ffffff',
        'list_item_hover': '#f1f3f5',
        'list_selected_bg': '#0366d6',
        'list_selected_text': '#ffffff',
        'scrollbar': '#d1d5da',
        'scrollbar_hover': '#959da5',
    },
    'github_dark': {
        'bg': '#0d1117',
        'text': '#c9d1d9',
        'header_bg': '#161b22',
        'header_text': '#c9d1d9',
        'hover': '#21262d',
        'border': '#30363d',
        'list_bg': '#0d1117',
        'list_item_hover': '#21262d',
        'list_selected_bg': '#058619',
        'list_selected_text': '#ffffff',
        'scrollbar': '#40444b',
        'scrollbar_hover': '#6e7681',
    },
    'sepia': {
        'bg': '#fdf6e3',
        'text': '#654321',
        'header_bg': '#f4e4c1',
        'header_text': '#654321',
        'hover': '#f0ddb5',
        'border': '#e8d5a8',
        'list_bg': '#fffef9',
        'list_item_hover': '#f0ddb5',
        'list_selected_bg': '#b58900',
        'list_selected_text': '#fdf6e3',
        'scrollbar': '#d9c9a5',
        'scrollbar_hover': '#c4a575',
    },
    'nordic': {
        'bg': '#2e3440',
        'text': '#eceff4',
        'header_bg': '#3b4252',
        'header_text': '#eceff4',
        'hover': '#434c5e',
        'border': '#4c566a',
        'list_bg': '#3b4252',
        'list_item_hover': '#434c5e',
        'list_selected_bg': '#88c0d0',
        'list_selected_text': '#2e3440',
        'scrollbar': '#81a1c1',
        'scrollbar_hover': '#5e81ac',
    },
    'pink': {
        'bg': '#fff0f5',
        'text': '#c2185b',
        'header_bg': '#fce4ec',
        'header_text': '#c2185b',
        'hover': '#f8bbd0',
        'border': '#f48fb1',
        'list_bg': '#fffbfe',
        'list_item_hover': '#f8bbd0',
        'list_selected_bg': '#c2185b',
        'list_selected_text': '#ffffff',
        'scrollbar': '#f48fb1',
        'scrollbar_hover': '#ec407a',
    },
    'toxic': {
        'bg': '#0d001a',
        'text': '#22ff00',
        'header_bg': '#1a0033',
        'header_text': '#22ff00',
        'hover': '#330066',
        'border': '#660099',
        'list_bg': '#0d001a',
        'list_item_hover': '#330066',
        'list_selected_bg': '#9d00ff',
        'list_selected_text': '#22ff00',
        'scrollbar': '#660099',
        'scrollbar_hover': '#9d00ff',
    },
    'cosmic': {
        'bg': '#0a0015',
        'text': '#00d4ff',
        'header_bg': '#1a0033',
        'header_text': '#00d4ff',
        'hover': '#2d0052',
        'border': '#4d0099',
        'list_bg': '#0a0015',
        'list_item_hover': '#2d0052',
        'list_selected_bg': '#ff6ec7',
        'list_selected_text': '#000000',
        'scrollbar': '#4d0099',
        'scrollbar_hover': '#7700cc',
    },
    'chaos': {
        'bg': '#1a0033',
        'text': '#ff00ff',
        'header_bg': '#330066',
        'header_text': '#ff00ff',
        'hover': '#660099',
        'border': '#990099',
        'list_bg': '#1a0033',
        'list_item_hover': '#660099',
        'list_selected_bg': '#ffff00',
        'list_selected_text': '#000000',
        'scrollbar': '#990099',
        'scrollbar_hover': '#ff00ff',
    },
    'chaos_ultra': {
        'bg': '#0a0a0a',
        'text': '#00ff00',
        'header_bg': '#1a1a1a',
        'header_text': '#ff00ff',
        'hover': '#330033',
        'border': '#ff00ff',
        'list_bg': '#0a0a0a',
        'list_item_hover': '#330033',
        'list_selected_bg': '#00ffff',
        'list_selected_text': '#000000',
        'scrollbar': '#ff00ff',
        'scrollbar_hover': '#00ffff',
    },
}


class FloatingNotesWidget(QWidget):
    """
    Плавающее окно для стикеров с файлами заметок
    Встроенный просмотр содержимого и управление файлами из папки 'notes'
    """
    
    notes_closed = pyqtSignal()
    
    def __init__(self, main_window, notes_folder: str, theme: str = 'dark'):
        super().__init__()
        self.main_window = main_window
        self.notes_folder = Path(notes_folder)
        self.notes_folder.mkdir(exist_ok=True)
        self.current_theme = theme
        
        self.is_pinned = False
        self.loaded_files = []  # Текущие открытые файлы
        self.current_note = None  # Текущая открытая заметка
        self.hide_timer = QTimer()
        self.hide_timer.timeout.connect(self._auto_hide)
        self.hide_timer.setSingleShot(True)
        
        # Регулярные выражения для фильтра
        self.supported_extensions = ('.txt', '.md')
        
        self._setup_ui()
        self._load_notes()
        self._load_state()
        self._apply_theme()

        # Плавное появление.
        # На Wayland виджет дочерний — QGraphicsOpacityEffect работает штатно.
        # На Windows/X11 виджет — toplevel-окно: QGraphicsOpacityEffect там
        # игнорируется; вместо него используем нативное свойство windowOpacity.
        if _is_wayland():
            self._opacity_effect = QGraphicsOpacityEffect(self)
            self._opacity_effect.setOpacity(1.0)
            self.setGraphicsEffect(self._opacity_effect)
            self._fade_anim = QPropertyAnimation(self._opacity_effect, b"opacity", self)
        else:
            self._opacity_effect = None
            self.setWindowOpacity(1.0)
            self._fade_anim = QPropertyAnimation(self, b"windowOpacity", self)
        self._fade_anim.setDuration(160)
        
    def _setup_ui(self):
        """Создание интерфейса плавающего окна"""
        self.setWindowTitle("📌 Быстрые заметки")

        if _is_wayland():
            # На Wayland toplevel-окна нельзя позиционировать абсолютно.
            # Делаем виджет дочерним к главному окну — move() работает
            # в локальных координатах и полностью поддерживается.
            self.setParent(self.main_window)
            self.setWindowFlags(
                Qt.WindowType.FramelessWindowHint |
                Qt.WindowType.Widget
            )
        else:
            self.setWindowFlags(
                Qt.WindowType.FramelessWindowHint |
                Qt.WindowType.WindowStaysOnTopHint |
                Qt.WindowType.Tool
            )
        
        # Размер по умолчанию
        self.resize(620, 400)
        
        # ─ Layout ─
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # ─ Header ─
        header = QFrame()
        header.setMaximumHeight(32)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(6, 3, 6, 3)
        header_layout.setSpacing(2)
        
        title_label = QLabel("📝 Заметки")
        title_font = QFont()
        title_font.setPointSize(9)
        title_font.setBold(True)
        title_label.setFont(title_font)
        
        # Кнопки управления
        self.pin_btn = QPushButton("📌")
        self.pin_btn.setFixedSize(24, 24)
        self.pin_btn.setToolTip("Закрепить окно")
        self.pin_btn.clicked.connect(self._toggle_pin)
        
        add_btn = QPushButton("+")
        add_btn.setFixedSize(24, 24)
        add_btn.setToolTip("Добавить новую заметку")
        add_btn.clicked.connect(self._show_add_menu)
        
        close_btn = QPushButton("✕")
        close_btn.setFixedSize(24, 24)
        close_btn.setToolTip("Закрыть")
        close_btn.clicked.connect(self._hide_window)
        
        header_layout.addWidget(title_label)
        header_layout.addStretch()
        header_layout.addWidget(self.pin_btn)
        header_layout.addWidget(add_btn)
        header_layout.addWidget(close_btn)
        
        main_layout.addWidget(header)
        
        # ─ Main Content (Splitter) ─
        content_splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Left: Notes List
        self.notes_list = QListWidget()
        self.notes_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.notes_list.customContextMenuRequested.connect(self._show_context_menu)
        self.notes_list.itemClicked.connect(self._on_note_selected)
        
        # Right: Note Viewer
        viewer_frame = QFrame()
        viewer_layout = QVBoxLayout(viewer_frame)
        viewer_layout.setContentsMargins(0, 0, 0, 0)
        
        viewer_label = QLabel("📖 Просмотр")
        viewer_label_font = QFont()
        viewer_label_font.setPointSize(9)
        viewer_label_font.setBold(True)
        viewer_label.setFont(viewer_label_font)
        viewer_layout.addWidget(viewer_label)
        
        self.note_viewer = QTextEdit()
        self.note_viewer.setReadOnly(True)
        self.note_viewer.setPlaceholderText("Выберите заметку для просмотра")
        viewer_layout.addWidget(self.note_viewer)
        
        content_splitter.addWidget(self.notes_list)
        content_splitter.addWidget(viewer_frame)
        content_splitter.setSizes([280, 320])
        content_splitter.setStretchFactor(0, 1)
        content_splitter.setStretchFactor(1, 1)
        
        main_layout.addWidget(content_splitter)
        
        self.setLayout(main_layout)
    
    def _load_notes(self):
        """Загрузить список файлов заметок из папки"""
        self.notes_list.clear()
        self.loaded_files = []
        
        try:
            for file_path in sorted(self.notes_folder.glob('*')):
                if file_path.suffix.lower() in self.supported_extensions:
                    self.loaded_files.append(file_path)
                    
                    # Получить первую строку как preview
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            preview = f.readline().strip()[:40]
                    except:
                        preview = "(ошибка чтения)"
                    
                    # Иконка по типу файла
                    icon = "📄" if file_path.suffix == '.txt' else "📝"
                    
                    item_text = f"{icon} {file_path.name}\n  {preview}"
                    item = QListWidgetItem(item_text)
                    item.setData(256, str(file_path))  # Qt.UserRole + 1
                    self.notes_list.addItem(item)
        except Exception as e:
            print(f"Error loading notes: {e}")
    
    def _on_note_selected(self, item: QListWidgetItem):
        """Когда пользователь кликает на заметку - показать содержимое"""
        file_path = item.data(256)
        if file_path:
            self.current_note = Path(file_path)
            self._display_note_content(self.current_note)
    
    def _display_note_content(self, file_path: Path):
        """Показать содержимое заметки в просмотрщике"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            self.note_viewer.setPlainText(content)
        except Exception as e:
            self.note_viewer.setPlainText(f"Ошибка при чтении файла:\n{e}")
    
    def _show_add_menu(self):
        """Меню добавления новой заметки"""
        menu = QMenu()
        
        new_txt = menu.addAction("📄 Новая .txt заметка")
        new_md = menu.addAction("📝 Новая .md заметка")
        menu.addSeparator()
        add_existing = menu.addAction("➕ Добавить существующий файл")
        
        action = menu.exec(QCursor.pos())
        
        if action == new_txt:
            self._create_note('.txt')
        elif action == new_md:
            self._create_note('.md')
        elif action == add_existing:
            self._add_existing_note()
    
    def _create_note(self, ext: str):
        """Создать новый файл заметки"""
        from datetime import datetime
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"note_{timestamp}{ext}"
        file_path = self.notes_folder / filename
        
        try:
            # Создать файл с шаблоном
            if ext == '.md':
                content = f"# Заметка от {datetime.now().strftime('%d.%m.%Y %H:%M')}\n\n"
            else:
                content = f"Заметка от {datetime.now().strftime('%d.%m.%Y %H:%M')}\n\n"
            
            file_path.write_text(content, encoding='utf-8')
            self._load_notes()
            
            # Автоматически открыть в редакторе
            self._open_file_in_editor(file_path)
            
        except Exception as e:
            QMessageBox.warning(self, "Ошибка", f"Не удалось создать заметку:\n{e}")
    
    def _add_existing_note(self):
        """Добавить существующий файл в стикеры"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Выбрать заметку", str(self.notes_folder),
            "Text Files (*.txt);;Markdown Files (*.md);;All Files (*)"
        )
        
        if file_path:
            file_path = Path(file_path)
            
            # Если файл не в папке notes, скопировать его
            if file_path.parent != self.notes_folder:
                import shutil
                dest = self.notes_folder / file_path.name
                try:
                    shutil.copy(file_path, dest)
                except Exception as e:
                    QMessageBox.warning(self, "Ошибка", f"Не удалось копировать файл:\n{e}")
                    return
            
            self._load_notes()
    
    def _show_context_menu(self, position):
        """Контекстное меню для элемента списка"""
        item = self.notes_list.itemAt(position)
        if not item:
            return
        
        file_path = item.data(256)
        if not file_path:
            return
        
        menu = QMenu()
        
        open_editor = menu.addAction("📖 Открыть в редакторе")
        menu.addSeparator()
        rename_action = menu.addAction("🏷️ Переименовать")
        menu.addSeparator()
        delete_action = menu.addAction("🗑️ Удалить")
        
        action = menu.exec(self.notes_list.mapToGlobal(position))
        
        if action == open_editor:
            self._open_file_in_editor(Path(file_path))
        elif action == rename_action:
            self._rename_note(item, Path(file_path))
        elif action == delete_action:
            self._delete_note(item, Path(file_path))
    
    def _open_file_in_editor(self, file_path: Path):
        """Открыть файл в основном редакторе"""
        try:
            if hasattr(self.main_window, 'open_file_path'):
                self.main_window.open_file_path(str(file_path))
            else:
                QMessageBox.warning(self, "Ошибка", "Метод open_file_path не найден")
        except Exception as e:
            QMessageBox.warning(self, "Ошибка", f"Не удалось открыть файл:\n{e}")
    
    def _rename_note(self, item: QListWidgetItem, file_path: Path):
        """Переименовать файл заметки"""
        from PyQt6.QtWidgets import QInputDialog
        
        new_name, ok = QInputDialog.getText(
            self, "Переименовать",
            "Новое имя (с расширением):",
            text=file_path.name
        )
        
        if ok and new_name and new_name != file_path.name:
            try:
                new_path = file_path.parent / new_name
                file_path.rename(new_path)
                self._load_notes()
            except Exception as e:
                QMessageBox.warning(self, "Ошибка", f"Не удалось переименовать:\n{e}")
    
    def _delete_note(self, item: QListWidgetItem, file_path: Path):
        """Удалить файл заметки"""
        reply = QMessageBox.question(
            self, "Подтверждение",
            f"Удалить '{file_path.name}'?\nЭто действие нельзя отменить.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                file_path.unlink()
                self._load_notes()
                self.note_viewer.clear()
                self.current_note = None
            except Exception as e:
                QMessageBox.warning(self, "Ошибка", f"Не удалось удалить:\n{e}")
    
    def _toggle_pin(self):
        """Закрепить/открепить окно"""
        self.is_pinned = not self.is_pinned
        
        if self.is_pinned:
            self.pin_btn.setText("📍")
            self.pin_btn.setToolTip("Открепить окно")
            self.hide_timer.stop()
        else:
            self.pin_btn.setText("📌")
            self.pin_btn.setToolTip("Закрепить окно")
        
        self._save_state()
    
    def show(self):
        """Показать окно с плавным появлением"""
        if _is_wayland():
            self._opacity_effect.setOpacity(0.0)
        else:
            self.setWindowOpacity(0.0)
        super().show()
        self._fade_anim.setStartValue(0.0)
        self._fade_anim.setEndValue(1.0)
        self._fade_anim.start()

    def _hide_window(self):
        """Скрыть окно"""
        self.hide()
        self.notes_closed.emit()
    
    def _auto_hide(self):
        """Автоматически скрыть окно при отводе мыши (если не закреплено)"""
        if not self.is_pinned and self.isVisible():
            cursor_pos = QCursor.pos()
            widget_rect = self.geometry()
            
            if not widget_rect.contains(cursor_pos):
                self.hide()
                self.notes_closed.emit()
    
    def enterEvent(self, event):
        """При наведении мыши - отменить таймер автоскрытия"""
        self.hide_timer.stop()
        super().enterEvent(event)
    
    def leaveEvent(self, event):
        """При отводе мыши - запустить таймер скрытия (если не закреплено)"""
        if not self.is_pinned:
            self.hide_timer.start(300)  # Скрыть через 300ms
        super().leaveEvent(event)
    
    def set_theme(self, theme: str):
        """Изменить тему"""
        self.current_theme = theme
        self._apply_theme()
    
    def _apply_theme(self):
        """Применить текущую тему из палитры NOTES_THEME_COLORS"""
        # Получить цветовую палитру для текущей темы
        if self.current_theme not in NOTES_THEME_COLORS:
            self.current_theme = 'dark'  # Fallback
        
        colors = NOTES_THEME_COLORS[self.current_theme]
        
        # Стиль для основного окна
        window_style = f"""
            QWidget {{ 
                background-color: {colors['bg']}; 
                color: {colors['text']}; 
            }}
            QLabel {{ 
                color: {colors['header_text']}; 
            }}
        """
        self.setStyleSheet(window_style)
        
        # Стиль для Header
        header_style = f"""
            QFrame {{
                background-color: {colors['header_bg']};
                border-bottom: 1px solid {colors['border']};
            }}
        """
        
        # Стиль для кнопок (Pin, Add, Close)
        button_style = f"""
            QPushButton {{
                background-color: {colors['header_bg']};
                color: {colors['header_text']};
                border: none;
                border-radius: 2px;
                font-size: 11px;
                padding: 2px;
            }}
            QPushButton:hover {{
                background-color: {colors['hover']};
            }}
        """
        
        # Стиль для списка заметок
        list_style = f"""
            QListWidget {{
                background-color: {colors['list_bg']};
                color: {colors['text']};
                border: none;
            }}
            QListWidget::item {{
                padding: 4px;
                color: {colors['text']};
            }}
            QListWidget::item:hover {{
                background-color: {colors['list_item_hover']};
            }}
            QListWidget::item:selected {{
                background-color: {colors['list_selected_bg']};
                color: {colors['list_selected_text']};
            }}
            QScrollBar:vertical {{
                background-color: {colors['list_bg']};
                width: 10px;
                border: none;
            }}
            QScrollBar::handle:vertical {{
                background-color: {colors['scrollbar']};
                border-radius: 5px;
                min-height: 20px;
            }}
            QScrollBar::handle:vertical:hover {{
                background-color: {colors['scrollbar_hover']};
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
        """
        
        # Стиль для просмотрщика заметок
        viewer_style = f"""
            QTextEdit {{
                background-color: {colors['bg']};
                color: {colors['text']};
                border: none;
                font-size: 11px;
            }}
            QScrollBar:vertical {{
                background-color: {colors['bg']};
                width: 10px;
                border: none;
            }}
            QScrollBar::handle:vertical {{
                background-color: {colors['scrollbar']};
                border-radius: 5px;
                min-height: 20px;
            }}
            QScrollBar::handle:vertical:hover {{
                background-color: {colors['scrollbar_hover']};
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
        """
        
        # Применяем стили ко всем элементам
        for frame in self.findChildren(QFrame):
            if frame.objectName() != 'qt_scrollarea_viewport':
                frame.setStyleSheet(header_style)
        
        for btn in self.findChildren(QPushButton):
            btn.setStyleSheet(button_style)
        
        self.notes_list.setStyleSheet(list_style)
        self.note_viewer.setStyleSheet(viewer_style)
    
    def _save_state(self):
        """Сохранить состояние окна"""
        settings = QSettings("MD_Editor", "FloatingNotes")
        settings.setValue("is_pinned", self.is_pinned)
        settings.setValue("position", self.pos())
    
    def _load_state(self):
        """Загрузить состояние окна"""
        settings = QSettings("MD_Editor", "FloatingNotes")
        
        self.is_pinned = settings.value("is_pinned", False, type=bool)
        
        if self.is_pinned:
            self.pin_btn.setText("📍")
        
        # На Wayland виджет дочерний — сохранённые глобальные координаты
        # (X11/Windows) несовместимы; позиция вычисляется при каждом показе.
        if not _is_wayland():
            position = settings.value("position")
            if position:
                self.move(position)
    
    def _get_safe_position(self, button_pos):
        """Вычислить безопасную позицию окна, чтобы оно не выходило за экран"""
        # Получить размер экрана
        screen = QApplication.primaryScreen()
        screen_geometry = screen.geometry()
        
        # Появляемся справа от кнопки, выровнены по её верхнему краю
        x = button_pos.x() + 8
        y = button_pos.y()
        
        # Проверить выход за правый край — сдвинуть влево
        if x + self.width() > screen_geometry.right():
            x = button_pos.x() - self.width() - 8
        
        # Проверить выход за левый край
        if x < screen_geometry.left():
            x = screen_geometry.left() + 10
        
        # Проверить выход за нижний край
        if y + self.height() > screen_geometry.bottom():
            y = screen_geometry.bottom() - self.height() - 10
        
        # Проверить выход за верхний край
        if y < screen_geometry.top():
            y = screen_geometry.top() + 10
        
        return QPoint(x, y)



class NotesActivityButton(QPushButton):
    """
    Кнопка в activity bar для управления плавающими заметками
    """
    
    def __init__(self, main_window, notes_folder: str):
        super().__init__()
        self.main_window = main_window
        self.notes_folder = Path(notes_folder)
        self.current_theme = getattr(main_window, 'current_theme', 'dark')
        
        self.floating_widget = None
        self.show_timer = QTimer()
        self.show_timer.timeout.connect(self._show_floating_window)
        self.show_timer.setSingleShot(True)
        
        self._setup_ui()
    
    def _setup_ui(self):
        """Настройка кнопки"""
        self.setText("📌")
        self.setFixedSize(40, 32)
        self.setToolTip("Быстрые заметки\n(наведите мышь)")
        self.setProperty("activityBtn", True)
        # НЕ устанавливаем hardcoded стили - стили будут из Activity Bar
        
        self.clicked.connect(self._on_button_clicked)
    
    def _show_floating_window(self):
        """Показать плавающее окно"""
        if self.floating_widget is None:
            self.floating_widget = FloatingNotesWidget(
                self.main_window, 
                str(self.notes_folder),
                self.current_theme
            )
            self.floating_widget.notes_closed.connect(self._on_notes_closed)
        
        if _is_wayland():
            # Виджет дочерний — позиционируем в координатах главного окна.
            button_global = self.mapToGlobal(self.rect().topRight())
            pos_in_main = self.main_window.mapFromGlobal(button_global)
            fw = self.floating_widget
            # Справа от кнопки, выровнены по верхнему краю
            x = pos_in_main.x() + 8
            y = pos_in_main.y()
            # Не выходить за границы главного окна; если справа нет места — слева
            if x + fw.width() > self.main_window.width():
                x = pos_in_main.x() - fw.width() - 8
            x = max(0, x)
            y = max(0, min(y, self.main_window.height() - fw.height()))
            fw.move(x, y)
        else:
            # X11 / Windows: абсолютное позиционирование работает штатно
            button_pos = self.mapToGlobal(self.rect().topRight())
            safe_pos = self.floating_widget._get_safe_position(button_pos)
            self.floating_widget.move(safe_pos)
        
        self.floating_widget.show()
        self.floating_widget.raise_()
        self.floating_widget.activateWindow()
    
    def _on_button_clicked(self):
        """Клик по кнопке"""
        if self.floating_widget and self.floating_widget.isVisible():
            self.floating_widget.hide()
        else:
            self._show_floating_window()
    
    def _on_notes_closed(self):
        """Окно было закрыто"""
        pass
    
    def set_theme(self, theme: str):
        """Изменить тему"""
        self.current_theme = theme
        if self.floating_widget:
            self.floating_widget.set_theme(theme)
    
    def enterEvent(self, event):
        """При наведении на кнопку - показать окно"""
        if self.floating_widget is None or not self.floating_widget.isVisible():
            self.show_timer.start(300)  # Показать через 300ms
        super().enterEvent(event)
    
    def leaveEvent(self, event):
        """При отводе мыши от кнопки"""
        self.show_timer.stop()
        super().leaveEvent(event)