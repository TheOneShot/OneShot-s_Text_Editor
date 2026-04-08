import sys
import json
import time
import os
import re
import logging
import shutil
import io
from datetime import datetime
from pathlib import Path

from PyQt6.QtWidgets import *
from PyQt6.QtWebEngineCore import *
from PyQt6.QtWebEngineWidgets import *
from PyQt6.QtWebChannel import *
from PyQt6.QtGui import *
from PyQt6.QtCore import *

# ═════════════════════════════════════════════════════════════════
# Подавление вывода во время импортов модулей
# ═════════════════════════════════════════════════════════════════
class _SuppressOutput:
    """Контекст-менеджер: глушит stdout/stderr на время блока."""
    def __enter__(self):
        self._old_out, self._old_err = sys.stdout, sys.stderr
        sys.stdout = sys.stderr = io.StringIO()
    def __exit__(self, *_):
        sys.stdout, sys.stderr = self._old_out, self._old_err

# ═════════════════════════════════════════════════════════════════
# Импорты модулей / Module imports
# ═════════════════════════════════════════════════════════════════
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

# ── Импорт тем и шаблонов / Import themes and templates ──
with _SuppressOutput():
    try:
        from src.gui.themes import THEMES, SELECTION_COLORS, generate_chaos_ultra_qss
        from src.gui.templates import *
        from src.core.render import get_full_html_template
        from src.gui.app import GUIManager
        from src.core.editor.advanced import *
        from src.gui.dialogs.help import show_help_dialog
        from src.core.settings import SettingsDialog
        HELP_DIALOG_AVAILABLE = True
    except ImportError as e:
        _import_error = str(e)
        THEMES = {'dark': '', 'light': ''}
        SELECTION_COLORS = {'dark': '#2d2d30', 'light': '#e8e8e8'}
        HELP_HTML = "<h1>Справка недоступна</h1>"
        MERMAID_HELP_HTML = "<h1>Mermaid справка недоступна</h1>"
        LATEX_HELP_HTML = "<h1>LaTeX справка недоступна</h1>"
        def get_full_html_template():
            return "<html><body><div id='content'></div></body></html>"
        HELP_DIALOG_AVAILABLE = False
        def show_help_dialog(parent=None):
            pass
    else:
        _import_error = None

    # Дополнительные библиотеки
    try:
        from docx import Document
        DOCX_AVAILABLE = True
    except ImportError:
        DOCX_AVAILABLE = False

    try:
        import html2text
        HTML2TEXT_AVAILABLE = True
    except ImportError:
        HTML2TEXT_AVAILABLE = False

    try:
        import subprocess
        PANDOC_AVAILABLE = True
    except ImportError:
        PANDOC_AVAILABLE = False

    try:
        from src.core.timeline.editor import TimelineEditorDialog
        TIMELINE_AVAILABLE = True
    except ImportError:
        TIMELINE_AVAILABLE = False

    try:
        from src.core.editor.html import HtmlEditorDialog
        HTML_EDITOR_AVAILABLE = True
    except ImportError:
        HTML_EDITOR_AVAILABLE = False

    try:
        from src.core.backlinks import BacklinkDatabase, BacklinkPanel
        BACKLINKS_AVAILABLE = True
    except ImportError:
        BACKLINKS_AVAILABLE = False

    try:
        from src.gui.dialogs.floating_notes import FloatingNotesWidget, NotesActivityButton
        FLOATING_NOTES_AVAILABLE = True
    except ImportError:
        FLOATING_NOTES_AVAILABLE = False

# ═════════════════════════════════════════════════════════════════
# Вспомогательные функции / Helper functions
# ═════════════════════════════════════════════════════════════════
def count_notes_in_folder():
    """Подсчитывает количество заметок в папке notes"""
    notes_dir = Path(current_dir) / "notes"
    if notes_dir.exists() and notes_dir.is_dir():
        note_files = list(notes_dir.glob("*.md")) + list(notes_dir.glob("*.txt"))
        count = len(note_files)
        print(f"✓ В папке notes находится {count} заметок")
        return count
    else:
        print("Папка notes не найдена или не является директорией")
        return 0

# count_notes_in_folder() вызывается внутри __main__

def resource_path(relative_path):
    """Получает абсолютный путь к ресурсам (для .exe и для обычного запуска)"""
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

class NetworkInterceptor(QWebEngineUrlRequestInterceptor):
    """
    Перехватчик сетевых запросов QWebEngineView.
    Логирует каждый URL, к которому обращается превью (рендер, ресурсы, внешние сервисы).
    """

    # Категории ресурсов для читаемого лога
    _RESOURCE_NAMES = {
        QWebEngineUrlRequestInfo.ResourceType.ResourceTypeMainFrame:    "MAIN_FRAME",
        QWebEngineUrlRequestInfo.ResourceType.ResourceTypeSubFrame:     "SUB_FRAME",
        QWebEngineUrlRequestInfo.ResourceType.ResourceTypeStylesheet:   "CSS",
        QWebEngineUrlRequestInfo.ResourceType.ResourceTypeScript:       "JS",
        QWebEngineUrlRequestInfo.ResourceType.ResourceTypeImage:        "IMAGE",
        QWebEngineUrlRequestInfo.ResourceType.ResourceTypeFontResource: "FONT",
        QWebEngineUrlRequestInfo.ResourceType.ResourceTypeXhr:          "XHR/FETCH",
        QWebEngineUrlRequestInfo.ResourceType.ResourceTypeWebSocket:    "WEBSOCKET",
        QWebEngineUrlRequestInfo.ResourceType.ResourceTypeMedia:        "MEDIA",
        QWebEngineUrlRequestInfo.ResourceType.ResourceTypeObject:       "OBJECT",
        QWebEngineUrlRequestInfo.ResourceType.ResourceTypePing:         "PING",
        QWebEngineUrlRequestInfo.ResourceType.ResourceTypePrefetch:     "PREFETCH",
    }

    def interceptRequest(self, info: QWebEngineUrlRequestInfo):
        url    = info.requestUrl().toString()
        method = info.requestMethod().data().decode(errors="replace")
        rtype  = self._RESOURCE_NAMES.get(info.resourceType(), f"TYPE({info.resourceType()})")

        # Фильтр: «шумные» локальные ресурсы выводим на DEBUG, внешние — на INFO
        is_local = url.startswith(("file:///", "qrc:/", "data:"))
        level    = logging.DEBUG if is_local else logging.INFO

        logging.log(level,
                    f"[NET] {method:<6} [{rtype:<12}] {url}")


class FilteredWebPage(QWebEnginePage):
    """
    QWebEnginePage с фильтрацией шумных JS-сообщений в консоли.
    Добавь в CONSOLE_NOISE любую подстроку, которую хочешь заглушить.
    """
    CONSOLE_NOISE = [
        "render is not defined",
        "Cannot read properties of null (reading 'style')",
    ]

    def javaScriptConsoleMessage(self, level, message, line_number, source_id):
        if any(noise in message for noise in self.CONSOLE_NOISE):
            return  # Молча отбрасываем
        super().javaScriptConsoleMessage(level, message, line_number, source_id)


from src.gui.panels.file_explorer import SortedTreeWidgetItem, ExplorerTree, FilePanel

