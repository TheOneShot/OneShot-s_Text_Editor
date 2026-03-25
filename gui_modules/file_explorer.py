import os
import sys
import shutil
import logging
from datetime import datetime
from pathlib import Path

from PyQt6.QtWidgets import *
from PyQt6.QtGui import *
from PyQt6.QtCore import *


# ═════════════════════════════════════════════════════════════════
# Дерево файлов / File Explorer
# ═════════════════════════════════════════════════════════════════

class SortedTreeWidgetItem(QTreeWidgetItem):
    """Кастомный элемент дерева для правильной сортировки: Папки всегда сверху."""
    def __lt__(self, other):
        # 0-я колонка содержит имя
        # Получаем данные: является ли элемент папкой?
        is_dir_self = self.data(0, Qt.ItemDataRole.UserRole + 1)  # True/False
        is_dir_other = other.data(0, Qt.ItemDataRole.UserRole + 1)

        # Если один папка, а другой файл — папка "меньше" (выше в списке)
        if is_dir_self != is_dir_other:
            return not is_dir_self
        
        # Иначе сортируем по алфавиту (регистронезависимо)
        return self.text(0).lower() < other.text(0).lower()


class ExplorerTree(QTreeWidget):
    """Дерево с поддержкой Drag & Drop для перемещения файлов."""
    def __init__(self, parent_panel):
        super().__init__()
        self.panel = parent_panel
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setHeaderHidden(True)
        self.setSortingEnabled(True)

    def dropEvent(self, event):
        """Обработка перетаскивания файлов внутри дерева."""
        item = self.currentItem()                                    # То, что тащим
        target_item = self.itemAt(event.position().toPoint())        # Куда тащим

        if item and target_item:
            source_path = item.data(0, Qt.ItemDataRole.UserRole)
            target_path = target_item.data(0, Qt.ItemDataRole.UserRole)

            # Если кидаем на файл, берем его родительскую папку
            if os.path.isfile(target_path):
                target_path = os.path.dirname(target_path)
            
            new_path = os.path.join(target_path, os.path.basename(source_path))

            # Проверки
            if source_path == new_path:
                return  # То же место
            if os.path.exists(new_path):
                QMessageBox.warning(self, "Ошибка", "Файл с таким именем уже есть в папке!")
                return

            # Перемещение
            try:
                shutil.move(source_path, new_path)
                super().dropEvent(event)        # Визуальное обновление (частичное)
                self.panel.refresh_tree()       # Полное обновление дерева
                logging.info(f"Перемещено: {source_path} -> {new_path}")
            except Exception as e:
                QMessageBox.critical(self, "Ошибка перемещения", str(e))
        else:
            event.ignore()


