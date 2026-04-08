import json
import os
from PyQt6.QtWidgets import *
from PyQt6.QtWebEngineCore import *
from PyQt6.QtWebEngineWidgets import *
from PyQt6.QtWebChannel import *
from PyQt6.QtGui import *
from PyQt6.QtCore import *

from collections.abc import Iterable

# Импортируем Ribbon-панель
try:
    from src.gui.toolbar import Panel
    RIBBON_AVAILABLE = True
except ImportError:
    RIBBON_AVAILABLE = False
    print("⚠ Ribbon panel module not found, using basic interface")

# Импортируем диалоги доп. инструментов
try:
    from src.core.editor.advanced import (
        ExtraRandomCharsDialog,
        ExtraColorizeDialog,
        ExtraMixCharsDialog,
        ExtraSpacesDialog,
        ExtraRandomYamlDialog,
        ExtraFrontmatterDialog,
        extra_mix_registers,
        extra_mix_words,
    )
    EXTRA_TOOLS_AVAILABLE = True
except ImportError:
    EXTRA_TOOLS_AVAILABLE = False

class DualLabel:
    """
    Прокси-обёртка вокруг двух QLabel — по одному для каждого статус бара.
    Пробрасывает setText / setStyleSheet / setToolTip на оба виджета,
    поэтому main.py может работать с одним объектом, а оба бара обновляются синхронно.
    """

    def __init__(self, label_bottom: QLabel, label_ribbon: QLabel):
        self._labels = (label_bottom, label_ribbon)
        # Публичный атрибут для совместимости с кодом, который обращается к .widget
        self.widget = label_bottom

    # ── Основные методы QLabel ──────────────────────────────────────────────
    def setText(self, text: str):
        for lbl in self._labels:
            lbl.setText(text)

    def setStyleSheet(self, style: str):
        for lbl in self._labels:
            lbl.setStyleSheet(style)

    def setToolTip(self, tip: str):
        for lbl in self._labels:
            lbl.setToolTip(tip)

    def setAlignment(self, alignment):
        for lbl in self._labels:
            lbl.setAlignment(alignment)

    def setFixedWidth(self, w: int):
        for lbl in self._labels:
            lbl.setFixedWidth(w)

    def setMinimumWidth(self, w: int):
        for lbl in self._labels:
            lbl.setMinimumWidth(w)

    def setAttribute(self, attr, on: bool = True):
        for lbl in self._labels:
            lbl.setAttribute(attr, on)

    def setSizePolicy(self, *args):
        for lbl in self._labels:
            lbl.setSizePolicy(*args)

    # ── Чтение (возвращаем значение из первого лейбла) ──────────────────────
    def text(self) -> str:
        return self._labels[0].text()

    def toolTip(self) -> str:
        return self._labels[0].toolTip()

    # ── Делегирование всех прочих атрибутов на первый лейбл ─────────────────
    def __getattr__(self, name):
        return getattr(self._labels[0], name)


class PreviewDialog(QDialog):
    """
    Немодальное диалоговое окно для превью.
    Синхронизирует сворачивание/разворачивание с основным окном.
    """

    dock_requested = pyqtSignal()  # пользователь нажал «вернуть в окно»

    def __init__(self, main_window):
        super().__init__(
            main_window,
            Qt.WindowType.Window |
            Qt.WindowType.WindowMinimizeButtonHint |
            Qt.WindowType.WindowMaximizeButtonHint |
            Qt.WindowType.WindowCloseButtonHint,
        )
        self.main_window = main_window
        self.setWindowTitle("Превью")
        self.setMinimumSize(300, 200)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.content_layout = layout

        # Кнопка «вернуть в главное окно» в заголовке диалога
        dock_btn = QPushButton("⬅ Вернуть в окно")
        dock_btn.setFixedHeight(24)
        dock_btn.setToolTip("Переместить превью обратно в основное окно")
        dock_btn.clicked.connect(self.dock_requested.emit)
        layout.addWidget(dock_btn)

    def closeEvent(self, event):
        """Закрытие диалога = вернуть превью в основное окно."""
        self.dock_requested.emit()
        event.ignore()  # dock_requested сам закроет диалог

    def changeEvent(self, event):
        """Синхронизируем сворачивание с основным окном."""
        if event.type() == QEvent.Type.WindowStateChange:
            mw = self.main_window
            if self.isMinimized() and not mw.isMinimized():
                mw.showMinimized()
        super().changeEvent(event)


