"""
modules/multi_panel.py — v4
Split-view + tear-off + preview sync + session persistence + backlinks sync.

Что нового в v4 (GUI overhaul)
────────────────────────────────
• _active_panel_style: 3px top accent + прозрачная боковая рамка + едва заметный tint
• _inactive_panel_style: тонкая dim-рамка — панели всегда визуально разделены
• _splitter_style: ручки сплиттера окрашиваются акцентом с hover-эффектом
• _CLOSE_PANEL_BTN_STYLE: ✕ с pressed-состоянием, softer цвета
• _menu_style: увеличенный padding, border-radius 6px, строчные отступы
• Контекстное меню: стрелочные иконки ↔ ↕ ⧉ →
• Сплиттеры перекрашиваются при apply_theme
• _hex_to_rgb / _rgba — хелперы для rgba в QSS без ручных вычислений
"""
from __future__ import annotations
import os
import logging
import weakref
from typing import Optional, Callable
from PyQt6.QtCore import Qt, QPoint, QTimer, QEvent, pyqtSignal
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import (
    QApplication, QTabWidget, QTabBar, QWidget, QSplitter,
    QMainWindow, QVBoxLayout, QPushButton, QMenu,
)

_DETACH_THRESHOLD_Y = 40

# ── Акцентные цвета для подсветки активной панели ─────────────────────────────
# Импортируем из themes.py чтобы не дублировать. Если themes недоступен —
# используем встроенный fallback-словарь.
try:
    from gui_modules.themes import PANEL_ACTIVE_COLORS  # type: ignore[import]
except (ImportError, AttributeError):
    PANEL_ACTIVE_COLORS: dict[str, str] = {
        "dark":           "#007acc",
        "light":          "#0078d4",
        "blue":           "#0056b3",
        "green":          "#228b22",
        "high_contrast":  "#f2cc60",
        "absolute_white": "#0078d4",
        "absolute_black": "#58a6ff",
        "github_light":   "#0969da",
        "github_dark":    "#58a6ff",
        "sepia":          "#8b6914",
        "nordic":         "#88c0d0",
        "pink":           "#e91e8c",
        "toxic":          "#cc00ff",
        "chaos":          "#ff0055",
        "cosmic":         "#9b4dff",
        "chaos_ultra":    "#ff0000",
    }

_DEFAULT_ACCENT = "#007acc"

# Тёмные темы — для выбора стиля контекстного меню
_DARK_THEMES: frozenset[str] = frozenset({
    "dark", "absolute_black", "high_contrast",
    "github_dark", "nordic", "toxic", "chaos", "cosmic", "chaos_ultra",
})


# ══════════════════════════════════════════════════════════════════════════════
# Цветовые хелперы
# ══════════════════════════════════════════════════════════════════════════════

def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    """#rrggbb → (r, g, b). Принимает 3- и 6-символьные hex."""
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _rgba(hex_color: str, alpha: float) -> str:
    """Возвращает строку rgba(r,g,b,α) для использования в QSS."""
    r, g, b = _hex_to_rgb(hex_color)
    return f"rgba({r},{g},{b},{alpha:.2f})"


# ══════════════════════════════════════════════════════════════════════════════
# Генераторы стилей
# ══════════════════════════════════════════════════════════════════════════════

def _active_panel_style(color: str) -> str:
    """
    QSS активной панели.

    ВАЖНО: 3px top-border намеренно НЕ ставится здесь — setDocumentMode(True)
    в PanelTabWidget убирает рамку QTabWidget::pane, поэтому border-top на pane
    никогда не отображается. Вместо этого используется _accent_line (QWidget
    поверх таб-бара). Здесь оставляем только едва заметный tint-фон.
    """
    tint = _rgba(color, 0.05)
    side = _rgba(color, 0.35)
    return (
        f"QTabWidget::pane {{"
        f"  border-left: 1px solid {side};"
        f"  border-right: 1px solid {side};"
        f"  border-bottom: 1px solid {side};"
        f"  background: {tint};"
        f"}}"
    )


def _inactive_panel_style(color: str) -> str:
    """QSS неактивной панели — тонкая dim-рамка для визуального разделения."""
    dim = _rgba(color, 0.18)
    return f"QTabWidget::pane {{ border: 1px solid {dim}; }}"


