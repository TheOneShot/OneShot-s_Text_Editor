"""
floating_notes.py — Плавающие стикеры для быстрых заметок

Ключевые улучшения v2:
  - Единая координация hover между кнопкой и окном через notify_hover_enter/leave
  - Drag-to-move по области заголовка (mousePressEvent / mouseMoveEvent)
  - Fade-анимация появления/скрытия через QPropertyAnimation
  - Правильная позиция появления: справа от кнопки (для вертикального Activity Bar)
  - _apply_theme через objectName — не перетирает стили вложенных виджетов
  - _load_state проверяет что сохранённая позиция находится на видимом экране
  - Увеличенная задержка hover (600ms) — комфортное перемещение мышью
  - WA_ShowWithoutActivating — окно не захватывает фокус при появлении
"""

import os
from pathlib import Path
from typing import Optional

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QListWidget,
    QListWidgetItem, QFileDialog, QMessageBox, QMenu, QApplication,
    QFrame, QSplitter, QTextEdit,
)
from PyQt6.QtCore import (
    Qt, pyqtSignal, QTimer, QSettings, QPoint, QRect,
    QPropertyAnimation, QEasingCurve,
)
from PyQt6.QtGui import QFont, QCursor

try:
    from themes import THEMES
    THEMES_AVAILABLE = True
except ImportError:
    THEMES_AVAILABLE = False
    THEMES = {'dark': ""}


# ═════════════════════════════════════════════════════════════════
# Цветовые палитры (без изменений)
# ═════════════════════════════════════════════════════════════════

