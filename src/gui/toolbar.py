from PyQt6.QtWidgets import *
from PyQt6.QtCore import *
from PyQt6.QtGui import *
import random as _random

def _rc():
    """Случайный hex-цвет"""
    return "#{:06x}".format(_random.randint(0, 0xFFFFFF))


# ─────────────────────────────────────────────────────────────────
# Вспомогательные виджеты
# ─────────────────────────────────────────────────────────────────

class RibbonButton(QPushButton):
    """
    Кнопка риббона: крупный emoji сверху + текст снизу.
    При hover — мягкое свечение + сдвиг вверх на 1px (через CSS).
    """
    def __init__(self, emoji: str, label: str, tooltip: str = "",
                 compact: bool = False, parent=None):
        super().__init__(parent)
        self.emoji = emoji
        self.label = label
        self.compact = compact

        if compact:
            self.setText(f"{emoji}  {label}")
            self.setFixedHeight(26)
        else:
            self.setText(f"{emoji}\n{label}")

        if tooltip:
            self.setToolTip(f"<b>{label}</b><br>{tooltip}")

        self.setSizePolicy(QSizePolicy.Policy.Preferred,
                           QSizePolicy.Policy.Fixed)
        if not compact:
            self.setMinimumWidth(52)
            self.setFixedHeight(56)