def _splitter_style(color: str) -> str:
    """
    Стиль ручки сплиттера для конкретного QSplitter-виджета.

    Обычное состояние — едва заметный цвет, hover — яркий акцент.
    Ширина/высота 5px для удобного захвата мышью.
    """
    dim    = _rgba(color, 0.18)
    bright = _rgba(color, 0.65)
    return (
        f"QSplitter::handle {{ background: {dim}; }}"
        f"QSplitter::handle:hover {{ background: {bright}; }}"
        f"QSplitter::handle:horizontal {{ width: 5px; border-radius: 2px; }}"
        f"QSplitter::handle:vertical {{ height: 5px; border-radius: 2px; }}"
    )


def _menu_style(dark: bool = True) -> str:
    """QSS контекстного меню — тёмный или светлый вариант."""
    if dark:
        return (
            "QMenu {"
            "  background: #252526;"
            "  color: #cccccc;"
            "  border: 1px solid #454545;"
            "  border-radius: 6px;"
            "  padding: 5px 2px;"
            "}"
            "QMenu::item {"
            "  padding: 6px 26px 6px 14px;"
            "  border-radius: 4px;"
            "  margin: 1px 4px;"
            "  font-size: 12px;"
            "}"
            "QMenu::item:selected {"
            "  background: #094771;"
            "  color: #ffffff;"
            "}"
            "QMenu::separator {"
            "  height: 1px;"
            "  background: #454545;"
            "  margin: 4px 10px;"
            "}"
        )
    return (
        "QMenu {"
        "  background: #f8f8f8;"
        "  color: #1a1a1a;"
        "  border: 1px solid #d0d0d0;"
        "  border-radius: 6px;"
        "  padding: 5px 2px;"
        "}"
        "QMenu::item {"
        "  padding: 6px 26px 6px 14px;"
        "  border-radius: 4px;"
        "  margin: 1px 4px;"
        "  font-size: 12px;"
        "}"
        "QMenu::item:selected {"
        "  background: #0078d4;"
        "  color: #ffffff;"
        "}"
        "QMenu::separator {"
        "  height: 1px;"
        "  background: #d8d8d8;"
        "  margin: 4px 10px;"
        "}"
    )


_CLOSE_PANEL_BTN_STYLE = (
    "QPushButton {"
    "  background: transparent;"
    "  color: #888;"
    "  border: 1px solid transparent;"
    "  font-size: 11px;"
    "  font-weight: bold;"
    "  border-radius: 4px;"
    "}"
    "QPushButton:hover {"
    "  background: #c0392b;"
    "  color: white;"
    "  border-color: #a93226;"
    "}"
    "QPushButton:pressed {"
    "  background: #922b21;"
    "  color: white;"
    "}"
)


# ══════════════════════════════════════════════════════════════════════════════
# TearOffTabBar
# ══════════════════════════════════════════════════════════════════════════════