NOTES_THEME_COLORS = {
    'dark': {
        'bg': '#1e1e1e', 'text': '#d4d4d4',
        'header_bg': '#2d2d30', 'header_text': '#d4d4d4',
        'hover': '#3e3e42', 'border': '#3e3e42',
        'list_bg': '#252526', 'list_item_hover': '#3e3e42',
        'list_selected_bg': '#094771', 'list_selected_text': '#e0e0e0',
        'scrollbar': '#424242', 'scrollbar_hover': '#555555',
    },
    'light': {
        'bg': '#f0f0f0', 'text': '#000000',
        'header_bg': '#e0e0e0', 'header_text': '#333333',
        'hover': '#e5e5e5', 'border': '#d0d0d0',
        'list_bg': '#ffffff', 'list_item_hover': '#e5e5e5',
        'list_selected_bg': '#007acc', 'list_selected_text': '#ffffff',
        'scrollbar': '#c1c1c1', 'scrollbar_hover': '#a8a8a8',
    },
    'blue': {
        'bg': '#e6f3ff', 'text': '#000000',
        'header_bg': '#add6ff', 'header_text': '#0056b3',
        'hover': '#cce5ff', 'border': '#add6ff',
        'list_bg': '#f0f8ff', 'list_item_hover': '#cce5ff',
        'list_selected_bg': '#0056b3', 'list_selected_text': '#ffffff',
        'scrollbar': '#7ab8e8', 'scrollbar_hover': '#5a9cd0',
    },
    'green': {
        'bg': '#f0fff0', 'text': '#000000',
        'header_bg': '#90ee90', 'header_text': '#228b22',
        'hover': '#d0f0d0', 'border': '#90ee90',
        'list_bg': '#f5fff5', 'list_item_hover': '#d0f0d0',
        'list_selected_bg': '#228b22', 'list_selected_text': '#ffffff',
        'scrollbar': '#80c080', 'scrollbar_hover': '#5aab5a',
    },
    'high_contrast': {
        'bg': '#000000', 'text': '#ffffff',
        'header_bg': '#333333', 'header_text': '#f2cc60',
        'hover': '#333333', 'border': '#f2cc60',
        'list_bg': '#000000', 'list_item_hover': '#333333',
        'list_selected_bg': '#f2cc60', 'list_selected_text': '#000000',
        'scrollbar': '#666666', 'scrollbar_hover': '#999999',
    },
    'absolute_white': {
        'bg': '#ffffff', 'text': '#000000',
        'header_bg': '#f0f0f0', 'header_text': '#000000',
        'hover': '#e5e5e5', 'border': '#e0e0e0',
        'list_bg': '#ffffff', 'list_item_hover': '#f5f5f5',
        'list_selected_bg': '#007acc', 'list_selected_text': '#ffffff',
        'scrollbar': '#d0d0d0', 'scrollbar_hover': '#b0b0b0',
    },
    'absolute_black': {
        'bg': '#000000', 'text': '#ffffff',
        'header_bg': '#0a0a0a', 'header_text': '#ffffff',
        'hover': '#1a1a1a', 'border': '#333333',
        'list_bg': '#000000', 'list_item_hover': '#1a1a1a',
        'list_selected_bg': '#ffffff', 'list_selected_text': '#000000',
        'scrollbar': '#404040', 'scrollbar_hover': '#606060',
    },
    'github_light': {
        'bg': '#f6f8fa', 'text': '#24292e',
        'header_bg': '#e1e4e8', 'header_text': '#24292e',
        'hover': '#f1f3f5', 'border': '#e1e4e8',
        'list_bg': '#ffffff', 'list_item_hover': '#f1f3f5',
        'list_selected_bg': '#0366d6', 'list_selected_text': '#ffffff',
        'scrollbar': '#d1d5da', 'scrollbar_hover': '#959da5',
    },
    'github_dark': {
        'bg': '#0d1117', 'text': '#c9d1d9',
        'header_bg': '#161b22', 'header_text': '#c9d1d9',
        'hover': '#21262d', 'border': '#30363d',
        'list_bg': '#0d1117', 'list_item_hover': '#21262d',
        'list_selected_bg': '#058619', 'list_selected_text': '#ffffff',
        'scrollbar': '#40444b', 'scrollbar_hover': '#6e7681',
    },
    'sepia': {
        'bg': '#fdf6e3', 'text': '#654321',
        'header_bg': '#f4e4c1', 'header_text': '#654321',
        'hover': '#f0ddb5', 'border': '#e8d5a8',
        'list_bg': '#fffef9', 'list_item_hover': '#f0ddb5',
        'list_selected_bg': '#b58900', 'list_selected_text': '#fdf6e3',
        'scrollbar': '#d9c9a5', 'scrollbar_hover': '#c4a575',
    },
    'nordic': {
        'bg': '#2e3440', 'text': '#eceff4',
        'header_bg': '#3b4252', 'header_text': '#eceff4',
        'hover': '#434c5e', 'border': '#4c566a',
        'list_bg': '#3b4252', 'list_item_hover': '#434c5e',
        'list_selected_bg': '#88c0d0', 'list_selected_text': '#2e3440',
        'scrollbar': '#81a1c1', 'scrollbar_hover': '#5e81ac',
    },
    'pink': {
        'bg': '#fff0f5', 'text': '#c2185b',
        'header_bg': '#fce4ec', 'header_text': '#c2185b',
        'hover': '#f8bbd0', 'border': '#f48fb1',
        'list_bg': '#fffbfe', 'list_item_hover': '#f8bbd0',
        'list_selected_bg': '#c2185b', 'list_selected_text': '#ffffff',
        'scrollbar': '#f48fb1', 'scrollbar_hover': '#ec407a',
    },
    'toxic': {
        'bg': '#0d001a', 'text': '#22ff00',
        'header_bg': '#1a0033', 'header_text': '#22ff00',
        'hover': '#330066', 'border': '#660099',
        'list_bg': '#0d001a', 'list_item_hover': '#330066',
        'list_selected_bg': '#9d00ff', 'list_selected_text': '#22ff00',
        'scrollbar': '#660099', 'scrollbar_hover': '#9d00ff',
    },
    'cosmic': {
        'bg': '#0a0015', 'text': '#00d4ff',
        'header_bg': '#1a0033', 'header_text': '#00d4ff',
        'hover': '#2d0052', 'border': '#4d0099',
        'list_bg': '#0a0015', 'list_item_hover': '#2d0052',
        'list_selected_bg': '#ff6ec7', 'list_selected_text': '#000000',
        'scrollbar': '#4d0099', 'scrollbar_hover': '#7700cc',
    },
    'chaos': {
        'bg': '#1a0033', 'text': '#ff00ff',
        'header_bg': '#330066', 'header_text': '#ff00ff',
        'hover': '#660099', 'border': '#990099',
        'list_bg': '#1a0033', 'list_item_hover': '#660099',
        'list_selected_bg': '#ffff00', 'list_selected_text': '#000000',
        'scrollbar': '#990099', 'scrollbar_hover': '#ff00ff',
    },
    'chaos_ultra': {
        'bg': '#0a0a0a', 'text': '#00ff00',
        'header_bg': '#1a1a1a', 'header_text': '#ff00ff',
        'hover': '#330033', 'border': '#ff00ff',
        'list_bg': '#0a0a0a', 'list_item_hover': '#330033',
        'list_selected_bg': '#00ffff', 'list_selected_text': '#000000',
        'scrollbar': '#ff00ff', 'scrollbar_hover': '#00ffff',
    },
}