class RibbonSeparator(QFrame):
    """Вертикальный разделитель между группами"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.VLine)
        self.setFixedWidth(1)
        self.setSizePolicy(QSizePolicy.Policy.Fixed,
                           QSizePolicy.Policy.Expanding)


class RibbonGroup(QWidget):
    """
    Группа кнопок с подписью снизу.
    Компоновка: кнопки в QHBoxLayout, заголовок — QLabel внизу.
    """
    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.title = title

        outer = QVBoxLayout(self)
        outer.setContentsMargins(4, 4, 4, 2)
        outer.setSpacing(0)

        self.btn_area = QHBoxLayout()
        self.btn_area.setContentsMargins(0, 0, 0, 0)
        self.btn_area.setSpacing(2)
        self.btn_area.setAlignment(Qt.AlignmentFlag.AlignLeft |
                                   Qt.AlignmentFlag.AlignVCenter)

        self.column_widget = QWidget()
        self.column_widget.setLayout(self.btn_area)

        self.title_label = QLabel(title)
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label.setObjectName("groupTitle")

        outer.addWidget(self.column_widget, 1)
        outer.addWidget(self.title_label)

        self.setSizePolicy(QSizePolicy.Policy.Minimum,
                           QSizePolicy.Policy.Expanding)

    def add_button(self, btn: RibbonButton) -> RibbonButton:
        self.btn_area.addWidget(btn)
        return btn

    def add_column(self, *buttons: RibbonButton) -> QWidget:
        """Добавляет вертикальную колонку компактных кнопок"""
        col = QWidget()
        col_layout = QVBoxLayout(col)
        col_layout.setContentsMargins(0, 0, 0, 0)
        col_layout.setSpacing(2)
        for btn in buttons:
            col_layout.addWidget(btn)
        self.btn_area.addWidget(col)
        return col

    def add_separator(self):
        sep = RibbonSeparator()
        sep.setObjectName("groupSep")
        self.btn_area.addWidget(sep)


class CommandSearchPopup(QDialog):
    """Быстрый поиск команд (Ctrl+P-style)"""
    command_selected = pyqtSignal(str, object)

    def __init__(self, commands: list, parent=None):
        super().__init__(parent, Qt.WindowType.Popup)
        self.commands = commands
        self.setMinimumWidth(340)
        self.setWindowTitle("Поиск команд")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("🔍  Начните вводить команду...")
        self.search_edit.setFixedHeight(32)
        self.search_edit.textChanged.connect(self._filter)
        layout.addWidget(self.search_edit)

        self.list_widget = QListWidget()
        self.list_widget.setFixedHeight(220)
        self.list_widget.itemActivated.connect(self._on_item_activated)
        layout.addWidget(self.list_widget)

        self._populate(self.commands)
        self.search_edit.setFocus()
        self.setStyleSheet("""
            QDialog { background: #ffffff; border: 1px solid #d0d0d0;
                       border-radius: 8px; }
            QLineEdit { border: 1px solid #c0c0c0; border-radius: 6px;
                        padding: 4px 10px; font-size: 13px; }
            QListWidget { border: none; font-size: 12px; outline: none; }
            QListWidget::item { padding: 6px 10px; border-radius: 4px; }
            QListWidget::item:hover { background: #f0f4ff; }
            QListWidget::item:selected { background: #0078d4; color: white; }
        """)

    def _populate(self, items):
        self.list_widget.clear()
        for emoji, label, action, args in items:
            item = QListWidgetItem(f"{emoji}  {label}")
            item.setData(Qt.ItemDataRole.UserRole, (action, args))
            self.list_widget.addItem(item)
        if self.list_widget.count():
            self.list_widget.setCurrentRow(0)

    def _filter(self, text):
        text = text.lower()
        filtered = [(e, l, a, args) for e, l, a, args in self.commands
                    if text in l.lower() or text in e]
        self._populate(filtered)

    def _on_item_activated(self, item):
        action, args = item.data(Qt.ItemDataRole.UserRole)
        self.command_selected.emit(action, args)
        self.close()

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            cur = self.list_widget.currentItem()
            if cur:
                self._on_item_activated(cur)
        elif event.key() == Qt.Key.Key_Escape:
            self.close()
        elif event.key() == Qt.Key.Key_Down:
            row = self.list_widget.currentRow()
            self.list_widget.setCurrentRow(
                min(row + 1, self.list_widget.count() - 1))
        elif event.key() == Qt.Key.Key_Up:
            row = self.list_widget.currentRow()
            self.list_widget.setCurrentRow(max(row - 1, 0))
        else:
            super().keyPressEvent(event)


# ─────────────────────────────────────────────────────────────────
# Мини-панель обратных ссылок (постоянная, справа в тулбаре)
# ─────────────────────────────────────────────────────────────────

class BacklinksInfoPanel(QWidget):
    """
    Компактная информационная панель, которая всегда видна в правой части тулбара.
    Показывает: кол-во обратных ссылок, теги, исходящие ссылки.
    Содержит кнопки для открытия полного графа и ручного обновления.
    """
    open_backlinks_requested = pyqtSignal()
    refresh_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("backlinksInfoPanel")
        self.setFixedWidth(230)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)

        root = QVBoxLayout(self)
        root.setContentsMargins(6, 3, 6, 2)
        root.setSpacing(2)

        # ── Заголовок + кнопки ───────────────────────────────────
        header_row = QHBoxLayout()
        header_row.setSpacing(4)
        header_row.setContentsMargins(0, 0, 0, 0)

        title = QLabel("🔗 Граф связей")
        title.setObjectName("backlinksTitle")
        header_row.addWidget(title)
        header_row.addStretch()

        self.refresh_btn = QPushButton("🔄")
        self.refresh_btn.setObjectName("backlinksRefreshBtn")
        self.refresh_btn.setFixedSize(18, 18)
        self.refresh_btn.setToolTip("Обновить данные для текущего файла")
        self.refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.refresh_btn.clicked.connect(self._on_refresh_clicked)
        header_row.addWidget(self.refresh_btn)

        self.open_btn = QPushButton("Открыть граф")
        self.open_btn.setObjectName("backlinksOpenBtn")
        self.open_btn.setFixedHeight(18)
        self.open_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.open_btn.clicked.connect(self.open_backlinks_requested)
        header_row.addWidget(self.open_btn)
        root.addLayout(header_row)

        # ── Разделитель ───────────────────────────────────────────
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setObjectName("backlinksSep")
        root.addWidget(sep)

        # ── Сетка метрик ─────────────────────────────────────────
        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(1)
        grid.setVerticalSpacing(0)

        def _make_metric(icon, label_text, row):
            icon_lbl = QLabel(icon)
            icon_lbl.setObjectName("backlinksIcon")
            icon_lbl.setFixedWidth(16)
            name_lbl = QLabel(label_text)
            name_lbl.setObjectName("backlinksLabel")
            val_lbl = QLabel("—")
            val_lbl.setObjectName("backlinksValue")
            val_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            grid.addWidget(icon_lbl,  row, 0)
            grid.addWidget(name_lbl,  row, 1)
            grid.addWidget(val_lbl,   row, 2)
            return val_lbl

        self.val_backlinks  = _make_metric("🔙", "Обр. ссылки:", 0)
        self.val_tags       = _make_metric("🏷️",  "Теги:",        1)

        root.addLayout(grid)

        # ── Строка тегов ──────────────────────────────────────────
        self.tags_row = QLabel()
        self.tags_row.setObjectName("backlinksTagsRow")
        self.tags_row.setWordWrap(False)
        self.tags_row.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        root.addWidget(self.tags_row)

        # ── Строка исходящих ссылок ───────────────────────────────
        self.outgoing_row = QLabel()
        self.outgoing_row.setObjectName("backlinksOutgoingRow")
        self.outgoing_row.setWordWrap(False)
        self.outgoing_row.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        root.addWidget(self.outgoing_row)

        # ── Строка входящих ссылок ────────────────────────────────
        self.incoming_row = QLabel()
        self.incoming_row.setObjectName("backlinksIncomingRow")
        self.incoming_row.setWordWrap(False)
        self.incoming_row.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        root.addWidget(self.incoming_row)
        root.addStretch()

    # ── Анимация кнопки обновления ────────────────────────────────

    def _on_refresh_clicked(self):
        self.refresh_btn.setEnabled(False)
        self.refresh_btn.setText("⏳")
        self.refresh_requested.emit()
        QTimer.singleShot(800, self._reset_refresh_btn)

    def _reset_refresh_btn(self):
        self.refresh_btn.setEnabled(True)
        self.refresh_btn.setText("🔄")

    # ── Публичный метод обновления ────────────────────────────────

    def update_info(self, node=None):
        """
        Обновляет все метрики. node — объект BacklinkNode или None.
        Если None — сбрасывает на прочерки.
        """
        if node is None:
            self.val_backlinks.setText("—")
            self.val_tags.setText("—")
            self.tags_row.setText("")
            self.tags_row.hide()
            self.outgoing_row.setText("")
            self.outgoing_row.hide()
            self.incoming_row.setText("")
            self.incoming_row.hide()
            return

        incoming = len(node.incoming_links)
        outgoing = len(node.outgoing_links)
        tags = list(node.tags)

        self.val_backlinks.setText(str(incoming))
        self.val_tags.setText(str(len(tags)))

        # ── Превью тегов ─────────────────────────────────────────
        if tags:
            tag_text = "  ".join(f"#{t}" for t in sorted(tags)[:6])
            if len(tags) > 6:
                tag_text += f" +{len(tags)-6}"
            self.tags_row.setText(tag_text)
            self.tags_row.show()
        else:
            self.tags_row.setText("")
            self.tags_row.hide()

        # ── Превью исходящих ссылок ───────────────────────────────
        if node.outgoing_links:
            sorted_out = sorted(node.outgoing_links)
            MAX_OUT = 4
            parts = [f"→\u202f{n}" for n in sorted_out[:MAX_OUT]]
            text = "  ".join(parts)
            if len(sorted_out) > MAX_OUT:
                text += f" +{len(sorted_out) - MAX_OUT}"
            self.outgoing_row.setText(text)
            self.outgoing_row.show()
        else:
            self.outgoing_row.setText("")
            self.outgoing_row.hide()

        # ── Превью входящих ссылок ────────────────────────────────
        if node.incoming_links:
            sorted_links = sorted(node.incoming_links)
            MAX_IN = 4
            parts = [f"←\u202f{n}" for n in sorted_links[:MAX_IN]]
            text = "  ".join(parts)
            if len(sorted_links) > MAX_IN:
                text += f" +{len(sorted_links) - MAX_IN}"
            self.incoming_row.setText(text)
            self.incoming_row.show()
        else:
            self.incoming_row.setText("")
            self.incoming_row.hide()

    def apply_theme_colors(self, c: dict):
        """Применяет цвета темы к панели"""
        self.setStyleSheet(f"""
            QWidget#backlinksInfoPanel {{
                background-color: {c['group_bg']};
                border-left: 1px solid {c['border']};
                border-top: 1px solid {c['border']};
            }}
            QLabel#backlinksTitle {{
                font-size: 10px;
                font-weight: 700;
                color: {c['button_text']};
            }}
            QFrame#backlinksSep {{
                background: {c['border']};
                max-height: 1px;
                margin: 1px 0;
            }}
            QLabel#backlinksIcon {{
                font-size: 10px;
            }}
            QLabel#backlinksLabel {{
                font-size: 9px;
                color: {c['group_title']};
                font-weight: 500;
            }}
            QLabel#backlinksValue {{
                font-size: 10px;
                font-weight: 700;
                color: {c['button_text']};
            }}
            QLabel#backlinksTagsRow {{
                font-size: 9px;
                color: {c['hover_border']};
                padding-top: 1px;
            }}
            QLabel#backlinksIncomingRow {{
                font-size: 9px;
                color: {c['incoming_color']};
                padding-top: 1px;
            }}
            QLabel#backlinksOutgoingRow {{
                font-size: 9px;
                color: {c['outgoing_color']};
                padding-top: 1px;
            }}
            QPushButton#backlinksOpenBtn {{
                background-color: {c['hover_bg']};
                border: 1px solid {c['border']};
                border-radius: 3px;
                padding: 0 6px;
                font-size: 9px;
                color: {c['button_text']};
            }}
            QPushButton#backlinksOpenBtn:hover {{
                background-color: {c['pressed_bg']};
                border-color: {c['hover_border']};
            }}
            QPushButton#backlinksRefreshBtn {{
                background-color: {c['hover_bg']};
                border: 1px solid {c['border']};
                border-radius: 3px;
                font-size: 10px;
                color: {c['button_text']};
                padding: 0;
            }}
            QPushButton#backlinksRefreshBtn:hover {{
                background-color: {c['pressed_bg']};
                border-color: {c['hover_border']};
            }}
            QPushButton#backlinksRefreshBtn:disabled {{
                color: {c['group_title']};
            }}
        """)


# ─────────────────────────────────────────────────────────────────
# Главный класс
# ─────────────────────────────────────────────────────────────────

class Panel(QWidget):
    """
    Современный Ribbon-тулбар с:
    • Quick-access панелью (новый, открыть, сохранить, отменить/повторить)
    • Вкладками: Главная / Вставка / Форматирование / Вид / Настройки
    • Поиском команд (Ctrl+P)
    • Сворачиванием риббона одной кнопкой
    • Адаптивной темизацией
    """

    settings_changed = pyqtSignal(dict)
    action_triggered = pyqtSignal(str, object)

    # ── Палитры тем ──────────────────────────────────────────────
    THEME_COLORS = {
        'light': {
            'bg': '#f3f3f3',
            'toolbar_bg': '#ffffff',
            'border': '#d8d8d8',
            'button_text': '#1f1f1f',
            'hover_bg': '#e8f0fe',
            'hover_border': '#0078d4',
            'pressed_bg': '#cce0f5',
            'group_bg': '#f9f9f9',
            'input_bg': '#ffffff',
            'input_border': '#c8c8c8',
            'focus_border': '#0078d4',
            'checkbox_checked': '#0078d4',
            'tab_bg': '#ebebeb',
            'tab_selected': '#ffffff',
            'tab_border': '#0078d4',
            'qa_bg': '#f0f0f0',
            'group_title': '#888888',
            'ribbon_shadow': 'rgba(0,0,0,0.06)',
            'incoming_color': '#2878c8',
            'outgoing_color': '#b06010',
        },
        'dark': {
            'bg': '#1e1e1e',
            'toolbar_bg': '#3e3e42',
            'border': '#555558',
            'button_text': '#e8e8e8',
            'hover_bg': '#4a4a50',
            'hover_border': '#007acc',
            'pressed_bg': '#5a5a62',
            'group_bg': '#313135',
            'input_bg': '#3c3c3c',
            'input_border': '#555558',
            'focus_border': '#007acc',
            'checkbox_checked': '#007acc',
            'tab_bg': '#2d2d30',
            'tab_selected': '#1e1e1e',
            'tab_border': '#007acc',
            'qa_bg': '#252527',
            'group_title': '#888888',
            'ribbon_shadow': 'rgba(0,0,0,0.3)',
            'incoming_color': '#4d9edc',
            'outgoing_color': '#d4921e',
        },
        'blue': {
            'bg': '#e6f0ff',
            'toolbar_bg': '#f0f7ff',
            'border': '#99c4f0',
            'button_text': '#0040a0',
            'hover_bg': '#cce0ff',
            'hover_border': '#0056b3',
            'pressed_bg': '#99c2ff',
            'group_bg': '#f5faff',
            'input_bg': '#ffffff',
            'input_border': '#99c4f0',
            'focus_border': '#0056b3',
            'checkbox_checked': '#0056b3',
            'tab_bg': '#c5deff',
            'tab_selected': '#ffffff',
            'tab_border': '#0056b3',
            'qa_bg': '#daeaff',
            'group_title': '#4488bb',
            'ribbon_shadow': 'rgba(0,80,200,0.1)',
            'incoming_color': '#0056b3',
            'outgoing_color': '#c07020',
        },
        'green': {
            'bg': '#edfaed',
            'toolbar_bg': '#f5fff5',
            'border': '#90d090',
            'button_text': '#1a5c1a',
            'hover_bg': '#c5eec5',
            'hover_border': '#228b22',
            'pressed_bg': '#90d890',
            'group_bg': '#f0fbf0',
            'input_bg': '#ffffff',
            'input_border': '#90d090',
            'focus_border': '#228b22',
            'checkbox_checked': '#228b22',
            'tab_bg': '#b5e8b5',
            'tab_selected': '#ffffff',
            'tab_border': '#228b22',
            'qa_bg': '#d5f5d5',
            'group_title': '#448844',
            'ribbon_shadow': 'rgba(0,100,0,0.08)',
            'incoming_color': '#1a6e9a',
            'outgoing_color': '#8a6a10',
        },
        'high_contrast': {
            'bg': '#000000',
            'toolbar_bg': '#000000',
            'border': '#f2cc60',
            'button_text': '#ffffff',
            'hover_bg': '#333300',
            'hover_border': '#f2cc60',
            'pressed_bg': '#555500',
            'group_bg': '#000000',
            'input_bg': '#000000',
            'input_border': '#f2cc60',
            'focus_border': '#f2cc60',
            'checkbox_checked': '#f2cc60',
            'tab_bg': '#222200',
            'tab_selected': '#000000',
            'tab_border': '#f2cc60',
            'qa_bg': '#111100',
            'group_title': '#f2cc60',
            'ribbon_shadow': 'rgba(255,200,0,0.15)',
            'incoming_color': '#00ccff',
            'outgoing_color': '#ffaa00',
        },
        'absolute_white': {
            'bg': '#ffffff',
            'toolbar_bg': '#ffffff',
            'border': '#e0e0e0',
            'button_text': '#000000',
            'hover_bg': '#f0f0f0',
            'hover_border': '#000000',
            'pressed_bg': '#e0e0e0',
            'group_bg': '#ffffff',
            'input_bg': '#ffffff',
            'input_border': '#d0d0d0',
            'focus_border': '#000000',
            'checkbox_checked': '#000000',
            'tab_bg': '#f8f8f8',
            'tab_selected': '#ffffff',
            'tab_border': '#000000',
            'qa_bg': '#fafafa',
            'group_title': '#aaaaaa',
            'ribbon_shadow': 'rgba(0,0,0,0.04)',
            'incoming_color': '#0000cc',
            'outgoing_color': '#cc6600',
        },
        'absolute_black': {
            'bg': '#000000',
            'toolbar_bg': '#000000',
            'border': '#333333',
            'button_text': '#ffffff',
            'hover_bg': '#1a1a1a',
            'hover_border': '#ffffff',
            'pressed_bg': '#333333',
            'group_bg': '#000000',
            'input_bg': '#000000',
            'input_border': '#333333',
            'focus_border': '#ffffff',
            'checkbox_checked': '#ffffff',
            'tab_bg': '#111111',
            'tab_selected': '#000000',
            'tab_border': '#ffffff',
            'qa_bg': '#080808',
            'group_title': '#666666',
            'ribbon_shadow': 'rgba(255,255,255,0.05)',
            'incoming_color': '#44aaff',
            'outgoing_color': '#ffaa44',
        },
        'github_light': {
            'bg': '#f6f8fa',
            'toolbar_bg': '#ffffff',
            'border': '#d0d7de',
            'button_text': '#24292f',
            'hover_bg': '#eaf0f6',
            'hover_border': '#0969da',
            'pressed_bg': '#dae5f0',
            'group_bg': '#ffffff',
            'input_bg': '#ffffff',
            'input_border': '#d0d7de',
            'focus_border': '#0969da',
            'checkbox_checked': '#0969da',
            'tab_bg': '#f6f8fa',
            'tab_selected': '#ffffff',
            'tab_border': '#fd8c73',
            'qa_bg': '#f0f2f4',
            'group_title': '#8c959f',
            'ribbon_shadow': 'rgba(31,35,40,0.06)',
            'incoming_color': '#0969da',
            'outgoing_color': '#bc4c00',
        },
        'github_dark': {
            'bg': '#0d1117',
            'toolbar_bg': '#161b22',
            'border': '#30363d',
            'button_text': '#c9d1d9',
            'hover_bg': '#21262d',
            'hover_border': '#58a6ff',
            'pressed_bg': '#2d333b',
            'group_bg': '#0d1117',
            'input_bg': '#161b22',
            'input_border': '#30363d',
            'focus_border': '#58a6ff',
            'checkbox_checked': '#58a6ff',
            'tab_bg': '#161b22',
            'tab_selected': '#0d1117',
            'tab_border': '#f78166',
            'qa_bg': '#090d13',
            'group_title': '#484f58',
            'ribbon_shadow': 'rgba(0,0,0,0.4)',
            'incoming_color': '#58a6ff',
            'outgoing_color': '#f0883e',
        },
        'sepia': {
            'bg': '#f4ead5',
            'toolbar_bg': '#fdf6e3',
            'border': '#d3c09a',
            'button_text': '#4a3728',
            'hover_bg': '#ece0c8',
            'hover_border': '#a07840',
            'pressed_bg': '#ddd0b0',
            'group_bg': '#fdf6e3',
            'input_bg': '#fdf6e3',
            'input_border': '#d3c09a',
            'focus_border': '#a07840',
            'checkbox_checked': '#a07840',
            'tab_bg': '#ece0c8',
            'tab_selected': '#fdf6e3',
            'tab_border': '#a07840',
            'qa_bg': '#f0e8d0',
            'group_title': '#9a8060',
            'ribbon_shadow': 'rgba(80,50,20,0.08)',
            'incoming_color': '#6080a0',
            'outgoing_color': '#a06020',
        },
        'nordic': {
            'bg': '#2e3440',
            'toolbar_bg': '#3b4252',
            'border': '#4c566a',
            'button_text': '#eceff4',
            'hover_bg': '#434c5e',
            'hover_border': '#88c0d0',
            'pressed_bg': '#4c566a',
            'group_bg': '#3b4252',
            'input_bg': '#3b4252',
            'input_border': '#4c566a',
            'focus_border': '#88c0d0',
            'checkbox_checked': '#88c0d0',
            'tab_bg': '#2e3440',
            'tab_selected': '#3b4252',
            'tab_border': '#88c0d0',
            'qa_bg': '#252d3a',
            'group_title': '#7b88a0',
            'ribbon_shadow': 'rgba(0,0,0,0.3)',
            'incoming_color': '#88c0d0',
            'outgoing_color': '#ebcb8b',
        },
        'pink': {
            'bg': '#fff0f8',
            'toolbar_bg': '#fff5fa',
            'border': '#f4a8c8',
            'button_text': '#8c1a4a',
            'hover_bg': '#fcd8ec',
            'hover_border': '#e0407a',
            'pressed_bg': '#f8b8d8',
            'group_bg': '#fff5fa',
            'input_bg': '#ffffff',
            'input_border': '#f4a8c8',
            'focus_border': '#e0407a',
            'checkbox_checked': '#e0407a',
            'tab_bg': '#fcd8ec',
            'tab_selected': '#ffffff',
            'tab_border': '#e0407a',
            'qa_bg': '#ffe8f4',
            'group_title': '#c060a0',
            'ribbon_shadow': 'rgba(200,0,100,0.06)',
            'incoming_color': '#6644cc',
            'outgoing_color': '#cc4455',
        },
        'toxic': {
            'bg': '#0d001a',
            'toolbar_bg': '#180030',
            'border': '#9000ff',
            'button_text': '#20ff00',
            'hover_bg': '#28004d',
            'hover_border': '#9000ff',
            'pressed_bg': '#380070',
            'group_bg': '#180030',
            'input_bg': '#180030',
            'input_border': '#9000ff',
            'focus_border': '#20ff00',
            'checkbox_checked': '#20ff00',
            'tab_bg': '#0d001a',
            'tab_selected': '#180030',
            'tab_border': '#20ff00',
            'qa_bg': '#08000e',
            'group_title': '#6000bb',
            'ribbon_shadow': 'rgba(100,0,255,0.3)',
            'incoming_color': '#00ffcc',
            'outgoing_color': '#ccff00',
        },
        'cosmic': {
            'bg': '#0a0015',
            'toolbar_bg': '#0f001a',
            'border': '#3d0066',
            'button_text': '#00d4ff',
            'hover_bg': '#1a003d',
            'hover_border': '#ff6ec7',
            'pressed_bg': '#2a0052',
            'group_bg': '#0f001a',
            'input_bg': '#0f001a',
            'input_border': '#3d0066',
            'focus_border': '#ff6ec7',
            'checkbox_checked': '#ff6ec7',
            'tab_bg': '#1a003d',
            'tab_selected': '#0f001a',
            'tab_border': '#ff6ec7',
            'qa_bg': '#06000e',
            'group_title': '#5500aa',
            'ribbon_shadow': 'rgba(100,0,255,0.3)',
            'incoming_color': '#00d4ff',
            'outgoing_color': '#ff9900',
        },
        'chaos': {
            'bg': '#3d0016',
            'toolbar_bg': '#00004d',
            'border': '#ff00ff',
            'button_text': '#ffff00',
            'hover_bg': '#4d4d00',
            'hover_border': '#00ffff',
            'pressed_bg': '#ff00ff',
            'group_bg': '#00004d',
            'input_bg': '#00004d',
            'input_border': '#ff00ff',
            'focus_border': '#00ff00',
            'checkbox_checked': '#ff00ff',
            'tab_bg': '#330033',
            'tab_selected': '#ff5500',
            'tab_border': '#ffffff',
            'qa_bg': '#1a0008',
            'group_title': '#ff00ff',
            'ribbon_shadow': 'rgba(255,0,255,0.2)',
            'incoming_color': '#00ffff',
            'outgoing_color': '#ff8800',
        },
        'chaos_ultra': {
            'bg': '#000000',
            'toolbar_bg': '#111111',
            'border': '#ff0000',
            'button_text': '#ffffff',
            'hover_bg': '#222222',
            'hover_border': '#ff00ff',
            'pressed_bg': '#ff0000',
            'group_bg': '#111111',
            'input_bg': '#111111',
            'input_border': '#ff0000',
            'focus_border': '#00ff00',
            'checkbox_checked': '#ff00ff',
            'tab_bg': '#111111',
            'tab_selected': '#222222',
            'tab_border': '#ff0000',
            'qa_bg': '#000000',
            'group_title': '#ff0000',
            'ribbon_shadow': 'rgba(255,0,0,0.2)',
            'incoming_color': '#00ff00',
            'outgoing_color': '#ff4400',
        },
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        self.main_window = parent
        self.current_theme = 'dark'
        self._last_chaos_colors = None
        self._all_ribbon_buttons: list[RibbonButton] = []
        self._all_groups: list[RibbonGroup] = []

        self._commands: list[tuple] = []
        self._settings = QSettings("MarkdownEditor", "Toolbar")

        self.setup_ui()
        self._load_persisted_settings()

    # ─────────────────────────────────────────────────────────────
    # Построение UI
    # ─────────────────────────────────────────────────────────────

    def setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── 1. Quick-access + вкладки + поиск ────────────────────
        top_bar = QWidget()
        top_bar.setObjectName("topBar")
        top_bar.setFixedHeight(32)
        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(6, 0, 6, 0)
        top_layout.setSpacing(2)

        # Quick-access кнопки
        qa_actions = [
            ("📁", "Новый",    "new_tab"),
            ("📂", "Открыть",  "open_file"),
            ("💾", "Сохранить","save_file"),
            ("↶",  "Отменить", "undo"),
            ("↷",  "Повторить","redo"),
        ]
        for emoji, label, action in qa_actions:
            btn = QPushButton(emoji)
            btn.setFixedSize(26, 26)
            btn.setToolTip(f"<b>{label}</b>")
            btn.setObjectName("qaButton")
            btn.clicked.connect(lambda _, a=action: self._emit(a))
            top_layout.addWidget(btn)

        qa_sep = QFrame()
        qa_sep.setFrameShape(QFrame.Shape.VLine)
        qa_sep.setObjectName("qaSep")
        qa_sep.setFixedWidth(1)
        top_layout.addWidget(qa_sep)

        # ── Вкладки ──
        self.tab_buttons: list[QPushButton] = []
        tab_defs = [
            ("🏠", "Главная"),
            ("➕", "Вставка"),
            ("🔧", "Доп.инструменты"),
            ("🎨", "Формат"),
            ("👁️", "Вид"),
            ("⚙️", "Настройки"),
        ]
        self.tab_button_group = QButtonGroup(self)
        self.tab_button_group.setExclusive(True)

        for i, (emoji, name) in enumerate(tab_defs):
            btn = QPushButton(f"{emoji}  {name}")
            btn.setCheckable(True)
            btn.setObjectName("tabButton")
            btn.setFixedHeight(26)
            btn.clicked.connect(lambda _, idx=i: self._switch_tab(idx))
            self.tab_button_group.addButton(btn, i)
            self.tab_buttons.append(btn)
            top_layout.addWidget(btn)

        self.tab_buttons[0].setChecked(True)

        top_layout.addStretch()

        # ── Поиск команд ──
        search_btn = QPushButton("🔍  Поиск команд")
        search_btn.setObjectName("searchButton")
        search_btn.setFixedHeight(22)
        search_btn.setToolTip("Быстрый поиск команд")
        search_btn.clicked.connect(self._show_command_search)
        top_layout.addWidget(search_btn)

        root.addWidget(top_bar)

        # ── 2. Тело риббона + мини-панель справа ──────────────────
        ribbon_row = QHBoxLayout()
        ribbon_row.setContentsMargins(0, 0, 0, 0)
        ribbon_row.setSpacing(0)

        self.ribbon_body = QStackedWidget()
        self.ribbon_body.setObjectName("ribbonBody")
        self.ribbon_body.setFixedHeight(94)

        self._build_home_tab()
        self._build_insert_tab()
        self._build_extra_tools_tab()
        self._build_format_tab()
        self._build_view_tab()
        self._build_settings_tab()

        ribbon_row.addWidget(self.ribbon_body, 1)

        # Мини-панель обратных ссылок (всегда видна)
        self.backlinks_panel = BacklinksInfoPanel()
        self.backlinks_panel.open_backlinks_requested.connect(
            lambda: self._emit("show_backlinks")
        )
        ribbon_row.addWidget(self.backlinks_panel)

        root.addLayout(ribbon_row)

    # ─────────────────────────────────────────────────────────────
    # Вкладки
    # ─────────────────────────────────────────────────────────────

    def _make_tab_widget(self) -> tuple[QWidget, QHBoxLayout]:
        """Создаёт страницу вкладки с горизонтальным layout"""
        page = QWidget()
        page.setObjectName("ribbonPage")
        lay = QHBoxLayout(page)
        lay.setContentsMargins(6, 2, 6, 0)
        lay.setSpacing(0)
        lay.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        return page, lay

    def _add_group(self, layout: QHBoxLayout, title: str) -> RibbonGroup:
        grp = RibbonGroup(title)
        self._all_groups.append(grp)
        layout.addWidget(grp)
        # Разделитель после группы
        sep = RibbonSeparator()
        sep.setObjectName("groupSep")
        layout.addWidget(sep)
        return grp

    def _make_btn(self, emoji, label, action, tooltip="",
                  compact=False, args=None) -> RibbonButton:
        btn = RibbonButton(emoji, label, tooltip, compact)
        btn.clicked.connect(lambda _, a=action, ar=args: self._emit(a, ar) if ar else self._emit(a))
        self._all_ribbon_buttons.append(btn)
        self._commands.append((emoji, label, action, args))
        return btn

    # ── Главная ──────────────────────────────────────────────────
    def _build_home_tab(self):
        page, lay = self._make_tab_widget()

        # Файл
        g = self._add_group(lay, "Файл")
        g.add_button(self._make_btn("📁", "Новый",   "new_tab",  ))
        g.add_button(self._make_btn("📂", "Открыть", "open_file"))
        g.add_button(self._make_btn("💾", "Сохранить","save_file"))
        g.add_column(
            self._make_btn("📄", "Сохр. как", "save_as",   compact=True),
            self._make_btn("📋", "Экспорт",   "export_html", compact=True),
        )

        # Правка
        g = self._add_group(lay, "Правка")
        g.add_button(self._make_btn("↶", "Отменить", "undo"))
        g.add_button(self._make_btn("↷", "Повторить","redo"))
        g.add_separator()
        g.add_column(
            self._make_btn("✂️", "Вырезать", "cut",         compact=True),
            self._make_btn("📋", "Копировать","copy",        compact=True),
        )
        g.add_column(
            self._make_btn("📌", "Вставить",    "paste",      compact=True),
            self._make_btn("⬚",  "Выд. всё",   "select_all", compact=True),
        )

        # Заголовки
        g = self._add_group(lay, "Заголовки")
        for i in range(1, 7):
            btn = RibbonButton(f"H{i}", "", compact=False)
            btn.setText(f"H{i}")
            btn.setToolTip(f"<b>Заголовок {i}</b>")
            btn.setFixedWidth(34)
            btn.clicked.connect(lambda _, lvl=i: self._emit("insert_header", lvl))
            g.add_button(btn)
            self._all_ribbon_buttons.append(btn)
            self._commands.append(("🔤", f"Заголовок {i}", "insert_header", i))

        lay.addStretch()
        self.ribbon_body.addWidget(page)

    # ── Вставка ──────────────────────────────────────────────────
    def _build_insert_tab(self):
        page, lay = self._make_tab_widget()

        g = self._add_group(lay, "Элементы")
        g.add_button(self._make_btn("📊", "Таблица",   "insert_table"))
        g.add_button(self._make_btn("🖼️", "Картинка",  "insert_image"))
        g.add_button(self._make_btn("🔢", "Формула",   "insert_math"))
        g.add_button(self._make_btn("📈", "Диаграмма", "insert_diagram"))

        g.add_button(self._make_btn("🌐", "HTML", "insert_html",
                                    tooltip="Открыть HTML-конструктор с подсветкой и превью"))

        g.add_column(
            self._make_btn("📄", "YAML",     "handle_yaml_click", compact=True),
            self._make_btn("📅", "Timeline", "insert_timeline",   compact=True),
        )

        g = self._add_group(lay, "Ссылки")
        g.add_button(self._make_btn("🔗", "Ссылка",    "insert_link"))
        g.add_column(
            self._make_btn("📖", "Wiki-ссылка", "insert_wiki_link", compact=True),
            self._make_btn("📝", "Сноска",      "insert_footnote",  compact=True),
        )

        g = self._add_group(lay, "Дополнительно")
        g.add_button(self._make_btn("💬", "Callout", "insert_callout"))
        g.add_button(self._make_btn("🎨", "Цвет",    "apply_color_logic"))
        g.add_column(
            self._make_btn("🕒", "Время",   "insert_timestamp", compact=True),
            self._make_btn("📋", "Details", "insert_details",   compact=True),
        )

        lay.addStretch()
        self.ribbon_body.addWidget(page)

    # ── Форматирование ───────────────────────────────────────────
    def _build_format_tab(self):
        page, lay = self._make_tab_widget()

        g = self._add_group(lay, "Текст")
        g.add_button(self._make_btn("𝐁",  "Жирный",   "make_bold",        ))
        g.add_button(self._make_btn("𝑰",  "Курсив",   "make_italic",      ))
        g.add_button(self._make_btn("`",  "Код",      "make_code",        ))
        g.add_column(
            self._make_btn("~~", "Зачёрк",  "make_strikethrough", compact=True),
            self._make_btn("Aa", "Регистр", "change_text_case",   compact=True),
        )

        g = self._add_group(lay, "Маркеры")
        g.add_button(self._make_btn("🔴", "Маркер",   "insert_marker_with_color",
                                    tooltip="Вставить маркер ==текст== с выбором цвета"))

        g = self._add_group(lay, "Списки")
        g.add_button(self._make_btn("•",  "Маркиров.",  "insert_list"))
        g.add_button(self._make_btn("1.", "Нумеров.",   "insert_numbered_list"))
        g.add_column(
            self._make_btn("☑", "Чеклист", "insert_checklist", compact=True),
            self._make_btn("»", "Цитата",  "fmt",              compact=True),
        )

        g = self._add_group(lay, "Блоки")
        g.add_button(self._make_btn("```", "Код-блок", "insert_code_block"))
        g.add_column(
            self._make_btn("─",  "Разделитель", "insert_horizontal_rule", compact=True),
            self._make_btn("🧹", "Очистить",    "strip_markdown_format",  compact=True),
        )

        lay.addStretch()
        self.ribbon_body.addWidget(page)

    # ── Вид ──────────────────────────────────────────────────────
    def _build_view_tab(self):
        page, lay = self._make_tab_widget()

        g = self._add_group(lay, "Отображение")
        g.add_button(self._make_btn("💡", "Подсветка", "toggle_highlighting",
                                    tooltip="Включить/выключить подсветку синтаксиса"))
        g.add_button(self._make_btn("🔍", "Поиск",     "show_search",
                                    tooltip="Открыть панель поиска и замены"))

        g = self._add_group(lay, "Файловая система")
        g.add_button(self._make_btn(
            "📂", "Открыть\nпапку", "open_folder",
            tooltip="Открыть папку с файлами проекта",
        ))
        g.add_column(
            self._make_btn("📁", "Папка файла", "open_current_folder",
                           tooltip="Открыть папку текущего файла", compact=True),
            self._make_btn("🔄", "Обновить", "refresh_folder",
                           tooltip="Обновить дерево файлов", compact=True),
        )

        g = self._add_group(lay, "Экспорт")
        exports = [
            ("📄", "HTML",  "export_html"),
            ("📕", "PDF",   "export_pdf"),
            ("📗", "DOCX",  "export_docx"),
            ("📘", "EPUB",  "export_epub"),
            ("📙", "LaTeX", "export_latex"),
        ]
        for emoji, label, action in exports:
            g.add_button(self._make_btn(emoji, label, action))

        g = self._add_group(lay, "Помощь")
        g.add_button(self._make_btn("📋", "Логи",       "show_logs"))
        g.add_column(
            self._make_btn("📊", "Статистика", "show_document_stats", compact=True),
            self._make_btn("❓", "Справка",    "show_help",           compact=True),
        )

        lay.addStretch()
        self.ribbon_body.addWidget(page)

    # ── Настройки ────────────────────────────────────────────────
    def _build_settings_tab(self):
        page = QWidget()
        page.setObjectName("ribbonPage")
        lay = QHBoxLayout(page)
        lay.setContentsMargins(6, 4, 6, 2)
        lay.setSpacing(4)

        def lbl(text):
            l = QLabel(text)
            l.setObjectName("settingsLabel")
            return l

        def make_group(title):
            g = QGroupBox(title)
            g.setObjectName("settingsGroup")
            g.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)
            return g

        def compact_form(g) -> QFormLayout:
            fl = QFormLayout(g)
            fl.setContentsMargins(6, 13, 6, 2)
            fl.setSpacing(2)
            fl.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
            fl.setHorizontalSpacing(5)
            return fl

        # ── Тема + Редактор (объединённая группа) ─────────────────
        g1 = make_group("🎨 Тема / ✏️ Ред.")
        g1_lay = compact_form(g1)

        self.theme_combo = QComboBox()
        self.theme_combo.setObjectName("ribbonCombo")
        self.theme_combo.setFixedHeight(20)
        self.theme_combo.setFixedWidth(100)
        self.theme_combo.addItems(list(self.THEME_COLORS.keys()))
        self.theme_combo.setCurrentText("dark")
        self.theme_combo.currentTextChanged.connect(self._on_theme_changed)
        g1_lay.addRow(lbl("Тема:"), self.theme_combo)

        self.font_size_spin = QSpinBox()
        self.font_size_spin.setObjectName("ribbonSpin")
        self.font_size_spin.setFixedHeight(20)
        self.font_size_spin.setFixedWidth(54)
        self.font_size_spin.setRange(8, 72)
        self.font_size_spin.setValue(11)
        self.font_size_spin.valueChanged.connect(self._on_font_size_changed)
        g1_lay.addRow(lbl("Шрифт:"), self.font_size_spin)

        self.syntax_check = QCheckBox()
        self.syntax_check.setObjectName("ribbonCheck")
        self.syntax_check.setChecked(True)
        self.syntax_check.toggled.connect(self._on_syntax_changed)
        g1_lay.addRow(lbl("Подсветка:"), self.syntax_check)

        lay.addWidget(g1)

        # ── Интерфейс ─────────────────────────────────────────────
        # Группа разбита на две колонки: левая — базовые опции,
        # правая — управление индикаторами изменений строк.
        g2 = make_group("🖥️ Интерфейс")

        # Горизонтальный контейнер внутри группы (две колонки)
        g2_inner = QWidget()
        g2_inner.setStyleSheet("background: transparent;")
        g2_h = QHBoxLayout(g2_inner)
        g2_h.setContentsMargins(6, 13, 6, 2)
        g2_h.setSpacing(8)

        # ── Левая колонка: Статус / Превью / Перенос ──────────────
        g2_left_w = QWidget()
        g2_left_w.setStyleSheet("background: transparent;")
        g2_left = QFormLayout(g2_left_w)
        g2_left.setContentsMargins(0, 0, 0, 0)
        g2_left.setSpacing(2)
        g2_left.setHorizontalSpacing(5)
        g2_left.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)

        self.status_combo = QComboBox()
        self.status_combo.setObjectName("ribbonCombo")
        self.status_combo.setFixedHeight(20)
        self.status_combo.setFixedWidth(88)
        self.status_combo.addItems(["Под Ribbon", "Внизу окна", "Скрыть"])
        self.status_combo.setCurrentText("Внизу окна")
        self.status_combo.currentTextChanged.connect(self._on_status_position_changed)
        g2_left.addRow(lbl("Статус:"), self.status_combo)

        self.statusbar_align_combo = QComboBox()
        self.statusbar_align_combo.setObjectName("ribbonCombo")
        self.statusbar_align_combo.setFixedHeight(20)
        self.statusbar_align_combo.setFixedWidth(88)
        self.statusbar_align_combo.addItems(["Слева", "По центру", "Справа"])
        self.statusbar_align_combo.setCurrentText("Слева")
        self.statusbar_align_combo.setToolTip("Положение элементов внутри статус бара")
        self.statusbar_align_combo.currentTextChanged.connect(self._on_statusbar_align_changed)
        g2_left.addRow(lbl("Контент:"), self.statusbar_align_combo)

        self.render_enabled_check = QCheckBox()
        self.render_enabled_check.setObjectName("ribbonCheck")
        self.render_enabled_check.setChecked(True)
        self.render_enabled_check.setToolTip("Включить/отключить рендер и превью")
        self.render_enabled_check.toggled.connect(self._on_render_enabled_changed)
        g2_left.addRow(lbl("Выкл. превью:"), self.render_enabled_check)

        self.word_wrap_check = QCheckBox()
        self.word_wrap_check.setObjectName("ribbonCheck")
        self.word_wrap_check.setChecked(True)
        self.word_wrap_check.setToolTip(
            "Вкл — текст переносится по ширине окна\n"
            "Выкл — горизонтальная прокрутка, строки не переносятся"
        )
        self.word_wrap_check.toggled.connect(self._on_word_wrap_changed)
        g2_left.addRow(lbl("Перенос строк:"), self.word_wrap_check)

        g2_h.addWidget(g2_left_w)

        # Тонкий вертикальный разделитель между колонками
        g2_sep = QFrame()
        g2_sep.setFrameShape(QFrame.Shape.VLine)
        g2_sep.setObjectName("groupSep")
        g2_h.addWidget(g2_sep)

        # ── Правая колонка: индикаторы изменений + таймер очистки ─
        g2_right_w = QWidget()
        g2_right_w.setStyleSheet("background: transparent;")
        g2_right = QFormLayout(g2_right_w)
        g2_right.setContentsMargins(0, 0, 0, 0)
        g2_right.setSpacing(2)
        g2_right.setHorizontalSpacing(5)
        g2_right.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)

        self.change_indicators_check = QCheckBox()
        self.change_indicators_check.setObjectName("ribbonCheck")
        self.change_indicators_check.setChecked(True)
        self.change_indicators_check.setToolTip(
            "Вкл — цветная полоска слева от номеров строк показывает\n"
            "изменённые (оранжевый) и сохранённые (зелёный) строки\n"
            "Выкл — полоска скрыта"
        )
        self.change_indicators_check.toggled.connect(self._on_change_indicators_changed)
        g2_right.addRow(lbl("Инд. изменений:"), self.change_indicators_check)

        self.ind_clear_check = QCheckBox()
        self.ind_clear_check.setObjectName("ribbonCheck")
        self.ind_clear_check.setChecked(False)
        self.ind_clear_check.setToolTip("Автоматически очищать индикаторы изменений через заданный интервал")
        self.ind_clear_check.toggled.connect(self._on_ind_clear_changed)
        g2_right.addRow(lbl("Авто-очистка:"), self.ind_clear_check)

        ind_interval_w = QWidget()
        ind_interval_w.setStyleSheet("background: transparent;")
        ind_interval_row = QHBoxLayout(ind_interval_w)
        ind_interval_row.setContentsMargins(0, 0, 0, 0)
        ind_interval_row.setSpacing(3)
        self.ind_clear_spin = QSpinBox()
        self.ind_clear_spin.setObjectName("ribbonSpin")
        self.ind_clear_spin.setFixedHeight(20)
        self.ind_clear_spin.setFixedWidth(40)
        self.ind_clear_spin.setRange(1, 999)
        self.ind_clear_spin.setValue(5)
        self.ind_clear_spin.setEnabled(False)
        self.ind_clear_spin.valueChanged.connect(self._on_ind_clear_interval_changed)
        ind_interval_row.addWidget(self.ind_clear_spin)
        self.ind_clear_unit = QComboBox()
        self.ind_clear_unit.setObjectName("ribbonCombo")
        self.ind_clear_unit.setFixedHeight(20)
        self.ind_clear_unit.setFixedWidth(60)
        self.ind_clear_unit.addItems(["секунд", "минут", "часов"])
        self.ind_clear_unit.setEnabled(False)
        self.ind_clear_unit.currentTextChanged.connect(self._on_ind_clear_interval_changed)
        ind_interval_row.addWidget(self.ind_clear_unit)
        g2_right.addRow(lbl("Каждые:"), ind_interval_w)

        g2_h.addWidget(g2_right_w)

        # Вставляем двухколоночный виджет в группу
        g2_outer = QVBoxLayout(g2)
        g2_outer.setContentsMargins(0, 0, 0, 0)
        g2_outer.setSpacing(0)
        g2_outer.addWidget(g2_inner)

        lay.addWidget(g2)

        # ── Автосохранение ────────────────────────────────────────
        g3 = make_group("💾 Автосохр.")
        g3_lay = compact_form(g3)

        self.autosave_check = QCheckBox("Вкл.")
        self.autosave_check.setObjectName("ribbonCheck")
        self.autosave_check.setChecked(True)
        self.autosave_check.toggled.connect(self._on_autosave_changed)
        g3_lay.addRow(lbl(""), self.autosave_check)

        # Интервал: спин + юнит в одном контейнере
        interval_w = QWidget()
        interval_row = QHBoxLayout(interval_w)
        interval_row.setContentsMargins(0, 0, 0, 0)
        interval_row.setSpacing(3)
        self.autosave_spin = QSpinBox()
        self.autosave_spin.setObjectName("ribbonSpin")
        self.autosave_spin.setFixedHeight(20)
        self.autosave_spin.setFixedWidth(42)
        self.autosave_spin.setRange(1, 999)
        self.autosave_spin.setValue(30)
        self.autosave_spin.valueChanged.connect(self._on_autosave_interval_changed)
        interval_row.addWidget(self.autosave_spin)
        self.autosave_unit = QComboBox()
        self.autosave_unit.setObjectName("ribbonCombo")
        self.autosave_unit.setFixedHeight(20)
        self.autosave_unit.setFixedWidth(62)
        self.autosave_unit.addItems(["секунд", "минут", "часов"])
        self.autosave_unit.currentTextChanged.connect(self._on_autosave_interval_changed)
        interval_row.addWidget(self.autosave_unit)
        g3_lay.addRow(lbl("Каждые:"), interval_w)

        lay.addWidget(g3)

        # ── Режим писателя ────────────────────────────────────────
        g4 = make_group("✍️ Писатель")
        g4_inner = QWidget()
        g4_inner.setStyleSheet("background: transparent;")
        g4_v = QVBoxLayout(g4_inner)
        g4_v.setContentsMargins(6, 14, 6, 2)
        g4_v.setSpacing(2)

        # Строка 1: Режим + Ширина
        row1 = QWidget(); row1.setStyleSheet("background: transparent;")
        row1_h = QHBoxLayout(row1)
        row1_h.setContentsMargins(0, 0, 0, 0); row1_h.setSpacing(4)
        self.writer_mode_check = QCheckBox()
        self.writer_mode_check.setObjectName("ribbonCheck")
        self.writer_mode_check.setToolTip("Центрирует полотно текста")
        self.writer_mode_check.toggled.connect(self._on_writer_mode_changed)
        self.writer_width_spin = QSpinBox()
        self.writer_width_spin.setObjectName("ribbonSpin")
        self.writer_width_spin.setFixedHeight(20)
        self.writer_width_spin.setFixedWidth(62)
        self.writer_width_spin.setRange(200, 2000)
        self.writer_width_spin.setValue(800)
        self.writer_width_spin.setSingleStep(50)
        self.writer_width_spin.setSuffix(" px")
        self.writer_width_spin.valueChanged.connect(self._on_writer_width_changed)
        row1_h.addWidget(lbl("Реж:"))
        row1_h.addWidget(self.writer_mode_check)
        row1_h.addSpacing(6)
        row1_h.addWidget(lbl("Шир:"))
        row1_h.addWidget(self.writer_width_spin)
        g4_v.addWidget(row1)

        # Строка 2: Машинка + Звук
        row2 = QWidget(); row2.setStyleSheet("background: transparent;")
        row2_h = QHBoxLayout(row2)
        row2_h.setContentsMargins(0, 0, 0, 0); row2_h.setSpacing(4)
        self.typewriter_mode_check = QCheckBox()
        self.typewriter_mode_check.setObjectName("ribbonCheck")
        self.typewriter_mode_check.setToolTip("Текущая строка удерживается по центру экрана")
        self.typewriter_mode_check.toggled.connect(self._on_typewriter_mode_changed)
        self.typewriter_sound_btn = QCheckBox()
        self.typewriter_sound_btn.setObjectName("ribbonCheck")
        self.typewriter_sound_btn.setChecked(False)
        self.typewriter_sound_btn.setToolTip("Включить/выключить звук клавиши при наборе")
        self.typewriter_sound_btn.toggled.connect(self._on_typewriter_sound_changed)
        row2_h.addWidget(lbl("Маш:"))
        row2_h.addWidget(self.typewriter_mode_check)
        row2_h.addSpacing(6)
        row2_h.addWidget(lbl("Звук:"))
        row2_h.addWidget(self.typewriter_sound_btn)
        g4_v.addWidget(row2)

        g4_outer = QVBoxLayout(g4)
        g4_outer.setContentsMargins(0, 0, 0, 0); g4_outer.setSpacing(0)
        g4_outer.addWidget(g4_inner)

        lay.addWidget(g4)

        # ── Кэш WebEngine ─────────────────────────────────────────
        g5 = make_group("🗑️ Кэш")
        g5.setFixedWidth(120)
        g5_grid = QGridLayout(g5)
        g5_grid.setContentsMargins(6, 14, 6, 4)
        g5_grid.setSpacing(2)

        self.cache_http_check = QCheckBox("HTTP")
        self.cache_http_check.setObjectName("ribbonCheck")
        self.cache_http_check.setChecked(True)
        self.cache_http_check.setToolTip("Очистить HTTP-кэш WebEngine")
        self.cache_storage_check = QCheckBox("Storage")
        self.cache_storage_check.setObjectName("ribbonCheck")
        self.cache_storage_check.setChecked(True)
        self.cache_storage_check.setToolTip("Очистить localStorage / IndexedDB")
        self.cache_cookies_check = QCheckBox("Cookie")
        self.cache_cookies_check.setObjectName("ribbonCheck")
        self.cache_cookies_check.setChecked(False)
        self.cache_cookies_check.setToolTip("Очистить cookies WebEngine")
        self.cache_disk_check = QCheckBox("Диск")
        self.cache_disk_check.setObjectName("ribbonCheck")
        self.cache_disk_check.setChecked(False)
        self.cache_disk_check.setToolTip("Удалить папку кэша на диске (нужен перезапуск)")

        g5_grid.addWidget(self.cache_http_check,    0, 0)
        g5_grid.addWidget(self.cache_storage_check, 0, 1)
        g5_grid.addWidget(self.cache_cookies_check, 1, 0)
        g5_grid.addWidget(self.cache_disk_check,    1, 1)

        btn_clear_cache = QPushButton("🗑 Очистить")
        btn_clear_cache.setObjectName("ribbonButton")
        btn_clear_cache.setFixedHeight(20)
        btn_clear_cache.setToolTip("Очистить выбранные типы кэша прямо сейчас")
        btn_clear_cache.clicked.connect(self._on_clear_cache_clicked)
        g5_grid.addWidget(btn_clear_cache, 2, 0, 1, 2)

        lay.addWidget(g5)

        lay.addStretch()
        self.ribbon_body.addWidget(page)

    # ── Доп. инструменты ─────────────────────────────────────────
    def _build_extra_tools_tab(self):
        page, lay = self._make_tab_widget()

        # ── Генерация ──────────────────────────────────────────────
        g = self._add_group(lay, "Генерация")
        g.add_button(self._make_btn(
            "🎲", "Рандом\nсимволы", "extra_random_chars",
            tooltip="Вставить случайные символы — выбор набора и количества"))
        g.add_button(self._make_btn(
            "📋", "Рандом\nYAML",    "extra_random_yaml",
            tooltip="Сгенерировать и вставить случайный YAML-блок"))
        g.add_button(self._make_btn(
            "📄", "Front\nMatter",   "extra_frontmatter",
            tooltip="Вставить YAML Front Matter в начало документа (file, path, author, created, status, tags, details)"))

        # ── Раскраска ──────────────────────────────────────────────
        g2 = self._add_group(lay, "Раскраска")
        g2.add_button(self._make_btn(
            "🎨", "Раскрасить\nвыделение", "extra_colorize",
            tooltip="Обернуть выделение HEX-тегами, маркерами или форматированием"))

        # ── Перемешивание ──────────────────────────────────────────
        g3 = self._add_group(lay, "Перемешивание")
        g3.add_button(self._make_btn(
            "Аа", "Регистры", "extra_mix_registers",
            tooltip="Случайно изменить регистр букв в выделении"))
        g3.add_button(self._make_btn(
            "📝", "Слова",    "extra_mix_words",
            tooltip="Перемешать слова в выделенной области"))
        g3.add_button(self._make_btn(
            "🔀", "Символы",  "extra_mix_chars",
            tooltip="Перемешать символы случайно или со смещением на ±n"))

        # ── Пробелы ────────────────────────────────────────────────
        g4 = self._add_group(lay, "Пробелы")
        g4.add_button(self._make_btn(
            "⎵", "Пробелы", "extra_spaces",
            tooltip="Добавить или удалить пробелы в выделении"))

        lay.addStretch()
        self.ribbon_body.addWidget(page)

    # ─────────────────────────────────────────────────────────────
    # Переключение вкладок
    # ─────────────────────────────────────────────────────────────

    def _switch_tab(self, index: int):
        self.ribbon_body.setCurrentIndex(index)
        for i, btn in enumerate(self.tab_buttons):
            btn.setChecked(i == index)

    # ─────────────────────────────────────────────────────────────
    # Поиск команд
    # ─────────────────────────────────────────────────────────────

    def _show_command_search(self):
        popup = CommandSearchPopup(self._commands, self)
        popup.command_selected.connect(
            lambda action, args: self._emit(action, args) if args else self._emit(action)
        )
        # Позиционируем под кнопкой поиска
        btn_pos = self.mapToGlobal(QPoint(self.width() - 250, 32))
        popup.move(btn_pos)
        popup.exec()

    # ─────────────────────────────────────────────────────────────
    # Сигналы
    # ─────────────────────────────────────────────────────────────

    def _emit(self, action, args=None):
        self.action_triggered.emit(action, args)

    # ─────────────────────────────────────────────────────────────
    # Обработчики настроек
    # ─────────────────────────────────────────────────────────────

    def _on_font_size_changed(self, value):
        self.settings_changed.emit({'type': 'font_size', 'value': value})
        self._save_persisted_settings()

    def _on_theme_changed(self, theme):
        self.settings_changed.emit({'type': 'theme', 'value': theme})
        self.apply_theme(theme)
        self._save_persisted_settings()

    def _on_syntax_changed(self, checked):
        self.settings_changed.emit({'type': 'syntax_highlighting', 'value': checked})
        self._save_persisted_settings()

    def _on_status_position_changed(self, position):
        self.settings_changed.emit({'type': 'status_position', 'value': position})
        self._save_persisted_settings()

    def _on_statusbar_align_changed(self, align_text: str):
        self.settings_changed.emit({'type': 'statusbar_content_align', 'value': align_text})
        self._save_persisted_settings()

    def _on_autosave_changed(self, checked):
        self.autosave_spin.setEnabled(checked)
        self.autosave_unit.setEnabled(checked)
        self._on_autosave_interval_changed()
        self._save_persisted_settings()

    def _on_autosave_interval_changed(self):
        if not self.autosave_check.isChecked():
            self.settings_changed.emit({'type': 'autosave', 'value': False})
            return
        value = self.autosave_spin.value()
        unit = self.autosave_unit.currentText()
        ms = value * 1000 if unit == "секунд" else \
             value * 60 * 1000 if unit == "минут" else \
             value * 3600 * 1000
        self.settings_changed.emit({'type': 'autosave', 'value': True})
        self.settings_changed.emit({'type': 'autosave_interval', 'value': ms})
        self._save_persisted_settings()

    def _on_writer_mode_changed(self, checked):
        self.settings_changed.emit({'type': 'writer_mode', 'value': checked})

    def _on_typewriter_mode_changed(self, checked):
        self.settings_changed.emit({'type': 'typewriter_mode', 'value': checked})

    def _on_typewriter_sound_changed(self, checked):
        self.settings_changed.emit({'type': 'typewriter_sound', 'value': checked})
        self._save_persisted_settings()

    def _on_writer_width_changed(self, value):
        self.settings_changed.emit({'type': 'writer_width', 'value': value})
        self._save_persisted_settings()

    def _on_render_enabled_changed(self, checked):
        self.settings_changed.emit({'type': 'render_enabled', 'value': checked})
        self._save_persisted_settings()

    def _on_clear_cache_clicked(self):
        self.settings_changed.emit(dict(
            type='clear_cache',
            http=self.cache_http_check.isChecked(),
            cookies=self.cache_cookies_check.isChecked(),
            storage=self.cache_storage_check.isChecked(),
            disk=self.cache_disk_check.isChecked(),
        ))

    def _on_word_wrap_changed(self, checked):
        self.settings_changed.emit({'type': 'word_wrap', 'value': checked})
        self._save_persisted_settings()

    def _on_change_indicators_changed(self, checked):
        self.settings_changed.emit({'type': 'change_indicators', 'value': checked})
        self._save_persisted_settings()

    def _on_ind_clear_changed(self, checked):
        self.ind_clear_spin.setEnabled(checked)
        self.ind_clear_unit.setEnabled(checked)
        self._on_ind_clear_interval_changed()
        self._save_persisted_settings()

    def _on_ind_clear_interval_changed(self):
        if not self.ind_clear_check.isChecked():
            self.settings_changed.emit({'type': 'ind_clear_interval', 'value': False})
            return
        value = self.ind_clear_spin.value()
        unit = self.ind_clear_unit.currentText()
        ms = value * 1000 if unit == "секунд" else \
             value * 60 * 1000 if unit == "минут" else \
             value * 3600 * 1000
        self.settings_changed.emit({'type': 'ind_clear_interval', 'value': ms})
        self._save_persisted_settings()

    # ─────────────────────────────────────────────────────────────
    # Публичное API совместимости
    # ─────────────────────────────────────────────────────────────

    def load_settings(self, settings: dict):
        if 'font_size' in settings:
            self.font_size_spin.setValue(settings['font_size'])
        if 'theme' in settings:
            self.theme_combo.setCurrentText(settings['theme'])
        if 'syntax_highlighting' in settings:
            self.syntax_check.setChecked(settings['syntax_highlighting'])
        if 'status_position' in settings:
            self.status_combo.setCurrentText(settings['status_position'])
        if 'statusbar_content_align' in settings:
            self.statusbar_align_combo.setCurrentText(settings['statusbar_content_align'])
        if 'autosave' in settings:
            self.autosave_check.setChecked(settings['autosave'])
        if 'writer_mode' in settings:
            self.writer_mode_check.setChecked(settings['writer_mode'])
        if 'writer_width' in settings:
            self.writer_width_spin.setValue(settings['writer_width'])
        if 'typewriter_mode' in settings:
            self.typewriter_mode_check.setChecked(bool(settings['typewriter_mode']))
        if 'typewriter_sound' in settings:
            checked = bool(settings['typewriter_sound'])
            self.typewriter_sound_btn.blockSignals(True)
            self.typewriter_sound_btn.setChecked(checked)
            self.typewriter_sound_btn.blockSignals(False)
        if 'render_enabled' in settings:
            self.render_enabled_check.setChecked(settings['render_enabled'])
        if 'word_wrap' in settings:
            self.word_wrap_check.setChecked(settings['word_wrap'])
        if 'change_indicators' in settings:
            self.change_indicators_check.setChecked(settings['change_indicators'])
        if 'ind_clear' in settings:
            self.ind_clear_check.setChecked(settings['ind_clear'])
        if 'autosave_interval' in settings:
            ms = settings['autosave_interval']
            if ms % 3600000 == 0:
                self.autosave_unit.setCurrentText("часов")
                self.autosave_spin.setValue(ms // 3600000)
            elif ms % 60000 == 0:
                self.autosave_unit.setCurrentText("минут")
                self.autosave_spin.setValue(ms // 60000)
            else:
                self.autosave_unit.setCurrentText("секунд")
                self.autosave_spin.setValue(ms // 1000)

    def get_current_settings(self) -> dict:
        return {
            'font_size': self.font_size_spin.value(),
            'theme': self.theme_combo.currentText(),
            'syntax_highlighting': self.syntax_check.isChecked(),
            'status_position': self.status_combo.currentText(),
            'statusbar_content_align': self.statusbar_align_combo.currentText(),
            'autosave': self.autosave_check.isChecked(),
            'writer_mode': self.writer_mode_check.isChecked(),
            'writer_width': self.writer_width_spin.value(),
            'typewriter_mode': self.typewriter_mode_check.isChecked(),
            'typewriter_sound': self.typewriter_sound_btn.isChecked(),
            'render_enabled': self.render_enabled_check.isChecked(),
            'word_wrap': self.word_wrap_check.isChecked(),
            'change_indicators': self.change_indicators_check.isChecked(),
            'ind_clear': self.ind_clear_check.isChecked(),
        }

    def update_backlinks_info(self, node=None):
        """
        Обновляет мини-панель обратных ссылок.
        Вызывается из main_window при смене текущего файла.
        node — объект BacklinkNode или None.
        """
        if hasattr(self, 'backlinks_panel'):
            self.backlinks_panel.update_info(node)

    # ─────────────────────────────────────────────────────────────
    # Сохранение / загрузка настроек между сессиями
    # ─────────────────────────────────────────────────────────────

    def _save_persisted_settings(self):
        s = self._settings
        s.setValue("font_size",           self.font_size_spin.value())
        s.setValue("theme",               self.theme_combo.currentText())
        s.setValue("syntax_highlighting", self.syntax_check.isChecked())
        s.setValue("status_position",     self.status_combo.currentText())
        s.setValue("statusbar_content_align", self.statusbar_align_combo.currentText())
        s.setValue("autosave",            self.autosave_check.isChecked())
        s.setValue("autosave_value",      self.autosave_spin.value())
        s.setValue("autosave_unit",       self.autosave_unit.currentText())
        s.setValue("writer_mode",         self.writer_mode_check.isChecked())
        s.setValue("writer_width",        self.writer_width_spin.value())
        s.setValue("typewriter_mode",     self.typewriter_mode_check.isChecked())
        s.setValue("typewriter_sound",    self.typewriter_sound_btn.isChecked())
        s.setValue("word_wrap",           self.word_wrap_check.isChecked())
        s.setValue("change_indicators",   self.change_indicators_check.isChecked())
        s.setValue("ind_clear",           self.ind_clear_check.isChecked())
        s.setValue("ind_clear_value",     self.ind_clear_spin.value())
        s.setValue("ind_clear_unit",      self.ind_clear_unit.currentText())
        s.sync()

    def _load_persisted_settings(self):
        """Восстанавливает настройки из QSettings и эмитирует все нужные сигналы."""
        s = self._settings

        # ── Тема (первой, чтобы сразу покрасить интерфейс) / Theme (first, to color interface immediately) ──
        config_exists = (
            hasattr(self.main_window, 'config_file') and
            self.main_window.config_file.exists()
        )
        theme = s.value("theme", "dark") if config_exists else "dark"
        self.theme_combo.blockSignals(True)
        self.theme_combo.setCurrentText(theme)
        self.theme_combo.blockSignals(False)
        self.apply_theme(theme)

        # ── Размер шрифта / Font size ──
        font_size = int(s.value("font_size", 11))
        self.font_size_spin.blockSignals(True)
        self.font_size_spin.setValue(font_size)
        self.font_size_spin.blockSignals(False)
        self.settings_changed.emit({'type': 'font_size', 'value': font_size})

        # ── Подсветка синтаксиса / Syntax highlighting ──
        syntax = s.value("syntax_highlighting", True, type=bool)
        self.syntax_check.blockSignals(True)
        self.syntax_check.setChecked(syntax)
        self.syntax_check.blockSignals(False)
        self.settings_changed.emit({'type': 'syntax_highlighting', 'value': syntax})

        # ── Статус-бар: позиция / Status bar position ──
        status_pos = s.value("status_position", "Внизу окна")
        self.status_combo.blockSignals(True)
        self.status_combo.setCurrentText(status_pos)
        self.status_combo.blockSignals(False)
        self.settings_changed.emit({'type': 'status_position', 'value': status_pos})

        # ── Статус-бар: выравнивание контента / Status bar content align ──
        align_val = s.value("statusbar_content_align", "Слева")
        self.statusbar_align_combo.blockSignals(True)
        self.statusbar_align_combo.setCurrentText(align_val)
        self.statusbar_align_combo.blockSignals(False)
        self.settings_changed.emit({'type': 'statusbar_content_align', 'value': align_val})

        # ── Автосохранение / Autosave ──
        autosave = s.value("autosave", True, type=bool)
        autosave_val = int(s.value("autosave_value", 30))
        autosave_unit = s.value("autosave_unit", "секунд")

        self.autosave_check.blockSignals(True)
        self.autosave_check.setChecked(autosave)
        self.autosave_check.blockSignals(False)
        self.autosave_spin.blockSignals(True)
        self.autosave_spin.setValue(autosave_val)
        self.autosave_spin.blockSignals(False)
        self.autosave_unit.blockSignals(True)
        self.autosave_unit.setCurrentText(autosave_unit)
        self.autosave_unit.blockSignals(False)
        self.autosave_spin.setEnabled(autosave)
        self.autosave_unit.setEnabled(autosave)
        if autosave:
            ms_map = {"секунд": 1000, "минут": 60000, "часов": 3600000}
            ms = autosave_val * ms_map.get(autosave_unit, 1000)
            self.settings_changed.emit({'type': 'autosave', 'value': True})
            self.settings_changed.emit({'type': 'autosave_interval', 'value': ms})

        # ── Режим писателя / Writer mode ──
        writer = s.value("writer_mode", False, type=bool)
        writer_w = int(s.value("writer_width", 800))

        self.writer_mode_check.blockSignals(True)
        self.writer_mode_check.setChecked(writer)
        self.writer_mode_check.blockSignals(False)
        self.writer_width_spin.blockSignals(True)
        self.writer_width_spin.setValue(writer_w)
        self.writer_width_spin.blockSignals(False)

        if writer:
            self.settings_changed.emit({'type': 'writer_mode', 'value': True})
            self.settings_changed.emit({'type': 'writer_width', 'value': writer_w})

        # ── Режим пишущей машинки / Typewriter mode ──
        tw_mode  = s.value("typewriter_mode",  False, type=bool)
        tw_sound = s.value("typewriter_sound", False, type=bool)

        self.typewriter_mode_check.blockSignals(True)
        self.typewriter_mode_check.setChecked(tw_mode)
        self.typewriter_mode_check.blockSignals(False)
        self.typewriter_sound_btn.blockSignals(True)
        self.typewriter_sound_btn.setChecked(tw_sound)
        self.typewriter_sound_btn.blockSignals(False)

        if tw_mode:
            self.settings_changed.emit({'type': 'typewriter_mode',  'value': True})
        if tw_sound:
            self.settings_changed.emit({'type': 'typewriter_sound', 'value': True})

        # ── Автоперенос строк / Word wrap ──
        word_wrap = s.value("word_wrap", True, type=bool)
        self.word_wrap_check.blockSignals(True)
        self.word_wrap_check.setChecked(word_wrap)
        self.word_wrap_check.blockSignals(False)
        # Всегда эмитируем, чтобы редакторы получили состояние при старте
        self.settings_changed.emit({'type': 'word_wrap', 'value': word_wrap})

        # ── Индикаторы изменений строк ──
        change_ind = s.value("change_indicators", True, type=bool)
        self.change_indicators_check.blockSignals(True)
        self.change_indicators_check.setChecked(change_ind)
        self.change_indicators_check.blockSignals(False)
        self.settings_changed.emit({'type': 'change_indicators', 'value': change_ind})

        # ── Таймер автоочистки индикаторов ──
        ind_clear     = s.value("ind_clear",       False, type=bool)
        ind_clear_val = int(s.value("ind_clear_value", 5))
        ind_clear_unit = s.value("ind_clear_unit", "секунд")

        self.ind_clear_check.blockSignals(True)
        self.ind_clear_check.setChecked(ind_clear)
        self.ind_clear_check.blockSignals(False)
        self.ind_clear_spin.blockSignals(True)
        self.ind_clear_spin.setValue(ind_clear_val)
        self.ind_clear_spin.blockSignals(False)
        self.ind_clear_unit.blockSignals(True)
        self.ind_clear_unit.setCurrentText(ind_clear_unit)
        self.ind_clear_unit.blockSignals(False)
        self.ind_clear_spin.setEnabled(ind_clear)
        self.ind_clear_unit.setEnabled(ind_clear)
        if ind_clear:
            ms_map = {"секунд": 1000, "минут": 60000, "часов": 3600000}
            ms = ind_clear_val * ms_map.get(ind_clear_unit, 1000)
            self.settings_changed.emit({'type': 'ind_clear_interval', 'value': ms})

    # ─────────────────────────────────────────────────────────────
    # Темизация
    # ─────────────────────────────────────────────────────────────

    def _generate_chaos_ultra_colors(self) -> dict:
        base = dict(self.THEME_COLORS['chaos_ultra'])
        for k in base:
            base[k] = _rc()
        return base

    def apply_theme(self, theme_name: str):
        if theme_name == 'chaos_ultra':
            self.current_theme = theme_name
            colors = self._generate_chaos_ultra_colors()
            self._last_chaos_colors = colors
        else:
            if theme_name not in self.THEME_COLORS:
                theme_name = 'light'
            self.current_theme = theme_name
            colors = self.THEME_COLORS[theme_name]
            self._last_chaos_colors = None

        self._apply_stylesheet(colors)

    def _apply_stylesheet(self, c: dict):
        """Применяет единый QSS ко всему риббону через objectName-селекторы"""
        sheet = f"""
        /* ── Основной контейнер ─────────────────────── */
        Panel, QWidget#ribbonPage {{
            background-color: {c['bg']};
        }}

        /* ── Верхняя полоса ─────────────────────────── */
        QWidget#topBar {{
            background-color: {c['qa_bg']};
            border-bottom: 1px solid {c['border']};
        }}

        /* ── Quick-access кнопки ────────────────────── */
        QPushButton#qaButton {{
            background: transparent;
            border: 1px solid {c['border']};
            border-radius: 5px;
            font-size: 14px;
            color: {c['button_text']};
            padding: 0;
        }}
        QPushButton#qaButton:hover {{
            background-color: {c['hover_bg']};
            border: 1px solid {c['hover_border']};
        }}
        QPushButton#qaButton:pressed {{
            background-color: {c['pressed_bg']};
            border: 1px solid {c['hover_border']};
        }}
        QPushButton#qaButton:checked {{
            background-color: {c['pressed_bg']};
            border: 1px solid {c['hover_border']};
        }}

        /* ── Разделитель QA ─────────────────────────── */
        QFrame#qaSep {{
            background-color: {c['border']};
            margin: 4px 4px;
        }}

        /* ── Кнопки вкладок ─────────────────────────── */
        QPushButton#tabButton {{
            background-color: transparent;
            border: none;
            border-bottom: 2px solid transparent;
            border-radius: 0;
            padding: 0 10px;
            font-size: 12px;
            font-weight: 500;
            color: {c['button_text']};
        }}
        QPushButton#tabButton:hover {{
            background-color: {c['hover_bg']};
            color: {c['button_text']};
        }}
        QPushButton#tabButton:checked {{
            border-bottom: 2px solid {c['tab_border']};
            background-color: {c['tab_selected']};
            color: {c['button_text']};
        }}

        /* ── Поиск команд ───────────────────────────── */
        QPushButton#searchButton {{
            background-color: {c['input_bg']};
            border: 1px solid {c['input_border']};
            border-radius: 4px;
            padding: 0 10px;
            font-size: 11px;
            color: {c['button_text']};
        }}
        QPushButton#searchButton:hover {{
            border-color: {c['hover_border']};
            background-color: {c['hover_bg']};
        }}

        /* ── Тело риббона ───────────────────────────── */
        QStackedWidget#ribbonBody {{
            background-color: {c['bg']};
            border-top: 1px solid {c['border']};
            border-bottom: 1px solid {c['border']};
        }}

        /* ── Разделители между группами ─────────────── */
        QFrame#groupSep {{
            background-color: {c['border']};
            margin: 8px 3px;
        }}

        /* ── Заголовки групп ────────────────────────── */
        QLabel#groupTitle {{
            font-size: 9px;
            color: {c['group_title']};
            font-weight: 500;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            padding: 1px 0;
        }}

        /* ── Ribbon-кнопки (большие) ────────────────── */
        RibbonButton {{
            background-color: transparent;
            border: 1px solid {c['border']};
            border-radius: 5px;
            padding: 4px 6px;
            font-size: 11px;
            color: {c['button_text']};
            text-align: center;
        }}
        RibbonButton:hover {{
            background-color: {c['hover_bg']};
            border: 1px solid {c['hover_border']};
        }}
        RibbonButton:pressed {{
            background-color: {c['pressed_bg']};
            border: 1px solid {c['hover_border']};
        }}

        /* ── Контролы настроек ──────────────────────── */
        QGroupBox#settingsGroup {{
            font-size: 10px;
            font-weight: 600;
            border: 1px solid {c['border']};
            border-radius: 5px;
            background-color: {c['group_bg']};
            margin-top: 6px;
            color: {c['button_text']};
        }}
        QGroupBox#settingsGroup::title {{
            subcontrol-origin: margin;
            left: 8px;
            padding: 0 4px;
            color: {c['button_text']};
        }}

        QComboBox#ribbonCombo {{
            background-color: {c['input_bg']};
            border: 1px solid {c['input_border']};
            border-radius: 3px;
            padding: 2px 6px;
            font-size: 11px;
            color: {c['button_text']};
        }}
        QComboBox#ribbonCombo:focus {{
            border: 1px solid {c['focus_border']};
        }}
        QComboBox#ribbonCombo::drop-down {{
            border: none;
            width: 18px;
        }}
        QComboBox#ribbonCombo QAbstractItemView {{
            background-color: {c['input_bg']};
            border: 1px solid {c['input_border']};
            selection-background-color: {c['focus_border']};
            color: {c['button_text']};
        }}

        QSpinBox#ribbonSpin {{
            background-color: {c['input_bg']};
            border: 1px solid {c['input_border']};
            border-radius: 3px;
            padding: 2px 4px;
            font-size: 11px;
            color: {c['button_text']};
        }}
        QSpinBox#ribbonSpin:focus {{
            border: 1px solid {c['focus_border']};
        }}
        QSpinBox#ribbonSpin::up-button, QSpinBox#ribbonSpin::down-button {{
            width: 16px;
            background-color: {c['toolbar_bg']};
            border: 1px solid {c['input_border']};
        }}
        QSpinBox#ribbonSpin::up-button:hover, QSpinBox#ribbonSpin::down-button:hover {{
            background-color: {c['hover_bg']};
        }}

        QCheckBox#ribbonCheck {{
            spacing: 6px;
            font-size: 11px;
            color: {c['button_text']};
            background: transparent;
        }}
        QCheckBox#ribbonCheck::indicator {{
            width: 16px; height: 16px;
            border-radius: 3px;
            border: 1px solid {c['input_border']};
            background-color: {c['input_bg']};
        }}
        QCheckBox#ribbonCheck::indicator:checked {{
            background-color: {c['checkbox_checked']};
            border-color: {c['checkbox_checked']};
        }}
        QCheckBox#ribbonCheck::indicator:hover {{
            border-color: {c['hover_border']};
        }}

        QLabel#settingsLabel {{
            background: transparent;
            font-size: 11px;
            color: {c['button_text']};
        }}
        """
        self.setStyleSheet(sheet)
        # Обновляем тему мини-панели обратных ссылок
        if hasattr(self, 'backlinks_panel'):
            self.backlinks_panel.apply_theme_colors(c)