class FilePanel(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.mw = main_window
        self.is_recent_blocked = False
        self._current_theme_name = 'dark'

        # ── ChaosUltra: таймер периодической перегенерации ──
        self._chaos_timer = QTimer()
        self._chaos_timer.setInterval(60000)   # 60000 мс между вспышками хаоса
        self._chaos_timer.timeout.connect(self._refresh_chaos_theme)
        
        # Провайдер системных иконок
        self.icon_provider = QFileIconProvider()
        
        # Автообновление
        self.watcher = QFileSystemWatcher()
        self.watcher.directoryChanged.connect(self.refresh_tree)
        
        self.init_ui()

        # Применяем тему сразу при создании
        initial_theme = getattr(self.mw, 'current_theme', 'dark')
        self.apply_theme(initial_theme)

        if hasattr(self.mw, 'current_directory') and self.mw.current_directory:
            QTimer.singleShot(100, self.refresh_tree)  # Небольшая задержка для стабильности отрисовки

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(5)

        # ── 1. Верхняя панель / Top toolbar ──
        top_bar = QHBoxLayout()
        top_bar.setSpacing(2)
        
        self.btn_open_folder = QPushButton("📂")
        self.btn_open_folder.setToolTip("Открыть папку проекта")
        self.btn_open_folder.setFixedSize(28, 28)
        self.btn_open_folder.clicked.connect(self.mw.open_folder)
        
        self.btn_collapse = QPushButton("⬆")
        self.btn_collapse.setToolTip("Свернуть все папки")
        self.btn_collapse.setFixedSize(28, 28)
        self.btn_collapse.clicked.connect(self.collapse_all_folders)
        
        self.btn_refresh = QPushButton("🔄")
        self.btn_refresh.setToolTip("Обновить дерево")
        self.btn_refresh.setFixedSize(28, 28)
        self.btn_refresh.clicked.connect(self.refresh_tree)
        
        self.btn_toggle_recent = QPushButton("🌑")
        self.btn_toggle_recent.setToolTip("Скрыть/показать недавние")
        self.btn_toggle_recent.setFixedSize(28, 28)
        self.btn_toggle_recent.clicked.connect(self.toggle_recent_visibility)

        top_bar.addWidget(self.btn_open_folder)
        top_bar.addWidget(self.btn_collapse)
        top_bar.addWidget(self.btn_refresh)
        top_bar.addWidget(self.btn_toggle_recent)
        top_bar.addStretch()  # Сдвигаем кнопки влево / Shift buttons to left
        layout.addLayout(top_bar)

        # ── 2. Поиск / Search ──
        self.search_bar = QLineEdit()
        self.search_bar.setPlaceholderText("🔍 Фильтр файлов...")
        self.search_bar.setClearButtonEnabled(True)
        self.search_bar.textChanged.connect(self.filter_tree)
        layout.addWidget(self.search_bar)

        # ── 3. Дерево файлов / File tree ──
        self.file_tree = ExplorerTree(self)  # Используем наш класс с Drag&Drop
        self.file_tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.file_tree.customContextMenuRequested.connect(self.show_context_menu)
        self.file_tree.itemDoubleClicked.connect(self.handle_tree_click)
        layout.addWidget(self.file_tree)

        # ── 4. Недавние файлы / Recent files ──
        self.recent_container = QWidget()
        recent_layout = QVBoxLayout(self.recent_container)
        recent_layout.setContentsMargins(0, 10, 0, 0)
        
        recent_header = QHBoxLayout()
        recent_label = QLabel("Недавние:")
        recent_label.setStyleSheet("font-weight: bold; color: gray;")
        recent_header.addWidget(recent_label)
        
        self.btn_block_recent = QPushButton("🔓") 
        self.btn_block_recent.setToolTip("Заблокировать список")
        self.btn_block_recent.setFixedSize(24, 24)
        self.btn_block_recent.setCheckable(True)
        self.btn_block_recent.clicked.connect(self.toggle_recent_blocking)
        
        self.btn_clear_recent = QPushButton("🧹")
        self.btn_clear_recent.setToolTip("Очистить историю")
        self.btn_clear_recent.setFixedSize(24, 24)
        self.btn_clear_recent.clicked.connect(self.clear_recent_list)
        
        recent_header.addStretch()
        recent_header.addWidget(self.btn_block_recent)
        recent_header.addWidget(self.btn_clear_recent)
        recent_layout.addLayout(recent_header)

        self.recent_list = QListWidget()
        self.recent_list.setMaximumHeight(320)
        self.recent_list.itemDoubleClicked.connect(self.handle_recent_click)
        recent_layout.addWidget(self.recent_list)
        layout.addWidget(self.recent_container)
        
        self.recent_container.hide()

    # ─────────────────────────────────────────────────────────────
    # Логика построения дерева / Tree building logic
    # ─────────────────────────────────────────────────────────────
    
    def refresh_tree(self):
        """Полное обновление дерева с сохранением состояния развернутых папок."""
        if not self.mw.current_directory or not os.path.exists(self.mw.current_directory):
            return

        # 1. Сохраняем состояние
        expanded_paths = self.get_expanded_paths()
        
        # 2. Отключаем сортировку для скорости вставки
        self.file_tree.setSortingEnabled(False)
        self.file_tree.clear()
        
        # 3. Строим дерево рекурсивно
        self._populate_recursive(None, self.mw.current_directory)
        
        # 4. Включаем сортировку и восстанавливаем состояние
        self.file_tree.setSortingEnabled(True)
        self.restore_expanded_paths(expanded_paths)
        
        # 5. Обновляем watcher
        if self.mw.current_directory not in self.watcher.directories():
            if self.watcher.directories():
                self.watcher.removePaths(self.watcher.directories())
            self.watcher.addPath(self.mw.current_directory)

    def _populate_recursive(self, parent_item, path):
        """Рекурсивный обход директории."""
        try:
            for name in os.listdir(path):
                if name.startswith('.'): continue  # Игнорируем скрытые
                
                full_path = os.path.join(path, name)
                is_dir = os.path.isdir(full_path)
                
                # Создаем наш сортируемый элемент
                if parent_item:
                    item = SortedTreeWidgetItem(parent_item)
                else:
                    item = SortedTreeWidgetItem(self.file_tree)
                
                item.setText(0, name)
                item.setData(0, Qt.ItemDataRole.UserRole, full_path)
                item.setData(0, Qt.ItemDataRole.UserRole + 1, is_dir)  # Флаг для сортировки
                
                # Системная иконка
                icon = self.icon_provider.icon(QFileInfo(full_path))
                item.setIcon(0, icon)
                
                if is_dir:
                    self._populate_recursive(item, full_path)
                    
        except PermissionError:
            pass  # Пропускаем папки без прав доступа

    def collapse_all_folders(self):
        self.file_tree.collapseAll()

    # ─────────────────────────────────────────────────────────────
    # Управление состоянием / State management (Expand/Collapse)
    # ─────────────────────────────────────────────────────────────
    def get_expanded_paths(self):
        expanded = set()
        iterator = QTreeWidgetItemIterator(self.file_tree)
        while iterator.value():
            item = iterator.value()
            if item.isExpanded():
                expanded.add(item.data(0, Qt.ItemDataRole.UserRole))
            iterator += 1
        return expanded

    def restore_expanded_paths(self, expanded_paths):
        iterator = QTreeWidgetItemIterator(self.file_tree)
        while iterator.value():
            item = iterator.value()
            if item.data(0, Qt.ItemDataRole.UserRole) in expanded_paths:
                item.setExpanded(True)
            iterator += 1

    # ─────────────────────────────────────────────────────────────
    # Фильтрация / Filtering
    # ─────────────────────────────────────────────────────────────
    def filter_tree(self, text):
        def recursive_filter(item):
            match = False
            for i in range(item.childCount()):
                child = item.child(i)
                child_match = recursive_filter(child)
                # Если совпал ребенок или текст есть в названии текущего элемента
                if child_match or text.lower() in child.text(0).lower():
                    child.setHidden(False)
                    match = True
                else:
                    child.setHidden(True)
            return match

        root = self.file_tree.invisibleRootItem()
        for i in range(root.childCount()):
            item = root.child(i)
            if recursive_filter(item) or text.lower() in item.text(0).lower():
                item.setHidden(False)
            else:
                item.setHidden(True)

    # ─────────────────────────────────────────────────────────────
    # Контекстное меню / Context menu
    # ─────────────────────────────────────────────────────────────
    def show_context_menu(self, position):
        item = self.file_tree.itemAt(position)
        menu = QMenu()
        
        target_dir = self.mw.current_directory
        path = None
        
        if item:
            path = item.data(0, Qt.ItemDataRole.UserRole)
            if os.path.isdir(path):
                target_dir = path
            else:
                target_dir = os.path.dirname(path)

        # 1. Создание
        create_menu = menu.addMenu("✨ Создать")
        act_new_folder = create_menu.addAction("📁 Новая папка")
        act_new_md = create_menu.addAction("📝 Markdown файл")
        act_new_zettel = create_menu.addAction("🆔 Zettelkasten заметка")
        act_new_canvas = create_menu.addAction("🎨 Холст (.json)")
        
        menu.addSeparator()
        
        # 2. Действия с файлом
        if path and item:
            act_copy_path = menu.addAction("📋 Копировать путь")
            act_copy_rel = menu.addAction("🔗 Копировать отн. путь")
            menu.addSeparator()
            act_rename = menu.addAction("✏️ Переименовать")
            act_duplicate = menu.addAction("👯 Дублировать")
            menu.addSeparator()
            act_reveal = menu.addAction("📂 Показать в системе")
            act_terminal = menu.addAction("💻 Открыть в терминале")
            menu.addSeparator()
            act_delete = menu.addAction("🗑️ Удалить (в корзину)")

        # Запуск меню
        action = menu.exec(self.file_tree.viewport().mapToGlobal(position))
        
        if not action: return

        # Обработка
        if action == act_new_folder: self.create_folder(target_dir)
        elif action == act_new_md: self.create_file(target_dir, ".md")
        elif action == act_new_zettel: self.create_zettel_file(target_dir)
        elif action == act_new_canvas: self.create_canvas_file(target_dir)
        
        elif path:
            if action == act_copy_path:
                QApplication.clipboard().setText(path)
            elif action == act_copy_rel:
                try:
                    rel = os.path.relpath(path, self.mw.current_directory)
                    QApplication.clipboard().setText(rel)
                except ValueError:
                    QApplication.clipboard().setText(path)
            elif action == act_rename: self.rename_file(item)
            elif action == act_duplicate: self.duplicate_file(item)
            elif action == act_reveal: self.reveal_in_explorer(item)
            elif action == act_terminal: self.open_in_terminal(path)
            elif action == act_delete: self.delete_file_safe(item)

    # ─────────────────────────────────────────────────────────────
    # Действия / Actions
    # ─────────────────────────────────────────────────────────────
    def open_in_terminal(self, path):
        target = path if os.path.isdir(path) else os.path.dirname(path)
        if sys.platform == 'win32':
            os.system(f'start cmd /K "cd /d {target}"')
        elif sys.platform == 'darwin':
            os.system(f'open -a Terminal "{target}"')
        else:
            os.system(f'gnome-terminal --working-directory="{target}"')

    def delete_file_safe(self, item):
        """Удаление в корзину."""
        path = item.data(0, Qt.ItemDataRole.UserRole)
        name = os.path.basename(path)
        
        ret = QMessageBox.question(self, "Удаление", 
                                 f"Переместить '{name}' в корзину?",
                                 QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        
        if ret == QMessageBox.StandardButton.Yes:
            # Пытаемся переместить в корзину
            if QFile.moveToTrash(path):
                self.refresh_tree()
                # Закрываем вкладку если файл открыт
                for i in range(self.mw.tabs.count()):
                    tab = self.mw.tabs.widget(i)
                    if hasattr(tab, 'file_path') and tab.file_path == path:
                        self.mw.close_tab(i)
            else:
                # Если корзина недоступна (сетевой диск и т.д.)
                if QMessageBox.warning(self, "Ошибка", 
                                     "Не удалось переместить в корзину. Удалить безвозвратно?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
                    try:
                        if os.path.isdir(path): shutil.rmtree(path)
                        else: os.remove(path)
                        self.refresh_tree()
                    except Exception as e:
                        QMessageBox.critical(self, "Ошибка", str(e))

    def create_folder(self, parent_dir):
        name, ok = QInputDialog.getText(self, "Новая папка", "Имя папки:")
        if ok and name:
            path = os.path.join(parent_dir, name)
            try:
                os.makedirs(path, exist_ok=True)
                self.refresh_tree()
            except Exception as e: QMessageBox.critical(self, "Ошибка", str(e))

    def create_file(self, folder, ext):
        name, ok = QInputDialog.getText(self, "Новый файл", "Имя файла:")
        if ok and name:
            if not name.endswith(ext): name += ext
            self._finish_creation(folder, name)

    def create_zettel_file(self, folder):
        """Создает Zettelkasten файл."""
        uid = datetime.now().strftime("%Y%m%d%H%M")
        name, ok = QInputDialog.getText(self, "Zettelkasten", "Название заметки:")
        if ok and name:
            filename = f"{uid}_{name}.md"
            path = os.path.join(folder, filename)
            
            content = f"---\nid: {uid}\ndate: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n---\n\n# {name}\n"
            try:
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(content)
                self.refresh_tree()
                self.mw.open_file_path(path)
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", str(e))

    def create_canvas_file(self, folder):
        """Создаёт новый файл холста (.json) и открывает его на холсте."""
        name, ok = QInputDialog.getText(self, "Новый холст", "Название холста:")
        if not ok or not name:
            return
        filename = name if name.endswith('.json') else name + '.json'
        path = os.path.join(folder, filename)
        if os.path.exists(path):
            QMessageBox.warning(self, "Ошибка", f"Файл '{filename}' уже существует.")
            return
        try:
            from modules.canvas import create_empty_canvas_json
            if create_empty_canvas_json(path):
                self.refresh_tree()
                # Переключаемся на режим холста и открываем файл
                gui_mgr = getattr(self.mw, 'gui_manager', None)
                if gui_mgr:
                    gui_mgr._on_activity_click("canvas")
                canvas = getattr(self.mw, 'canvas_widget', None)
                if canvas:
                    canvas.open_file(path)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка создания холста", str(e))

    def _finish_creation(self, folder, name):
        p = os.path.join(folder, name)
        try:
            with open(p, 'w', encoding='utf-8') as f: f.write("")
            self.refresh_tree()
            self.mw.open_file_path(p)
        except Exception as e: QMessageBox.critical(self, "Ошибка", str(e))

    def rename_file(self, item):
        old_path = item.data(0, Qt.ItemDataRole.UserRole)
        new_name, ok = QInputDialog.getText(self, "Переименовать", "Новое имя:", text=os.path.basename(old_path))
        if ok and new_name:
            new_path = os.path.join(os.path.dirname(old_path), new_name)
            try:
                os.rename(old_path, new_path)
                self.refresh_tree()
            except Exception as e: QMessageBox.critical(self, "Ошибка", str(e))

    def duplicate_file(self, item):
        path = item.data(0, Qt.ItemDataRole.UserRole)
        if os.path.isfile(path):
            base, ext = os.path.splitext(path)
            new_path = f"{base}_copy{ext}"
            shutil.copy2(path, new_path)
            self.refresh_tree()

    def reveal_in_explorer(self, item):
        path = item.data(0, Qt.ItemDataRole.UserRole)
        if sys.platform == 'win32': os.startfile(os.path.dirname(path) if os.path.isfile(path) else path)
        elif sys.platform == 'darwin': os.system(f'open -R "{path}"')
        else: os.system(f'xdg-open "{os.path.dirname(path)}"')

    # ─────────────────────────────────────────────────────────────
    # Клики и недавние файлы / Clicks and recent files
    # ─────────────────────────────────────────────────────────────
    def handle_tree_click(self, item):
        path = item.data(0, Qt.ItemDataRole.UserRole)
        if path and os.path.isfile(path): self.mw.open_file_path(path)

    def handle_recent_click(self, item):
        path = item.data(Qt.ItemDataRole.UserRole)
        if path: self.mw.open_file_path(path)

    def update_recent_files_list(self):
        self.recent_list.clear()
        for p in self.mw.recent_files:
            if os.path.exists(p):
                it = QListWidgetItem(os.path.basename(p))
                it.setToolTip(p)
                it.setData(Qt.ItemDataRole.UserRole, p)
                self.recent_list.addItem(it)

    def clear_recent_list(self):
        self.mw.recent_files.clear()
        self.update_recent_files_list()
        self.mw.save_settings()

    def toggle_recent_blocking(self, checked):
        self.is_recent_blocked = checked
        self.btn_block_recent.setText("🔒" if checked else "🔓")

    def toggle_recent_visibility(self):
        v = self.recent_container.isVisible()
        self.recent_container.setVisible(not v)
        self.btn_toggle_recent.setText("👁️" if not v else "🌑")
    # ─────────────────────────────────────────────────────────────
    # Тема / Theme
    # ─────────────────────────────────────────────────────────────

    def _refresh_chaos_theme(self):
        """Вызывается таймером: перегенерирует ChaosUltra каждые 700 мс."""
        if self._current_theme_name == 'chaos_ultra':
            self.apply_theme('chaos_ultra')

    @staticmethod
    def _luminance(hex_color: str) -> float:
        """Относительная яркость цвета по стандарту WCAG (0.0 — чёрный, 1.0 — белый)."""
        hex_color = hex_color.lstrip('#')
        if len(hex_color) == 3:
            hex_color = ''.join(c * 2 for c in hex_color)
        r, g, b = (int(hex_color[i:i+2], 16) / 255.0 for i in (0, 2, 4))
        def linearize(c):
            return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
        return 0.2126 * linearize(r) + 0.7152 * linearize(g) + 0.0722 * linearize(b)

    def apply_theme(self, theme_name: str):
        """Применяет цвета темы к дереву файлов и списку недавних."""
        self._current_theme_name = theme_name

        # ── ChaosUltra: полностью рандомные цвета ──
        if theme_name == 'chaos_ultra':
            import random as _rand
            def _rnd() -> str:
                return "#{:06x}".format(_rand.randint(0, 0xFFFFFF))
            bg     = _rnd()
            text   = _rnd()
            sel_bg = _rnd()
            hover  = _rnd()
            border = _rnd()
            sel_text = '#ffffff' if self._luminance(sel_bg) < 0.35 else '#1a1a1a'
            # Запускаем таймер хаоса
            if not self._chaos_timer.isActive():
                self._chaos_timer.start()
        else:
            # Останавливаем таймер если тема сменилась
            if self._chaos_timer.isActive():
                self._chaos_timer.stop()
            try:
                from gui_modules.toolbar import Panel
                c = Panel.THEME_COLORS.get(theme_name, Panel.THEME_COLORS['dark'])
            except (ImportError, AttributeError):
                c = {
                    'bg': '#2d2d30', 'button_text': '#e8e8e8',
                    'focus_border': '#007acc', 'hover_bg': '#4a4a50',
                    'border': '#555558',
                }
            bg     = c['bg']
            text   = c['button_text']
            sel_bg = c['focus_border']
            hover  = c['hover_bg']
            border = c['border']
            sel_text = '#ffffff' if self._luminance(sel_bg) < 0.35 else '#1a1a1a'

        qss = f"""
            QTreeWidget {{
                background-color: {bg};
                color: {text};
                border: none;
                outline: none;
            }}
            QTreeWidget::item {{
                padding: 2px 0px;
                border-radius: 3px;
            }}
            QTreeWidget::item:hover {{
                background-color: {hover};
            }}
            QTreeWidget::item:selected {{
                background-color: {sel_bg};
                color: {sel_text};
            }}
            QTreeWidget::item:selected:!active {{
                background-color: {hover};
                color: {text};
            }}
            QTreeWidget::branch:selected {{
                background-color: {sel_bg};
            }}
            QTreeWidget::branch:selected:!active {{
                background-color: {hover};
            }}
            QListWidget {{
                background-color: {bg};
                color: {text};
                border: 1px solid {border};
                border-radius: 4px;
                outline: none;
            }}
            QListWidget::item {{
                padding: 3px 6px;
                border-radius: 3px;
            }}
            QListWidget::item:hover {{
                background-color: {hover};
            }}
            QListWidget::item:selected {{
                background-color: {sel_bg};
                color: {sel_text};
            }}
            QListWidget::item:selected:!active {{
                background-color: {hover};
                color: {text};
            }}
        """
        self.file_tree.setStyleSheet(qss)
        self.recent_list.setStyleSheet(qss)