class GUIManager:
    """Класс для управления GUI элементами приложения"""
    
    def __init__(self, main_window):
        self.main_window = main_window
        self.status_position = "bottom"  # "ribbon", "bottom", "hidden"
        self._preview_dialog = None       # ссылка на плавающий диалог (или None)
        
    def setup_ui(self):
        """Настройка основного интерфейса с вертикальным сплиттером"""
        main_widget = QWidget()
        self.main_window.setCentralWidget(main_widget)
        
        # Основной layout
        self.main_layout = QVBoxLayout(main_widget)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)

        # === ВЕРТИКАЛЬНЫЙ СПЛИТТЕР (Ribbon | Основное содержимое) ===
        self.outer_splitter = QSplitter(Qt.Orientation.Vertical)
        self.main_window.outer_splitter = self.outer_splitter
        
        # === 1. RIBBON ПАНЕЛЬ ===
        if RIBBON_AVAILABLE:
            self.ribbon = Panel(self.main_window)
            self.ribbon.settings_changed.connect(self._handle_settings_change)
            self.ribbon.action_triggered.connect(self._handle_action)
            # Отключаем сигналы перед загрузкой настроек
            self.ribbon.settings_changed.disconnect()
            # Загружаем сохраненные настройки в ribbon
            self.ribbon.load_settings(self.main_window.settings)
            # Включаем сигналы обратно после загрузки
            self.ribbon.settings_changed.connect(self._handle_settings_change)
            # Подключаем кнопку обновления мини-панели
            if hasattr(self.ribbon, 'backlinks_panel'):
                self.ribbon.backlinks_panel.refresh_requested.connect(
                    self._refresh_backlinks_for_current_tab
                )
            self.outer_splitter.addWidget(self.ribbon)
        else:
            # Fallback: простая панель
            toolbar_widget = QWidget()
            toolbar_layout = QVBoxLayout(toolbar_widget)
            toolbar_layout.setContentsMargins(0, 0, 0, 0)
            self._create_simple_toolbar(toolbar_layout)
            self.outer_splitter.addWidget(toolbar_widget)

        # === 2. КОНТЕЙНЕР ДЛЯ ОСНОВНОГО СОДЕРЖИМОГО ===
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        # === СТАТУС БАР ПОД RIBBON (опционально) ===
        self.status_under_ribbon = QStatusBar()
        self.status_under_ribbon.setMinimumHeight(28)
        self.status_under_ribbon.setMaximumHeight(28)
        self.status_under_ribbon.setContentsMargins(5, 2, 5, 2)
        self.status_under_ribbon.setSizeGripEnabled(False)
        self.status_under_ribbon.setStyleSheet("""
            QStatusBar {
                border-top: 1px solid #ccc;
                border-bottom: 1px solid #ccc;
                padding: 0;
                spacing: 0;
                min-height: 28px;
                max-height: 28px;
            }
            QStatusBar::item { border: none; }
        """)
        self.status_under_ribbon.hide()  # По умолчанию скрыт
        content_layout.addWidget(self.status_under_ribbon)

        # === 3. ОСНОВНОЙ СПЛИТТЕР (Файлы | Редактор + Превью) ===
        self.main_window.main_splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Панель файлов
        from src.gui.panels.file_explorer import FilePanel
        self.main_window.file_panel = FilePanel(self.main_window)
        self.main_window.file_tree = self.main_window.file_panel.file_tree
        self.main_window.recent_list = self.main_window.file_panel.recent_list
        
        # Рабочая область (Редактор | Превью)
        self.main_window.editor_preview_splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Вкладки редактора — мультипанельный контейнер (split-view + tear-off)
        from src.gui.panels.multi_panel import SplitEditorPanel
        self.main_window.split_panel = SplitEditorPanel(self.main_window)
        self.main_window.tabs = self.main_window.split_panel.active_tabs

        # При смене активной панели обновляем main_window.tabs
        self.main_window.split_panel.active_panel_changed.connect(
            lambda tw: setattr(self.main_window, 'tabs', tw)
        )

        # Проксируемые сигналы от активной панели
        self.main_window.split_panel.tabCloseRequested.connect(self.main_window.close_tab)
        self.main_window.split_panel.currentChanged.connect(self.main_window.on_tab_changed)
        self.main_window.split_panel.currentChanged.connect(self._on_tab_changed_update_backlinks)

        # ── Preview sync + Backlinks sync ──────────────────────────────────────
        # Когда пользователь кликает или меняет вкладку в любой панели,
        # превью и граф знаний обновляются автоматически по активному файлу.
        self.main_window.split_panel.active_file_changed.connect(
            self.main_window._on_active_file_changed
        )
        
        # Превью
        preview_container = QWidget()
        self._preview_container = preview_container          # сохраняем ссылку
        self.main_window._preview_container = preview_container
        preview_layout = QVBoxLayout(preview_container)
        preview_layout.setContentsMargins(0, 0, 0, 0)
        
        # Панель инструментов превью
        p_tools = QHBoxLayout()
        p_tools.setContentsMargins(5, 5, 5, 5)
        self.main_window.slider_font = QSlider(Qt.Orientation.Horizontal)
        self.main_window.slider_font.setRange(10, 30)
        self.main_window.slider_font.setValue(16)
        self.main_window.slider_font.valueChanged.connect(self.main_window.update_preview_style)
        p_tools.addWidget(QLabel("Шрифт превью:"))
        p_tools.addWidget(self.main_window.slider_font)
        p_tools.addStretch()

        # Кнопка убийства/восстановления рендер-процесса
        self._btn_preview_kill = QPushButton("👁 Превью: ВКЛ")
        self._btn_preview_kill.setToolTip(
            "Убить рендер-процесс WebEngine и скрыть превью\n"
            "Повторное нажатие — восстановить"
        )
        self._btn_preview_kill.setCheckable(True)
        self._btn_preview_kill.setFixedHeight(24)
        self._btn_preview_kill.clicked.connect(self._on_preview_kill_clicked)
        p_tools.addWidget(self._btn_preview_kill)
        self.main_window._btn_preview_kill = self._btn_preview_kill

        # Кнопка «вынести превью в отдельное окно»
        self._btn_popout = QPushButton("⧉")
        self._btn_popout.setToolTip("Вынести превью в отдельное окно / вернуть обратно")
        self._btn_popout.setCheckable(True)
        self._btn_popout.setFixedHeight(24)
        self._btn_popout.setFixedWidth(28)
        self._btn_popout.clicked.connect(self._on_popout_clicked)
        p_tools.addWidget(self._btn_popout)
        self.main_window._btn_popout = self._btn_popout

        preview_layout.addLayout(p_tools)

        self.main_window.preview = QWebEngineView()
        from src.app import FilteredWebPage
        self.main_window.preview.setPage(FilteredWebPage(self.main_window.preview))
        s = self.main_window.preview.settings()
        s.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True)
        s.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True)
        self.main_window.preview.loadFinished.connect(self.main_window.on_preview_load_finished)
        preview_layout.addWidget(self.main_window.preview)

        # Заглушка — показывается когда превью убито
        self.main_window.preview_placeholder = QLabel(
            "🚫  Превью отключено\n\nРендер-процесс остановлен\nВключите превью для отображения"
        )
        self.main_window.preview_placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.main_window.preview_placeholder.setStyleSheet(
            "color: #888; font-size: 16px; line-height: 2;"
        )
        self.main_window.preview_placeholder.setVisible(False)
        preview_layout.addWidget(self.main_window.preview_placeholder)
        
        self.main_window.editor_preview_splitter.addWidget(self.main_window.split_panel)
        self.main_window.editor_preview_splitter.addWidget(preview_container)
        self.main_window.editor_preview_splitter.setStretchFactor(0, 1)
        self.main_window.editor_preview_splitter.setStretchFactor(1, 1)

        # === CANVAS WIDGET (LEGACY) ===
        # Canvas находится в режиме легаси и по умолчанию отключён.
        # Включить можно через флажок «Включить Canvas (устаревший)» в панели настроек.
        _canvas_legacy_enabled = self.main_window.settings.get('canvas_legacy_enabled', False)
        if _canvas_legacy_enabled:
            try:
                from legacy.canvas import CanvasWidget
                self.canvas_widget = CanvasWidget(self.main_window)
                self.canvas_widget.restore_session()
                CANVAS_AVAILABLE = True
                print("✓ Canvas (legacy) загружен и активен")
            except Exception as _ce:
                print(f"⚠ Canvas (legacy) module not available: {_ce}")
                self.canvas_widget = QWidget()  # fallback placeholder
                CANVAS_AVAILABLE = False
        else:
            # Холст в гибернации: модуль не импортируется, виджет не создаётся
            self.canvas_widget = QWidget()  # нейтральный placeholder
            CANVAS_AVAILABLE = False
            print("ℹ Canvas (legacy) отключён. Включите в настройках при необходимости.")
        self.main_window.canvas_widget = self.canvas_widget
        self.main_window._canvas_available = CANVAS_AVAILABLE
        self.main_window._canvas_legacy_enabled = _canvas_legacy_enabled

        # === RIGHT PANEL STACK (editor | canvas | settings) ===
        from PyQt6.QtWidgets import QStackedWidget as _SW
        self._right_stack = _SW()
        self._right_stack.addWidget(self.main_window.editor_preview_splitter)  # index 0
        self._right_stack.addWidget(self.canvas_widget)                        # index 1
        # index 2 — панель настроек (создаётся лениво при первом открытии)
        self._settings_panel_placeholder = QWidget()
        self._right_stack.addWidget(self._settings_panel_placeholder)
        self.main_window._right_stack = self._right_stack

        self.main_window.main_splitter.addWidget(self.main_window.file_panel)
        self.main_window.main_splitter.addWidget(self._right_stack)
        self.main_window.main_splitter.setSizes([250, 1350])

        # === ACTIVITY BAR (самое левое узкое меню с иконками) ===
        workspace_container = QWidget()
        workspace_layout = QHBoxLayout(workspace_container)
        workspace_layout.setContentsMargins(0, 0, 0, 0)
        workspace_layout.setSpacing(0)

        self.activity_bar = self._create_activity_bar()
        workspace_layout.addWidget(self.activity_bar)
        workspace_layout.addWidget(self.main_window.main_splitter)

        content_layout.addWidget(workspace_container)
        
        # Добавляем контейнер с содержимым в сплиттер
        self.outer_splitter.addWidget(content_widget)
        
        # Настраиваем размеры вертикального сплиттера
        self.outer_splitter.setSizes([170, 800])
        self.outer_splitter.setStretchFactor(0, 0)  # Ribbon не растягивается
        self.outer_splitter.setStretchFactor(1, 1)  # Основное содержимое растягивается
        
        self.main_layout.addWidget(self.outer_splitter)
        
        # === 4. СТАТУС БАР ВНИЗУ (прокачанный — секционный, тема-адаптивный) ===
        self.status_bottom = QStatusBar()
        self.status_bottom.setSizeGripEnabled(True)
        self.status_bottom.setFixedHeight(26)
        # Только структура — цвета берём из QSS темы (QStatusBar { background:...; color:...; })
        self.status_bottom.setStyleSheet("""
            QStatusBar { padding: 0; spacing: 0; }
            QStatusBar::item { border: none; }
        """)

        # Стиль пилюлей: цвет текста наследуется от темы через palette(text),
        # фон прозрачный, разделитель — нейтральный полупрозрачный.
        _SEP = "rgba(127, 127, 127, 0.35)"
        _pill = (
            "QLabel {"
            "  background: transparent;"
            "  font-size: 11px;"
            "  padding: 0 7px;"
            f" border-right: 1px solid {_SEP};"
            "  min-height: 26px;"
            "  max-height: 26px;"
            "}"
        )
        _pill_no_border = (
            "QLabel {"
            "  background: transparent;"
            "  font-size: 11px;"
            "  padding: 0 7px;"
            "  min-height: 26px;"
            "  max-height: 26px;"
            "}"
        )

        # ── Вспомогательная функция: создаёт пару QLabel + DualLabel ──────────
        def _make(text: str, style: str, **kwargs) -> tuple:
            """Возвращает (dual, lbl_bottom, lbl_ribbon)."""
            def _build():
                lbl = QLabel(text)
                lbl.setStyleSheet(style)
                for attr, val in kwargs.items():
                    if attr == "tooltip":
                        lbl.setToolTip(val)
                    elif attr == "align":
                        lbl.setAlignment(val)
                    elif attr == "fixed_w":
                        lbl.setFixedWidth(val)
                    elif attr == "min_w":
                        lbl.setMinimumWidth(val)
                return lbl
            b, r = _build(), _build()
            return DualLabel(b, r), b, r

        # ── Создание DualLabel-пар для каждого элемента ─────────────────────
        _modified_style = (
            f"QLabel {{ color: #6a9955; background: transparent; font-size: 13px;"
            f" padding: 0 4px; border-right: 1px solid {_SEP};"
            f" min-height: 26px; max-height: 26px; }}"
        )

        self._sb_message,  _msg_b,  _msg_r  = _make("",              _pill_no_border)
        self._sb_modified, _mod_b,  _mod_r  = _make(
            "○", _modified_style,
            tooltip="Состояние файла: ○ сохранён  ●  изменён",
            align=Qt.AlignmentFlag.AlignCenter,
            fixed_w=26,
        )
        self._sb_cursor,   _cur_b,  _cur_r  = _make("Стр 1  Кол 1", _pill, tooltip="Позиция курсора",            min_w=110)
        self._sb_words,    _wrd_b,  _wrd_r  = _make("0 сл / 0 зн",  _pill, tooltip="Количество слов и знаков",    min_w=110)
        self._sb_size,     _sz_b,   _sz_r   = _make("0 B",           _pill, tooltip="Размер документа в памяти",   min_w=55)
        self._sb_session,  _ses_b,  _ses_r  = _make("⏱ 00:00:00",   _pill, tooltip="Время текущей сессии",         min_w=105)
        self._sb_autosave, _aut_b,  _aut_r  = _make("💾 выкл",       _pill, tooltip="До следующего автосохранения", min_w=80)
        self._sb_mode,     _mod2_b, _mod2_r = _make("MD",            _pill, tooltip="Режим редактора",              min_w=40)
        self._sb_theme,    _thm_b,  _thm_r  = _make("dark",          _pill_no_border, tooltip="Активная тема интерфейса", min_w=70)
        self._sb_preview,  _prv_b,  _prv_r  = _make("👁 Превью: ВКЛ", _pill_no_border, tooltip="Состояние рендер-процесса превью", min_w=100)

        # ── Хранимые списки физических лейблов для каждого бара ─────────────
        # Порядок: [message, modified, cursor, words, size, session, autosave, mode, theme, preview]
        self._labels_bottom = [_msg_b,  _mod_b,  _cur_b,  _wrd_b,  _sz_b,  _ses_b,  _aut_b,  _mod2_b, _thm_b,  _prv_b]
        self._labels_ribbon = [_msg_r,  _mod_r,  _cur_r,  _wrd_r,  _sz_r,  _ses_r,  _aut_r,  _mod2_r, _thm_r,  _prv_r]

        # ── Регистрация тагов / Register status labels ──
        mw = self.main_window
        mw.setStatusBar(self.status_bottom)
        mw.status = self.status_bottom          # совместимость

        # Создаём постоянные контейнеры со статичным layout.
        # Выравнивание управляется двумя spacer-виджетами (_sb_lsp / _sb_rsp),
        # которые просто показываются или скрываются — никакого reparenting.
        def _make_sb_container(labels):
            container = QWidget()
            container.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
            container.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

            lay = QHBoxLayout(container)
            lay.setContentsMargins(0, 0, 0, 0)
            lay.setSpacing(0)

            lsp = QWidget()   # левый spacer
            lsp.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
            lsp.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
            lsp.hide()

            rsp = QWidget()   # правый spacer
            rsp.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
            rsp.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
            rsp.show()

            lay.addWidget(lsp)
            for lbl in labels:
                lay.addWidget(lbl)
            lay.addWidget(rsp)

            return container, lsp, rsp

        self._sb_container_bottom, self._sb_lsp_bottom, self._sb_rsp_bottom =             _make_sb_container(self._labels_bottom)
        self._sb_container_ribbon, self._sb_lsp_ribbon, self._sb_rsp_ribbon =             _make_sb_container(self._labels_ribbon)

        self.status_bottom.addWidget(self._sb_container_bottom, 1)
        self.status_under_ribbon.addWidget(self._sb_container_ribbon, 1)

        # Текущее выравнивание контента (обновляется из настроек при старте)
        self._statusbar_align = "left" 

        # Ссылки на DualLabel для update_status() — изменения видны в обоих барах сразу
        mw._sb_message  = self._sb_message
        mw._sb_modified = self._sb_modified
        mw._sb_cursor   = self._sb_cursor
        mw._sb_words    = self._sb_words
        mw._sb_size     = self._sb_size
        mw._sb_session  = self._sb_session
        mw._sb_autosave = self._sb_autosave
        mw._sb_mode     = self._sb_mode
        mw._sb_theme    = self._sb_theme
        mw._sb_preview  = self._sb_preview

        # Совместимость со старым кодом, который обращается к autosave_countdown_label
        mw.autosave_countdown_label = self._sb_autosave
        
        self.main_window.new_tab()
        
        self._setup_splitter_tracking()

        # Восстанавливаем положение статус бара из сохранённых настроек
        QTimer.singleShot(50, self._restore_status_bar_position)

        # Применяем сохранённый режим писателя после создания первой вкладки
        QTimer.singleShot(100, self._load_writer_mode_on_startup)

        # Восстанавливаем режим (editor / canvas) из прошлой сессии
        QTimer.singleShot(250, self._restore_app_mode)

    def setup_docks(self):
        """Настройка док-панелей"""
        # Док для свойств файла
        self.main_window.file_dock = QDockWidget("Свойства файла", self.main_window)
        self.main_window.file_dock.setAllowedAreas(
            Qt.DockWidgetArea.LeftDockWidgetArea | Qt.DockWidgetArea.RightDockWidgetArea
        )
        file_widget = QWidget()
        file_layout = QVBoxLayout(file_widget)
        self.main_window.file_info = QTextBrowser()
        self.main_window.file_info.setPlainText("Файл не выбран")
        file_layout.addWidget(self.main_window.file_info)
        self.main_window.file_dock.setWidget(file_widget)
        self.main_window.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.main_window.file_dock)
        self.main_window.file_dock.hide()

    def _populate_status_bar(self, container: QWidget, labels: list, align: str = "left"):
        """Устаревший метод — оставлен для обратной совместимости.
        Реальное управление выравниванием теперь в _apply_statusbar_align.
        """
        pass

    # === ОБРАБОТЧИКИ RIBBON ===
    
    def _handle_settings_change(self, settings):
        """Обработка изменений настроек из Ribbon"""
        setting_type = settings.get('type')
        value = settings.get('value')
        
        if setting_type == 'font_size':
            self._apply_font_size(value)
        elif setting_type == 'font_family':
            self._apply_font_family(value)
        elif setting_type == 'theme':
            self._apply_theme(value)
        elif setting_type == 'syntax_highlighting':
            self._apply_syntax_highlighting(value)
        elif setting_type == 'status_position':
            self._apply_status_position(value)
        elif setting_type == 'statusbar_content_align':
            self._apply_statusbar_align(value)
        elif setting_type == 'autosave':
            self._apply_autosave(value)
        elif setting_type == 'autosave_interval':
            self._apply_autosave_interval(value)
            
        elif setting_type == 'writer_mode':
            self._apply_writer_mode(value)
        elif setting_type == 'writer_width':
            self._apply_writer_width(value)
        elif setting_type == 'typewriter_mode':
            self._apply_typewriter_mode(value)
        elif setting_type == 'typewriter_sound':
            self._apply_typewriter_sound(value)
        elif setting_type == 'render_enabled':
            self._apply_render_enabled(value)
        elif setting_type == 'word_wrap':
            self._apply_word_wrap(value)
        elif setting_type == 'change_indicators':
            self._apply_change_indicators(value)
        elif setting_type == 'ind_clear_interval':
            self._apply_ind_clear_interval(value)
        elif setting_type == 'splitter_sizes':
            self._apply_splitter_sizes(value)
        elif setting_type == 'save_splitter_state':
            self.save_splitter_state()
        elif setting_type == 'load_splitter_state':
            self.load_splitter_state()
        elif setting_type == 'reset_splitter_state':
            self.reset_splitter_state()
        elif setting_type == 'clear_cache':
            self._apply_clear_cache(settings)
            
    def _apply_clear_cache(self, settings):
        """Очистка кэша WebEngine по выбранным опциям."""
        import shutil, os
        from PyQt6.QtWebEngineCore import QWebEngineProfile

        mw = self.main_window
        profile = None
        try:
            if hasattr(mw, 'preview') and hasattr(mw.preview, 'page'):
                profile = mw.preview.page().profile()
        except Exception:
            pass

        cleared = []

        # HTTP кэш (в памяти)
        if settings.get('http') and profile:
            try:
                profile.clearHttpCache()
                cleared.append("HTTP кэш")
            except Exception as e:
                import logging; logging.warning(f"clearHttpCache: {e}")

        # Cookies
        if settings.get('cookies') and profile:
            try:
                profile.cookieStore().deleteAllCookies()
                cleared.append("Cookies")
            except Exception as e:
                import logging; logging.warning(f"clearCookies: {e}")

        # localStorage / IndexedDB через JS
        if settings.get('storage') and profile:
            try:
                if hasattr(mw, 'preview') and hasattr(mw.preview, 'page'):
                    mw.preview.page().runJavaScript("localStorage.clear(); indexedDB.databases().then(dbs => dbs.forEach(db => indexedDB.deleteDatabase(db.name)));")
                profile.clearAllVisitedLinks()
                cleared.append("Storage/Links")
            except Exception as e:
                import logging; logging.warning(f"clearStorage: {e}")

        # Папка кэша на диске
        if settings.get('disk'):
            try:
                cache_path = None
                if profile:
                    cache_path = profile.cachePath()
                if not cache_path:
                    # Стандартный путь Qt на Windows
                    import os
                    cache_path = os.path.join(os.environ.get("LOCALAPPDATA", ""), "MD_Editor", "cache")
                if cache_path and os.path.exists(cache_path):
                    shutil.rmtree(cache_path, ignore_errors=True)
                    cleared.append(f"Диск ({cache_path})")
            except Exception as e:
                import logging; logging.warning(f"clearDiskCache: {e}")

        # Уведомление
        from PyQt6.QtWidgets import QMessageBox
        if cleared:
            QMessageBox.information(mw, "Кэш очищен", "Очищено:\n• " + "\n• ".join(cleared))
        else:
            QMessageBox.warning(mw, "Кэш", "Ничего не выбрано или WebEngine недоступен.")

    def save_splitter_state(self):
        """Сохранение текущего состояния сплиттеров"""
        if not hasattr(self.main_window, 'settings'):
            return
            
        sizes = {
            'outer_splitter': self.main_window.outer_splitter.sizes() if hasattr(self.main_window, 'outer_splitter') else self.outer_splitter.sizes(),
            'main_splitter': self.main_window.main_splitter.sizes(),
            'editor_preview_splitter': self.main_window.editor_preview_splitter.sizes()
        }
        
        # Сохраняем размеры в настройки
        self.main_window.settings['splitter_sizes'] = sizes
        
        # Вместо вызова save_settings(), вызываем прямой метод сохранения сплиттеров
        if hasattr(self.main_window, '_save_splitter_state'):
            self.main_window._save_splitter_state()
        else:
            # Если метода нет, сохраняем настройки напрямую
            try:
                with open(self.main_window.config_file, 'w', encoding='utf-8') as f:
                    json.dump(self.main_window.settings, f, indent=4, ensure_ascii=False)
            except Exception as e:
                print(f"✗ Ошибка сохранения сплиттеров: {e}")
        
        print("✓ Состояние сплиттеров сохранено (тихо)")

    def load_splitter_state(self):
        """Загрузка сохраненного состояния сплиттеров"""
        if not hasattr(self.main_window, 'settings'):
            return
            
        sizes = self.main_window.settings.get('splitter_sizes')
        if not sizes:
            # Без уведомления - тихий режим
            # if hasattr(self.main_window, 'status'):
            #     self.main_window.status.showMessage("Нет сохраненного состояния сплиттеров", 2000)
            return
        
        try:
            # Применяем размеры с проверкой
            if 'outer_splitter' in sizes:
                self._apply_splitter_sizes_with_check(
                    self.outer_splitter, 
                    sizes['outer_splitter'],
                    [170, 800]  # значения по умолчанию
                )
            
            if 'main_splitter' in sizes:
                self._apply_splitter_sizes_with_check(
                    self.main_window.main_splitter, 
                    sizes['main_splitter'],
                    [250, 1350]  # значения по умолчанию
                )
            
            if 'editor_preview_splitter' in sizes:
                self._apply_splitter_sizes_with_check(
                    self.main_window.editor_preview_splitter, 
                    sizes['editor_preview_splitter'],
                    [1, 1]  # значения по умолчанию
                )
            
            # Обновляем интерфейс
            QTimer.singleShot(50, self._refresh_splitters)
            
            # ТИХОЕ восстановление
            # if hasattr(self.main_window, 'status'):
            #     self.main_window.status.showMessage("Состояние сплиттеров восстановлено", 2000)
            
            print("✓ Состояние сплиттеров восстановлено (тихо)")
            
        except Exception as e:
            print(f"✗ Ошибка восстановления сплиттеров: {e}")
            # Без уведомления

    def reset_splitter_state(self):
        """Сброс состояния ВСЕХ сплиттеров к значениям по умолчанию"""
        default_sizes = {
            'outer_splitter': [170, 800],
            'main_splitter': [250, 1350],
            'editor_preview_splitter': [1, 1]
        }
        
        # Применяем значения по умолчанию
        self._apply_splitter_sizes_with_check(self.outer_splitter, default_sizes['outer_splitter'])
        self._apply_splitter_sizes_with_check(self.main_window.main_splitter, default_sizes['main_splitter'])
        self._apply_splitter_sizes_with_check(self.main_window.editor_preview_splitter, default_sizes['editor_preview_splitter'])
        
        # Удаляем сохраненные настройки
        if hasattr(self.main_window, 'settings') and 'splitter_sizes' in self.main_window.settings:
            del self.main_window.settings['splitter_sizes']
            self.main_window.save_settings()
        
        # Обновляем интерфейс
        QTimer.singleShot(50, self._refresh_splitters)
        
        # Уведомление
        if hasattr(self.main_window, 'status'):
            self.main_window.status.showMessage("Состояние сплиттеров сброшено", 2000)
        
        print("✓ Состояние сплиттеров сброшено")

    def _apply_splitter_sizes(self, sizes_dict):
        """Применение размеров сплиттеров из словаря"""
        if 'outer_splitter' in sizes_dict:
            self._apply_splitter_sizes_with_check(self.outer_splitter, sizes_dict['outer_splitter'])
        
        if 'main_splitter' in sizes_dict:
            self._apply_splitter_sizes_with_check(self.main_window.main_splitter, sizes_dict['main_splitter'])
        
        if 'editor_preview_splitter' in sizes_dict:
            self._apply_splitter_sizes_with_check(self.main_window.editor_preview_splitter, sizes_dict['editor_preview_splitter'])
        
        QTimer.singleShot(50, self._refresh_splitters)

    def _apply_splitter_sizes_with_check(self, splitter, sizes, default_sizes=None):
        """Безопасное применение размеров с проверкой"""
        if not splitter:
            return
            
        if not sizes or len(sizes) != splitter.count():
            if default_sizes:
                sizes = default_sizes
            else:
                return
        
        # Проверяем, что размеры положительные
        if all(s > 0 for s in sizes):
            try:
                splitter.setSizes(sizes)
            except Exception as e:
                print(f"Ошибка применения размеров сплиттера: {e}")

    def _refresh_splitters(self):
        """Обновление сплиттеров для корректного отображения"""
        try:
            self.outer_splitter.refresh()
            self.main_window.main_splitter.refresh()
            self.main_window.editor_preview_splitter.refresh()
        except:
            # Если метод refresh() не доступен, просто обновляем виджеты
            self.outer_splitter.update()
            self.main_window.main_splitter.update()
            self.main_window.editor_preview_splitter.update()

    def _load_writer_mode_on_startup(self):
        """Восстанавливает режим писателя и пишущей машинки после запуска"""
        settings = self.main_window.settings
        enabled = settings.get('writer_mode', False)
        width   = settings.get('writer_width', 800)
        if enabled:
            self._set_all_editors_writer_mode(True, width)
            print(f"✓ Режим писателя восстановлен (ширина полотна: {width}px)")

        tw_mode  = settings.get('typewriter_mode',  False)
        tw_sound = settings.get('typewriter_sound', False)
        if tw_mode or tw_sound:
            self._apply_typewriter_mode(tw_mode)
            self._apply_typewriter_sound(tw_sound)
            print(f"✓ Режим пишущей машинки восстановлен (центр={tw_mode}, звук={tw_sound})")

    def _restore_app_mode(self):
        """Восстанавливает последний режим (редактор / холст) из настроек."""
        mode = self.main_window.settings.get('app_mode', 'editor')
        # Canvas — легаси: восстанавливаем только если флаг явно включён
        if mode == 'canvas':
            if (getattr(self.main_window, '_canvas_legacy_enabled', False)
                    and getattr(self.main_window, '_canvas_available', False)):
                self._on_activity_click('canvas')
                print("✓ Режим холста восстановлен (legacy)")
            else:
                # Canvas в гибернации — тихо падаем на редактор
                print("ℹ Canvas (legacy) отключён — восстановлен режим редактора")

    def _restore_status_bar_position(self):
        """Восстанавливает положение и выравнивание контента статус бара из настроек"""
        settings = self.main_window.settings
        position = settings.get('status_position', 'Внизу окна')
        self._apply_status_position(position)
        print(f"✓ Статус бар позиция восстановлена: {position}")

        align_text = settings.get('statusbar_content_align', 'Слева')
        self._apply_statusbar_align(align_text)
        print(f"✓ Выравнивание контента статус бара восстановлено: {align_text}")

    # Обработчик изменения размеров сплиттеров в реальном времени
    def _setup_splitter_tracking(self):
        """Настройка отслеживания изменений ВСЕХ сплиттеров"""
        # Создаем таймер для отложенного сохранения
        self.splitter_change_timer = QTimer()
        self.splitter_change_timer.setSingleShot(True)
        self.splitter_change_timer.timeout.connect(self._auto_save_splitter_state)
        
        # Подключаем сигналы изменений ВСЕХ сплиттеров
        if hasattr(self, 'outer_splitter'):
            self.outer_splitter.splitterMoved.connect(self._on_splitter_moved)
        
        if hasattr(self.main_window, 'main_splitter'):
            self.main_window.main_splitter.splitterMoved.connect(self._on_splitter_moved)
        
        if hasattr(self.main_window, 'editor_preview_splitter'):
            self.main_window.editor_preview_splitter.splitterMoved.connect(self._on_splitter_moved)

    def _on_splitter_moved(self, pos, index):
        """Обработчик перемещения любого сплиттера"""
        # Запускаем таймер для отложенного сохранения
        self.splitter_change_timer.start(1000)  # Сохраняем через 1 секунду после изменения
        
        # Если активен режим писателя — пересчитываем отступы и центрируем курсоры
        if self.main_window.settings.get('writer_mode', False):
            for i in range(self.main_window.tabs.count()):
                tab = self.main_window.tabs.widget(i)
                if tab and hasattr(tab, 'editor') and tab.editor.writer_mode:
                    tab.editor._recalc_writer_margins()

    def _auto_save_splitter_state(self):
        """Автоматическое сохранение состояния ВСЕХ сплиттеров"""
        if hasattr(self.main_window, 'settings') and self.main_window.settings.get('auto_save_splitter', True):
            self.save_splitter_state()
            
    def _handle_action(self, action, params):
        """Обработка действий из Ribbon"""
        # Методы конфигурации
        config_actions = {
            'save_config': 'save_config',
            'load_config': 'load_config',
            'export_config': 'export_config',
            'import_config': 'import_config',
            'create_preset': 'create_preset',
            'load_preset': 'load_preset',
            'reset_config': 'reset_config',
            'open_config_dir': 'open_config_dir',
        }
        
        if action in config_actions:
            method_name = config_actions[action]
            if hasattr(self.main_window, method_name):
                method = getattr(self.main_window, method_name)
                if callable(method):
                    method()
                    return
        
        # ── Доп. инструменты ──────────────────────────────────────
        if action.startswith("extra_") and EXTRA_TOOLS_AVAILABLE:
            self._handle_extra_tool(action)
            return

        # ── Файловая система ──────────────────────────────────────
        if action == 'open_folder':
            self._action_open_folder()
            return
        if action == 'open_current_folder':
            self._action_open_current_folder()
            return
        if action == 'refresh_folder':
            self._action_refresh_folder()
            return

        # Получаем метод главного окна
        if hasattr(self.main_window, action):
            method = getattr(self.main_window, action)
            if callable(method):
                if params is not None:
                    # Проверяем, является ли params итерируемым (но не строкой)
                    if isinstance(params, Iterable) and not isinstance(params, (str, bytes)):
                        method(*params)
                    else:
                        # Если params не итерируемый или строка, передаем как один аргумент
                        method(params)
                else:
                    method()
                    
    # === ФАЙЛОВАЯ СИСТЕМА ===

    def _action_open_folder(self):
        """Открывает диалог выбора папки и устанавливает её как корневую для проекта"""
        folder = QFileDialog.getExistingDirectory(
            self.main_window,
            "Открыть папку проекта",
            self._get_start_dir(),
            QFileDialog.Option.ShowDirsOnly | QFileDialog.Option.DontResolveSymlinks,
        )
        if not folder:
            return
        # Делегируем в main_window, если он умеет
        if hasattr(self.main_window, 'set_project_folder'):
            self.main_window.set_project_folder(folder)
        elif hasattr(self.main_window, 'open_folder'):
            self.main_window.open_folder(folder)
        else:
            # Минимальный fallback: обновляем backlinks по новой папке
            if hasattr(self.main_window, 'backlink_db'):
                self.main_window.backlink_db.scan_directory(folder)
                if hasattr(self.main_window, '_update_backlinks_panel'):
                    self.main_window._update_backlinks_panel()
            # Сохраняем в настройки
            settings = QSettings("MarkdownEditor", "App")
            settings.setValue("last_folder", folder)

    def _action_open_current_folder(self):
        """Открывает в проводнике папку, в которой лежит текущий файл"""
        import os, subprocess, sys

        folder = None

        # Берём file_path из активной вкладки — единственный реальный источник
        mw = self.main_window
        if hasattr(mw, 'tabs'):
            tab = mw.tabs.currentWidget()
            if tab is not None:
                file_path = getattr(tab, 'file_path', None)
                if file_path and os.path.isfile(file_path):
                    folder = os.path.dirname(os.path.abspath(file_path))

        if not folder or not os.path.isdir(folder):
            QMessageBox.information(
                mw, "Папка файла",
                "Текущая вкладка не привязана к файлу на диске.\n"
                "Сохраните файл, затем попробуйте снова."
            )
            return

        if sys.platform == 'win32':
            subprocess.Popen(['explorer', folder])
        elif sys.platform == 'darwin':
            subprocess.Popen(['open', folder])
        else:
            subprocess.Popen(['xdg-open', folder])

    def _action_refresh_folder(self):
        """Обновляет дерево файлов / индекс обратных ссылок"""
        if hasattr(self.main_window, 'refresh_file_tree'):
            self.main_window.refresh_file_tree()
        if hasattr(self.main_window, 'backlink_db') and \
                hasattr(self.main_window.backlink_db, 'root_directory') and \
                self.main_window.backlink_db.root_directory:
            self.main_window.backlink_db.scan_directory(
                self.main_window.backlink_db.root_directory
            )
            if hasattr(self.main_window, '_update_backlinks_panel'):
                self.main_window._update_backlinks_panel()

    def _get_start_dir(self) -> str:
        """Возвращает разумный стартовый каталог для диалогов"""
        import os
        # Сначала пробуем file_path активной вкладки
        mw = self.main_window
        if hasattr(mw, 'tabs'):
            tab = mw.tabs.currentWidget()
            if tab is not None:
                fp = getattr(tab, 'file_path', None)
                if fp and os.path.isfile(fp):
                    return os.path.dirname(os.path.abspath(fp))
        # Потом — последнюю открытую папку
        settings = QSettings("MarkdownEditor", "App")
        last = settings.value("last_folder", "")
        if last and os.path.isdir(last):
            return last
        return os.path.expanduser("~")

    # === ДОП. ИНСТРУМЕНТЫ ===

    def _get_active_editor(self):
        """Возвращает CodeEditor активной вкладки или None."""
        mw = self.main_window
        if not hasattr(mw, 'tabs'):
            return None
        tab = mw.tabs.currentWidget()
        return getattr(tab, 'editor', None) if tab else None

    def _handle_extra_tool(self, action: str):
        """Обрабатывает action-строки вкладки 'Доп.инструменты'."""
        if not EXTRA_TOOLS_AVAILABLE:
            QMessageBox.warning(
                self.main_window, "Недоступно",
                "Модуль advanced_editor не загружен.")
            return

        editor = self._get_active_editor()
        parent = self.main_window

        if action == "extra_random_chars":
            if not editor:
                return
            ExtraRandomCharsDialog(editor, parent).exec()

        elif action == "extra_colorize":
            if not editor:
                return
            ExtraColorizeDialog(editor, parent).exec()

        elif action == "extra_mix_registers":
            if editor:
                extra_mix_registers(editor)

        elif action == "extra_mix_words":
            if editor:
                extra_mix_words(editor)

        elif action == "extra_mix_chars":
            if not editor:
                return
            ExtraMixCharsDialog(editor, parent).exec()

        elif action == "extra_spaces":
            if not editor:
                return
            ExtraSpacesDialog(editor, parent).exec()

        elif action == "extra_random_yaml":
            if not editor:
                return
            ExtraRandomYamlDialog(editor, parent).exec()

        elif action == "extra_frontmatter":
            if not editor:
                return
            # Пробуем получить путь текущего файла для автозаполнения
            file_path = ""
            mw = self.main_window
            if hasattr(mw, 'tabs'):
                tab = mw.tabs.currentWidget()
                if tab:
                    file_path = getattr(tab, 'file_path', "") or ""
            ExtraFrontmatterDialog(editor, file_path, parent).exec()

    # === ПРИМЕНЕНИЕ НАСТРОЕК ===
    
    def _apply_font_size(self, size):
        """Переписанный метод: применяет размер шрифта ко всем редакторам"""
        self.main_window.font_size = size
        
        # Для каждой вкладки
        for i in range(self.main_window.tabs.count()):
            tab = self.main_window.tabs.widget(i)
            if not tab:
                continue
                
            # Применяем размер шрифта к редактору
            if hasattr(tab, 'editor'):
                editor = tab.editor
                # Создаем новый шрифт с нужным размером
                new_font = QFont("Consolas", size)
                new_font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
                editor.setFont(new_font)
                
                # КРИТИЧЕСКИ ВАЖНО: пересчитываем ширину области номеров строк
                if hasattr(editor, 'line_number_area'):
                    editor.update_line_number_area_width(0)
                    editor.line_number_area.update()
                    editor.viewport().update()
                
                # Обновляем отступы для области номеров
                editor.setTabStopDistance(editor.fontMetrics().horizontalAdvance(' ') * 4)
        
        # Сохраняем настройки
        self.main_window.save_settings()
        
    def _apply_font_family(self, family):
        """Применяет семейство шрифта ко всем редакторам"""
        for i in range(self.main_window.tabs.count()):
            tab = self.main_window.tabs.widget(i)
            if tab and hasattr(tab, 'editor'):
                font = tab.editor.font()
                font.setFamily(family)
                tab.editor.setFont(font)
                
    def _apply_theme(self, theme):
        """Применяет тему"""
        self.main_window.current_theme = theme
        self.main_window.apply_theme()
        
        # Обновляем цвета дерева файлов
        if hasattr(self.main_window, 'file_panel'):
            self.main_window.file_panel.apply_theme(theme)
        
        # Переменяем размер шрифта после смены темы
        if hasattr(self.main_window, 'font_size'):
            self._apply_font_size(self.main_window.font_size)
        
        # Синхронизируем тему с холстом в реальном времени
        self._sync_canvas_theme()
        
    def _apply_syntax_highlighting(self, enabled):
        """Включает/выключает подсветку синтаксиса"""
        for i in range(self.main_window.tabs.count()):
            tab = self.main_window.tabs.widget(i)
            if tab:
                tab.enable_highlighting = enabled
                if hasattr(tab, 'highlighter'):
                    if enabled:
                        tab.highlighter.update_rules()
                        tab.highlighter.rehighlight()
                    else:
                        tab.highlighter.rules = []
                        tab.highlighter.rehighlight()
                        
    def _apply_status_position(self, position):
        """Изменяет положение статус бара"""
        if position == "Под Ribbon":
            self.status_under_ribbon.show()
            self.status_bottom.hide()
            self.main_window.status = self.status_under_ribbon
        elif position == "Внизу окна":
            self.status_under_ribbon.hide()
            self.status_bottom.show()
            self.main_window.status = self.status_bottom
        else:  # Скрыть
            self.status_under_ribbon.hide()
            self.status_bottom.hide()

        self.main_window.update_status()

    def _apply_statusbar_align(self, align_text: str):
        """Управляет выравниванием контента статус бара через два spacer-виджета.
        Никакого reparenting — только show/hide левого и правого spacer.
        align_text: "Слева" | "По центру" | "Справа"
        """
        mapping = {"Слева": "left", "По центру": "center", "Справа": "right"}
        align = mapping.get(align_text, "left")
        self._statusbar_align = align

        # left:   lsp hidden,  rsp shown
        # center: lsp shown,   rsp shown
        # right:  lsp shown,   rsp hidden
        lsp_visible = align in ("center", "right")
        rsp_visible = align in ("left", "center")

        for lsp, rsp in (
            (self._sb_lsp_bottom, self._sb_rsp_bottom),
            (self._sb_lsp_ribbon, self._sb_rsp_ribbon),
        ):
            lsp.setVisible(lsp_visible)
            rsp.setVisible(rsp_visible)

        # Сохраняем в настройки для восстановления между сессиями
        self.main_window.settings["statusbar_content_align"] = align_text
        if hasattr(self.main_window, "save_settings"):
            self.main_window.save_settings()

    def _apply_autosave(self, enabled):
        """Включение/выключение автосохранения"""
        if enabled:
            self.main_window.autosave_timer.start(self.main_window.autosave_interval)
            self.main_window.autosave_countdown_timer.start(100)
            self.main_window.settings['autosave'] = True
        else:
            self.main_window.autosave_timer.stop()
            self.main_window.autosave_countdown_timer.stop()
            self.main_window.settings['autosave'] = False
            
        self.main_window.save_settings()

        
    def _apply_autosave_interval(self, interval_ms):
        """Настраивает интервал автосохранения"""
        if interval_ms > 0:
            self.main_window.autosave_interval = interval_ms
            self.main_window.autosave_countdown_ms = interval_ms
            self.main_window.settings['autosave_interval'] = interval_ms
            self.main_window.autosave_timer.start(interval_ms)
            self.main_window.autosave_countdown_timer.start(100)
            self.main_window.settings['autosave'] = True
        else:
            self.main_window.autosave_timer.stop()
            self.main_window.autosave_countdown_timer.stop()
            self.main_window.settings['autosave'] = False
            
        self.main_window.save_settings()

    # === РЕЖИМ ПИСАТЕЛЯ ===

    def _apply_writer_mode(self, enabled: bool):
        """Включить/выключить режим писателя для всех вкладок"""
        self.main_window.settings['writer_mode'] = enabled
        width = self.main_window.settings.get('writer_width', 800)
        self._set_all_editors_writer_mode(enabled, width)
        
        self.main_window.save_settings()

    def _apply_writer_width(self, width: int):
        """Изменить ширину полотна во всех вкладках"""
        self.main_window.settings['writer_width'] = width
        enabled = self.main_window.settings.get('writer_mode', False)
        if enabled:
            self._set_all_editors_writer_mode(True, width)
        self.main_window.save_settings()

    def _apply_typewriter_mode(self, enabled: bool):
        """Включить/выключить центрирование строки (режим пишущей машинки)"""
        self.main_window.settings['typewriter_mode'] = enabled
        sound = self.main_window.settings.get('typewriter_sound', False)
        for i in range(self.main_window.tabs.count()):
            tab = self.main_window.tabs.widget(i)
            if tab and hasattr(tab, 'editor'):
                tab.editor.set_typewriter_mode(enabled, sound=sound)
        self.main_window.save_settings()

    def _apply_typewriter_sound(self, enabled: bool):
        """Включить/выключить звук клавиши пишущей машинки"""
        self.main_window.settings['typewriter_sound'] = enabled
        tw_mode = self.main_window.settings.get('typewriter_mode', False)
        for i in range(self.main_window.tabs.count()):
            tab = self.main_window.tabs.widget(i)
            if tab and hasattr(tab, 'editor'):
                tab.editor.set_typewriter_mode(tw_mode, sound=enabled)
        self.main_window.save_settings()

    def _apply_word_wrap(self, enabled: bool):
        """Включить/выключить автоперенос строк во всех открытых вкладках"""
        self.main_window.settings['word_wrap'] = enabled
        for i in range(self.main_window.tabs.count()):
            tab = self.main_window.tabs.widget(i)
            if tab and hasattr(tab, 'editor'):
                tab.editor.set_word_wrap(enabled)
        self.main_window.save_settings()

    def _apply_change_indicators(self, enabled: bool):
        """Включить/выключить полоску индикаторов изменений во всех вкладках"""
        self.main_window.settings['change_indicators'] = enabled
        for i in range(self.main_window.tabs.count()):
            tab = self.main_window.tabs.widget(i)
            if tab and hasattr(tab, 'editor'):
                tab.editor.set_change_indicators_enabled(enabled)
        self.main_window.save_settings()

    def _apply_ind_clear_interval(self, value):
        """
        Запускает или останавливает таймер автоочистки индикаторов изменений.
        value=False — выключить таймер; value=<int ms> — установить интервал.
        """
        if not hasattr(self, '_ind_clear_timer'):
            self._ind_clear_timer = QTimer(self.main_window)
            self._ind_clear_timer.timeout.connect(self._clear_all_change_indicators)

        if value is False or value == 0:
            self._ind_clear_timer.stop()
        else:
            self._ind_clear_timer.start(int(value))
        self.main_window.save_settings()

    def _clear_all_change_indicators(self):
        """Сбрасывает только зелёные (сохранённые) индикаторы во всех вкладках.
        Оранжевые (изменённые, несохранённые) остаются нетронутыми."""
        for i in range(self.main_window.tabs.count()):
            tab = self.main_window.tabs.widget(i)
            if tab and hasattr(tab, 'editor'):
                tab.editor.clear_saved_indicators()

    def _on_preview_kill_clicked(self, checked: bool):
        """Кнопка убийства/восстановления рендер-процесса превью."""
        self._apply_render_enabled(not checked)

    # ── Вынос превью в отдельное окно ──────────────────────────────────────

    def _on_popout_clicked(self, checked: bool):
        """Вынести превью в плавающее немодальное окно или вернуть обратно."""
        if checked:
            self._popout_preview()
        else:
            self._dock_preview()

    def _popout_preview(self):
        """Перемещает preview_container в отдельный немодальный диалог."""
        mw = self.main_window
        container = self._preview_container

        # Создаём диалог
        dlg = PreviewDialog(mw)
        dlg.dock_requested.connect(self._dock_preview)
        self._preview_dialog = dlg

        # Запоминаем текущие размеры сплиттера, чтобы восстановить позже
        self._splitter_sizes_before_popout = mw.editor_preview_splitter.sizes()

        # Переносим контейнер в диалог (Qt автоматически меняет parent)
        dlg.content_layout.addWidget(container)
        container.show()

        # Расширяем редактор на всю ширину
        mw.editor_preview_splitter.setSizes([1, 0])
        # Скрываем правую часть сплиттера (теперь пустую)
        if mw.editor_preview_splitter.count() > 1:
            mw.editor_preview_splitter.widget(1).hide()

        # Размер и позиция диалога
        mw_geom = mw.geometry()
        screen = mw.screen() or QApplication.primaryScreen()
        screen_geom = screen.geometry()          # полная площадь экрана
        avail_geom  = screen.availableGeometry() # без панели задач

        # Считаем окно «на весь экран», если оно максимизировано ИЛИ
        # его размер совпадает с размером экрана с допуском ±4 px на каждую сторону.
        TOLERANCE = 4
        is_fullscreen = (
            mw.isMaximized() or mw.isFullScreen() or (
                abs(mw_geom.width()  - screen_geom.width())  <= TOLERANCE and
                abs(mw_geom.height() - screen_geom.height()) <= TOLERANCE
            )
        )

        dlg_w = max(400, avail_geom.width() // 3)
        dlg_h = max(300, avail_geom.height() * 2 // 3)

        if is_fullscreen:
            # Центрируем диалог поверх главного окна
            cx = avail_geom.left() + (avail_geom.width()  - dlg_w) // 2
            cy = avail_geom.top()  + (avail_geom.height() - dlg_h) // 2
            dlg.resize(dlg_w, dlg_h)
            dlg.move(cx, cy)
        else:
            # Ставим вплотную справа от главного окна (старое поведение)
            dlg.resize(dlg_w, mw_geom.height())
            dlg.move(mw_geom.right(), mw_geom.top())

        dlg.show()

        self._btn_popout.setChecked(True)
        self._btn_popout.setToolTip("Вернуть превью в основное окно")

        # Синхронизируем сворачивание главного окна → диалог
        mw.installEventFilter(self._MainWindowFilter(dlg))

    def _dock_preview(self):
        """Возвращает preview_container обратно в editor_preview_splitter."""
        mw = self.main_window
        container = self._preview_container
        dlg = self._preview_dialog

        # Возвращаем контейнер в сплиттер
        mw.editor_preview_splitter.addWidget(container)
        container.show()

        # Показываем правую часть и восстанавливаем размеры
        if mw.editor_preview_splitter.count() > 1:
            mw.editor_preview_splitter.widget(1).show()
        prev_sizes = getattr(self, '_splitter_sizes_before_popout', None)
        if prev_sizes and len(prev_sizes) == mw.editor_preview_splitter.count():
            mw.editor_preview_splitter.setSizes(prev_sizes)
        else:
            total = sum(mw.editor_preview_splitter.sizes()) or 1200
            mw.editor_preview_splitter.setSizes([total // 2, total // 2])

        # Закрываем диалог
        if dlg:
            self._preview_dialog = None
            dlg.hide()
            dlg.deleteLater()

        self._btn_popout.setChecked(False)
        self._btn_popout.setToolTip("Вынести превью в отдельное окно / вернуть обратно")

    class _MainWindowFilter(QObject):
        """Event-filter: синхронизирует свернуть/развернуть главного окна с диалогом."""
        def __init__(self, dialog):
            super().__init__(dialog)
            self._dialog = dialog

        def eventFilter(self, obj, event):
            if event.type() == QEvent.Type.WindowStateChange:
                if obj.isMinimized():
                    self._dialog.showMinimized()
                elif not obj.isMinimized():
                    self._dialog.showNormal()
            return False  # не блокируем событие

    def _apply_render_enabled(self, enabled: bool):
        """Включить/выключить рендер и убить/восстановить рендер-процесс WebEngine."""
        from PyQt6.QtWebEngineCore import QWebEnginePage

        mw = self.main_window
        mw.render_enabled = enabled

        preview      = mw.preview
        placeholder  = getattr(mw, 'preview_placeholder', None)
        btn          = getattr(mw, '_btn_preview_kill', None)
        sb           = getattr(mw, '_sb_preview', None)

        if enabled:
            # ── Восстанавливаем рендер-процесс ──────────────────────────
            try:
                preview.page().setLifecycleState(
                    QWebEnginePage.LifecycleState.Active
                )
            except Exception:
                pass

            preview.setVisible(True)
            if placeholder:
                placeholder.setVisible(False)

            if btn:
                btn.setChecked(False)
                btn.setText("👁 Превью: ВКЛ")

            if sb:
                sb.setText("👁 Превью: ВКЛ")
                sb.setStyleSheet("color: inherit;")

            # Перезагружаем шаблон и рендерим (после Discarded страница пуста)
            QTimer.singleShot(100, mw._load_preview_template)
            QTimer.singleShot(400, mw.update_preview)

        else:
            # ── Убиваем рендер-процесс ──────────────────────────────────
            try:
                preview.page().setLifecycleState(
                    QWebEnginePage.LifecycleState.Discarded
                )
            except Exception:
                pass

            preview.setVisible(False)
            if placeholder:
                placeholder.setVisible(True)

            if btn:
                btn.setChecked(True)
                btn.setText("👁 Превью: ВЫКЛ")

            if sb:
                sb.setText("🚫 Превью: ВЫКЛ")
                sb.setStyleSheet("color: #e07b39;")

        mw.save_settings()

    def _set_all_editors_writer_mode(self, enabled: bool, width: int):
        """Применить режим писателя ко всем открытым вкладкам"""
        for i in range(self.main_window.tabs.count()):
            tab = self.main_window.tabs.widget(i)
            if tab and hasattr(tab, 'editor'):
                tab.editor.set_writer_mode(enabled, width)
                
    def apply_writer_mode_to_new_tab(self, editor):
        """Вызывается при открытии новой вкладки — применяет текущий режим писателя и пишущей машинки"""
        settings = self.main_window.settings
        enabled = settings.get('writer_mode', False)
        width   = settings.get('writer_width', 800)
        if enabled:
            editor.set_writer_mode(True, width)

        tw_mode  = settings.get('typewriter_mode',  False)
        tw_sound = settings.get('typewriter_sound', False)
        if tw_mode or tw_sound:
            editor.set_typewriter_mode(tw_mode, sound=tw_sound)

        word_wrap = settings.get('word_wrap', True)
        editor.set_word_wrap(word_wrap)

        change_ind = settings.get('change_indicators', True)
        editor.set_change_indicators_enabled(change_ind)

    # === ACTIVITY BAR ===

    def _create_activity_bar(self):
        """
        Создаёт узкую вертикальную панель активности (à la VS Code).
        Содержит иконки-кнопки для переключения режимов: редактор / холст.
        """
        bar = QWidget()
        bar.setFixedWidth(40)
        bar.setObjectName("ActivityBar")

        layout = QVBoxLayout(bar)
        layout.setContentsMargins(4, 8, 4, 8)
        layout.setSpacing(4)


        # ── Кнопки режимов ──────────────────────────────────────────────
        self._ab_editor_btn = self._make_activity_button("📝", "Текстовый редактор", checked=True)
        self._ab_editor_btn.clicked.connect(lambda: self._on_activity_click("editor"))
        layout.addWidget(self._ab_editor_btn)

        # Кнопка Canvas добавляется только если legacy включён
        _canvas_legacy_on = self.main_window.settings.get('canvas_legacy_enabled', False)
        if _canvas_legacy_on:
            self._ab_canvas_btn = self._make_activity_button("🎨", "Бесконечный Холст")
            self._ab_canvas_btn.clicked.connect(lambda: self._on_activity_click("canvas"))
            layout.addWidget(self._ab_canvas_btn)
        else:
            self._ab_canvas_btn = None

        layout.addStretch()  # толкает заметки и настройки вниз
        # ── Кнопка для быстрых заметок (плавающее окно) ───────────────
        try:
            from src.gui.dialogs.floating_notes import NotesActivityButton
            notes_folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'notes')
            self._notes_btn = NotesActivityButton(self.main_window, notes_folder)
            # Применяем стиль активити-кнопки
            self._notes_btn.setProperty("activityBtn", True)
            layout.addWidget(self._notes_btn)
            self.main_window._notes_btn = self._notes_btn
        except Exception as e:
            print(f"⚠ Floating notes button not available: {e}")

        # ── Кнопка настроек — всегда внизу ───────────────────────────────
        self._ab_settings_btn = self._make_activity_button("⚙️", "Настройки")
        self._ab_settings_btn.clicked.connect(lambda: self._on_activity_click("settings"))
        layout.addWidget(self._ab_settings_btn)

        # ── Стиль панели (тонкая полоса, почти невидимая) ───────────────
        bar.setStyleSheet("""
            QWidget#ActivityBar {
                background: transparent;
                border-right: 1px solid rgba(127, 127, 127, 0.20);
            }
            QPushButton[activityBtn="true"] {
                background: transparent;
                border: none;
                border-radius: 6px;
                font-size: 16px;
                padding: 0px;
                min-width:  32px;
                max-width:  32px;
                min-height: 32px;
                max-height: 32px;
                color: inherit;
                opacity: 0.55;
            }
            QPushButton[activityBtn="true"]:hover {
                background: rgba(127, 127, 127, 0.15);
                opacity: 1.0;
            }
            QPushButton[activityBtn="true"]:checked {
                background: rgba(0, 122, 204, 0.20);
                border-left: 2px solid #007acc;
                border-radius: 0px 6px 6px 0px;
                opacity: 1.0;
            }
        """)

        return bar

    def _make_activity_button(self, icon_text: str, tooltip: str, *, checked: bool = False) -> QPushButton:
        """Вспомогательный метод: создаёт одну кнопку для activity bar."""
        btn = QPushButton(icon_text)
        btn.setCheckable(True)
        btn.setChecked(checked)
        btn.setToolTip(tooltip)
        btn.setProperty("activityBtn", True)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        return btn

    def _on_activity_click(self, mode: str):
        """Переключение режима: редактор ↔ холст."""
        mw = self.main_window
        stack = getattr(mw, '_right_stack', None)

        if mode == "editor":
            self._ab_editor_btn.setChecked(True)
            if self._ab_canvas_btn:
                self._ab_canvas_btn.setChecked(False)
            if stack:
                stack.setCurrentIndex(0)
            # Показываем тулбар
            toolbar_widget = self.outer_splitter.widget(0)
            if toolbar_widget:
                toolbar_widget.show()
            # Показываем статус бар и дерево файлов
            self.status_bottom.show()
            if hasattr(mw, 'file_panel'):
                mw.file_panel.show()
            # Восстанавливаем двойной клик по файлам для редактора
            if hasattr(mw, 'file_panel'):
                mw.file_panel.file_tree.itemDoubleClicked.disconnect()
                mw.file_panel.file_tree.itemDoubleClicked.connect(
                    mw.file_panel.handle_tree_click)
            # Сохраняем режим
            if hasattr(mw, 'settings'):
                mw.settings['app_mode'] = 'editor'
                if hasattr(mw, 'save_settings'):
                    mw.save_settings()

        elif mode == "canvas":
            # Легаси-проверка: если флаг не включён, canvas полностью заморожен
            if not getattr(mw, '_canvas_legacy_enabled', False):
                if hasattr(mw, 'status') and mw.status:
                    mw.status.showMessage(
                        "🎨 Canvas отключён (устаревший режим). Включите в ⚙️ Настройках.", 4000
                    )
                if self._ab_canvas_btn:
                    self._ab_canvas_btn.setChecked(False)
                return
            if not getattr(mw, '_canvas_available', False):
                if hasattr(mw, 'status') and mw.status:
                    mw.status.showMessage("⚠ Canvas модуль недоступен", 3000)
                if self._ab_canvas_btn:
                    self._ab_canvas_btn.setChecked(False)
                self._ab_editor_btn.setChecked(True)
                return
            if self._ab_canvas_btn:
                self._ab_canvas_btn.setChecked(True)
            self._ab_editor_btn.setChecked(False)
            if stack:
                stack.setCurrentIndex(1)
            # Скрываем тулбар — он не актуален для холста
            toolbar_widget = self.outer_splitter.widget(0)
            if toolbar_widget:
                toolbar_widget.hide()
            # Скрываем статус бар — он не актуален для холста
            self.status_bottom.hide()
            # Перехватываем двойной клик: открывать только .json в холсте
            if hasattr(mw, 'file_panel'):
                mw.file_panel.file_tree.itemDoubleClicked.disconnect()
                mw.file_panel.file_tree.itemDoubleClicked.connect(
                    self._canvas_tree_click)
            # Применяем текущую тему к холсту
            self._sync_canvas_theme()
            # Сохраняем режим
            if hasattr(mw, 'settings'):
                mw.settings['app_mode'] = 'canvas'
                if hasattr(mw, 'save_settings'):
                    mw.save_settings()
            if hasattr(mw, 'file_panel'):
                mw.file_panel.show()

        elif mode == "settings":
            # Повторный клик — возврат в предыдущий режим
            if self._ab_settings_btn.isChecked() and stack and stack.currentIndex() == 2:
                prev = getattr(mw, '_prev_app_mode', 'editor')
                self._ab_settings_btn.setChecked(False)
                self._on_activity_click(prev)
                return
            # Запоминаем текущий режим
            mw._prev_app_mode = getattr(mw, 'settings', {}).get('app_mode', 'editor')
            self._ab_settings_btn.setChecked(True)
            self._ab_editor_btn.setChecked(False)
            if self._ab_canvas_btn:
                self._ab_canvas_btn.setChecked(False)
            # Лениво создаём панель настроек
            if isinstance(self._settings_panel_placeholder, QWidget) and \
                    not getattr(self, '_settings_panel_built', False):
                self._build_settings_panel()
            if stack:
                stack.setCurrentIndex(2)
            # Скрываем тулбар, статусбар и дерево файлов
            toolbar_widget = self.outer_splitter.widget(0)
            if toolbar_widget:
                toolbar_widget.hide()
            self.status_bottom.hide()
            if hasattr(mw, 'file_panel'):
                mw.file_panel.hide()

    def _build_settings_panel(self):
        """Лениво строит панель настроек и подменяет placeholder в _right_stack."""
        try:
            from src.core.settings import SettingsDialog
            panel = SettingsDialog(self.main_window, embedded=True)
        except Exception:
            # Fallback — простая заглушка
            panel = QWidget()
            lbl = QLabel("⚙️  Панель настроек\n\nФайл modules/settings.py не найден")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setStyleSheet("color: #888; font-size: 16px;")
            QVBoxLayout(panel).addWidget(lbl)

        stack = self.main_window._right_stack
        # Заменяем placeholder на настоящую панель
        stack.removeWidget(self._settings_panel_placeholder)
        self._settings_panel_placeholder.deleteLater()
        stack.insertWidget(2, panel)
        self._settings_panel_placeholder = panel
        self._settings_panel_built = True

    def _canvas_tree_click(self, item, column):
        """Обработчик двойного клика в режиме холста — только .json."""
        path = item.data(0, Qt.ItemDataRole.UserRole)
        if not path or not os.path.isfile(path):
            return
        if not path.endswith('.json'):
            mw = self.main_window
            if hasattr(mw, 'status') and mw.status:
                mw.status.showMessage("🎨 В режиме холста открываются только .json файлы", 3000)
            return
        canvas = getattr(self.main_window, 'canvas_widget', None)
        if canvas:
            canvas.open_file(path)

    def _sync_canvas_theme(self):
        """Передаёт текущую тему в холст."""
        mw = self.main_window
        canvas = getattr(mw, 'canvas_widget', None)
        if not canvas:
            return
        theme_name = getattr(mw, 'current_theme', 'dark')
        try:
            from src.gui.themes import THEMES
            canvas.apply_theme(theme_name, THEMES)
        except Exception:
            pass

    # === FALLBACK ИНТЕРФЕЙС ===
    
    def _create_simple_toolbar(self, layout):
        """Создает простую панель инструментов если Ribbon недоступен"""
        toolbar = QToolBar("Инструменты")
        toolbar.setMovable(False)
        
        toolbar.addAction("📄 Новый", self.main_window.new_tab)
        toolbar.addAction("📂 Открыть", self.main_window.open_file)
        toolbar.addAction("💾 Сохранить", self.main_window.save_file)
        toolbar.addSeparator()
        toolbar.addAction("⚙️ Настройки", self.main_window.show_settings)
        
        layout.addWidget(toolbar)
        
    # === СОВМЕСТИМОСТЬ ===
    
    def create_ribbon(self, container):
        """Заглушка для обратной совместимости"""
        pass
        
    def create_menu(self):
        """Заглушка для обратной совместимости"""
        pass
        
    def update_ribbon_indicators(self):
        """Обновление индикаторов в Ribbon"""
        # Здесь можно добавить логику обновления состояния кнопок
        # Например, отключение/включение кнопок в зависимости от контекста
        pass

    def _on_tab_changed_update_backlinks(self, index):
        """Обновляет мини-панель обратных ссылок и центрирует курсор при смене вкладки"""
        if not RIBBON_AVAILABLE or not hasattr(self, 'ribbon'):
            return
        try:
            tab = self.main_window.tabs.widget(index)
            if tab is None:
                self.ribbon.update_backlinks_info(None)
                return
                
            # Пробуем найти backlink node для текущего файла
            file_path = getattr(tab, 'file_path', None)
            if file_path is None:
                self.ribbon.update_backlinks_info(None)
                return
                
            mw = self.main_window
            db = getattr(mw, 'backlink_db', None)
            if db is None:
                self.ribbon.update_backlinks_info(None)
                return
                
            import os
            file_name = os.path.splitext(os.path.basename(file_path))[0]
            node = db.nodes.get(file_name)
            self.ribbon.update_backlinks_info(node)
            
        except Exception as e:
            print(f"⚠ backlinks panel update error: {e}")
            self.ribbon.update_backlinks_info(None)

    def refresh_backlinks_panel(self):
        """
        Вызывается из main_window после перестройки backlink_db,
        чтобы обновить мини-панель для текущей вкладки.
        """
        if hasattr(self.main_window, 'tabs'):
            self._on_tab_changed_update_backlinks(
                self.main_window.tabs.currentIndex()
            )

    def _refresh_backlinks_for_current_tab(self):
        """
        Инкрементально пересканирует текущий файл и обновляет мини-панель.
        Вызывается при нажатии кнопки 🔄 в BacklinksInfoPanel.
        """
        try:
            mw = self.main_window
            db = getattr(mw, 'backlink_db', None)
            if db is None:
                return
            tab = mw.tabs.currentWidget()
            if tab is None:
                return
            file_path = getattr(tab, 'file_path', None)
            if file_path:
                # Инкрементальное обновление только текущего файла
                db.scan_directory(only_file=file_path)
            else:
                # Нет файла — просто перечитываем из уже готовой db
                pass
            self.refresh_backlinks_panel()
        except Exception as e:
            print(f"⚠ refresh backlinks error: {e}")
            self.refresh_backlinks_panel()