# ═════════════════════════════════════════════════════════════════
# Главный редактор / Main editor window
# ═════════════════════════════════════════════════════════════════
class MainEditor(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("OneShot's Text Editor")
        self.resize(1600, 900)
        
        # Инициализация основных переменных
        self._init_variables()
        self._init_logging()
        self._init_backlinks()
        
        # Создание GUI
        self.gui_manager = GUIManager(self)
        self.gui_manager.setup_ui()
        self.gui_manager.setup_docks()
        
        # Настройка приложения
        self._setup_application()
        self._setup_timers()
        self._setup_connections()
        
        # Загрузка и настройка превью
        # ВАЖНО: bridge должен быть установлен ДО вызова setHtml
        # Если превью отключено — не инициализируем WebEngine совсем
        if self.render_enabled:
            self._setup_preview_bridge()
            self._load_preview_template()
        else:
            # Сразу применяем состояние без создания WebEngine процесса
            QTimer.singleShot(100, lambda: self.gui_manager._apply_render_enabled(False))
        
        # Восстановление вкладок из предыдущей сессии
        self.restore_tabs()
            
        if hasattr(self, 'gui_manager'):
            # Небольшая задержка для гарантии, что все виджеты созданы
            QTimer.singleShot(100, self.gui_manager._setup_splitter_tracking)

    # ═════════════════════════════════════════════════════════════════
    # Инициализация / Initialization
    # ═════════════════════════════════════════════════════════════════
    def _init_variables(self):
        """Инициализация переменных состояния"""
        conf_dir = Path(current_dir) / '.conf'
        conf_dir.mkdir(exist_ok=True)
        self.config_file = conf_dir / '.markdown_editor_config.json'
        self.settings = self.load_settings()
        self.mode = self.settings.get('mode', 'markdown')
        self.current_theme = self.settings.get('theme', 'dark')
        self.recent_files = [f for f in self.settings.get('recent_files', []) if os.path.exists(f)]
        _config_exists = self.config_file.exists()
        self.current_directory = self.settings.get('current_directory', '') if _config_exists else ''
        self.font_size = self.settings.get('font_size', 11)
        self.autosave_interval = self.settings.get('autosave_interval', 30000)  # 30 сек по умолчанию
        self.session_start = time.time()
        self.total_chars = 0
        self.total_words = 0
        self.open_tabs_list = self.settings.get('open_tabs', [])  # Список открытых вкладок
        self.current_tab_index = self.settings.get('current_tab_index', 0)  # Индекс активной вкладки
        # Настройки сплиттеров
        self.settings['auto_save_splitter'] = self.settings.get('auto_save_splitter', True)
        
        # Флаг включения превью и рендера
        self.render_enabled = self.settings.get('render_enabled', True)
        
        # ── ChaosUltra таймер / ChaosUltra timer ──
        self._chaos_ultra_timer = QTimer(self)
        self._chaos_ultra_timer.setInterval(60_000)  # 60 секунд
        self._chaos_ultra_timer.timeout.connect(self._chaos_ultra_tick)


    def _init_logging(self):
        """Настройка логирования"""
        # Получаем путь к корневой директории проекта (на уровень выше src/)
        project_root = os.path.dirname(current_dir)
        logs_dir = os.path.join(project_root, 'logs')
        
        # Создаем директорию логов если её нет
        os.makedirs(logs_dir, exist_ok=True)
        
        log_path = os.path.join(logs_dir, 'markdown_editor.log')
        logging.basicConfig(
            filename=log_path, 
            level=logging.INFO,
            encoding='utf-8',
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        
        try:
            with open(log_path, 'w') as f:
                f.write("")
        except:
            pass

    def _init_backlinks(self):
        """Инициализация системы обратных ссылок"""
        if BACKLINKS_AVAILABLE:
            self.backlink_db = BacklinkDatabase(self.current_directory)
            if self.current_directory:
                self.backlink_db.scan_directory()
        else:
            self.backlink_db = None

    # ═════════════════════════════════════════════════════════════════
    # Настройка приложения / Application setup
    # ═════════════════════════════════════════════════════════════════
    def _setup_application(self):
        """Базовая настройка приложения"""
        if self.current_directory:
            self.update_file_tree(self.current_directory)
        
        self.apply_theme()
        self.setup_shortcuts()
        
        # Восстанавливаем состояние сплиттеров
        self._restore_splitter_state()
        
        # Настраиваем автосохранение сплиттеров
        self._setup_splitter_autosave()
        
    def _restore_splitter_state(self):
        """Восстановление состояния сплиттеров при запуске"""
        if not hasattr(self, 'settings') or not self.settings.get('auto_save_splitter', True):
            return
        
        sizes = self.settings.get('splitter_sizes')
        if not sizes:
            return
        
        # Применяем с небольшой задержкой, чтобы интерфейс успел загрузиться
        QTimer.singleShot(100, lambda: self._apply_splitter_sizes(sizes))

    def _apply_splitter_sizes(self, sizes_dict):
        """Применение размеров сплиттеров"""
        try:
            if 'outer_splitter' in sizes_dict and hasattr(self, 'outer_splitter'):
                self._safe_set_splitter_sizes(self.outer_splitter, sizes_dict['outer_splitter'])
            
            if 'main_splitter' in sizes_dict and hasattr(self, 'main_splitter'):
                self._safe_set_splitter_sizes(self.main_splitter, sizes_dict['main_splitter'])
            
            if 'editor_preview_splitter' in sizes_dict and hasattr(self, 'editor_preview_splitter'):
                self._safe_set_splitter_sizes(self.editor_preview_splitter, sizes_dict['editor_preview_splitter'])
        except Exception as e:
            logging.error(f"Ошибка применения размеров сплиттеров: {e}")

    def _safe_set_splitter_sizes(self, splitter, sizes):
        """Безопасная установка размеров сплиттера"""
        if not splitter or not sizes or len(sizes) != splitter.count():
            return
        
        # Проверяем, что размеры валидны
        total_width = sum(sizes)
        if total_width <= 0:
            return
        
        splitter.setSizes(sizes)
        splitter.update()

    def _setup_splitter_autosave(self):
        """Настройка автосохранения сплиттеров"""
        # Теперь это делается через gui_manager._setup_splitter_tracking
        pass

    def _on_splitter_changed(self, pos, index):
        """Обработчик изменения сплиттера"""
        if hasattr(self, 'splitter_save_timer'):
            self.splitter_save_timer.start(2000)  # Сохраняем через 2 секунды

    def _save_splitter_state(self):
        """Сохранение текущего состояния сплиттеров"""
        if not self.settings.get('auto_save_splitter', True):
            return
        
        # Просто сохраняем размеры сплиттеров в настройки без рекурсии
        sizes = {}
        try:
            if hasattr(self, 'outer_splitter'):
                sizes['outer_splitter'] = self.outer_splitter.sizes()
            
            if hasattr(self, 'main_splitter'):
                sizes['main_splitter'] = self.main_splitter.sizes()
            
            if hasattr(self, 'editor_preview_splitter'):
                sizes['editor_preview_splitter'] = self.editor_preview_splitter.sizes()
            
            self.settings['splitter_sizes'] = sizes
            
            # Сохраняем НАПРЯМУЮ в файл без вызова save_settings()
            try:
                # Сохраняем все настройки, включая сплиттеры
                settings_to_save = self.settings.copy()
                settings_to_save['current_directory'] = self.current_directory
                settings_to_save['recent_files'] = self.recent_files
                settings_to_save['theme'] = self.current_theme
                settings_to_save['font_size'] = self.font_size
                
                # Сохранение информации об открытых вкладках
                open_tabs = []
                for i in range(self.tabs.count()):
                    tab = self.tabs.widget(i)
                    if tab and hasattr(tab, 'file_path') and tab.file_path:
                        open_tabs.append({
                            'file_path': tab.file_path,
                            'scroll_position': tab.editor.verticalScrollBar().value() if hasattr(tab, 'editor') else 0
                        })
                
                settings_to_save['open_tabs'] = open_tabs
                settings_to_save['current_tab_index'] = self.tabs.currentIndex()

                # ── Сохраняем полную раскладку мультипанелей ──────────────────
                if hasattr(self, 'split_panel'):
                    settings_to_save['panel_layout'] = self.split_panel.save_layout()
                settings_to_save['mode'] = getattr(self, 'mode', 'markdown')
                
                # Геометрия окна
                settings_to_save['window_maximized'] = self.isMaximized()
                if not self.isMaximized():
                    geom = self.geometry()
                    settings_to_save['window_geometry'] = {
                        'x': geom.x(), 'y': geom.y(),
                        'width': geom.width(), 'height': geom.height()
                    }
                
                with open(self.config_file, 'w', encoding='utf-8') as f:
                    json.dump(settings_to_save, f, indent=4, ensure_ascii=False)
                    
                logging.debug("Состояние сплиттеров сохранено (прямая запись)")
            except Exception as e:
                logging.error(f"Ошибка сохранения сплиттеров: {e}")
                
        except Exception as e:
            logging.error(f"Ошибка получения размеров сплиттеров: {e}")

    def _setup_timers(self):
        """Настройка таймеров"""
        self.preview_timer = QTimer()
        self.preview_timer.setSingleShot(True)
        self.preview_timer.timeout.connect(self.update_preview)
        
        self.autosave_timer = QTimer()
        self.autosave_timer.timeout.connect(self.autosave)
        if self.settings.get('autosave', True):
            self.autosave_timer.start(self.autosave_interval)
        
        # Таймер обратного отсчёта до автосохранения
        self.autosave_countdown_timer = QTimer()
        self.autosave_countdown_timer.timeout.connect(self.update_autosave_countdown)
        self.autosave_countdown_ms = self.autosave_interval
        if self.settings.get('autosave', True):
            self.autosave_countdown_timer.start(100)  # Обновляем каждые 100ms

        self.status_timer = QTimer()
        self.status_timer.timeout.connect(self.update_status)
        self.status_timer.start(1000)

    def _setup_connections(self):
        """Настройка соединений сигналов"""
        self.split_panel.currentChanged.connect(self.sync_backlinks_panel)
        self.split_panel.currentChanged.connect(self.on_tab_changed)
        self.split_panel.currentChanged.connect(self.on_tab_changed_for_preview)
        
    def on_tab_changed_for_preview(self, index):
        """Обновление превью при смене вкладки"""
        if index >= 0:  # Проверяем, что индекс валидный
            # Запускаем обновление превью с небольшой задержкой
            QTimer.singleShot(50, self.update_preview)

    def _on_active_file_changed(self, file_path: str):
        """
        Вызывается когда пользователь активничает в любой панели:
        кликает по другой панели или меняет вкладку внутри неё.

        Это «зона коллизии» — активная панель автоматически синхронизирует:
          • превью  → показывает рендер активного файла
          • backlinks панель → обновляется по активному файлу
        """
        QTimer.singleShot(30, self.update_preview)
        QTimer.singleShot(30, self.sync_backlinks_panel)
            
    def on_tab_changed(self, index):
        """Обработка переключения вкладок"""
        if index == -1:
            return
            
        current_tab = self.tabs.widget(index)
        
        if hasattr(current_tab, 'file_path') and current_tab.file_path:
            file_path = current_tab.file_path
            
            if hasattr(self, 'backlinks_panel') and self.backlinks_panel:
                self.backlinks_panel.update_for_file(file_path)
        
        # Переприменяем режим пишущей машинки при переключении вкладки
        if hasattr(self, 'gui_manager') and hasattr(current_tab, 'editor'):
            self.gui_manager.apply_writer_mode_to_new_tab(current_tab.editor)
        
        # Добавьте этот вызов для обновления превью
        QTimer.singleShot(50, self.update_preview)

    # ═════════════════════════════════════════════════════════════════
    # Превью и визуализация / Preview and visualization
    # ═════════════════════════════════════════════════════════════════
    def _load_preview_template(self):
        """Загрузка HTML шаблона для превью.
        ВЫЗЫВАТЬ после _setup_preview_bridge!
        """
        try:
            html_content = get_full_html_template()
            
            # Разрешаем доступ к локальным файлам (для картинок через file://)
            try:
                from PyQt6.QtWebEngineCore import QWebEngineSettings
                s = self.preview.settings()
                s.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True)
                s.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True)
            except Exception as e:
                logging.warning(f"⚠ WebEngine settings: {e}")
            
            # Загружаем с base URL file:/// чтобы WebEngine давал доступ к локальным ресурсам
            self.preview.setHtml(html_content, QUrl("file:///"))
            logging.info("✓ HTML шаблон загружен")
        except Exception as e:
            logging.error(f"✗ Ошибка загрузки HTML шаблона: {e}")
            self.preview.setHtml("""
                <!DOCTYPE html>
                <html>
                <body>
                    <div id="yaml-container"></div>
                    <div id="content">Предпросмотр недоступен</div>
                </body>
                </html>
            """, QUrl("file:///"))

    def _setup_preview_bridge(self):
        """Настройка моста между Python и JavaScript для чекбоксов и backlinks.
        ДОЛЖЕН вызываться ДО _load_preview_template (т.е. до setHtml)!
        """
        try:
            # ── Перехватчик сетевых запросов ──────────────────────────────
            self._net_interceptor = NetworkInterceptor()
            self.preview.page().profile().setUrlRequestInterceptor(self._net_interceptor)
            logging.info("✓ NetworkInterceptor установлен на профиль превью")
            # ─────────────────────────────────────────────────────────────

            channel = QWebChannel()
            self.preview.page().setWebChannel(channel)
            
            # CheckboxBridge — всегда нужен
            self.checkbox_bridge = CheckboxBridge(self)
            channel.registerObject('PyBridge', self.checkbox_bridge)
            self.checkbox_bridge.checkbox_changed.connect(self._on_checkbox_changed)
            
            # BacklinksBridge — только если модуль доступен
            if BACKLINKS_AVAILABLE:
                self.backlinks_bridge = BacklinksBridge(self)
                channel.registerObject('backlinks', self.backlinks_bridge)
            
            logging.info("✓ QWebChannel мосты инициализированы")
        except Exception as e:
            logging.error(f"✗ Ошибка инициализации моста: {e}")
            import traceback
            traceback.print_exc()

    # ═════════════════════════════════════════════════════════════════
    # Работа с файлами / File operations
    # ═════════════════════════════════════════════════════════════════
    def open_file(self):
        """Выбор файлов через диалоговое окно"""
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Открыть", self.current_directory, "Markdown (*.md);;All (*.*)"
        )
        for path in paths:
            self.open_file_path(path)
    
    def open_file_path(self, path):
        """Открытие файла по переданному пути"""
        if not os.path.exists(path) or not os.path.isfile(path): 
            return
            
        # Проверка, не открыт ли уже этот файл
        for i in range(self.tabs.count()):
            tab = self.tabs.widget(i)
            if hasattr(tab, 'file_path') and tab.file_path == path:
                self.tabs.setCurrentIndex(i)
                # Добавьте синхронизацию при переключении на существующую вкладку
                QTimer.singleShot(50, self.sync_backlinks_panel)
                return
        
        # Создание новой вкладки
        tab = self.new_tab()
        
        # Настройка темы редактора
        if hasattr(tab, 'editor'):
            tab.editor.set_theme(self.current_theme)
        
        # Загрузка файла
        tab.load_file(path)
        
        # Принудительное обновление подсветки строки
        if hasattr(tab, 'editor'):
            tab.editor.highlight_current_line()
            
        if hasattr(self, 'gui_manager'):
            self.gui_manager.update_ribbon_indicators()
        
        self.tabs.setTabText(self.tabs.indexOf(tab), os.path.basename(path))
        self.add_to_recent(path)
        
        # Добавьте синхронизацию после загрузки файла
        QTimer.singleShot(200, self.sync_backlinks_panel)
        
        self.update_preview()
        logging.info(f"Открыт файл: {path}")

    def import_file(self):
        """Импорт сторонних форматов с конвертацией в Markdown"""
        path, _ = QFileDialog.getOpenFileName(
            self, "Импорт файла", self.current_directory, 
            "HTML (*.html);;Word (*.docx);;Text (*.txt)"
        )
        if not path: return
        ext = os.path.splitext(path)[1].lower()
        md = ""
        try:
            if ext == '.html' and HTML2TEXT_AVAILABLE:
                with open(path, 'r', encoding='utf-8') as f:
                    html = f.read()
                h = html2text.HTML2Text()
                h.ignore_links = False
                md = h.handle(html)
            elif ext == '.docx' and DOCX_AVAILABLE:
                doc = Document(path)
                md = "\n".join([p.text for p in doc.paragraphs])
            elif ext == '.txt':
                with open(path, 'r', encoding='utf-8') as f:
                    md = f.read()
            else:
                QMessageBox.warning(self, "Ошибка", f"Формат {ext} не поддерживается или библиотека не установлена.")
                return
                
            tab = self.new_tab()
            tab.set_text(md)
            logging.info(f"Импортирован файл: {path}")
        except Exception as e:
            QMessageBox.warning(self, "Ошибка импорта", str(e))
            logging.error(f"Ошибка импорта {path}: {e}")

    def save_file(self):
        """Сохранение текущей активной вкладки"""
        tab = self.tabs.currentWidget()
        if not tab: return
        
        if not tab.file_path:
            path, _ = QFileDialog.getSaveFileName(self, "Сохранить", self.current_directory, "Markdown (*.md)")
            if not path: return
            tab.file_path = path
            
        if tab.save_file():
            self.status.showMessage(f"Сохранено: {tab.file_path}", 2000)
            self.tabs.setTabText(self.tabs.currentIndex(), os.path.basename(tab.file_path))
            self.add_to_recent(tab.file_path)
            logging.info(f"Файл сохранен: {tab.file_path}")
            # Инкрементально обновляем backlinks для сохранённого файла
            if BACKLINKS_AVAILABLE and hasattr(self, 'backlink_db') and self.backlink_db:
                try:
                    self.backlink_db.scan_directory(only_file=tab.file_path)
                except Exception:
                    pass
            if hasattr(self, 'gui_manager'):
                QTimer.singleShot(150, self.gui_manager.refresh_backlinks_panel)

    def save_as(self):
        """Сохранение текущей вкладки под новым именем"""
        tab = self.tabs.currentWidget()
        if not tab: return
        
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить как", self.current_directory, "Markdown (*.md)")
        if path:
            tab.file_path = path
            if tab.save_file():
                self.status.showMessage(f"Сохранено: {tab.file_path}", 2000)
                self.tabs.setTabText(self.tabs.currentIndex(), os.path.basename(tab.file_path))
                self.add_to_recent(tab.file_path)
                logging.info(f"Файл сохранен как: {tab.file_path}")
                # Инкрементально обновляем backlinks для нового файла
                if BACKLINKS_AVAILABLE and hasattr(self, 'backlink_db') and self.backlink_db:
                    try:
                        self.backlink_db.scan_directory(only_file=tab.file_path)
                    except Exception:
                        pass
                if hasattr(self, 'gui_manager'):
                    QTimer.singleShot(150, self.gui_manager.refresh_backlinks_panel)

    def open_folder(self):
        """Выбор рабочей папки для дерева файлов"""
        d = QFileDialog.getExistingDirectory(self, "Выбрать папку", self.current_directory)
        
        if d:
            self.current_directory = d
            self.save_settings()
            
            # Обновление заголовка окна
            self.setWindowTitle(f"OneShot's Text Editor - {os.path.basename(d)}")
            
            # Обновление дерева файлов
            if hasattr(self, 'file_panel'):
                self.file_panel.watcher.removePaths(self.file_panel.watcher.directories())
                self.file_panel.refresh_tree()
            
            # База обратных ссылок
            if BACKLINKS_AVAILABLE and self.backlink_db:
                self.status.showMessage("⏳ Обновление базы связей...", 2000)
                self.backlink_db.scan_directory(d)
            
            logging.info(f"Папка открыта: {d}")

    # ═════════════════════════════════════════════════════════════════
    # Вкладки и редактор / Tabs and editor
    # ═════════════════════════════════════════════════════════════════
    def new_tab(self):
        """Создание новой вкладки редактора"""
        tab = EditorTab(theme=self.current_theme)
        font = QFont("Consolas", self.font_size)
        tab.editor.setFont(font)
        tab.textChanged.connect(self.on_editor_changed)
        tab.editor.verticalScrollBar().valueChanged.connect(self.sync_scroll)
        
        idx = self.tabs.addTab(tab, "Без имени")
        self.tabs.setCurrentIndex(idx)
        
        # Применяем режим писателя и пишущей машинки к новой вкладке
        if hasattr(self, 'gui_manager'):
            self.gui_manager.apply_writer_mode_to_new_tab(tab.editor)
        
        # Добавьте эту строку для синхронизации панели обратных ссылок
        QTimer.singleShot(100, self.sync_backlinks_panel)
        
        QTimer.singleShot(1000, self.update_preview)
        logging.info("Создан новый таб")
        return tab

    def close_tab(self, index):
        """Закрытие вкладки"""
        if self.tabs.count() == 1: 
            self.new_tab()
            self.tabs.removeTab(0)
            return
        self.tabs.removeTab(index)

    def on_editor_changed(self):
        """Обработка изменений в редакторе"""
        tab = self.tabs.currentWidget()
        if not tab: return
        
        idx = self.tabs.currentIndex()
        name = os.path.basename(tab.file_path) if tab.file_path else "Без имени"
        self.tabs.setTabText(idx, f"{name} *" if tab.is_modified else name)
        
        # Обновляем индикатор в статус-баре
        if hasattr(self, '_sb_modified'):
            self._sb_modified.setText("●" if tab.is_modified else "○")
        
        if hasattr(self, 'preview_timer'):
            self.preview_timer.start(600)
            
        if hasattr(self, 'gui_manager'):
            self.gui_manager.update_ribbon_indicators()
        
        logging.info(f"Текст изменен в табе: {name}")
        
        # Обновление статус бара
        cursor = tab.editor.textCursor()
        text = tab.get_text()
        word_count = len(text.split()) if text else 0
        self.total_chars = max(self.total_chars, len(text))
        self.total_words = max(self.total_words, word_count)
        self.update_status()

    # ═════════════════════════════════════════════════════════════════
    # Форматирование текста / Text formatting
    # ═════════════════════════════════════════════════════════════════
    def fmt(self, before, after):
        """Базовое форматирование текста"""
        tab = self.tabs.currentWidget()
        if not tab: return
        cursor = tab.editor.textCursor()
        if cursor.hasSelection():
            cursor.insertText(f"{before}{cursor.selectedText()}{after}")
        else:
            cursor.insertText(f"{before}{after}")
            cursor.movePosition(QTextCursor.MoveOperation.Left, QTextCursor.MoveMode.MoveAnchor, len(after))
            tab.editor.setTextCursor(cursor)
        tab.editor.setFocus()

    def insert_timestamp(self):
        """Вставка временной метки"""
        current_tab = self.tabs.currentWidget()
        if not current_tab or not hasattr(current_tab, 'editor'):
            return
            
        editor = current_tab.editor
        cursor = editor.textCursor()
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

        menu = QMenu(self)
        menu.setStyleSheet("QMenu { border: 1px solid #555; padding: 5px; }")

        # Секция простых форматов
        simple_formats = {
            "Просто текст": f"{now_str}",
            "Курсив _..._": f"_{now_str}_",
            "Жирный **...**": f"**{now_str}**",
            "Код `...`": f"`{now_str}`",
        }

        for label, text in simple_formats.items():
            menu.addAction(label, lambda t=text: cursor.insertText(t))

        menu.addSeparator()

        # Секция заголовков
        header_menu = menu.addMenu("Заголовки")
        for i in range(1, 4):
            header_menu.addAction(f"H{i} {'#'*i}", lambda h=i: cursor.insertText(f"{'#'*h} {now_str}\n"))

        menu.addSeparator()

        # Секция Callouts
        callout_menu = menu.addMenu("Callouts")
        callouts = ["NOTE", "TIP", "WARNING", "CAUTION", "INFO"]
        for c in callouts:
            callout_text = f"> [!{c}]\n> {now_str}\n"
            callout_menu.addAction(f"[{c}]", lambda t=callout_text: cursor.insertText(t))

        # Секция Блоков
        menu.addSeparator()
        menu.addAction("Цитата >", lambda: cursor.insertText(f"> {now_str}"))
        menu.addAction("Блок кода ```", lambda: cursor.insertText(f"```\n{now_str}\n```"))

        menu.exec(QCursor.pos())
        editor.setFocus()
        
    # ═════════════════════════════════════════════════════════════════
    # Дополнительные методы форматирования / Extra formatting methods
    # ═════════════════════════════════════════════════════════════════

    def make_bold(self):
        """Сделать текст жирным"""
        self.fmt("**", "**")

    def make_italic(self):
        """Сделать текст курсивом"""
        self.fmt("*", "*")

    def make_code(self):
        """Сделать текст кодом"""
        self.fmt("`", "`")

    def make_strikethrough(self):
        """Зачеркнуть текст"""
        self.fmt("~~", "~~")

    def insert_horizontal_rule(self):
        """Вставить горизонтальную линию"""
        tab = self.tabs.currentWidget()
        if tab and hasattr(tab, 'editor'):
            cursor = tab.editor.textCursor()
            cursor.insertText("\n---\n")
            tab.editor.setTextCursor(cursor)
            
    # ═════════════════════════════════════════════════════════════════
    # Основные методы вставки / Core insertion methods
    # ═════════════════════════════════════════════════════════════════

    def insert_code_block(self):
        """Вставить блок кода с выбором языка"""
        languages = [
            "python", "javascript", "java", "c", "cpp", "csharp", 
            "html", "css", "sql", "bash", "powershell", "markdown",
            "json", "xml", "yaml", "plaintext"
        ]
        
        language, ok = QInputDialog.getItem(
            self, "Блок кода", "Выберите язык:", languages, 0, True
        )
        
        if ok:
            self.fmt(f"```{language}\n", "\n```")

    # ═════════════════════════════════════════════════════════════════
    # Навигация / Navigation
    # ═════════════════════════════════════════════════════════════════

    def go_to_line(self):
        """Перейти к указанной строке"""
        tab = self.tabs.currentWidget()
        if not tab or not hasattr(tab, 'editor'):
            return
            
        max_line = tab.editor.document().blockCount()
        line_num, ok = QInputDialog.getInt(
            self, "Перейти к строке", 
            f"Номер строки (1-{max_line}):", 
            1, 1, max_line
        )
        
        if ok:
            cursor = QTextCursor(tab.editor.document().findBlockByLineNumber(line_num - 1))
            tab.editor.setTextCursor(cursor)
            tab.editor.centerCursor()
            logging.info(f"Переход к строке {line_num}")

    def scroll_to_top(self):
        """Прокрутить к началу документа"""
        tab = self.tabs.currentWidget()
        if tab and hasattr(tab, 'editor'):
            cursor = tab.editor.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.Start)
            tab.editor.setTextCursor(cursor)
            tab.editor.centerCursor()

    def scroll_to_bottom(self):
        """Прокрутить к концу документа"""
        tab = self.tabs.currentWidget()
        if tab and hasattr(tab, 'editor'):
            cursor = tab.editor.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.End)
            tab.editor.setTextCursor(cursor)
            tab.editor.centerCursor()

    # ═════════════════════════════════════════════════════════════════
    # Операции с документом / Document operations
    # ═════════════════════════════════════════════════════════════════

    def duplicate_line(self):
        """Дублировать текущую строку"""
        tab = self.tabs.currentWidget()
        if not tab or not hasattr(tab, 'editor'):
            return
            
        editor = tab.editor
        cursor = editor.textCursor()
        
        # Сохраняем позицию
        position = cursor.position()
        
        # Выделяем всю строку
        cursor.movePosition(QTextCursor.MoveOperation.StartOfLine)
        cursor.movePosition(QTextCursor.MoveOperation.EndOfLine, QTextCursor.MoveMode.KeepAnchor)
        
        # Копируем текст строки
        line_text = cursor.selectedText()
        
        # Вставляем копию
        cursor.movePosition(QTextCursor.MoveOperation.EndOfLine)
        cursor.insertText("\n" + line_text)
        
        editor.setTextCursor(cursor)

    def delete_line(self):
        """Удалить текущую строку"""
        tab = self.tabs.currentWidget()
        if not tab or not hasattr(tab, 'editor'):
            return
            
        editor = tab.editor
        cursor = editor.textCursor()
        
        # Выделяем всю строку включая перевод строки
        cursor.movePosition(QTextCursor.MoveOperation.StartOfLine)
        cursor.movePosition(QTextCursor.MoveOperation.Down, QTextCursor.MoveMode.KeepAnchor)
        
        cursor.removeSelectedText()
        editor.setTextCursor(cursor)

    def move_line_up(self):
        """Переместить строку вверх"""
        tab = self.tabs.currentWidget()
        if not tab or not hasattr(tab, 'editor'):
            return
            
        editor = tab.editor
        cursor = editor.textCursor()
        
        # Получаем номер текущей строки
        block = cursor.block()
        if block.blockNumber() == 0:
            return  # Уже в начале
            
        # Сохраняем текст текущей строки
        cursor.movePosition(QTextCursor.MoveOperation.StartOfLine)
        cursor.movePosition(QTextCursor.MoveOperation.EndOfLine, QTextCursor.MoveMode.KeepAnchor)
        current_line = cursor.selectedText()
        
        # Удаляем текущую строку
        cursor.movePosition(QTextCursor.MoveOperation.StartOfLine)
        cursor.movePosition(QTextCursor.MoveOperation.Down, QTextCursor.MoveMode.KeepAnchor)
        cursor.removeSelectedText()
        
        # Переходим к предыдущей строке
        cursor.movePosition(QTextCursor.MoveOperation.Up)
        cursor.movePosition(QTextCursor.MoveOperation.StartOfLine)
        
        # Вставляем строку
        cursor.insertText(current_line + "\n")
        
        # Возвращаемся на вставленную строку
        cursor.movePosition(QTextCursor.MoveOperation.Up)
        editor.setTextCursor(cursor)

    def move_line_down(self):
        """Переместить строку вниз"""
        tab = self.tabs.currentWidget()
        if not tab or not hasattr(tab, 'editor'):
            return
            
        editor = tab.editor
        cursor = editor.textCursor()
        
        # Проверяем, не последняя ли это строка
        if cursor.block().blockNumber() >= editor.document().blockCount() - 1:
            return
            
        # Сохраняем текст текущей строки
        cursor.movePosition(QTextCursor.MoveOperation.StartOfLine)
        cursor.movePosition(QTextCursor.MoveOperation.EndOfLine, QTextCursor.MoveMode.KeepAnchor)
        current_line = cursor.selectedText()
        
        # Удаляем текущую строку
        cursor.movePosition(QTextCursor.MoveOperation.StartOfLine)
        cursor.movePosition(QTextCursor.MoveOperation.Down, QTextCursor.MoveMode.KeepAnchor)
        cursor.removeSelectedText()
        
        # Переходим к концу следующей строки
        cursor.movePosition(QTextCursor.MoveOperation.EndOfLine)
        
        # Вставляем строку
        cursor.insertText("\n" + current_line)
        
        editor.setTextCursor(cursor)

    # ═════════════════════════════════════════════════════════════════
    # Отступы / Indentation
    # ═════════════════════════════════════════════════════════════════

    def increase_indent(self):
        """Увеличить отступ"""
        tab = self.tabs.currentWidget()
        if tab and hasattr(tab, 'editor'):
            tab.editor.indent_selection(False)

    def decrease_indent(self):
        """Уменьшить отступ"""
        tab = self.tabs.currentWidget()
        if tab and hasattr(tab, 'editor'):
            tab.editor.indent_selection(True)

    # ═════════════════════════════════════════════════════════════════
    # Статистика / Statistics
    # ═════════════════════════════════════════════════════════════════

    def show_document_stats(self):
        """Показать статистику документа"""
        tab = self.tabs.currentWidget()
        if not tab:
            return
            
        text = tab.get_text()
        
        # Подсчет метрик
        chars_total = len(text)
        chars_no_spaces = len(text.replace(" ", "").replace("\n", "").replace("\r", ""))
        words = len(text.split())
        lines = text.count('\n') + 1 if text else 0
        paragraphs = len([p for p in text.split('\n\n') if p.strip()])
        
        # Подсчет элементов Markdown
        headers = len(re.findall(r'^#{1,6}\s', text, re.MULTILINE))
        links = len(re.findall(r'\[.*?\]\(.*?\)', text))
        images = len(re.findall(r'!\[.*?\]\(.*?\)', text))
        code_blocks = len(re.findall(r'```[\s\S]*?```', text))
        
        # Время чтения (примерно 200 слов в минуту)
        reading_time = words / 200
        reading_minutes = int(reading_time)
        reading_seconds = int((reading_time - reading_minutes) * 60)
        
        stats = f"""
        <h3>Статистика документа</h3>
        
        <h4>Основное:</h4>
        <ul>
            <li>Символов (всего): <b>{chars_total}</b></li>
            <li>Символов (без пробелов): <b>{chars_no_spaces}</b></li>
            <li>Слов: <b>{words}</b></li>
            <li>Строк: <b>{lines}</b></li>
            <li>Абзацев: <b>{paragraphs}</b></li>
        </ul>
        
        <h4>Элементы Markdown:</h4>
        <ul>
            <li>Заголовков: <b>{headers}</b></li>
            <li>Ссылок: <b>{links}</b></li>
            <li>Изображений: <b>{images}</b></li>
            <li>Блоков кода: <b>{code_blocks}</b></li>
        </ul>
        
        <h4>Время чтения:</h4>
        <p>Примерно <b>{reading_minutes} мин {reading_seconds} сек</b></p>
        """
        
        # Создаем диалог
        dialog = QDialog(self)
        dialog.setWindowTitle("Статистика документа")
        dialog.resize(400, 500)
        
        layout = QVBoxLayout()
        browser = QTextBrowser()
        browser.setHtml(stats)
        layout.addWidget(browser)
        
        btn_close = QPushButton("Закрыть")
        btn_close.clicked.connect(dialog.close)
        layout.addWidget(btn_close)
        
        dialog.setLayout(layout)
        dialog.exec()

    # ═════════════════════════════════════════════════════════════════
    # Обновление превью / Preview update
    # ═════════════════════════════════════════════════════════════════
    def _embed_local_images(self, text: str, file_dir: str) -> str:
        """Заменяет локальные пути к картинкам на base64 data-URI.
        Работает надёжнее чем file:// в WebEngine на всех платформах.
        Паттерны: ![alt](path) и HTML <img src="path">
        """
        import base64
        import mimetypes as _mimetypes
        
        if not file_dir:
            return text
        
        def _to_data_uri(img_path: str) -> str:
            """Конвертирует путь к картинке в data: URI. Возвращает None при ошибке."""
            # Пропускаем уже готовые URI и remote URL
            if img_path.startswith(('data:', 'http://', 'https://', '//', 'ftp:')):
                return None
            
            # Резолвим путь
            if not os.path.isabs(img_path):
                resolved = os.path.normpath(os.path.join(file_dir, img_path))
            else:
                resolved = img_path
            
            if not os.path.isfile(resolved):
                logging.debug(f"_embed_local_images: файл не найден: {resolved}")
                return None
            
            # Определяем MIME-тип
            mime, _ = _mimetypes.guess_type(resolved)
            if not mime or not mime.startswith('image/'):
                # Определяем по расширению
                ext = os.path.splitext(resolved)[1].lower()
                mime = {
                    '.png': 'image/png',
                    '.jpg': 'image/jpeg',
                    '.jpeg': 'image/jpeg',
                    '.gif': 'image/gif',
                    '.webp': 'image/webp',
                    '.svg': 'image/svg+xml',
                    '.bmp': 'image/bmp',
                    '.ico': 'image/x-icon',
                }.get(ext, 'image/png')
            
            try:
                with open(resolved, 'rb') as f:
                    data = base64.b64encode(f.read()).decode('ascii')
                return f'data:{mime};base64,{data}'
            except Exception as e:
                logging.warning(f"_embed_local_images: не удалось прочитать {resolved}: {e}")
                return None
        
        # Заменяем Markdown-картинки: ![alt](path "title")
        def _replace_md_img(m):
            alt   = m.group(1)
            path  = m.group(2).strip()
            title = m.group(3) or ''
            uri = _to_data_uri(path)
            if uri is None:
                return m.group(0)  # оставляем как есть
            title_part = f' "{title}"' if title else ''
            return f'![{alt}]({uri}{title_part})'
        
        # Паттерн markdown: ![alt](path) или ![alt](path "title")
        text = re.sub(
            r'!\[([^\]]*)\]\(([^)\s"]+)(?:\s+"([^"]*)")?\)',
            _replace_md_img,
            text
        )
        
        # Заменяем HTML img src= (если юзер вставил сырой HTML в md)
        def _replace_html_img(m):
            quote = m.group(1)
            path  = m.group(2)
            uri   = _to_data_uri(path)
            if uri is None:
                return m.group(0)
            return f'src={quote}{uri}{quote}'
        
        text = re.sub(
            r'src=(["\'])([^"\']+)\1',
            _replace_html_img,
            text
        )
        
        return text

    def update_preview(self):
        """Обновление превью через render() с backlinks"""
        tab = self.tabs.currentWidget()
        if not tab: 
            return
        
        # Если превью отключено — вебвью скрыт, просто выходим
        if not self.render_enabled:
            return
        
        text = tab.get_text()
        
        # Преобразуем локальные картинки в base64 (надёжно на всех платформах)
        tab_file_path = getattr(tab, 'file_path', '') or ''
        if tab_file_path and os.path.isfile(tab_file_path):
            file_dir = os.path.dirname(os.path.abspath(tab_file_path))
        else:
            file_dir = self.current_directory or ''
        
        if file_dir:
            text = self._embed_local_images(text, file_dir)
        
        safe_text = json.dumps(text)
        
        # Получаем данные backlinks
        backlinks_data = json.dumps(self.get_current_backlinks_data())
        
        js_code = f"""
        // Устанавливаем данные backlinks
        window.backlinksCachedData = {backlinks_data};
        
        window.getBacklinks = async function() {{
            return window.backlinksCachedData;
        }};
        
        window.openFile = function(filePath) {{
            window.callPyBridge && window.callPyBridge('openFile', [filePath]);
        }};
        
        render({safe_text}, 'markdown', '{self.current_theme}');
        """
        
        self.preview.page().runJavaScript(js_code)
        self.update_preview_style()
        
        if self.current_theme == 'chaos_ultra':
            QTimer.singleShot(150, self._apply_chaos_ultra_preview)

    def update_preview_style(self):
        """Обновление размера шрифта в превью"""
        size = self.slider_font.value()
        self.preview.page().runJavaScript(
            f"document.body.style.fontSize = '{size}px';"
        )
    
    def _on_checkbox_changed(self, checkbox_id: str, title: str, checked: bool):
        """Обработчик изменения чекбокса из JavaScript.
        Находит N-й чекбокс в тексте и меняет [ ] / [x], сохраняет файл.
        """
        # Извлекаем idx из data-idx (надёжнее чем hash из id)
        # checkbox_id имеет формат "cb_{hash}_{idx}"
        try:
            cb_idx = int(checkbox_id.rsplit('_', 1)[-1])
        except (ValueError, IndexError):
            logging.warning(f"Не удалось извлечь индекс чекбокса: {checkbox_id}")
            return
        
        tab = self.tabs.currentWidget()
        if not tab:
            return
        
        text = tab.get_text()
        lines = text.split('\n')
        
        # Ищем N-й чекбокс: строки с "- [ ]" или "- [x]" (любой отступ, - * +)
        checkbox_pat = re.compile(r'^(\s*[-*+]\s*)\[([ xX])\](\s.+)$')
        count = 0
        changed_idx = -1
        
        for i, line in enumerate(lines):
            m = checkbox_pat.match(line)
            if m:
                if count == cb_idx:
                    new_mark = 'x' if checked else ' '
                    lines[i] = f"{m.group(1)}[{new_mark}]{m.group(3)}"
                    changed_idx = i
                    break
                count += 1
        
        if changed_idx == -1:
            logging.warning(f"Чекбокс #{cb_idx} не найден (title='{title}')")
            return
        
        new_text = '\n'.join(lines)
        
        # Обновляем редактор без рекурсивного рендера
        cursor = tab.editor.textCursor()
        saved_pos = cursor.position()
        
        tab.editor.blockSignals(True)
        try:
            tab.editor.setPlainText(new_text)
            cursor.setPosition(min(saved_pos, len(new_text)))
            tab.editor.setTextCursor(cursor)
        finally:
            tab.editor.blockSignals(False)
        
        # Помечаем как изменённый (для показа *)
        tab.is_modified = True
        
        # Сохраняем файл немедленно
        if hasattr(tab, 'file_path') and tab.file_path:
            try:
                with open(tab.file_path, 'w', encoding='utf-8') as f:
                    f.write(new_text)
                tab.is_modified = False
                idx = self.tabs.indexOf(tab)
                self.tabs.setTabText(idx, os.path.basename(tab.file_path))
                logging.info(f"{'✓' if checked else '○'} Чекбокс #{cb_idx} сохранён: {tab.file_path}")
            except Exception as e:
                logging.error(f"✗ Сохранение чекбокса: {e}")
        
        # Статус-бар
        try:
            total   = len(self.checkbox_bridge.checkbox_history)
            done    = sum(1 for v in self.checkbox_bridge.checkbox_history.values() if v.get('checked'))
            mark    = '✓' if checked else '○'
            self.statusBar().showMessage(f"{mark} {title[:50]}  |  Выполнено: {done}/{total}", 3000)
        except Exception:
            pass

    # ═════════════════════════════════════════════════════════════════
    # Оформление окна / Window styling
    # ═════════════════════════════════════════════════════════════════
    def apply_theme(self):
        """Применение темы интерфейса"""
        if self.current_theme == 'chaos_ultra':
            qss = generate_chaos_ultra_qss()
            # Запускаем таймер хаоса, если ещё не запущен
            if not self._chaos_ultra_timer.isActive():
                self._chaos_ultra_timer.start()
        else:
            qss = THEMES.get(self.current_theme, THEMES.get('light', ''))
            # Останавливаем таймер, если переключились на другую тему
            if self._chaos_ultra_timer.isActive():
                self._chaos_ultra_timer.stop()
        
        if self.settings.get('custom_css'):
            qss += self.settings['custom_css']

        # Применяем стиль к главному окну
        self.setStyleSheet(qss)

        # Цвет выделения текущей строки
        sel_color = SELECTION_COLORS.get(self.current_theme, "#e8e8e8")

        # Обновляем вкладки во ВСЕХ панелях (не только в активной self.tabs)
        all_panels = (
            self.split_panel.all_panels()
            if hasattr(self, 'split_panel') else [self.tabs]
        )
        for panel in all_panels:
            for i in range(panel.count()):
                tab = panel.widget(i)
                if tab:
                    tab.theme = self.current_theme

                    if hasattr(tab, 'highlighter'):
                        tab.highlighter.theme = self.current_theme
                        tab.highlighter.update_rules()
                        tab.highlighter.rehighlight()

                    if hasattr(tab, 'editor'):
                        tab.editor.set_theme(self.current_theme)
                        tab.editor.highlight_current_line(sel_color)
                        tab.editor.viewport().update()

        if hasattr(self, 'gui_manager'):
            self.gui_manager.update_ribbon_indicators()

        # ── Подсветка активной/неактивной панелей ─────────────────────────────
        # Это была главная причина нерабочей подсветки: вызов отсутствовал.
        if hasattr(self, 'split_panel'):
            self.split_panel.apply_theme(self.current_theme)

        # Синхронизируем тему со всеми открепёнными окнами
        try:
            from src.gui.panels.multi_panel import DetachedEditorWindow
            DetachedEditorWindow.apply_theme_to_all(self.current_theme, qss)
        except Exception:
            pass

        # Обновляем превью
        self.update_preview()
        
        # Для ChaosUltra — инжектируем рандомный CSS в превью после рендера
        if self.current_theme == 'chaos_ultra':
            QTimer.singleShot(200, self._apply_chaos_ultra_preview)
        
        # Обновляем статус-бар
        self.update_status()
        self.update()
        
        # Синхронизируем тему с плавающими заметками
        if hasattr(self, '_notes_btn') and self._notes_btn:
            self._notes_btn.set_theme(self.current_theme)

        # Синхронизируем тему с панелью обратных ссылок (в реальном времени)
        if hasattr(self, 'backlink_panel') and self.backlink_panel:
            try:
                if self.backlink_panel.isVisible():
                    self.backlink_panel.apply_theme(self.current_theme)
            except RuntimeError:
                self.backlink_panel = None
        
        logging.info(f"✓ Тема применена: {self.current_theme}")
        
    def on_theme_changed(self, theme_name):
        """Обработчик изменения темы"""
        self.current_theme = theme_name
        self.apply_theme()

    def _chaos_ultra_tick(self):
        """Срабатывает каждые 60 секунд когда активна тема ChaosUltra — перекрашивает всё"""
        if self.current_theme == 'chaos_ultra':
            self.apply_theme()
            logging.info("💥 ChaosUltra: рандомная перекраска интерфейса")

    def _generate_chaos_ultra_preview_css(self):
        """Генерирует случайный CSS для превью и инжектирует его в WebView"""
        import random as _r

        def rc():
            return "#{:06x}".format(_r.randint(0, 0xFFFFFF))

        def rc_rgba(alpha=None):
            a = alpha if alpha is not None else round(_r.uniform(0.3, 1.0), 2)
            return "rgba({},{},{},{})".format(
                _r.randint(0, 255), _r.randint(0, 255), _r.randint(0, 255), a)

        border_styles = ['solid', 'dashed', 'dotted', 'double', 'groove', 'ridge']
        fonts = ["'Papyrus'", "'Impact'", "'Comic Sans MS'", "'Courier New'", "'Arial Black'", "'Georgia'"]

        css = f"""
        body.chaos_ultra {{
            background: {rc()} !important;
            color: {rc()} !important;
            font-family: {_r.choice(fonts)}, sans-serif !important;
        }}
        body.chaos_ultra .yaml-metadata {{
            background: {rc()} !important;
            border-left: {_r.randint(4,12)}px {_r.choice(border_styles)} {rc()} !important;
            color: {rc()} !important;
        }}
        body.chaos_ultra h1 {{
            background: {rc()} !important;
            color: {rc()} !important;
            text-align: {_r.choice(['left','center','right'])} !important;
            border-bottom: {_r.randint(2,8)}px {_r.choice(border_styles)} {rc()} !important;
        }}
        body.chaos_ultra h2 {{
            color: {rc()} !important;
            background: {rc()} !important;
            border-bottom: {_r.randint(1,5)}px {_r.choice(border_styles)} {rc()} !important;
        }}
        body.chaos_ultra h3, body.chaos_ultra h4, body.chaos_ultra h5, body.chaos_ultra h6 {{
            color: {rc()} !important;
        }}
        body.chaos_ultra p {{
            color: {rc()} !important;
        }}
        body.chaos_ultra code {{
            background: {rc()} !important;
            color: {rc()} !important;
            border: {_r.randint(1,4)}px {_r.choice(border_styles)} {rc()} !important;
            border-radius: {_r.randint(0,8)}px !important;
        }}
        body.chaos_ultra pre {{
            background: {rc()} !important;
            color: {rc()} !important;
            border: {_r.randint(2,6)}px {_r.choice(border_styles)} {rc()} !important;
            border-radius: {_r.randint(0,12)}px !important;
        }}
        body.chaos_ultra a {{
            color: {rc()} !important;
            background: {rc()} !important;
            text-decoration: {_r.choice(['underline','overline','line-through','none'])} !important;
            border-bottom: {_r.randint(1,5)}px {_r.choice(border_styles)} {rc()} !important;
        }}
        body.chaos_ultra blockquote {{
            border-left: {_r.randint(5,15)}px {_r.choice(border_styles)} {rc()} !important;
            background: {rc()} !important;
            color: {rc()} !important;
        }}
        body.chaos_ultra table {{
            border: {_r.randint(1,4)}px {_r.choice(border_styles)} {rc()} !important;
        }}
        body.chaos_ultra th {{
            background: {rc()} !important;
            color: {rc()} !important;
            border: {_r.randint(1,3)}px solid {rc()} !important;
        }}
        body.chaos_ultra td {{
            background: {rc()} !important;
            color: {rc()} !important;
            border: 1px solid {rc()} !important;
        }}
        body.chaos_ultra hr {{
            border: {_r.randint(2,6)}px {_r.choice(border_styles)} {rc()} !important;
        }}
        body.chaos_ultra ul li, body.chaos_ultra ol li {{
            color: {rc()} !important;
        }}
        body.chaos_ultra .tag {{
            border-color: {rc()} !important;
            color: {rc()} !important;
        }}
        body.chaos_ultra .wiki-link {{
            border-color: {rc()} !important;
            color: {rc()} !important;
        }}
        body.chaos_ultra .callout {{
            background: {rc_rgba(0.2)} !important;
            border-left: 4px solid {rc()} !important;
        }}
        """

        # Экранируем backticks и инжектируем через JS
        escaped = css.replace('`', '\\`').replace('${', '\\${')
        js = f"""
        (function() {{
            var existing = document.getElementById('chaos-ultra-style');
            if (existing) existing.remove();
            var style = document.createElement('style');
            style.id = 'chaos-ultra-style';
            style.textContent = `{escaped}`;
            document.head.appendChild(style);
        }})();
        """
        return js

    def _apply_chaos_ultra_preview(self):
        """Инжектирует рандомный CSS в превью WebView"""
        if hasattr(self, 'preview'):
            js = self._generate_chaos_ultra_preview_css()
            self.preview.page().runJavaScript(js)

    # ═════════════════════════════════════════════════════════════════
    # Обратные ссылки / Backlinks
    # ═════════════════════════════════════════════════════════════════
    def show_backlinks(self):
        """Показывает панель обратных ссылок"""
        if not BACKLINKS_AVAILABLE:
            QMessageBox.warning(self, "Модуль недоступен", "Модуль не найден.")
            return
        
        # Получаем текущий файл
        tab = self.tabs.currentWidget()
        current_file = tab.file_path if tab and hasattr(tab, 'file_path') else None

        if hasattr(self, 'backlink_panel') and self.backlink_panel is not None:
            try:
                if self.backlink_panel.isVisible():
                    self.backlink_panel.current_file = current_file
                    self.backlink_panel.update_content()
                    self.backlink_panel.raise_()
                    self.backlink_panel.activateWindow()
                    return
            except RuntimeError:
                self.backlink_panel = None

        # Создаем панель заново
        self.backlink_panel = BacklinkPanel(self.backlink_db, current_file, self)
        self.backlink_panel.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.backlink_panel.file_opened.connect(self.open_file_path)
        self.backlink_panel.apply_theme(self.current_theme)
        self.backlink_panel.show()
        
    def sync_backlinks_panel(self):
        """Синхронизирует данные в открытой панели при смене файла"""
        if hasattr(self, 'backlink_panel') and self.backlink_panel:
            try:
                # Проверяем, существует ли еще панель и видима ли она
                if self.backlink_panel and self.backlink_panel.isVisible():
                    tab = self.tabs.currentWidget()
                    current_file = tab.file_path if tab and hasattr(tab, 'file_path') else None
                    
                    # Обновляем current_file в панели
                    self.backlink_panel.current_file = current_file
                    
                    # Обновляем содержимое панели
                    self.backlink_panel.update_content()
                    
                    # Принудительно обновляем отображение
                    self.backlink_panel.repaint()
                    
                    logging.debug(f"Панель backlinks синхронизирована с файлом: {current_file}")
            except RuntimeError as e:
                # Панель была удалена
                logging.warning(f"Панель backlinks больше не существует: {e}")
                self.backlink_panel = None
            except Exception as e:
                logging.error(f"Ошибка синхронизации панели backlinks: {e}")

    def get_current_backlinks_data(self) -> dict:
        """Возвращает данные обратных ссылок для текущего файла"""
        tab = self.tabs.currentWidget()
        if not tab or not hasattr(tab, 'file_path') or not tab.file_path:
            return {'incoming': [], 'outgoing': [], 'current_file': ''}
        
        if not BACKLINKS_AVAILABLE or not self.backlink_db:
            return {'incoming': [], 'outgoing': [], 'current_file': tab.file_path}
        
        file_name = os.path.splitext(os.path.basename(tab.file_path))[0]
        
        incoming_names = self.backlink_db.get_backlinks(tab.file_path)
        outgoing_names = self.backlink_db.get_outgoing_links(tab.file_path)
        
        incoming_data = []
        for name in incoming_names:
            if name in self.backlink_db.nodes:
                node = self.backlink_db.nodes[name]
                incoming_data.append({
                    'name': name,
                    'path': node.file_path,
                    'pagerank': node.pagerank,
                    'connections': node.total_connections(),
                    'preview': self._get_link_preview(node.file_path, file_name)
                })
        
        outgoing_data = []
        for name in outgoing_names:
            if name in self.backlink_db.nodes:
                node = self.backlink_db.nodes[name]
                outgoing_data.append({
                    'name': name,
                    'path': node.file_path,
                    'exists': True,
                    'pagerank': node.pagerank,
                    'connections': node.total_connections()
                })
            else:
                outgoing_data.append({
                    'name': name,
                    'path': '',
                    'exists': False,
                    'pagerank': 0,
                    'connections': 0
                })
        
        return {
            'incoming': incoming_data,
            'outgoing': outgoing_data,
            'current_file': tab.file_path
        }

    # ═════════════════════════════════════════════════════════════════
    # Системные операции / System operations
    # ═════════════════════════════════════════════════════════════════
    def restore_tabs(self):
        """Восстановление открытых вкладок из предыдущей сессии"""
        # ── Восстанавливаем через split_panel (поддерживает мультипанели) ────
        panel_layout = self.settings.get('panel_layout')
        if hasattr(self, 'split_panel') and panel_layout:
            self.split_panel.restore_layout(panel_layout, tab_factory=self.new_tab)
            logging.info("✓ Раскладка мультипанелей восстановлена")
            return

        # ── Fallback: старый формат (open_tabs) ──────────────────────────────
        # Сначала очищаем все табы
        while self.tabs.count() > 0:
            self.tabs.removeTab(0)

        tabs_to_load = []
        if self.open_tabs_list:
            for tab_info in self.open_tabs_list:
                file_path = tab_info.get('file_path')
                if file_path and os.path.exists(file_path):
                    tabs_to_load.append((file_path, tab_info.get('scroll_position', 0)))

        if not tabs_to_load:
            self.new_tab()
            logging.info("✓ Создан новый пустой таб")
            return

        for file_path, scroll_position in tabs_to_load:
            tab = self.new_tab()
            tab.load_file(file_path)
            self.tabs.setTabText(self.tabs.indexOf(tab), os.path.basename(file_path))
            if hasattr(tab, 'editor') and scroll_position > 0:
                QTimer.singleShot(100, lambda sp=scroll_position, t=tab:
                                 t.editor.verticalScrollBar().setValue(sp))

        if 0 <= self.current_tab_index < self.tabs.count():
            self.tabs.setCurrentIndex(self.current_tab_index)

        logging.info(f"✓ Восстановлено {len(tabs_to_load)} вкладок из предыдущей сессии")

    def add_to_recent(self, path):
        """Добавление пути в список недавних"""
        if hasattr(self, 'file_panel') and self.file_panel.is_recent_blocked:
            return
            
        if path in self.recent_files: 
            self.recent_files.remove(path)
            
        self.recent_files.insert(0, path)
        self.recent_files = self.recent_files[:10]
        
        if hasattr(self, 'file_panel'):
            self.file_panel.update_recent_files_list()
            
        self.save_settings()

    def load_settings(self):
        """Загрузка настроек"""
        if not self.config_file.exists():
            return {}
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logging.warning(f"⚠ Не удалось загрузить настройки: {e}")
            return {}

    def save_settings(self):
        """Сохранение настроек"""
        self.settings['current_directory'] = self.current_directory
        self.settings['recent_files'] = self.recent_files
        self.settings['theme'] = self.current_theme
        self.settings['font_size'] = self.font_size
        self.settings['mode'] = getattr(self, 'mode', 'markdown')
        self.settings['render_enabled'] = self.render_enabled
        
                # Сохраняем текущий режим (editor / canvas)
        right_stack = getattr(self, '_right_stack', None)
        if right_stack:
            self.settings['app_mode'] = 'canvas' if right_stack.currentIndex() == 1 else 'editor'
        elif 'app_mode' not in self.settings:
            self.settings['app_mode'] = 'editor'
        # Геометрия окна
        self.settings['window_maximized'] = self.isMaximized()
        if not self.isMaximized():
            geom = self.geometry()
            self.settings['window_geometry'] = {
                'x': geom.x(), 'y': geom.y(),
                'width': geom.width(), 'height': geom.height()
            }
        
        # Сохранение информации об открытых вкладках
        open_tabs = []
        for i in range(self.tabs.count()):
            tab = self.tabs.widget(i)
            if tab and hasattr(tab, 'file_path') and tab.file_path:
                open_tabs.append({
                    'file_path': tab.file_path,
                    'scroll_position': tab.editor.verticalScrollBar().value() if hasattr(tab, 'editor') else 0
                })
        
        self.settings['open_tabs'] = open_tabs
        self.settings['current_tab_index'] = self.tabs.currentIndex()
        
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.settings, f, indent=4, ensure_ascii=False)
        except Exception as e:
            logging.error(f"Ошибка сохранения настроек: {e}")

    def update_status(self):
        """Обновление прокачанной статусной строки (секционный, тема-адаптивный режим)."""
        _has_labels = all(hasattr(self, a) for a in (
            '_sb_cursor', '_sb_words', '_sb_size',
            '_sb_session', '_sb_autosave', '_sb_mode', '_sb_theme',
            '_sb_modified', '_sb_message', '_sb_preview'
        ))
        if not _has_labels:
            return

        tab = self.tabs.currentWidget() if hasattr(self, 'tabs') else None

        # ── 1. Данные из вкладки ──────────────────────────────────────────────
        _SEP = "rgba(127, 127, 127, 0.35)"

        if tab and hasattr(tab, 'editor'):
            cursor = tab.editor.textCursor()
            text   = tab.get_text()

            line = cursor.blockNumber() + 1
            col  = cursor.columnNumber() + 1
            self._sb_cursor.setText(f"Стр {line}  Кол {col}")

            word_count  = len(text.split()) if text else 0
            total_chars = len(text)
            self._sb_words.setText(f"{word_count} сл / {total_chars} зн")
            self._sb_size.setText(self.format_size(text))

            # Индикатор изменений — только здесь допустимы явные цвета (семантика)
            is_modified = getattr(tab, 'is_modified', False)
            if is_modified:
                self._sb_modified.setText("●")
                self._sb_modified.setStyleSheet(
                    f"QLabel {{ color: #e07b39; background: transparent; font-size: 13px;"
                    f" padding: 0 4px; border-right: 1px solid {_SEP};"
                    f" min-height: 26px; max-height: 26px; }}"
                )
                self._sb_modified.setToolTip("Файл изменён — не сохранён")
            else:
                self._sb_modified.setText("○")
                self._sb_modified.setStyleSheet(
                    f"QLabel {{ color: #6a9955; background: transparent; font-size: 13px;"
                    f" padding: 0 4px; border-right: 1px solid {_SEP};"
                    f" min-height: 26px; max-height: 26px; }}"
                )
                self._sb_modified.setToolTip("Файл сохранён")
        else:
            self._sb_cursor.setText("—")
            self._sb_words.setText("—")
            self._sb_size.setText("—")
            self._sb_modified.setText("○")

        # ── 2. Время сессии ───────────────────────────────────────────────────
        session_time = time.time() - self.session_start
        h = int(session_time // 3600)
        m = int((session_time % 3600) // 60)
        s = int(session_time % 60)
        self._sb_session.setText(f"⏱ {h:02d}:{m:02d}:{s:02d}")

        # ── 3. Автосохранение (цвет — семантика предупреждения, допустим явно) ─
        _pill_colored = (
            "QLabel {{ color: {}; background: transparent; font-size: 11px;"
            f" padding: 0 7px; border-right: 1px solid {_SEP};"
            " min-height: 26px; max-height: 26px; }}"
        )
        _pill_inherit = (
            f"QLabel {{ background: transparent; font-size: 11px;"
            f" padding: 0 7px; border-right: 1px solid {_SEP};"
            f" min-height: 26px; max-height: 26px; }}"
        )
        if hasattr(self, 'autosave_countdown_ms') and self.autosave_timer.isActive():
            remaining = max(0, self.autosave_countdown_ms // 1000)
            self._sb_autosave.setText(f"💾 {remaining}с")
            if remaining <= 5:
                self._sb_autosave.setStyleSheet(_pill_colored.format("#e07b39"))
            elif remaining <= 10:
                self._sb_autosave.setStyleSheet(_pill_colored.format("#c4a35a"))
            else:
                self._sb_autosave.setStyleSheet(_pill_inherit)
        else:
            self._sb_autosave.setText("💾 выкл")
            self._sb_autosave.setStyleSheet(_pill_inherit)

        # ── 4. Режим редактора ────────────────────────────────────────────────
        _mode_labels = {
            'markdown': 'MD', 'mermaid': 'MMD', 'latex': 'LaTeX',
            'html': 'HTML', 'text': 'TXT',
        }
        self._sb_mode.setText(_mode_labels.get(getattr(self, 'mode', 'markdown'), 'MD'))

        # ── 5. Тема (без явного цвета — наследует из palette) ─────────────────
        theme_name = getattr(self, 'current_theme', 'dark')
        _theme_icons = {
            'dark': '🌑', 'light': '☀️', 'sepia': '📜',
            'chaos_ultra': '🌈', 'chaos': '💥', 'cosmic': '🌌',
            'nordic': '❄️', 'github_dark': '🐙', 'github_light': '🐙',
            'high_contrast': '⚡', 'absolute_black': '◼', 'absolute_white': '◻',
            'pink': '🌸', 'toxic': '☢️', 'blue': '🔵', 'green': '🟢',
        }
        icon = _theme_icons.get(theme_name, '🎨')
        self._sb_theme.setText(f"{icon} {theme_name}")

    def format_size(self, text):
        """Форматирование размера текста"""
        size_bytes = len(text.encode('utf-8'))
        if size_bytes < 1024:
            return f"{size_bytes} B"
        elif size_bytes < 1024**2:
            return f"{size_bytes / 1024:.1f} KB"
        elif size_bytes < 1024**3:
            return f"{size_bytes / 1024**2:.1f} MB"
        elif size_bytes < 1024**4:
            return f"{size_bytes / 1024**3:.1f} GB"
        else:
            return f"{size_bytes / 1024**4:.1f} TB"

    # ═════════════════════════════════════════════════════════════════
    # Вспомогательные методы / Utility methods
    # ═════════════════════════════════════════════════════════════════
    def _get_link_preview(self, file_path: str, search_term: str, max_length: int = 150) -> str:
        """Получает превью текста вокруг ссылки"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            patterns = [
                rf'\[\[{re.escape(search_term)}[^\]]*\]\]',
                rf'\[([^\]]+)\]\([^)]*{re.escape(search_term)}[^)]*\)'
            ]
            
            for pattern in patterns:
                match = re.search(pattern, content, re.IGNORECASE)
                if match:
                    start = max(0, match.start() - 50)
                    end = min(len(content), match.end() + 100)
                    preview = content[start:end].strip()
                    
                    preview = re.sub(r'[#*`]', '', preview)
                    preview = re.sub(r'\s+', ' ', preview)
                    
                    if len(preview) > max_length:
                        preview = preview[:max_length] + '...'
                    
                    return preview
            
            lines = content.split('\n')[:3]
            preview = ' '.join(lines)
            preview = re.sub(r'[#*`]', '', preview)
            preview = re.sub(r'\s+', ' ', preview)
            
            if len(preview) > max_length:
                preview = preview[:max_length] + '...'
            
            return preview
            
        except Exception as e:
            logging.warning(f"Не удалось получить превью для {file_path}: {e}")
            return ''
        
        # ========== ДИАЛОГИ И ОКНА ==========
    def show_settings(self):
        """Показ диалога настроек"""
        dialog = SettingsDialog(self)
        dialog.set_settings(self.settings)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            new_settings = dialog.get_settings()
            self._apply_new_settings(new_settings)

    def _apply_new_settings(self, new_settings):
        """Применение новых настроек"""
        self.settings.update(new_settings)
        self.save_settings()
        
        # Применить изменения
        self.current_theme = new_settings.get('theme', self.current_theme)
        self.font_size = new_settings.get('font_size', self.font_size)
        self.render_enabled = new_settings.get('render_enabled', self.render_enabled)
        
        self.apply_theme()
        
        # Обновить шрифт во всех редакторах
        font = QFont("Consolas", self.font_size)
        for i in range(self.tabs.count()):
            self.tabs.widget(i).editor.setFont(font)
        
        # Настройка автосохранения
        if new_settings.get('autosave', self.settings.get('autosave', True)):
            # Используем интервал из настроек, если передан
            interval = new_settings.get('autosave_interval', self.autosave_interval)
            self.autosave_interval = interval
            self.autosave_timer.start(interval)
        else:
            self.autosave_timer.stop()
        
        # Если изменился флаг рендера, обновляем превью
        if 'render_enabled' in new_settings:
            self.update_preview()

    def show_logs(self):
        """Показ логов приложения"""
        log_content = self._read_log_file()
        
        dialog = QDialog(self)
        dialog.setWindowTitle("Логи приложения")
        dialog.resize(800, 600)
        
        layout = QVBoxLayout()
        text_edit = QTextEdit()
        text_edit.setPlainText(log_content)
        text_edit.setReadOnly(True)
        layout.addWidget(text_edit)
        
        btn_layout = QHBoxLayout()
        btn_clear = QPushButton("Стереть всё")
        btn_clear.clicked.connect(lambda: self.clear_logs(dialog))
        btn_close = QPushButton("Закрыть")
        btn_close.clicked.connect(dialog.close)
        btn_layout.addWidget(btn_clear)
        btn_layout.addWidget(btn_close)
        layout.addLayout(btn_layout)
        
        dialog.setLayout(layout)
        dialog.exec()

    def _read_log_file(self):
        """Чтение файла логов"""
        log_file = os.path.join(current_dir, '.logs/markdown_editor.log')
        encodings = ['utf-8', 'cp1251', 'latin-1']
        
        for encoding in encodings:
            try:
                with open(log_file, 'r', encoding=encoding) as f:
                    return f.read()
            except UnicodeDecodeError:
                continue
            except FileNotFoundError:
                return "Лог-файл не найден."
            except Exception as e:
                return f"Ошибка чтения логов: {e}"
        
        return "Не удалось прочитать лог-файл."

    def clear_logs(self, dialog=None):
        """Очистка файла логов"""
        try:
            with open('.logs/markdown_editor.log', 'w') as f:
                f.write("")
            
            if dialog:
                QMessageBox.information(self, "Логи", "Логи очищены.")
                dialog.close()
            else:
                QMessageBox.information(self, "Логи", "Логи очищены.")
        except Exception as e:
            QMessageBox.warning(self, "Ошибка", f"Не удалось очистить логи: {e}")

    def show_help(self):
        """Показ расширенной справки с вкладками"""
        show_help_dialog(self)

    def show_search(self):
        """Показ диалога поиска"""
        if not hasattr(self, 'search_dialog'):
            self.search_dialog = SearchDialog(self)
        self.search_dialog.show()

    # ═════════════════════════════════════════════════════════════════
    # Поиск и замена / Search and replace
    # ═════════════════════════════════════════════════════════════════
    def toggle_highlighting(self):
        """Включение/выключение подсветки синтаксиса"""
        tab = self.tabs.currentWidget()
        if not tab:
            return
            
        tab.enable_highlighting = not getattr(tab, 'enable_highlighting', True)
        
        if tab.enable_highlighting:
            tab.highlighter.update_rules()
            tab.highlighter.rehighlight()
        else:
            tab.highlighter.rules = []
            tab.highlighter.rehighlight()

    def find_text(self, text, case_sensitive):
        """Поиск текста в редакторе"""
        tab = self.tabs.currentWidget()
        if not tab:
            return
            
        options = QTextDocument.FindFlag.FindCaseSensitively if case_sensitive else QTextDocument.FindFlag(0)
        
        if not tab.editor.find(text, options):
            # Если не найдено, вернуться к началу и попробовать снова
            cursor = tab.editor.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.Start)
            tab.editor.setTextCursor(cursor)
            tab.editor.find(text, options)

    def replace_text(self, text):
        """Замена текста в редакторе"""
        tab = self.tabs.currentWidget()
        if tab:
            tab.editor.textCursor().insertText(text)

    # ═════════════════════════════════════════════════════════════════
    # Экспорт / Export
    # ═════════════════════════════════════════════════════════════════
    def _export_with_pandoc(self, format_name, file_filter, title):
        """Общий метод для экспорта через pandoc"""
        if not PANDOC_AVAILABLE:
            QMessageBox.warning(self, "Ошибка", f"pandoc не установлен.")
            return
            
        path, _ = QFileDialog.getSaveFileName(
            self, title, "", file_filter
        )
        if not path:
            return
            
        tab = self.tabs.currentWidget()
        if not tab:
            return
            
        # Создаем временный файл если нет сохраненного
        md_path = tab.file_path or "temp.md"
        if not tab.file_path:
            with open(md_path, 'w', encoding='utf-8') as f:
                f.write(tab.get_text())
        
        try:
            subprocess.run(["pandoc", md_path, "-o", path])
            QMessageBox.information(self, "Экспорт", f"{format_name} экспортирован успешно.")
            
            if not tab.file_path:
                os.remove(md_path)
        except Exception as e:
            QMessageBox.warning(self, "Ошибка", str(e))

    def export_html(self):
        """Экспорт в HTML"""
        self.preview.page().toHtml(
            lambda html: self._save_export_dialog(html, "Экспорт HTML", "HTML (*.html)", "html")
        )

    def export_pdf(self):
        """Экспорт в PDF"""
        path, _ = QFileDialog.getSaveFileName(self, "Экспорт PDF", "", "PDF (*.pdf)")
        if path:
            self.preview.page().printToPdf(path)

    def export_docx(self):
        """Экспорт в DOCX"""
        if not DOCX_AVAILABLE:
            QMessageBox.warning(self, "Ошибка", 
                              "python-docx не установлен. Установите: pip install python-docx")
            return
            
        path, _ = QFileDialog.getSaveFileName(self, "Экспорт DOCX", "", "Word (*.docx)")
        if not path:
            return
            
        tab = self.tabs.currentWidget()
        if not tab:
            return
            
        self._export_to_docx(tab.get_text(), path)

    def _export_to_docx(self, text, path):
        """Экспорт текста в DOCX формат"""
        doc = Document()
        lines = text.split('\n')
        
        for line in lines:
            if line.startswith('# '):
                doc.add_heading(line[2:], level=1)
            elif line.startswith('## '):
                doc.add_heading(line[3:], level=2)
            elif line.startswith('### '):
                doc.add_heading(line[4:], level=3)
            elif line.strip() == '':
                continue
            else:
                doc.add_paragraph(line)
        
        doc.save(path)
        QMessageBox.information(self, "Экспорт", "DOCX экспортирован успешно.")

    def export_epub(self):
        """Экспорт в EPUB"""
        self._export_with_pandoc("EPUB", "EPUB (*.epub)", "Экспорт EPUB")

    def export_latex(self):
        """Экспорт в LaTeX"""
        self._export_with_pandoc("LaTeX", "LaTeX (*.tex)", "Экспорт LaTeX")

    def export_pandoc(self):
        """Экспорт через Pandoc в произвольный формат"""
        if not PANDOC_AVAILABLE:
            QMessageBox.warning(self, "Ошибка", "pandoc не установлен.")
            return
            
        format, ok = QInputDialog.getText(
            self, "Pandoc экспорт", "Формат (например, pdf, docx, html):"
        )
        if not ok or not format:
            return
            
        self._export_with_pandoc(
            format.upper(), 
            f"{format.upper()} (*.{format})", 
            f"Экспорт {format.upper()}"
        )

    def _save_export_dialog(self, content, title, file_filter, default_ext=None):
        """Общий метод для сохранения экспортируемого контента"""
        path, _ = QFileDialog.getSaveFileName(self, title, "", file_filter)
        if path:
            try:
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(content)
                QMessageBox.information(self, "Экспорт", "Файл сохранен успешно.")
            except Exception as e:
                QMessageBox.warning(self, "Ошибка", f"Не удалось сохранить файл: {e}")

    # ═════════════════════════════════════════════════════════════════
    # Вставка элементов / Element insertion
    # ═════════════════════════════════════════════════════════════════
    def _insert_with_dialog(self, dialog_class, getter_name, format_func=None):
        """Общий метод для вставки через диалоговое окно"""
        tab = self.tabs.currentWidget()
        if not tab:
            return
            
        dialog = dialog_class(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            content = getattr(dialog, getter_name)()
            
            if format_func:
                content = format_func(content)
                
            cursor = tab.editor.textCursor()
            cursor.insertText(content)
            tab.editor.setTextCursor(cursor)

    def insert_table(self):
        """Вставка таблицы"""
        self._insert_with_dialog(TableEditorDialog, 'get_markdown')

    def insert_math(self):
        """Вставка математической формулы"""
        def format_math(formula):
            return f"$$\n{formula}\n$$"
        self._insert_with_dialog(MathEditorDialog, 'get_formula', format_math)

    def insert_diagram(self):
        """Вставка диаграммы"""
        def format_diagram(code):
            return f"```mermaid\n{code}\n```"
        self._insert_with_dialog(DiagramEditorDialog, 'get_code', format_diagram)

    def insert_html(self):
        """Вставка HTML через HTML-конструктор"""
        if not HTML_EDITOR_AVAILABLE:
            QMessageBox.warning(
                self, "HTML-редактор",
                "Модуль html_editor.py не найден.\n"
                "Убедитесь, что файл находится в папке modules/ или рядом с main.py."
            )
            return
        self._insert_with_dialog(HtmlEditorDialog, 'get_html')

    def insert_timeline(self):
        """Вставка таймлайна"""
        if not TIMELINE_AVAILABLE:
            QMessageBox.warning(self, "Модуль недоступен", "Модуль timeline не найден.")
            return
            
        dialog = TimelineEditorDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            code = dialog.get_code()
            tab = self.tabs.currentWidget()
            if tab:
                cursor = tab.editor.textCursor()
                cursor.insertText(code)
                tab.editor.setTextCursor(cursor)

    def insert_image(self):
        """Вставка изображения"""
        path, _ = QFileDialog.getOpenFileName(
            self, "Выбрать изображение", self.current_directory,
            "Images (*.png *.jpg *.jpeg *.gif *.bmp)"
        )
        
        if not path:
            return
            
        alt, ok = QInputDialog.getText(self, "Альтернативный текст", "Alt текст:")
        if ok:
            # Определяем относительный путь
            tab = self.tabs.currentWidget()
            if tab and tab.file_path:
                base_dir = os.path.dirname(tab.file_path)
                try:
                    rel_path = os.path.relpath(path, base_dir)
                except ValueError:
                    rel_path = path  # На разных дисках
            else:
                rel_path = path
                
            self.fmt("![", f"{alt}]({rel_path})")

    def insert_link(self):
        """Вставка ссылки"""
        url, ok = QInputDialog.getText(self, "Ссылка", "URL:")
        if ok and url:
            self.fmt("[", f"]({url})")

    def insert_marker_with_color(self):
        """Вставка маркера ==текст== с выбором цвета"""
        # Получаем выделенный текст или используем плейсхолдер
        tab = self.tabs.currentWidget()
        if not tab:
            return
        editor = tab.editor
        
        cursor = editor.textCursor()
        selected_text = cursor.selectedText() or "важный текст"
        
        # Диалог выбора цвета маркера
        colors = {
            '🔴 Красный [к]': 'к',
            '🔵 Синий [с]': 'с',
            '🟢 Зелёный [з]': 'з',
            '🩷 Розовый [р]': 'р',
            '🟡 Жёлтый [ж]': 'ж',
            '🔵 Голубой [г]': 'г',
            '⚫ Серый [б]': 'б',
        }
        
        items = list(colors.keys())
        item, ok = QInputDialog.getItem(self, "Выбор цвета маркера", 
                                         "Цвет:", items, 0, False)
        
        if ok and item in colors:
            color_code = colors[item]
            self.fmt(f"=={selected_text}==[", f"{color_code}]")

    def insert_header(self, level):
        """Вставка заголовка"""
        self.fmt("#" * level + " ", "")

    def insert_list(self):
        """Вставка маркированного списка"""
        self._insert_list_item("- ")

    def insert_numbered_list(self):
        """Вставка нумерованного списка"""
        self._insert_list_item("1. ")

    def insert_checklist(self):
        """Вставка чеклиста"""
        self._insert_list_item("- [ ] ")

    def _insert_list_item(self, prefix):
        """Общий метод для вставки элементов списка"""
        tab = self.tabs.currentWidget()
        if not tab:
            return
            
        cursor = tab.editor.textCursor()
        current_line = cursor.block().text()
        
        if current_line.strip() == "":
            # Пустая строка - начинаем новый список
            cursor.insertText(prefix)
        else:
            # Добавляем новую строку с таким же префиксом
            cursor.movePosition(QTextCursor.MoveOperation.EndOfLine)
            tab.editor.setTextCursor(cursor)
            tab.editor.insertPlainText(f"\n{prefix}")
            cursor.movePosition(QTextCursor.MoveOperation.EndOfLine)
            tab.editor.setTextCursor(cursor)

    def insert_callout(self):
        """Вставка callout"""
        types = ["NOTE", "WARNING", "INFO", "TIP", "CAUTION"]
        type_, ok = QInputDialog.getItem(
            self, "Callout", "Тип:", types, 0, False
        )
        if ok:
            self.fmt(f"> [!{type_}]\n> ", "")

    def insert_details(self):
        """Вставка details/spoiler"""
        summary, ok1 = QInputDialog.getText(self, "Details", "Заголовок:")
        if not ok1:
            return
            
        content, ok2 = QInputDialog.getText(self, "Details", "Содержимое:")
        if not ok2:
            return
            
        details_md = f"<details>\n<summary>{summary}</summary>\n\n{content}\n\n</details>"
        
        tab = self.tabs.currentWidget()
        if tab:
            cursor = tab.editor.textCursor()
            cursor.insertText(details_md)
            tab.editor.setTextCursor(cursor)

    def insert_footnote(self):
        """Вставка сноски"""
        ref, ok1 = QInputDialog.getText(self, "Footnote", "Ссылка (число):")
        if not ok1:
            return
            
        text, ok2 = QInputDialog.getText(self, "Footnote", "Текст сноски:")
        if not ok2:
            return
            
        # Вставляем ссылку на сноску
        self.fmt(f"[^{ref}]", "")
        
        # Переходим в конец и вставляем определение сноски
        tab = self.tabs.currentWidget()
        if tab:
            cursor = tab.editor.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.End)
            tab.editor.setTextCursor(cursor)
            tab.editor.insertPlainText(f"\n\n[^{ref}]: {text}")

    def insert_wiki_link(self):
        """Вставка wiki-ссылки"""
        link, ok = QInputDialog.getText(self, "Wiki Link", "Ссылка:")
        if ok:
            self.fmt("[[", f"{link}]]")

    # ═════════════════════════════════════════════════════════════════
    # Оформление текста / Text formatting
    # ═════════════════════════════════════════════════════════════════
    def apply_color_logic(self):
        """Применение цвета к тексту"""
        tab = self.tabs.currentWidget()
        if not tab or not hasattr(tab, 'editor'):
            return
            
        editor = tab.editor
        cursor = editor.textCursor()
        
        # Выбор цвета
        color = QColorDialog.getColor()
        if not color.isValid():
            return
            
        color_hex = color.name()
        
        if cursor.hasSelection():
            # Режим А: Оборачиваем выделенный текст
            selected_text = cursor.selectedText().replace('\u2029', '\n')
            colored_text = f'<span style="color: {color_hex}">{selected_text}</span>'
            
            cursor.beginEditBlock()
            cursor.insertText(colored_text)
            cursor.endEditBlock()
        else:
            # Режим Б: Запрашиваем текст, если ничего не выделено
            text, ok = QInputDialog.getText(
                self, "Цветной текст", 
                "Введите текст для вставки:", 
                text="Цветной текст"
            )
            if ok and text:
                colored_text = f'<span style="color: {color_hex}">{text}</span>'
                cursor.insertText(colored_text)
        
        editor.setFocus()

    def change_text_case(self):
        """Изменение регистра текста"""
        tab = self.tabs.currentWidget()
        if not tab or not hasattr(tab, 'editor'):
            return
            
        editor = tab.editor
        cursor = editor.textCursor()
        
        if not cursor.hasSelection():
            return
            
        text = cursor.selectedText().replace('\u2029', '\n')
        
        # Циклическое переключение регистра
        if text.islower():
            new_text = text.upper()
        elif text.isupper():
            new_text = text.title()  # Каждое слово с большой буквы
        else:
            new_text = text.lower()

        cursor.beginEditBlock()
        cursor.insertText(new_text)
        cursor.endEditBlock()
        editor.setFocus()

    def strip_markdown_format(self):
        """Удаление markdown-форматирования"""
        tab = self.tabs.currentWidget()
        if not tab or not hasattr(tab, 'editor'):
            return
            
        editor = tab.editor
        cursor = editor.textCursor()
        
        if not cursor.hasSelection():
            QMessageBox.information(self, "Инфо", "Сначала выделите текст для очистки.")
            return

        # Подтверждение
        reply = QMessageBox.question(
            self, 
            "Подтверждение", 
            "Это удалит всё Markdown-форматирование из выделенного фрагмента. Продолжить?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            text = cursor.selectedText().replace('\u2029', '\n')
            text = self._strip_markdown(text)
            
            cursor.beginEditBlock()
            cursor.insertText(text)
            cursor.endEditBlock()
            editor.setFocus()

    def _strip_markdown(self, text):
        """Удаление markdown-форматирования из текста"""
        # Ссылки
        text = re.sub(r'\[(.*?)\]\(.*?\)', r'\1', text)
        # Форматирование и код
        text = re.sub(r'[*_~`]{1,3}', '', text)
        # Заголовки
        text = re.sub(r'(?m)^#{1,6}\s+', '', text)
        # Списки
        text = re.sub(r'(?m)^(\s*[-*+]|\s*\d+\.)\s+', '', text)
        # Чекбоксы
        text = re.sub(r'\[[ xX]\]\s+', '', text)
        
        return text

    def handle_yaml_click(self):
        """Обработка клика по кнопке YAML"""
        current_tab = self.tabs.currentWidget()
        if current_tab:
            file_path = getattr(current_tab, 'file_path', "") 
            current_tab.editor.insert_smart_yaml(file_path)
            
    # ═════════════════════════════════════════════════════════════════
    # Операции редактирования / Edit operations
    # ═════════════════════════════════════════════════════════════════
    def undo(self):
        """Отменить последнее действие"""
        tab = self.tabs.currentWidget()
        if tab and hasattr(tab, 'editor'):
            tab.editor.undo()
            logging.info("Отменено действие")

    def redo(self):
        """Повторить отмененное действие"""
        tab = self.tabs.currentWidget()
        if tab and hasattr(tab, 'editor'):
            tab.editor.redo()
            logging.info("Повторено действие")

    def cut(self):
        """Вырезать выделенный текст"""
        tab = self.tabs.currentWidget()
        if tab and hasattr(tab, 'editor'):
            tab.editor.cut()
            logging.info("Текст вырезан")

    def copy(self):
        """Копировать выделенный текст"""
        tab = self.tabs.currentWidget()
        if tab and hasattr(tab, 'editor'):
            tab.editor.copy()
            logging.info("Текст скопирован")

    def paste(self):
        """Вставить текст из буфера обмена"""
        tab = self.tabs.currentWidget()
        if tab and hasattr(tab, 'editor'):
            tab.editor.paste()
            logging.info("Текст вставлен")

    def select_all(self):
        """Выделить весь текст"""
        tab = self.tabs.currentWidget()
        if tab and hasattr(tab, 'editor'):
            tab.editor.selectAll()
            logging.info("Весь текст выделен")

    def find(self):
        """Открыть диалог поиска"""
        self.show_search()

    def replace(self):
        """Открыть диалог замены"""
        self.show_search()  # SearchDialog уже содержит функцию замены

    # ═════════════════════════════════════════════════════════════════
    # Системные функции / System functions
    # ═════════════════════════════════════════════════════════════════
    def toggle_theme(self):
        """Переключение темы"""
        self.current_theme = 'light' if self.current_theme == 'dark' else 'dark'
        self.apply_theme()
        
        # Обновляем все вкладки
        for i in range(self.tabs.count()):
            self.tabs.widget(i).update_theme(self.current_theme)
            
        self.update_preview()
        self.save_settings()
        logging.info(f"Тема переключена на: {self.current_theme}")

    def toggle_ribbon(self):
        """Переключение видимости ribbon"""
        visible = not self.ribbon.isVisible()
        self.ribbon.setVisible(visible)
        self.btn_toggle_ribbon.setText("▲" if visible else "▼")
        
        if not visible:
            self.btn_toggle_ribbon.setStyleSheet(
                "background-color: #007acc; color: white; font-weight: bold; border: 2px solid #005a9e;"
            )
        else:
            self.btn_toggle_ribbon.setStyleSheet("")

    def autosave(self):
        """Автосохранение всех измененных файлов"""
        for i in range(self.tabs.count()):
            tab = self.tabs.widget(i)
            if tab.is_modified and tab.file_path:
                tab.save_file()
                # Убираем * из названия вкладки после сохранения
                name = os.path.basename(tab.file_path)
                self.tabs.setTabText(i, name)
        
        # Сбрасываем таймер обратного отсчёта
        self.autosave_countdown_ms = self.autosave_interval

    def update_file_info(self):
        """Обновление информации о файле"""
        tab = self.tabs.currentWidget()
        if tab and tab.file_path:
            stat = os.stat(tab.file_path)
            info = (
                f"Путь: {tab.file_path}\n"
                f"Размер: {stat.st_size} байт\n"
                f"Изменен: {datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M')}"
            )
        else:
            info = "Файл не выбран"
            
        self.file_info.setPlainText(info)

    def toggle_preview_visibility(self):
        """Переключение видимости превью"""
        sizes = self.editor_preview_splitter.sizes()
        if sizes[1] > 0:
            self.last_preview_size = sizes[1]
            self.editor_preview_splitter.setSizes([1, 0])
        else:
            sz = getattr(self, 'last_preview_size', 500)
            self.editor_preview_splitter.setSizes([1000, sz])

    def toggle_fullscreen(self):
        """Переключение полноэкранного режима"""
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()
    
    def update_autosave_countdown(self):
        """Обновляет обратный отсчёт до автосохранения"""
        self.autosave_countdown_ms -= 100
        if self.autosave_countdown_ms < 0:
            self.autosave_countdown_ms = self.autosave_interval
        
        # Обновляем статус-бар через основной метод
        self.update_status()
    def on_preview_load_finished(self, ok):
        """Обработка завершения загрузки превью"""
        if ok:
            logging.info("✓ Страница превью загружена")
            tab = self.tabs.currentWidget()
            if tab:
                text = tab.get_text()
                safe_text = json.dumps(text)
                js = f"render({safe_text}, '{self.mode}', '{self.current_theme}');"
                self.preview.page().runJavaScript(js)
                self.update_preview_style()
        else:
            logging.error("✗ Ошибка загрузки превью")

    def sync_scroll(self, value):
        """Синхронизация прокрутки редактора и превью"""
        tab = self.tabs.currentWidget()
        if not tab:
            return
            
        v_max = tab.editor.verticalScrollBar().maximum()
        if v_max > 0:
            ratio = value / v_max
            self.preview.page().runJavaScript(
                f"window.scrollTo(0, document.body.scrollHeight * {ratio});"
            )

    def update_file_tree(self, directory):
        """Обновление дерева файлов"""
        if not directory or not os.path.exists(directory):
            return
            
        # Используем file_panel вместо прямого доступа к file_tree
        if hasattr(self, 'file_panel') and hasattr(self.file_panel, 'file_tree'):
            self.file_panel.refresh_tree()
        else:
            # Старый код для обратной совместимости
            if hasattr(self, 'file_tree'):
                self.file_tree.clear()
                root = QTreeWidgetItem(self.file_tree, [os.path.basename(directory)])
                root.setData(0, Qt.ItemDataRole.UserRole, directory)
                self.populate_tree(directory, root)
                root.setExpanded(True)

    def populate_tree(self, path, parent):
        """Рекурсивное заполнение дерева файлов"""
        try:
            for entry in os.scandir(path):
                if entry.name.startswith('.'):
                    continue
                    
                item = QTreeWidgetItem(parent, [entry.name])
                item.setData(0, Qt.ItemDataRole.UserRole, entry.path)
                
                if entry.is_dir():
                    self.populate_tree(entry.path, item)
        except:
            pass

    def setup_shortcuts(self):
        """Настройка горячих клавиш"""
        shortcuts = [
            # Правка
            (QKeySequence.StandardKey.Undo, self.undo),
            (QKeySequence.StandardKey.Redo, self.redo),
            (QKeySequence.StandardKey.Cut, self.cut),
            (QKeySequence.StandardKey.Copy, self.copy),
            (QKeySequence.StandardKey.Paste, self.paste),
            (QKeySequence.StandardKey.SelectAll, self.select_all),
            
            # Файлы
            (QKeySequence("Ctrl+S"), self.save_file),
            (QKeySequence("Ctrl+Shift+S"), self.save_as),
            (QKeySequence("Ctrl+N"), self.new_tab),
            (QKeySequence("Ctrl+O"), self.open_file),
            (QKeySequence("Ctrl+W"), lambda: self.close_tab(self.tabs.currentIndex())),
            
            # Поиск
            (QKeySequence.StandardKey.Find, self.show_search),
            (QKeySequence("Ctrl+H"), self.show_search),  # Замена
            (QKeySequence("Ctrl+G"), self.go_to_line),
            
            # Форматирование
            (QKeySequence("Ctrl+B"), self.make_bold),
            (QKeySequence("Ctrl+I"), self.make_italic),
            (QKeySequence("Ctrl+K"), self.make_code),
            
            # Навигация
            (QKeySequence("Ctrl+Home"), self.scroll_to_top),
            (QKeySequence("Ctrl+End"), self.scroll_to_bottom),
            
            # Работа со строками
            (QKeySequence("Ctrl+D"), self.duplicate_line),
            (QKeySequence("Ctrl+L"), self.delete_line),
            (QKeySequence("Alt+Up"), self.move_line_up),
            (QKeySequence("Alt+Down"), self.move_line_down),
            
            # Отступы
            (QKeySequence("Ctrl+]"), self.increase_indent),
            (QKeySequence("Ctrl+["), self.decrease_indent),
            
            # Дополнительно
            (QKeySequence("Ctrl+Y"), lambda: self._execute_editor_action('insert_yaml_front_matter')),
            (QKeySequence("F11"), self.toggle_fullscreen),
            (QKeySequence("Ctrl+Shift+I"), self.show_document_stats),
        ]
        
        for key_seq, handler in shortcuts:
            QShortcut(key_seq, self).activated.connect(handler)

    def _execute_editor_action(self, action_name):
        """Выполнение действия в текущем редакторе"""
        tab = self.tabs.currentWidget()
        if tab and hasattr(tab.editor, action_name):
            getattr(tab.editor, action_name)()
            
    def restore_window_state(self):
        """Восстанавливает геометрию и состояние окна из настроек."""
        was_maximized = self.settings.get('window_maximized', True)
        geom = self.settings.get('window_geometry')

        if geom and not was_maximized:
            try:
                self.setGeometry(
                    geom['x'], geom['y'],
                    geom['width'], geom['height']
                )
                self.show()
                logging.info(
                    f"✓ Геометрия окна восстановлена: "
                    f"{geom['width']}×{geom['height']} @ ({geom['x']},{geom['y']})"
                )
                return
            except Exception as e:
                logging.warning(f"⚠ Не удалось восстановить геометрию окна: {e}")

        # Если был максимизирован или нет данных — максимизируем
        self.showMaximized()
        logging.info("✓ Окно развёрнуто на весь экран")

    def closeEvent(self, event):
        """Сохраняем настройки при закрытии приложения"""
        try:
            # Сохраняем режим (editor/canvas) в настройки
            right_stack = getattr(self, '_right_stack', None)
            if right_stack:
                self.settings['app_mode'] = 'canvas' if right_stack.currentIndex() == 1 else 'editor'
            self.save_settings()
            logging.info("✓ Настройки и геометрия окна сохранены при закрытии")
        except Exception as e:
            logging.error(f"✗ Ошибка сохранения настроек при закрытии: {e}")
            
        try:
            self.save_settings()
            logging.info("✓ Настройки сохранены при закрытии приложения")
        except Exception as e:
            logging.error(f"✗ Ошибка сохранения настроек при закрытии: {e}")

        # Сохраняем сессию холста (открытые вкладки) — только если легаси включён
        try:
            canvas = getattr(self, 'canvas_widget', None)
            if canvas and getattr(self, '_canvas_legacy_enabled', False) and hasattr(canvas, 'save_session'):
                canvas.save_session()
                logging.info("✓ Сессия холста сохранена")
        except Exception as e:
            logging.error(f"✗ Ошибка сохранения сессии холста: {e}")
        
        # Закрываем все открытые панели
        if hasattr(self, 'backlink_panel') and self.backlink_panel:
            try:
                self.backlink_panel.close()
            except:
                pass

        # Закрываем плавающее окно превью, если оно открыто
        if hasattr(self, 'gui') and hasattr(self.gui, '_preview_dialog') and self.gui._preview_dialog:
            try:
                self.gui._preview_dialog.hide()
                self.gui._preview_dialog.deleteLater()
                self.gui._preview_dialog = None
            except:
                pass
        
        event.accept()
                
def count_total():
    """Считает строки, символы и слова в файлах проекта (новая структура).
    Сканирует src/ директорию и legacy/ для полной статистики.
    """
    total_lines   = 0
    total_chars   = 0
    total_nospace = 0
    total_words   = 0
    report = []
    details_by_section = {}
    
    # Новая структура файлов
    files_to_check = [
        ('ТОЧКА ВХОДА', [
            ('main.py', '.'),
        ]),
        ('CORE - БИЗНЕС-ЛОГИКА', [
            ('src/app.py', '.'),
            ('src/core/render.py', '.'),
            ('src/core/settings.py', '.'),
            ('src/core/backlinks.py', '.'),
            ('src/core/editor/advanced.py', '.'),
            ('src/core/editor/html.py', '.'),
            ('src/core/timeline/editor.py', '.'),
            ('src/core/timeline/logic.py', '.'),
        ]),
        ('GUI - ИНТЕРФЕЙС', [
            ('src/gui/app.py', '.'),
            ('src/gui/toolbar.py', '.'),
            ('src/gui/templates.py', '.'),
            ('src/gui/themes/__init__.py', '.'),
            ('src/gui/panels/file_explorer.py', '.'),
            ('src/gui/panels/multi_panel.py', '.'),
            ('src/gui/dialogs/help.py', '.'),
            ('src/gui/dialogs/floating_notes.py', '.'),
        ]),
        ('LEGACY', [
            ('legacy/canvas.py', '.'),
        ]),
    ]

    # Сканируем файлы
    for section_name, file_list in files_to_check:
        section_lines = section_chars = section_nospace = section_words = 0
        section_count = 0
        section_found = 0
        
        for file_name, base_path in file_list:
            try:
                # Пытаемся найти файл
                if base_path == '.':
                    # Относительный путь от корня проекта
                    project_root = os.path.dirname(current_dir)
                    path = os.path.join(project_root, file_name)
                else:
                    path = file_name if os.path.exists(file_name) else os.path.join(base_path, file_name)
                
                if os.path.exists(path):
                    with open(path, 'r', encoding='utf-8') as f:
                        text = f.read()
                    lines   = text.count('\n') + (1 if text and not text.endswith('\n') else 0)
                    chars   = len(text)
                    nospace = len(text.replace(' ', '').replace('\t', '').replace('\n', '').replace('\r', ''))
                    words   = len(text.split())
                    
                    total_lines   += lines
                    total_chars   += chars
                    total_nospace += nospace
                    total_words   += words
                    
                    section_lines   += lines
                    section_chars   += chars
                    section_nospace += nospace
                    section_words   += words
                    section_count   += 1
                    section_found   += 1
                    
                    report.append(
                        f"    {file_name:<45} │ "
                        f"{lines:>5} стр │ {chars:>7} сим │ {words:>5} слов"
                    )
                else:
                    section_count += 1
                    report.append(f"    {file_name:<45} │ [файл не найден]")
            except Exception as e:
                section_count += 1
                report.append(f"    {file_name:<45} │ [ошибка: {str(e)[:30]}]")
        
        # Добавляем итоги секции
        if section_count > 0:
            report.insert(len(report) - section_count, f"\n  📦 {section_name} ({section_found}/{section_count})")
            if section_found > 0:
                report.append(
                    f"     └─ Итого: {section_lines:>5} стр │ {section_chars:>7} сим │ {section_words:>5} слов\n"
                )
            details_by_section[section_name] = {
                'lines': section_lines,
                'chars': section_chars,
                'nospace': section_nospace,
                'words': section_words,
                'found': section_found,
                'total': section_count
            }

    return total_lines, total_chars, total_nospace, total_words, report, details_by_section

def main():
        # ── Определение платформы ──────────────────────────────────────
        _on_windows = sys.platform == 'win32'
        _on_linux   = sys.platform == 'linux'
        _is_wayland = _on_linux and (
            os.environ.get('XDG_SESSION_TYPE', '').lower() == 'wayland'
            or bool(os.environ.get('WAYLAND_DISPLAY'))
        )
        if _is_wayland:
            # Явно указываем нативный Wayland-бэкенд Qt
            os.environ.setdefault('QT_QPA_PLATFORM', 'wayland')

        _platform_str = 'Windows' if _on_windows else 'Linux'
        if _is_wayland:
            _platform_str += ' / Wayland'
        elif _on_linux:
            _platform_str += ' / X11'

        app = QApplication(sys.argv)
        app.setStyle("Fusion")

        # Сообщаем об ошибках импорта если были
        if _import_error:
            print(f"⚠ Ошибка импорта тем/шаблонов: {_import_error}")
        else:
            print("✓ Темы и шаблоны загружены успешно")

        count_notes_in_folder()

        total_lines, total_chars, total_nospace, total_words, detailed_report, details_by_section = count_total()

        # ═══════════════════════════════════════════════════════════════════════════════
        # КРАСИВЫЙ ВЫВОД СТАТИСТИКИ
        # ═══════════════════════════════════════════════════════════════════════════════
        
        print()
        print("╔═════════════════════════════════════════════════════════════════════════════╗")
        print("║                          🚀 OneShot-s_Text_Editor                           ║")
        print("╚═════════════════════════════════════════════════════════════════════════════╝")
        print()
        
        # Статистика кода
        print("📊 СТАТИСТИКА ПРОЕКТА:")
        print("─" * 80)
        for line in detailed_report:
            if line.strip():
                print(line)
        print()
        print("┌─ ОБЩАЯ СТАТИСТИКА ─────────────────────────────────────────────────────────┐")
        print(f"│ Строк кода:     {total_lines:<58} │")
        print(f"│ Символов:       {total_chars:<58} │")
        print(f"│ Пусто/служебн:  {total_nospace:<58} │")
        print(f"│ Слов:           {total_words:<58} │")
        print("└────────────────────────────────────────────────────────────────────────────┘")
        print()
        
        # Информация о системе
        print("⚙️  КОНФИГУРАЦИЯ СИСТЕМЫ:")
        print("─" * 80)
        print(f"  🎨 Темы оформления:       {len(THEMES)} доступно")
        print(f"  💻 Платформа:             {_platform_str}")
        print(f"  📅 Sessions/Timeline:     {'✓ включено' if TIMELINE_AVAILABLE else '✗ отключено'}")
        print(f"  📄 DOCX поддержка:        {'✓ включено' if DOCX_AVAILABLE else '✗ отключено'}")
        print(f"  🌐 HTML2Text:             {'✓ включено' if HTML2TEXT_AVAILABLE else '✗ отключено'}")
        print(f"  📝 Pandoc интеграция:     {'✓ включено' if PANDOC_AVAILABLE else '✗ отключено'}")
        print()
        
        # Архитектура проекта
        print("📁 АРХИТЕКТУРА ПРОЕКТА")
        print("─" * 80)
        print("  NewSrc-структура:")
        print("    ├─ src/app.py           ← Главное приложение (точка входа)")
        print("    ├─ src/core/            ← Бизнес-логика (без GUI)")
        print("    │  ├─ editor/           ← Advanced & HTML редакторы")
        print("    │  ├─ timeline/         ← Timeline функциональность")
        print("    │  ├─ backlinks.py      ← Система обратных ссылок")
        print("    │  ├─ render.py         ← Markdown → HTML рендер")
        print("    │  └─ settings.py       ← Управление параметрами")
        print("    └─ src/gui/             ← Пользовательский интерфейс")
        print("       ├─ app.py            ← GUI менеджер")
        print("       ├─ panels/           ← Файловое дерево, мультипанели")
        print("       ├─ dialogs/          ← Диалоги и плавающие заметки")
        print("       ├─ themes/           ← Система тем оформления")
        print("       ├─ toolbar.py        ← Панель инструментов")
        print("       └─ templates.py      ← HTML шаблоны и констант")
        print()
        print("  Прочие директории:")
        print("    ├─ config/              ← Файлы конфигурации")
        print("    ├─ logs/                ← Логи приложения")
        print("    └─ legacy/              ← Устаревший код (Canvas)")
        print()
        
        # Статус модулей
        print("✅ СТАТУС МОДУЛЕЙ:")
        print("─" * 80)
        modules_status = [
            ("GUI Manager",            "✓"),
            ("Advanced Editor",        "✓"),
            ("HTML Editor",            "✓" if HTML_EDITOR_AVAILABLE else "✗"),
            ("Timeline Editor",        "✓" if TIMELINE_AVAILABLE else "✗"),
            ("Backlinks System",       "✓" if BACKLINKS_AVAILABLE else "✗"),
            ("Floating Notes",         "✓" if FLOATING_NOTES_AVAILABLE else "✗"),
            ("Help Dialog",            "✓" if HELP_DIALOG_AVAILABLE else "✗"),
        ]
        for name, status in modules_status:
            icon = "✓" if status == "✓" else "✗"
            print(f"  {icon} {name:<40}")
        print()
        
        print("=" * 80)
        print("🎯 Запуск основного приложения...")
        print("=" * 80)
        print()


        try:
            window = MainEditor()
            window.restore_window_state()
            window.show()
        except Exception as e:
            import traceback
            logging.critical(f"✗ FATAL при создании окна: {e}")
            traceback.print_exc()
            sys.exit(1)

        sys.exit(app.exec())

if __name__ == '__main__':
    main()
