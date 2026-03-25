"""
Модуль HelpDialog - продвинутый диалог справки с вкладками, поиском и навигацией
"""

from gui_modules.templates import (
    HELP_OVERVIEW_HTML,
    HELP_MARKDOWN_HTML,
    HELP_SPECIAL_HTML,
    HELP_SHORTCUTS_HTML,
    HELP_BACKLINKS_HTML,
    HELP_THEMES_HTML,
    HELP_EXPORT_HTML,
    HELP_EXTRA_TOOLS_HTML,
)

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QTextBrowser, 
    QLineEdit, QLabel, QWidget, QPushButton, QScrollArea
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QIcon, QFont, QColor, QTextCharFormat, QTextCursor
from PyQt6.QtGui import QTextDocument


class HelpDialog(QDialog):
    """Диалог справки с вкладками, поиском и breadcrumbs навигацией"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("📚 Справка — OneShot's Text Editor")
        self.resize(1200, 900)
        self.setModal(True)
        
        # Содержимое справки по вкладкам
        self.help_content = self._init_help_content()
        self.current_page = None
        self.breadcrumb_path = []
        
        self._setup_ui()
        self._connect_signals()
        
    def _setup_ui(self):
        """Настройка пользовательского интерфейса"""
        layout = QVBoxLayout()
        
        # ═══════════════════════════════════════════════════════════
        # Хлебные крошки (Breadcrumbs)
        # ═══════════════════════════════════════════════════════════
        breadcrumb_layout = QHBoxLayout()
        self.breadcrumb_label = QLabel("📚 Справка")
        self.breadcrumb_label.setStyleSheet("""
            QLabel {
                color: #0366d6;
                font-weight: bold;
                padding: 4px 8px;
            }
        """)
        breadcrumb_layout.addWidget(self.breadcrumb_label)
        breadcrumb_layout.addStretch()
        layout.addLayout(breadcrumb_layout)
        
        # Разделитель
        separator = QWidget()
        separator.setFixedHeight(1)
        separator.setStyleSheet("background-color: #e1e4e8;")
        layout.addWidget(separator)
        
        # ═══════════════════════════════════════════════════════════
        # Поисковая строка
        # ═══════════════════════════════════════════════════════════
        search_layout = QHBoxLayout()
        search_layout.setContentsMargins(12, 8, 12, 8)
        
        search_label = QLabel("🔍 Поиск:")
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Введите для поиска по всеми вкладкам...")
        self.search_input.setMaximumWidth(400)
        
        search_layout.addWidget(search_label)
        search_layout.addWidget(self.search_input)
        search_layout.addStretch()
        layout.addLayout(search_layout)
        
        # ═══════════════════════════════════════════════════════════
        # Вкладки с содержимым
        # ═══════════════════════════════════════════════════════════
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabBar::tab {
                background-color: #f6f8fa;
                border: 1px solid #e1e4e8;
                border-bottom: none;
                padding: 6px 16px;
                margin-right: 2px;
            }
            QTabBar::tab:selected {
                background-color: #fff;
                border-bottom: 2px solid #0366d6;
                font-weight: bold;
            }
            QTabBar::tab:hover:!selected {
                background-color: #f0f2f5;
            }
        """)
        
        # Создаём вкладки
        self._create_tabs()
        layout.addWidget(self.tabs, 1)
        
        # ═══════════════════════════════════════════════════════════
        # Нижние копки
        # ═══════════════════════════════════════════════════════════
        button_layout = QHBoxLayout()
        button_layout.setContentsMargins(12, 8, 12, 8)
        
        self.back_button = QPushButton("← Назад")
        self.back_button.setMaximumWidth(100)
        self.back_button.clicked.connect(self._go_back)
        self.back_button.setEnabled(False)
        
        button_layout.addWidget(self.back_button)
        button_layout.addStretch()
        
        self.close_button = QPushButton("✕ Закрыть")
        self.close_button.setMaximumWidth(100)
        self.close_button.clicked.connect(self.close)
        button_layout.addWidget(self.close_button)
        
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
    
    def _create_tabs(self):
        """Создает вкладки справки"""
        
        # Вкладка 1: Обзор
        self.tabs.addTab(self._create_overview_tab(), "📖 Обзор")
        
        # Вкладка 2: Markdown синтаксис
        self.tabs.addTab(self._create_markdown_tab(), "📝 Markdown")
        
        # Вкладка 3: Специальные возможности
        self.tabs.addTab(self._create_special_tab(), "✨ Специальное")
        
        # Вкладка 4: Горячие клавиши
        self.tabs.addTab(self._create_shortcuts_tab(), "⌨️ Клавиши")
        
        # Вкладка 5: Граф знаний
        self.tabs.addTab(self._create_backlinks_tab(), "🕸️ Граф")
        
        # Вкладка 6: Темы и настройки
        self.tabs.addTab(self._create_themes_tab(), "🎨 Темы")
        
        # Вкладка 7: Экспорт и импорт
        self.tabs.addTab(self._create_export_tab(), "📤 Экспорт")
        
        # Вкладка 8: Дополнительные инструменты
        self.tabs.addTab(self._create_extra_tools_tab(), "🔧 Доп.инструменты")
    
    def _create_overview_tab(self) -> QWidget:
        """Вкладка с обзором возможностей"""
        browser = self._create_browser()
        browser.setHtml(HELP_OVERVIEW_HTML)
        return browser
    
    def _create_markdown_tab(self) -> QWidget:
        """Вкладка с синтаксисом Markdown"""
        browser = self._create_browser()
        browser.setHtml(HELP_MARKDOWN_HTML)
        return browser
    
    def _create_special_tab(self) -> QWidget:
        """Вкладка со специальными возможностями"""
        browser = self._create_browser()
        browser.setHtml(HELP_SPECIAL_HTML)
        return browser
    
    def _create_shortcuts_tab(self) -> QWidget:
        """Вкладка с горячими клавишами"""
        browser = self._create_browser()
        browser.setHtml(HELP_SHORTCUTS_HTML)
        return browser
    
    def _create_backlinks_tab(self) -> QWidget:
        """Вкладка о графе знаний"""
        browser = self._create_browser()
        browser.setHtml(HELP_BACKLINKS_HTML)
        return browser
    
    def _create_themes_tab(self) -> QWidget:
        """Вкладка с темами и настройками"""
        browser = self._create_browser()
        browser.setHtml(HELP_THEMES_HTML)
        return browser
    
    def _create_export_tab(self) -> QWidget:
        """Вкладка об экспорте и импорте"""
        browser = self._create_browser()
        browser.setHtml(HELP_EXPORT_HTML)
        return browser
    
    def _create_extra_tools_tab(self) -> QWidget:
        """Вкладка с дополнительными инструментами"""
        browser = self._create_browser()
        browser.setHtml(HELP_EXTRA_TOOLS_HTML)
        return browser
    
    def _create_browser(self) -> QTextBrowser:
        """Создаёт текстовый браузер с стилем"""
        browser = QTextBrowser()
        browser.setStyleSheet("""
            QTextBrowser {
                background: #fff;
                color: #24292e;
                border: none;
                padding: 16px;
            }
            QTextBrowser:focus {
                border: none;
                outline: none;
            }
        """)
        browser.setOpenExternalLinks(True)
        return browser
    
    def _init_help_content(self) -> dict:
        """Подготавливает словарь с содержимым справки"""
        return {
            'overview': 'Обзор',
            'markdown': 'Markdown синтаксис',
            'special': 'Специальные возможности',
            'shortcuts': 'Горячие клавиши',
            'backlinks': 'Граф знаний',
            'themes': 'Темы и настройки',
            'export': 'Экспорт и импорт',
        }
    
    def _connect_signals(self):
        """Подключает сигналы"""
        self.search_input.textChanged.connect(self._on_search)
        self.tabs.currentChanged.connect(self._on_tab_changed)
    
    def _on_search(self, text: str):
        """Обработка поиска по содержимому"""
        current_browser = self.tabs.currentWidget()
        if not isinstance(current_browser, QTextBrowser):
            return
        
        if not text:
            # Очищаем подсветку
            cursor = current_browser.textCursor()
            cursor.clearSelection()
            current_browser.setTextCursor(cursor)
            return
        
        # Ищем текст в текущем браузере
        current_browser.find(text)
    
    def _on_tab_changed(self, index: int):
        """Обновляет хлебные крошки при изменении вкладки"""
        tab_titles = ["📖 Обзор", "📝 Markdown", "✨ Специальное", 
                      "⌨️ Клавиши", "🕸️ Граф", "🎨 Темы", "📤 Экспорт"]
        
        if 0 <= index < len(tab_titles):
            self.breadcrumb_label.setText(f"📚 Справка → {tab_titles[index]}")
    
    def _go_back(self):
        """Переход назад в навигации"""
        if len(self.breadcrumb_path) > 1:
            self.breadcrumb_path.pop()
            previous = self.breadcrumb_path[-1]
            # Здесь можно добавить логику переключения вкладок
            self.back_button.setEnabled(len(self.breadcrumb_path) > 1)
    
    def keyPressEvent(self, event):
        """Обработка горячих клавиш"""
        if event.key() == Qt.Key.Key_Escape:
            self.close()
        elif event.key() == Qt.Key.Key_F and event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            self.search_input.setFocus()
        else:
            super().keyPressEvent(event)


# Функция для использования в main.py
def show_help_dialog(parent=None):
    """Показать диалог справки"""
    dialog = HelpDialog(parent)
    dialog.exec()