class TearOffTabBar(QTabBar):
    tab_tearoff_requested = pyqtSignal(int, QPoint)

    def __init__(self, parent):
        super().__init__(parent)
        self.setMovable(True)
        self.setExpanding(False)
        self._drag_idx    = -1
        self._drag_origin = QPoint()
        self._dragging    = False

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._drag_idx    = self.tabAt(e.pos())
            self._drag_origin = e.pos()
            self._dragging    = False
            # Активируем родительскую панель при любом клике по таббару
            parent = self.parent()
            if isinstance(parent, PanelTabWidget):
                parent.split_panel.set_active_panel(parent)
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        if (
            e.buttons() & Qt.MouseButton.LeftButton
            and self._drag_idx >= 0
            and not self._dragging
        ):
            if (e.pos() - self._drag_origin).manhattanLength() > QApplication.startDragDistance():
                if e.pos().y() > self.height() + _DETACH_THRESHOLD_Y:
                    self._dragging = True
                    idx  = self._drag_idx
                    pos  = self.mapToGlobal(e.pos())
                    self._drag_idx = -1
                    QTimer.singleShot(0, lambda: self.tab_tearoff_requested.emit(idx, pos))
                    return
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):
        self._drag_idx = -1
        self._dragging = False
        super().mouseReleaseEvent(e)

    def contextMenuEvent(self, e):
        idx = self.tabAt(e.pos())
        if idx < 0:
            return
        tw: PanelTabWidget = self.parent()  # type: ignore[assignment]
        sp: SplitEditorPanel = tw.split_panel
        dark = sp._current_theme in _DARK_THEMES
        menu = QMenu(self)
        menu.setStyleSheet(_menu_style(dark))

        # ── Разделить (вкладка переносится + создаётся новый таб) ─────────────
        ar = QAction("↔  Разделить вправо", self)
        ad = QAction("↕  Разделить вниз",   self)
        ar.triggered.connect(lambda: sp.split_right(tw, idx))
        ad.triggered.connect(lambda: sp.split_down(tw, idx))
        menu.addAction(ar)
        menu.addAction(ad)
        menu.addSeparator()

        # ── Создать пустую панель (вкладка остаётся, новая панель — пустая) ───
        sub_empty = menu.addMenu("⬜  Создать пустую панель")
        sub_empty.setStyleSheet(_menu_style(dark))
        for label, direction in [
            ("← Слева",  "left"),
            ("→ Справа", "right"),
            ("↑ Сверху", "up"),
            ("↓ Снизу",  "down"),
        ]:
            a = QAction(label, self)
            a.triggered.connect(lambda _=False, d=direction: sp.split_empty(tw, d))
            sub_empty.addAction(a)

        menu.addSeparator()

        adet = QAction("⧉  Открыть в отдельном окне", self)
        adet.triggered.connect(lambda: sp.detach_tab(tw, idx, self.mapToGlobal(e.pos())))
        menu.addAction(adet)

        others = [p for p in sp.all_panels() if p is not tw]
        if others:
            menu.addSeparator()
            sub = menu.addMenu("→  Переместить в панель")
            sub.setStyleSheet(_menu_style(dark))
            for i, panel in enumerate(others, 1):
                a = QAction(f"  Панель {i}", self)
                a.triggered.connect(lambda _=False, p=panel: sp.move_tab(tw, idx, p))
                sub.addAction(a)

        menu.exec(self.mapToGlobal(e.pos()))


# ══════════════════════════════════════════════════════════════════════════════
# PanelTabWidget
# ══════════════════════════════════════════════════════════════════════════════

class PanelTabWidget(QTabWidget):
    focus_gained = pyqtSignal(object)

    _ACCENT_HEIGHT = 3  # px — высота цветной полосы сверху

    def __init__(self, split_panel: "SplitEditorPanel", main_window=None):
        super().__init__()
        self.split_panel = split_panel
        self.main_window = main_window
        self._bar = TearOffTabBar(self)
        self.setTabBar(self._bar)
        self._bar.tab_tearoff_requested.connect(self._on_tearoff)
        self.setTabsClosable(True)
        self.setDocumentMode(True)
        self.setUsesScrollButtons(True)
        self.setMovable(True)

        # ── Акцентная полоса (3px сверху, поверх таб-бара) ───────────────────
        # setDocumentMode(True) убирает рамку QTabWidget::pane, поэтому
        # border-top через QSS не работает. Используем отдельный QWidget.
        self._accent_line = QWidget(self)
        self._accent_line.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._accent_line.setFixedHeight(self._ACCENT_HEIGHT)
        self._accent_line.hide()
        # ─────────────────────────────────────────────────────────────────────

        self._close_btn = QPushButton("✕")
        self._close_btn.setFixedSize(22, 22)
        self._close_btn.setToolTip("Закрыть эту панель")
        self._close_btn.setStyleSheet(_CLOSE_PANEL_BTN_STYLE)
        self._close_btn.clicked.connect(lambda: split_panel.close_panel(self))
        # Corner widget НЕ ставим сразу: Qt резервирует под него место даже при
        # hide(), что создаёт пустой артефакт в углу таб-бара.
        # Кнопка добавляется/убирается динамически через show_close_button().

        self.currentChanged.connect(lambda _: split_panel.set_active_panel(self))

    def resizeEvent(self, event):
        """Держим акцентную полосу растянутой на всю ширину."""
        super().resizeEvent(event)
        self._accent_line.setGeometry(0, 0, self.width(), self._ACCENT_HEIGHT)
        self._accent_line.raise_()

    def show_accent(self, color: str):
        """Показывает цветную полосу (активная панель)."""
        self._accent_line.setStyleSheet(f"background: {color};")
        self._accent_line.setGeometry(0, 0, self.width(), self._ACCENT_HEIGHT)
        self._accent_line.show()
        self._accent_line.raise_()

    def hide_accent(self):
        """Скрывает цветную полосу (неактивная панель)."""
        self._accent_line.hide()

    # ── Реактивная активация панели при вводе текста ──────────────────────────

    def tabInserted(self, index: int):
        """Устанавливаем фильтр только на корневой виджет вкладки.

        Ранее фильтр ставился на всех потомков (O(n) при каждом tabInserted)
        и никогда не снимался. Теперь достаточно корня: FocusIn всплывает
        вверх по иерархии, и панель активируется при первом клике/вводе.
        """
        super().tabInserted(index)
        w = self.widget(index)
        if w:
            w.installEventFilter(self)

    def eventFilter(self, obj, event):
        """Активируем панель когда фокус входит в её корневой виджет.

        FocusIn на корне достаточно: он срабатывает при клике мышью,
        Tab-навигации и программном setFocus() — без перебора потомков.
        """
        if event.type() == QEvent.Type.FocusIn:
            if self.split_panel._active is not self:
                self.split_panel.set_active_panel(self)
        return super().eventFilter(obj, event)

    # ── Прочее ───────────────────────────────────────────────────────────────

    def mousePressEvent(self, e):
        super().mousePressEvent(e)
        self.split_panel.set_active_panel(self)

    def focusInEvent(self, e):
        super().focusInEvent(e)
        self.focus_gained.emit(self)

    def show_close_button(self, show: bool):
        if show:
            self.setCornerWidget(self._close_btn, Qt.Corner.TopRightCorner)
            self._close_btn.show()
        else:
            # Убираем corner widget полностью — иначе Qt оставляет
            # пустое зарезервированное место, которое выглядит как артефакт.
            self.setCornerWidget(None, Qt.Corner.TopRightCorner)
            self._close_btn.hide()

    def _on_tearoff(self, idx: int, pos: QPoint):
        self.split_panel.detach_tab(self, idx, pos)

    def current_file_path(self) -> Optional[str]:
        tab = self.currentWidget()
        return getattr(tab, "file_path", None) if tab else None