# ─────────────────────────────────────────────────────────────────
# FloatingNotesWidget
# ─────────────────────────────────────────────────────────────────

class FloatingNotesWidget(QWidget):
    """
    Плавающее окно-стикер для быстрых заметок.

    Поведение:
      • Появляется по hover над NotesActivityButton (с задержкой SHOW_DELAY_MS)
      • Прячется через HIDE_DELAY_MS после того, как мышь ушла и с кнопки, и с окна
      • Перетаскивается за область заголовка (32 px сверху)
      • Fade-анимация при показе и скрытии
      • Закреплённое окно (is_pinned=True) не прячется автоматически
    """

    notes_closed = pyqtSignal()

    # ── Константы тайминга ────────────────────────────────────────
    SHOW_DELAY_MS  = 300   # задержка перед показом при hover
    HIDE_DELAY_MS  = 600   # задержка перед скрытием при уходе мыши
    FADE_DURATION  = 160   # длительность fade-анимации (мс)

    def __init__(self, main_window, notes_folder: str, theme: str = 'dark'):
        super().__init__()
        self.main_window    = main_window
        self.notes_folder   = Path(notes_folder)
        self.notes_folder.mkdir(exist_ok=True)
        self.current_theme  = theme

        self.is_pinned      = False
        self.loaded_files   = []
        self.current_note: Optional[Path] = None

        # Drag-to-move state
        self._drag_active   = False
        self._drag_offset   = QPoint()

        # Обратная ссылка на кнопку-источник (устанавливается снаружи)
        self._source_button: Optional['NotesActivityButton'] = None

        # ── Таймер автоскрытия ────────────────────────────────────
        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self._do_hide)

        # ── Fade-анимация ─────────────────────────────────────────
        self._anim = QPropertyAnimation(self, b"windowOpacity", self)
        self._anim.setDuration(self.FADE_DURATION)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)

        self.supported_extensions = ('.txt', '.md')

        self._setup_ui()
        self._load_notes()
        self._load_state()
        self._apply_theme()

    # ─────────────────────────────────────────────────────────────
    # UI
    # ─────────────────────────────────────────────────────────────

    def _setup_ui(self):
        self.setWindowTitle("📌 Быстрые заметки")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        # Окно появляется без захвата фокуса
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.resize(620, 400)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ── Header ───────────────────────────────────────────────
        # objectName задан явно — стили применяются точечно, без findChildren
        header = QFrame()
        header.setObjectName("notes_header")
        header.setFixedHeight(32)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(8, 3, 6, 3)
        header_layout.setSpacing(2)

        title_label = QLabel("📝 Заметки")
        title_font = QFont()
        title_font.setPointSize(9)
        title_font.setBold(True)
        title_label.setFont(title_font)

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

        # ── Content splitter ─────────────────────────────────────
        content_splitter = QSplitter(Qt.Orientation.Horizontal)

        self.notes_list = QListWidget()
        self.notes_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.notes_list.customContextMenuRequested.connect(self._show_context_menu)
        self.notes_list.itemClicked.connect(self._on_note_selected)

        viewer_frame = QFrame()
        viewer_frame.setObjectName("notes_viewer_frame")
        viewer_layout = QVBoxLayout(viewer_frame)
        viewer_layout.setContentsMargins(0, 0, 0, 0)
        viewer_layout.setSpacing(0)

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

    # ─────────────────────────────────────────────────────────────
    # Hover-координация (единая точка для кнопки и окна)
    # ─────────────────────────────────────────────────────────────

    def notify_hover_enter(self):
        """
        Вызывается когда мышь вошла в зону интереса —
        либо из enterEvent самого окна, либо из enterEvent кнопки.
        Отменяет запланированное скрытие.
        """
        self._hide_timer.stop()

    def notify_hover_leave(self):
        """
        Вызывается когда мышь покинула зону интереса —
        либо из leaveEvent окна, либо из leaveEvent кнопки.
        Планирует скрытие (если окно не закреплено).
        """
        if not self.is_pinned:
            self._hide_timer.start(self.HIDE_DELAY_MS)

    def enterEvent(self, event):
        self.notify_hover_enter()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.notify_hover_leave()
        super().leaveEvent(event)

    def _do_hide(self):
        """
        Реальная проверка перед скрытием.
        Отменяем скрытие если курсор всё ещё над окном или кнопкой.
        """
        if self.is_pinned:
            return
        cursor = QCursor.pos()
        if self.geometry().contains(cursor):
            return
        if self._source_button and self._source_button.isVisible():
            btn_tl = self._source_button.mapToGlobal(QPoint(0, 0))
            btn_rect = QRect(btn_tl, self._source_button.size())
            if btn_rect.contains(cursor):
                return
        self._fade_out()

    # ─────────────────────────────────────────────────────────────
    # Анимации показа / скрытия
    # ─────────────────────────────────────────────────────────────

    def show_animated(self):
        """Плавное появление с fade-in."""
        self._anim.stop()
        # disconnect() бросает TypeError (PyQt6) или RuntimeError (PyQt5)
        # если сигнал ни к чему не подключён — просто игнорируем
        try:
            self._anim.finished.disconnect()
        except (RuntimeError, TypeError):
            pass
        self.setWindowOpacity(0.0)
        self.show()
        self.raise_()
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.start()

    def _fade_out(self):
        """Плавное исчезновение с fade-out."""
        self._anim.stop()
        try:
            self._anim.finished.disconnect()
        except (RuntimeError, TypeError):
            pass
        self._anim.setStartValue(self.windowOpacity())
        self._anim.setEndValue(0.0)
        self._anim.finished.connect(self._on_fade_out_done)
        self._anim.start()

    def _on_fade_out_done(self):
        try:
            self._anim.finished.disconnect(self._on_fade_out_done)
        except (RuntimeError, TypeError):
            pass
        # Скрываем только если анимация действительно дошла до 0
        if self.windowOpacity() < 0.05:
            self.hide()
            self.setWindowOpacity(1.0)
            self.notes_closed.emit()

    def _hide_window(self):
        """Скрыть по кнопке ✕ (с анимацией)."""
        self._hide_timer.stop()
        self._fade_out()

    # ─────────────────────────────────────────────────────────────
    # Drag-to-move (только по области заголовка)
    # ─────────────────────────────────────────────────────────────

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            # Активируем drag только если клик в пределах header (32 px)
            if event.position().y() <= 32:
                self._drag_active = True
                self._drag_offset = (
                    event.globalPosition().toPoint() - self.frameGeometry().topLeft()
                )
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._drag_active and (event.buttons() & Qt.MouseButton.LeftButton):
            new_pos = event.globalPosition().toPoint() - self._drag_offset
            self.move(new_pos)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._drag_active:
            self._drag_active = False
            self._save_state()   # сохраняем новую позицию
            event.accept()
            return
        super().mouseReleaseEvent(event)

    # ─────────────────────────────────────────────────────────────
    # Позиционирование
    # ─────────────────────────────────────────────────────────────

    def _get_safe_position(self, source_button: QWidget) -> QPoint:
        """
        Вычисляет позицию окна справа от source_button (Activity Bar слева).
        Гарантирует, что окно не выходит за границы рабочей области экрана.
        """
        btn_tl = source_button.mapToGlobal(QPoint(0, 0))
        btn_rect = QRect(btn_tl, source_button.size())

        # Экран, на котором находится кнопка
        screen = QApplication.screenAt(btn_tl) or QApplication.primaryScreen()
        sg = screen.availableGeometry()

        w, h = self.width(), self.height()

        # Базовая позиция: справа от кнопки, выровнено по её верху
        x = btn_rect.right() + 6
        y = btn_rect.top()

        # Не выходить за нижний край
        if y + h > sg.bottom() - 4:
            y = sg.bottom() - h - 4

        # Не выходить за правый край (уходим влево от кнопки)
        if x + w > sg.right() - 4:
            x = btn_rect.left() - w - 6

        # Защита от выхода за левый / верхний край
        x = max(sg.left() + 4, x)
        y = max(sg.top() + 4, y)

        return QPoint(x, y)

    # ─────────────────────────────────────────────────────────────
    # Заметки: загрузка, выбор, CRUD
    # ─────────────────────────────────────────────────────────────

    def _load_notes(self):
        self.notes_list.clear()
        self.loaded_files = []
        try:
            for file_path in sorted(self.notes_folder.glob('*')):
                if file_path.suffix.lower() in self.supported_extensions:
                    self.loaded_files.append(file_path)
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            preview = f.readline().strip()[:40]
                    except Exception:
                        preview = "(ошибка чтения)"
                    icon = "📄" if file_path.suffix == '.txt' else "📝"
                    item = QListWidgetItem(f"{icon} {file_path.name}\n  {preview}")
                    item.setData(256, str(file_path))
                    self.notes_list.addItem(item)
        except Exception as e:
            print(f"Error loading notes: {e}")

    def _on_note_selected(self, item: QListWidgetItem):
        file_path = item.data(256)
        if file_path:
            self.current_note = Path(file_path)
            self._display_note_content(self.current_note)

    def _display_note_content(self, file_path: Path):
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            self.note_viewer.setPlainText(content)
        except Exception as e:
            self.note_viewer.setPlainText(f"Ошибка при чтении файла:\n{e}")

    def _show_add_menu(self):
        menu = QMenu()
        new_txt      = menu.addAction("📄 Новая .txt заметка")
        new_md       = menu.addAction("📝 Новая .md заметка")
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
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_path = self.notes_folder / f"note_{timestamp}{ext}"
        try:
            if ext == '.md':
                content = f"# Заметка от {datetime.now().strftime('%d.%m.%Y %H:%M')}\n\n"
            else:
                content = f"Заметка от {datetime.now().strftime('%d.%m.%Y %H:%M')}\n\n"
            file_path.write_text(content, encoding='utf-8')
            self._load_notes()
            self._open_file_in_editor(file_path)
        except Exception as e:
            QMessageBox.warning(self, "Ошибка", f"Не удалось создать заметку:\n{e}")

    def _add_existing_note(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Выбрать заметку", str(self.notes_folder),
            "Text Files (*.txt);;Markdown Files (*.md);;All Files (*)"
        )
        if file_path:
            file_path = Path(file_path)
            if file_path.parent != self.notes_folder:
                import shutil
                dest = self.notes_folder / file_path.name
                try:
                    shutil.copy(file_path, dest)
                except Exception as e:
                    QMessageBox.warning(self, "Ошибка", f"Не удалось скопировать файл:\n{e}")
                    return
            self._load_notes()

    def _show_context_menu(self, position):
        item = self.notes_list.itemAt(position)
        if not item:
            return
        file_path = item.data(256)
        if not file_path:
            return
        menu = QMenu()
        open_editor   = menu.addAction("📖 Открыть в редакторе")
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
        try:
            if hasattr(self.main_window, 'open_file_path'):
                self.main_window.open_file_path(str(file_path))
            else:
                QMessageBox.warning(self, "Ошибка", "Метод open_file_path не найден")
        except Exception as e:
            QMessageBox.warning(self, "Ошибка", f"Не удалось открыть файл:\n{e}")

    def _rename_note(self, item: QListWidgetItem, file_path: Path):
        from PyQt6.QtWidgets import QInputDialog
        new_name, ok = QInputDialog.getText(
            self, "Переименовать", "Новое имя (с расширением):", text=file_path.name
        )
        if ok and new_name and new_name != file_path.name:
            try:
                file_path.rename(file_path.parent / new_name)
                self._load_notes()
            except Exception as e:
                QMessageBox.warning(self, "Ошибка", f"Не удалось переименовать:\n{e}")

    def _delete_note(self, item: QListWidgetItem, file_path: Path):
        reply = QMessageBox.question(
            self, "Подтверждение",
            f"Удалить '{file_path.name}'?\nЭто действие нельзя отменить.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                file_path.unlink()
                self._load_notes()
                self.note_viewer.clear()
                self.current_note = None
            except Exception as e:
                QMessageBox.warning(self, "Ошибка", f"Не удалось удалить:\n{e}")

    # ─────────────────────────────────────────────────────────────
    # Pin
    # ─────────────────────────────────────────────────────────────

    def _toggle_pin(self):
        self.is_pinned = not self.is_pinned
        if self.is_pinned:
            self.pin_btn.setText("📍")
            self.pin_btn.setToolTip("Открепить окно")
            self._hide_timer.stop()
        else:
            self.pin_btn.setText("📌")
            self.pin_btn.setToolTip("Закрепить окно")
        self._save_state()

    # ─────────────────────────────────────────────────────────────
    # Состояние (save / load)
    # ─────────────────────────────────────────────────────────────

    def _save_state(self):
        settings = QSettings("MD_Editor", "FloatingNotes")
        settings.setValue("is_pinned", self.is_pinned)
        settings.setValue("position", self.pos())

    def _load_state(self):
        settings = QSettings("MD_Editor", "FloatingNotes")
        self.is_pinned = settings.value("is_pinned", False, type=bool)
        if self.is_pinned:
            self.pin_btn.setText("📍")
            self.pin_btn.setToolTip("Открепить окно")

        position = settings.value("position")
        if position:
            # Восстанавливаем позицию только если она на видимом экране
            # (защита от смены разрешения / отключения монитора)
            screen = QApplication.screenAt(position)
            if screen is not None:
                self.move(position)

    # ─────────────────────────────────────────────────────────────
    # Тема — точечная стилизация через objectName
    # ─────────────────────────────────────────────────────────────

    def set_theme(self, theme: str):
        self.current_theme = theme
        self._apply_theme()

    def _apply_theme(self):
        if self.current_theme not in NOTES_THEME_COLORS:
            self.current_theme = 'dark'
        c = NOTES_THEME_COLORS[self.current_theme]

        # Общий фон окна (не перекрывает дочерние стили)
        self.setStyleSheet(f"""
            FloatingNotesWidget {{
                background-color: {c['bg']};
            }}
            QWidget {{
                color: {c['text']};
            }}
        """)

        # Header — строго по objectName, не задевает ничего снаружи
        header = self.findChild(QFrame, "notes_header")
        if header:
            header.setStyleSheet(f"""
                QFrame#notes_header {{
                    background-color: {c['header_bg']};
                    border-bottom: 1px solid {c['border']};
                }}
                QFrame#notes_header QLabel {{
                    color: {c['header_text']};
                    background: transparent;
                }}
                QFrame#notes_header QPushButton {{
                    background-color: transparent;
                    color: {c['header_text']};
                    border: none;
                    border-radius: 3px;
                    font-size: 11px;
                    padding: 2px;
                }}
                QFrame#notes_header QPushButton:hover {{
                    background-color: {c['hover']};
                }}
            """)

        # Список заметок
        _sb = self._scrollbar_css(c)
        self.notes_list.setStyleSheet(f"""
            QListWidget {{
                background-color: {c['list_bg']};
                color: {c['text']};
                border: none;
                outline: none;
            }}
            QListWidget::item {{
                padding: 4px 6px;
                color: {c['text']};
            }}
            QListWidget::item:hover {{
                background-color: {c['list_item_hover']};
            }}
            QListWidget::item:selected {{
                background-color: {c['list_selected_bg']};
                color: {c['list_selected_text']};
            }}
            {_sb}
        """)

        # Просмотрщик содержимого
        _sb_viewer = self._scrollbar_css(c, bg_key='bg')
        self.note_viewer.setStyleSheet(f"""
            QTextEdit {{
                background-color: {c['bg']};
                color: {c['text']};
                border: none;
                font-size: 11px;
            }}
            {_sb_viewer}
        """)

    @staticmethod
    def _scrollbar_css(c: dict, bg_key: str = 'list_bg') -> str:
        """Генерирует CSS для тонкого скроллбара из цветовой палитры."""
        return f"""
            QScrollBar:vertical {{
                background: {c[bg_key]}; width: 8px; border: none; margin: 0;
            }}
            QScrollBar::handle:vertical {{
                background: {c['scrollbar']}; border-radius: 4px; min-height: 20px;
            }}
            QScrollBar::handle:vertical:hover {{
                background: {c['scrollbar_hover']};
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
        """


# ─────────────────────────────────────────────────────────────────
# NotesActivityButton
# ─────────────────────────────────────────────────────────────────

class NotesActivityButton(QPushButton):
    """
    Кнопка в Activity Bar для управления плавающими заметками.

    Hover-логика:
      • enterEvent → отменить скрытие окна + запланировать показ (если окна нет)
      • leaveEvent → остановить show_timer + сообщить окну о выходе мыши
      • Клик → toggle видимости окна
    """

    def __init__(self, main_window, notes_folder: str):
        super().__init__()
        self.main_window    = main_window
        self.notes_folder   = Path(notes_folder)
        self.current_theme  = getattr(main_window, 'current_theme', 'dark')

        self.floating_widget: Optional[FloatingNotesWidget] = None

        # Таймер задержки перед показом при hover
        self._show_timer = QTimer(self)
        self._show_timer.setSingleShot(True)
        self._show_timer.timeout.connect(self._do_show)

        self._setup_ui()

    def _setup_ui(self):
        self.setText("📌")
        self.setFixedSize(40, 32)
        self.setToolTip("Быстрые заметки\n(наведите мышь для открытия)")
        self.setProperty("activityBtn", True)
        self.clicked.connect(self._on_button_clicked)

    # ── Ленивое создание виджета ──────────────────────────────────

    def _ensure_widget(self):
        """Создаёт FloatingNotesWidget при первом обращении."""
        if self.floating_widget is None:
            self.floating_widget = FloatingNotesWidget(
                self.main_window,
                str(self.notes_folder),
                self.current_theme,
            )
            # Регистрируем обратную ссылку — нужна для проверки в _do_hide
            self.floating_widget._source_button = self
            self.floating_widget.notes_closed.connect(self._on_notes_closed)

    # ── Показ ─────────────────────────────────────────────────────

    def _do_show(self):
        """Показывает окно с позиционированием (вызывается таймером или по клику)."""
        self._ensure_widget()
        pos = self.floating_widget._get_safe_position(self)
        self.floating_widget.move(pos)
        self.floating_widget.show_animated()

    def _on_button_clicked(self):
        """Клик по кнопке: toggle видимости."""
        self._show_timer.stop()
        if self.floating_widget and self.floating_widget.isVisible():
            self.floating_widget._hide_window()
        else:
            self._do_show()

    def _on_notes_closed(self):
        """Колбэк — окно скрылось."""
        pass  # можно добавить логику обновления иконки

    # ── Hover-события (координируем с окном) ─────────────────────

    def enterEvent(self, event):
        """Мышь над кнопкой."""
        if self.floating_widget and self.floating_widget.isVisible():
            # Окно открыто — сообщаем ему что мышь «вернулась»
            self.floating_widget.notify_hover_enter()
        else:
            # Окна нет — планируем показ с задержкой
            self._show_timer.start(FloatingNotesWidget.SHOW_DELAY_MS)
        super().enterEvent(event)

    def leaveEvent(self, event):
        """Мышь ушла с кнопки."""
        self._show_timer.stop()
        if self.floating_widget and self.floating_widget.isVisible():
            # Сообщаем окну — мышь ушла с кнопки (возможно идёт к окну)
            self.floating_widget.notify_hover_leave()
        super().leaveEvent(event)

    # ── Тема ──────────────────────────────────────────────────────

    def set_theme(self, theme: str):
        self.current_theme = theme
        if self.floating_widget:
            self.floating_widget.set_theme(theme)