# ══════════════════════════════════════════════════════════════════════════════
# DetachedEditorWindow
# ══════════════════════════════════════════════════════════════════════════════

class DetachedEditorWindow(QMainWindow):
    """
    Немодальное окно редактора (tear-off).

    Все открытые окна регистрируются в _all_windows.
    При смене темы главное окно вызывает:
        DetachedEditorWindow.apply_theme_to_all(theme_name, qss)
    """

    # WeakSet автоматически удаляет мёртвые Qt-объекты — не нужно ловить RuntimeError
    # и вручную чистить список при каждом вызове apply_theme_to_all.
    _all_windows: weakref.WeakSet["DetachedEditorWindow"] = weakref.WeakSet()

    def __init__(self, main_window=None):
        super().__init__()
        self.main_window = main_window
        self.setWindowTitle("MD Editor — окно")
        self.resize(800, 600)

        self.split_panel = SplitEditorPanel(main_window, detached=True)
        self.setCentralWidget(self.split_panel)
        self.tabs = self.split_panel.active_tabs
        self.split_panel.active_panel_changed.connect(
            lambda tw: setattr(self, "tabs", tw)
        )

        DetachedEditorWindow._all_windows.add(self)

        if main_window:
            theme = getattr(main_window, "current_theme", "dark")
            self._apply_theme(theme)

    def closeEvent(self, event):
        # WeakSet сам уберёт ссылку после удаления объекта;
        # явный discard нужен, чтобы окно сразу пропало из набора.
        DetachedEditorWindow._all_windows.discard(self)
        super().closeEvent(event)

    # ── Применение темы ───────────────────────────────────────────────────────

    def _apply_theme(self, theme_name: str):
        """Применяет тему к окну и его SplitEditorPanel."""
        try:
            from gui_modules.themes import THEMES
            qss = THEMES.get(theme_name, "")
            if self.main_window:
                custom = getattr(self.main_window, "settings", {}).get("custom_css", "")
                if custom:
                    qss += custom
        except ImportError:
            qss = ""
        self.setStyleSheet(qss)
        self.split_panel.apply_theme(theme_name)

    @classmethod
    def apply_theme_to_all(cls, theme_name: str, qss: str = ""):
        """
        Вызывается из main.apply_theme() для синхронизации всех окон.

        Пример использования в main.py::

            from multi_panel import DetachedEditorWindow
            DetachedEditorWindow.apply_theme_to_all(self.current_theme, qss)
        """
        # WeakSet уже не содержит мёртвых объектов — try/except для надёжности
        for win in list(cls._all_windows):
            try:
                win._apply_theme(theme_name)
            except RuntimeError:
                # Объект уже уничтожен Qt — WeakSet уберёт его сам
                pass

    # ── Добавление вкладок ────────────────────────────────────────────────────

    def add_tab(self, widget: QWidget, title: str):
        idx = self.tabs.addTab(widget, title)
        self.tabs.setCurrentIndex(idx)

    @staticmethod
    def create_with_tab(
        widget: QWidget,
        title: str,
        pos: QPoint,
        main_window=None,
    ) -> "DetachedEditorWindow":
        win = DetachedEditorWindow(main_window)
        win.add_tab(widget, title)
        win.move(pos - QPoint(50, 20))
        win.show()
        win.activateWindow()
        return win


# ══════════════════════════════════════════════════════════════════════════════
# SplitEditorPanel
# ══════════════════════════════════════════════════════════════════════════════

class SplitEditorPanel(QWidget):
    """
    Главный контейнер панелей.

    Сигналы
    -------
    active_panel_changed(PanelTabWidget)
    active_file_changed(str)   — путь к файлу активной вкладки | ""
    tabCloseRequested(int)     — проброс от активной панели
    currentChanged(int)        — проброс от активной панели

    Тема
    ----
    apply_theme(theme_name)    — обновить подсветку активной панели

    Session persistence
    -------------------
    save_layout()              → dict
    restore_layout(data, tab_factory)
    """

    active_panel_changed = pyqtSignal(object)
    active_file_changed  = pyqtSignal(str)
    tabCloseRequested    = pyqtSignal(int)
    currentChanged       = pyqtSignal(int)

    def __init__(self, main_window=None, detached: bool = False):
        super().__init__()
        self.main_window   = main_window
        self._detached     = detached
        self._panels: list[PanelTabWidget]     = []
        self._active: Optional[PanelTabWidget] = None
        self._current_theme: str = (
            getattr(main_window, "current_theme", "dark") if main_window else "dark"
        )

        self._root = QSplitter(Qt.Orientation.Horizontal)
        self._root.setChildrenCollapsible(False)
        lo = QVBoxLayout(self)
        lo.setContentsMargins(0, 0, 0, 0)
        lo.addWidget(self._root)

        # Стилизуем корневой сплиттер сразу
        self._apply_splitter_style(self._root)

        first = self._make_panel()
        self._root.addWidget(first)
        self.set_active_panel(first)

    # ── Публичные свойства ────────────────────────────────────────────────────

    @property
    def active_tabs(self) -> Optional[PanelTabWidget]:
        return self._active

    def all_panels(self) -> list[PanelTabWidget]:
        return list(self._panels)

    # ── Стилизация сплиттеров ─────────────────────────────────────────────────

    def _apply_splitter_style(self, sp: QSplitter):
        """Применяет текущий акцентный стиль к конкретному QSplitter."""
        color = PANEL_ACTIVE_COLORS.get(self._current_theme, _DEFAULT_ACCENT)
        sp.setStyleSheet(_splitter_style(color))

    def _walk_splitters(self, node: QWidget):
        """Рекурсивно обходит дерево и стилизует все QSplitter-ы."""
        if isinstance(node, QSplitter):
            self._apply_splitter_style(node)
            for i in range(node.count()):
                self._walk_splitters(node.widget(i))

    # ── Тема ──────────────────────────────────────────────────────────────────

    def apply_theme(self, theme_name: str):
        """
        Синхронизирует подсветку панелей и сплиттеров с новой темой.
        Вызывается из main.apply_theme() и DetachedEditorWindow._apply_theme().
        """
        self._current_theme = theme_name
        color = PANEL_ACTIVE_COLORS.get(theme_name, _DEFAULT_ACCENT)

        for p in self._panels:
            if p is self._active:
                p.setStyleSheet(_active_panel_style(color))
                p.show_accent(color)
            else:
                p.setStyleSheet(_inactive_panel_style(color))
                p.hide_accent()

        # Перекрашиваем все сплиттеры
        self._walk_splitters(self._root)

    # ── Создание панелей ──────────────────────────────────────────────────────

    def _make_panel(self) -> PanelTabWidget:
        p = PanelTabWidget(self, self.main_window)
        p.tabCloseRequested.connect(lambda idx, pp=p: self._prx_close(pp, idx))
        p.currentChanged.connect(   lambda idx, pp=p: self._prx_current(pp, idx))
        p.focus_gained.connect(self.set_active_panel)
        self._panels.append(p)

        # Новая панель — неактивная по умолчанию, акцентная полоса скрыта
        color = PANEL_ACTIVE_COLORS.get(self._current_theme, _DEFAULT_ACCENT)
        p.setStyleSheet(_inactive_panel_style(color))
        p.hide_accent()

        self._refresh_x_btns()
        return p

    def _prx_close(self, panel: PanelTabWidget, idx: int):
        if panel is self._active:
            self.tabCloseRequested.emit(idx)

    def _prx_current(self, panel: PanelTabWidget, idx: int):
        if panel is self._active:
            self.currentChanged.emit(idx)
            self._fire_file(panel)

    # ── Активная панель ───────────────────────────────────────────────────────

    def set_active_panel(self, panel: PanelTabWidget):
        if panel is self._active:
            return
        color = PANEL_ACTIVE_COLORS.get(self._current_theme, _DEFAULT_ACCENT)

        if self._active:
            self._active.setStyleSheet(_inactive_panel_style(color))
            self._active.hide_accent()

        self._active = panel
        panel.setStyleSheet(_active_panel_style(color))
        panel.show_accent(color)

        self.active_panel_changed.emit(panel)
        if self.main_window and not self._detached:
            self.main_window.tabs = panel
        self._fire_file(panel)

    def _fire_file(self, panel: PanelTabWidget):
        self.active_file_changed.emit(panel.current_file_path() or "")

    # ── Split ─────────────────────────────────────────────────────────────────

    def split_right(self, src: PanelTabWidget, idx: int):
        self._split(src, idx, Qt.Orientation.Horizontal, add_new_tab=True)

    def split_down(self, src: PanelTabWidget, idx: int):
        self._split(src, idx, Qt.Orientation.Vertical, add_new_tab=True)

    def _split(self, src: PanelTabWidget, idx: int, orient: Qt.Orientation, add_new_tab: bool = False):
        widget = src.widget(idx)
        title  = src.tabText(idx)
        if not widget:
            return
        parent = self._find_sp(src) or self._root
        pos    = parent.indexOf(src)
        if parent.orientation() == orient:
            new = self._make_panel()
            src.removeTab(idx)
            new.addTab(widget, title)
            parent.insertWidget(pos + 1, new)
            self._eq(parent)
            # Обновляем стиль уже существующего сплиттера
            self._apply_splitter_style(parent)
        else:
            sp2 = QSplitter(orient)
            sp2.setChildrenCollapsible(False)
            src.setParent(None)           # type: ignore[arg-type]
            sp2.addWidget(src)
            new = self._make_panel()
            src.removeTab(idx)
            new.addTab(widget, title)
            sp2.addWidget(new)
            parent.insertWidget(pos, sp2)
            self._eq(sp2)
            # Стилизуем новый сплиттер
            self._apply_splitter_style(sp2)
        self.set_active_panel(new)
        new.setCurrentIndex(0)
        # Создаём «Новый таб» в ИСХОДНОЙ панели только если она опустела после переноса.
        # Если вкладки остались — не трогаем src.
        if add_new_tab and src.count() == 0 and self.main_window and not self._detached:
            if hasattr(self.main_window, "new_tab"):
                self._set_active_for_factory(src)
                self.main_window.new_tab()
                self.set_active_panel(new)

    def split_empty(self, src: PanelTabWidget, direction: str):
        """
        Создаёт пустую панель в указанном направлении (left/right/up/down).
        Существующая панель остаётся на противоположной стороне.
        В новую панель добавляется «Новый таб».
        """
        orient       = Qt.Orientation.Horizontal if direction in ("left", "right") else Qt.Orientation.Vertical
        insert_before = direction in ("left", "up")

        parent = self._find_sp(src) or self._root
        pos    = parent.indexOf(src)
        new    = self._make_panel()

        if parent.orientation() == orient:
            if insert_before:
                parent.insertWidget(pos, new)
            else:
                parent.insertWidget(pos + 1, new)
            self._eq(parent)
            self._apply_splitter_style(parent)
        else:
            sp2 = QSplitter(orient)
            sp2.setChildrenCollapsible(False)
            src.setParent(None)           # type: ignore[arg-type]
            if insert_before:
                sp2.addWidget(new)
                sp2.addWidget(src)
            else:
                sp2.addWidget(src)
                sp2.addWidget(new)
            parent.insertWidget(pos, sp2)
            self._eq(sp2)
            self._apply_splitter_style(sp2)

        self.set_active_panel(new)
        if self.main_window and not self._detached and hasattr(self.main_window, "new_tab"):
            self.main_window.new_tab()
        return new

    def _find_sp(self, panel: PanelTabWidget) -> Optional[QSplitter]:
        return self._walk_sp(self._root, panel)

    def _walk_sp(self, sp: QSplitter, panel: PanelTabWidget) -> Optional[QSplitter]:
        for i in range(sp.count()):
            c = sp.widget(i)
            if c is panel:
                return sp
            if isinstance(c, QSplitter):
                r = self._walk_sp(c, panel)
                if r:
                    return r
        return None

    @staticmethod
    def _eq(sp: QSplitter):
        n = sp.count()
        t = sum(sp.sizes()) or (
            sp.width() if sp.orientation() == Qt.Orientation.Horizontal else sp.height()
        )
        if n and t:
            sp.setSizes([t // n] * n)

    # ── Закрытие панели ───────────────────────────────────────────────────────

    def close_panel(self, panel: PanelTabWidget):
        if len(self._panels) <= 1:
            return
        target = next((p for p in self._panels if p is not panel), None)
        if target is None:
            # Инвариант нарушен — некуда переносить вкладки
            logging.warning("close_panel: не найдена целевая панель, отмена закрытия")
            return
        while panel.count():
            w, t = panel.widget(0), panel.tabText(0)
            panel.removeTab(0)
            target.addTab(w, t)
        self._panels.remove(panel)
        panel.deleteLater()
        self.set_active_panel(target)
        self._refresh_x_btns()
        self._compress(self._root)

    def _compress(self, sp: QSplitter):
        for i in range(sp.count() - 1, -1, -1):
            c = sp.widget(i)
            if isinstance(c, QSplitter):
                self._compress(c)
                if c.count() == 0:
                    c.deleteLater()
                elif c.count() == 1:
                    gc = c.widget(0)
                    gc.setParent(None)           # type: ignore[arg-type]
                    sp.insertWidget(i, gc)
                    c.deleteLater()

    def _refresh_x_btns(self):
        multi = len(self._panels) > 1
        for p in self._panels:
            p.show_close_button(multi)

    # ── Tear-off ──────────────────────────────────────────────────────────────

    def detach_tab(self, src: PanelTabWidget, idx: int, pos: QPoint):
        if src.count() <= 1 and len(self._panels) <= 1 and not self._detached:
            return
        w = src.widget(idx)
        t = src.tabText(idx)
        if not w:
            return
        src.removeTab(idx)
        DetachedEditorWindow.create_with_tab(w, t, pos, self.main_window)
        if src.count() == 0:
            if len(self._panels) > 1:
                self.close_panel(src)
            elif self._detached:
                top = self.window()
                if isinstance(top, DetachedEditorWindow):
                    QTimer.singleShot(0, top.close)

    # ── Перемещение вкладки ───────────────────────────────────────────────────

    def move_tab(self, src: PanelTabWidget, idx: int, dst: PanelTabWidget):
        w = src.widget(idx)
        t = src.tabText(idx)
        if not w:
            return
        src.removeTab(idx)
        dst.setCurrentIndex(dst.addTab(w, t))
        self.set_active_panel(dst)
        if src.count() == 0 and len(self._panels) > 1:
            self.close_panel(src)

    # ══════════════════════════════════════════════════════════════════════════
    # Session persistence
    # ══════════════════════════════════════════════════════════════════════════

    def save_layout(self) -> dict:
        """
        Сериализует раскладку в dict для settings['panel_layout'].

        Формат::

            splitter → { type, orientation:"H"|"V", sizes, children }
            panel    → { type:"panel", tabs:[{path,scroll},...], current }
        """
        return self._ser(self._root)

    def _ser(self, node) -> dict:
        if isinstance(node, QSplitter):
            return {
                "type":        "splitter",
                "orientation": "H" if node.orientation() == Qt.Orientation.Horizontal else "V",
                "sizes":       node.sizes(),
                "children":    [self._ser(node.widget(i)) for i in range(node.count())],
            }
        if isinstance(node, PanelTabWidget):
            tabs = []
            for i in range(node.count()):
                tab    = node.widget(i)
                path   = getattr(tab, "file_path", None)
                scroll = 0
                try:
                    if tab and hasattr(tab, "editor"):
                        scroll = tab.editor.verticalScrollBar().value()
                except Exception:
                    pass
                tabs.append({"path": path, "scroll": scroll})
            return {"type": "panel", "tabs": tabs, "current": node.currentIndex()}
        return {}

    def restore_layout(self, data: Optional[dict], tab_factory: Callable):
        """
        Восстанавливает раскладку из dict (от save_layout).

        tab_factory — callable() → EditorTab  (обычно main_window.new_tab)
        """
        for p in list(self._panels):
            while p.count():
                p.removeTab(0)
        first = self._panels[0] if self._panels else None
        while self._root.count():
            self._root.widget(0).setParent(None)   # type: ignore[arg-type]

        if not data or data.get("type") != "splitter":
            p = first or self._make_panel()
            self._root.addWidget(p)
            self._set_active_for_factory(p)
            tab_factory()
            self.set_active_panel(p)
            return

        try:
            restored = self._deser(data, tab_factory, first)
            self._root.addWidget(restored)
            sizes = data.get("sizes")
            if sizes and isinstance(restored, QSplitter) and len(sizes) == restored.count():
                QTimer.singleShot(60, lambda: restored.setSizes(sizes))
            if not self._panels:
                p = self._make_panel()
                self._root.addWidget(p)
                self._set_active_for_factory(p)
                tab_factory()
            self.set_active_panel(self._panels[0])
            self._refresh_x_btns()
            # После восстановления — перекрашиваем все сплиттеры
            self._walk_splitters(self._root)
        except Exception as ex:
            logging.warning(f"multi_panel restore_layout error: {ex}", exc_info=True)
            p = first or self._make_panel()
            if self._root.count() == 0:
                self._root.addWidget(p)
            self._set_active_for_factory(p)
            tab_factory()
            self.set_active_panel(p)

    def _set_active_for_factory(self, panel: PanelTabWidget):
        """Временно выставляет активную панель перед вызовом tab_factory."""
        self._active = panel
        if self.main_window and not self._detached:
            self.main_window.tabs = panel

    def _deser(self, data: dict, factory: Callable, reuse=None) -> QWidget:
        kind = data.get("type")

        if kind == "splitter":
            orient = (
                Qt.Orientation.Horizontal
                if data.get("orientation", "H") == "H"
                else Qt.Orientation.Vertical
            )
            sp = QSplitter(orient)
            sp.setChildrenCollapsible(False)
            first_child = True
            for cd in data.get("children", []):
                child = self._deser(cd, factory, reuse if first_child else None)
                sp.addWidget(child)
                first_child = False
            sizes = data.get("sizes")
            if sizes and len(sizes) == sp.count():
                QTimer.singleShot(80, lambda s=sp, sz=sizes: s.setSizes(sz))
            # Стилизуем восстановленный сплиттер
            self._apply_splitter_style(sp)
            return sp

        if kind == "panel":
            panel     = reuse if reuse is not None else self._make_panel()
            tabs_data = data.get("tabs", [])
            if not tabs_data:
                self._set_active_for_factory(panel)
                factory()
            else:
                for ti in tabs_data:
                    path, scroll = ti.get("path"), ti.get("scroll", 0)
                    self._set_active_for_factory(panel)
                    tab = factory()
                    if path and os.path.exists(path) and tab:
                        tab.load_file(path)
                        panel.setTabText(panel.indexOf(tab), os.path.basename(path))
                        if scroll:
                            QTimer.singleShot(
                                160,
                                lambda sp=scroll, t=tab: (
                                    t.editor.verticalScrollBar().setValue(sp)
                                    if hasattr(t, "editor") else None
                                ),
                            )
            cur = data.get("current", 0)
            if 0 <= cur < panel.count():
                panel.setCurrentIndex(cur)
            return panel

        # fallback
        p = self._make_panel()
        self._set_active_for_factory(p)
        factory()
        return p