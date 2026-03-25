"""
html_editor.py
──────────────
Модуль HTML-конструктора для встраивания в advanced_editor.

Содержит:
  • HtmlHighlighter        — подсветка синтаксиса HTML (QSyntaxHighlighter)
  • HtmlEditorDialog       — редактор + живой превью + 5 форматов экспорта
  • open_html_editor_dialog — удобная функция-хелпер для вызова диалога

Кнопка вызова добавляется через create_html_editor_ribbon_button()
и может быть встроена в существующий RibbonGroup из toolbar.py.

Импорт в advanced_editor.py:
──────────────────────────────
    try:
        from html_editor import HtmlEditorDialog, open_html_editor_dialog
        HTML_EDITOR_AVAILABLE = True
    except ImportError as e:
        HTML_EDITOR_AVAILABLE = False
        print(f"⚠ HTML editor not available: {e}")
"""

import re

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTextEdit, QSplitter, QDialogButtonBox, QComboBox, QFrame,
    QWidget, QApplication, QToolButton, QMenu, QMessageBox,
    QSizePolicy,
)
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtGui import (
    QSyntaxHighlighter, QTextCharFormat, QColor, QFont,
    QTextCursor,
)
from PyQt6.QtCore import Qt, QUrl, pyqtSignal


# ═══════════════════════════════════════════════════════════════════════════
# HTML-подсветка синтаксиса
# ═══════════════════════════════════════════════════════════════════════════

class HtmlHighlighter(QSyntaxHighlighter):
    """
    Подсветка синтаксиса HTML для QTextEdit / QPlainTextEdit.
    Поддерживает: теги, атрибуты, значения, комментарии, DOCTYPE,
    строки, CSS-встройки, JS-блоки.
    """

    def __init__(self, parent=None, theme: str = "dark"):
        super().__init__(parent)
        self.theme = theme
        self._rules: list[tuple[re.Pattern, QTextCharFormat]] = []
        self._build_rules()

    # ── Цветовые схемы ────────────────────────────────────────────────────

    _PALETTES = {
        "dark": {
            "tag":       "#569cd6",   # имена тегов        <div>
            "attr":      "#9cdcfe",   # атрибуты           class=
            "value":     "#ce9178",   # значения           "foo"
            "comment":   "#6a9955",   # <!-- comment -->
            "doctype":   "#c586c0",   # <!DOCTYPE ...>
            "entity":    "#d7ba7d",   # &amp; &lt;
            "css_prop":  "#d19a66",   # свойства внутри <style>
            "js_kw":     "#c586c0",   # ключевые слова внутри <script>
            "string":    "#ce9178",   # строки внутри script/style
            "special":   "#dcdcaa",   # специальные теги script/style
        },
        "light": {
            "tag":       "#0000cc",
            "attr":      "#7d0000",
            "value":     "#008000",
            "comment":   "#808080",
            "doctype":   "#005cc5",
            "entity":    "#795e26",
            "css_prop":  "#c7254e",
            "js_kw":     "#0000ff",
            "string":    "#a31515",
            "special":   "#af00db",
        },
    }

    def _fmt(self, color: str, bold: bool = False,
             italic: bool = False) -> QTextCharFormat:
        f = QTextCharFormat()
        f.setForeground(QColor(color))
        if bold:
            f.setFontWeight(QFont.Weight.Bold)
        if italic:
            f.setFontItalic(True)
        return f

    def _build_rules(self):
        p = self._PALETTES.get(self.theme, self._PALETTES["dark"])
        self._rules.clear()

        # DOCTYPE
        self._rules.append((
            re.compile(r"<!DOCTYPE[^>]*>", re.IGNORECASE),
            self._fmt(p["doctype"], bold=True),
        ))

        # HTML-комментарии (однострочные)
        self._rules.append((
            re.compile(r"<!--.*?-->", re.DOTALL),
            self._fmt(p["comment"], italic=True),
        ))

        # Значения атрибутов (двойные и одинарные кавычки)
        self._rules.append((
            re.compile(r'"[^"]*"'),
            self._fmt(p["value"]),
        ))
        self._rules.append((
            re.compile(r"'[^']*'"),
            self._fmt(p["value"]),
        ))

        # Имена тегов (с / для закрывающих)
        self._rules.append((
            re.compile(r"</?([a-zA-Z][a-zA-Z0-9\-]*)"),
            self._fmt(p["tag"], bold=True),
        ))

        # Угловые скобки тегов
        self._rules.append((
            re.compile(r"[<>/]+"),
            self._fmt(p["tag"]),
        ))

        # Атрибуты (word=)
        self._rules.append((
            re.compile(r"\b([a-zA-Z\-:]+)\s*="),
            self._fmt(p["attr"]),
        ))

        # Одиночные атрибуты без значения (disabled, checked…)
        self._rules.append((
            re.compile(r"\b(disabled|checked|readonly|required|"
                       r"selected|multiple|autofocus|autoplay|"
                       r"controls|loop|muted|open|defer|async)\b"),
            self._fmt(p["attr"], italic=True),
        ))

        # HTML-сущности
        self._rules.append((
            re.compile(r"&[a-zA-Z#0-9]+;"),
            self._fmt(p["entity"], bold=True),
        ))

        # Специальные теги script / style
        self._rules.append((
            re.compile(r"\b(script|style)\b", re.IGNORECASE),
            self._fmt(p["special"], bold=True),
        ))

        # CSS-свойства внутри style-блоков (простая эвристика)
        self._rules.append((
            re.compile(r"([a-z\-]+)\s*:", re.IGNORECASE),
            self._fmt(p["css_prop"]),
        ))

        # JS-ключевые слова внутри script
        js_kw = r"\b(var|let|const|function|return|if|else|for|while|"  \
                r"class|new|this|typeof|instanceof|true|false|null|"      \
                r"undefined|import|export|default|async|await)\b"
        self._rules.append((
            re.compile(js_kw),
            self._fmt(p["js_kw"]),
        ))

    def set_theme(self, theme: str):
        self.theme = theme
        self._build_rules()
        self.rehighlight()

    def highlightBlock(self, text: str):
        for pattern, fmt in self._rules:
            for m in pattern.finditer(text):
                self.setFormat(m.start(), m.end() - m.start(), fmt)


# ═══════════════════════════════════════════════════════════════════════════
# Утилиты форматирования HTML
# ═══════════════════════════════════════════════════════════════════════════

def _html_as_is(html: str) -> str:
    return html

def _html_no_spaces(html: str) -> str:
    """Удаляет лишние пробелы внутри тегов и между словами,
    но НЕ трогает структуру/отступы."""
    # Сжимаем пробелы внутри тегов
    result = re.sub(r'(<[^>]+>)', lambda m: re.sub(r'\s+', ' ', m.group()), html)
    # Сжимаем повторяющиеся пробелы вне тегов
    result = re.sub(r'[ \t]{2,}', ' ', result)
    return result

def _html_no_indents(html: str) -> str:
    """Удаляет ведущие пробелы/табуляции в начале каждой строки."""
    lines = html.split('\n')
    return '\n'.join(line.lstrip() for line in lines)

def _html_no_spaces_no_indents(html: str) -> str:
    return _html_no_spaces(_html_no_indents(html))

def _html_one_line(html: str) -> str:
    """Схлопывает весь HTML в одну строку."""
    result = re.sub(r'\s+', ' ', html)
    # Убираем пробелы вокруг угловых скобок
    result = re.sub(r'\s*>\s*', '>', result)
    result = re.sub(r'\s*<\s*', '<', result)
    return result.strip()

_EXPORT_MODES = {
    "Как есть":                   _html_as_is,
    "Без пробелов":               _html_no_spaces,
    "Без отступов":               _html_no_indents,
    "Без пробелов и отступов":    _html_no_spaces_no_indents,
    "1 строкой":                  _html_one_line,
}


# ═══════════════════════════════════════════════════════════════════════════
# Диалог HTML-редактора
# ═══════════════════════════════════════════════════════════════════════════

_DEFAULT_HTML = """\
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Мой документ</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            max-width: 800px;
            margin: 40px auto;
            padding: 0 20px;
            color: #333;
        }
        h1 { color: #2c3e50; }
        .highlight { background: #f0f8ff; padding: 10px; border-radius: 4px; }
    </style>
</head>
<body>
    <h1>Заголовок</h1>
    <p class="highlight">Добро пожаловать в HTML-редактор!</p>
    <ul>
        <li>Пункт 1</li>
        <li>Пункт 2</li>
        <li>Пункт 3</li>
    </ul>
</body>
</html>
"""

# ── Сниппеты для тулбара ─────────────────────────────────────────────────
_SNIPPET_CATEGORIES = {
    "Структура": [
        ("DOCTYPE",  '<!DOCTYPE html>\n<html lang="ru">\n<head>\n    <meta charset="UTF-8">\n    <title></title>\n</head>\n<body>\n    \n</body>\n</html>'),
        ("div",      '<div class="">\n    \n</div>'),
        ("section",  '<section>\n    \n</section>'),
        ("article",  '<article>\n    \n</article>'),
        ("header",   '<header>\n    \n</header>'),
        ("footer",   '<footer>\n    \n</footer>'),
        ("nav",      '<nav>\n    \n</nav>'),
        ("main",     '<main>\n    \n</main>'),
    ],
    "Текст": [
        ("h1",       '<h1></h1>'),
        ("h2",       '<h2></h2>'),
        ("h3",       '<h3></h3>'),
        ("p",        '<p></p>'),
        ("span",     '<span class=""></span>'),
        ("strong",   '<strong></strong>'),
        ("em",       '<em></em>'),
        ("blockquote", '<blockquote>\n    \n</blockquote>'),
    ],
    "Списки": [
        ("ul",       '<ul>\n    <li></li>\n    <li></li>\n</ul>'),
        ("ol",       '<ol>\n    <li></li>\n    <li></li>\n</ol>'),
        ("li",       '<li></li>'),
        ("dl",       '<dl>\n    <dt>Термин</dt>\n    <dd>Определение</dd>\n</dl>'),
    ],
    "Медиа": [
        ("img",      '<img src="" alt="" width="" height="">'),
        ("video",    '<video src="" controls>\n    Ваш браузер не поддерживает видео.\n</video>'),
        ("audio",    '<audio src="" controls></audio>'),
        ("figure",   '<figure>\n    <img src="" alt="">\n    <figcaption></figcaption>\n</figure>'),
        ("iframe",   '<iframe src="" width="600" height="400" frameborder="0"></iframe>'),
        ("svg",      '<svg width="100" height="100" xmlns="http://www.w3.org/2000/svg">\n    <circle cx="50" cy="50" r="40" fill="#3498db"/>\n</svg>'),
    ],
    "Таблицы": [
        ("table",    '<table border="1">\n    <thead>\n        <tr><th>Колонка 1</th><th>Колонка 2</th></tr>\n    </thead>\n    <tbody>\n        <tr><td></td><td></td></tr>\n    </tbody>\n</table>'),
        ("tr/td",    '<tr>\n    <td></td>\n    <td></td>\n</tr>'),
        ("th",       '<th scope="col"></th>'),
    ],
    "Формы": [
        ("form",     '<form action="" method="post">\n    \n    <button type="submit">Отправить</button>\n</form>'),
        ("input",    '<input type="text" name="" placeholder="" required>'),
        ("label",    '<label for="">\n    <input type="text" id="" name="">\n</label>'),
        ("select",   '<select name="">\n    <option value="">Выберите...</option>\n    <option value="1">Вариант 1</option>\n</select>'),
        ("textarea", '<textarea name="" rows="4" cols="50" placeholder=""></textarea>'),
        ("button",   '<button type="button"></button>'),
        ("checkbox", '<input type="checkbox" id="" name="" value="">\n<label for=""></label>'),
    ],
    "Мета/Линк": [
        ("meta",     '<meta name="description" content="">'),
        ("link css", '<link rel="stylesheet" href="style.css">'),
        ("script",   '<script src="script.js" defer></script>'),
        ("style",    '<style>\n    \n</style>'),
        ("charset",  '<meta charset="UTF-8">'),
        ("viewport", '<meta name="viewport" content="width=device-width, initial-scale=1.0">'),
        ("og:title", '<meta property="og:title" content="">'),
    ],
}


class HtmlEditorDialog(QDialog):
    """
    HTML-конструктор с:
      • подсветкой синтаксиса HTML в редакторе
      • живым превью через QWebEngineView
      • 5 форматами экспорта (копирование в буфер / вставка в редактор)

    Использование:
        dlg = HtmlEditorDialog(parent=self, initial_html="<p>Hi</p>",
                               theme="dark")
        if dlg.exec() == QDialog.DialogCode.Accepted:
            html = dlg.get_html()
    """

    # Сигнал — передаёт HTML при нажатии OK
    html_accepted = pyqtSignal(str)

    def __init__(self, parent=None, initial_html: str = "",
                 theme: str = "dark"):
        super().__init__(parent)
        self.setWindowTitle("🌐 HTML-конструктор")
        self.setModal(True)
        self.resize(1100, 700)
        self._theme = theme

        self._build_ui(initial_html or _DEFAULT_HTML)

    # ── Построение UI ─────────────────────────────────────────────────────

    def _build_ui(self, initial_html: str):
        root = QVBoxLayout(self)
        root.setContentsMargins(6, 6, 6, 6)
        root.setSpacing(4)

        # ── 1. Тулбар сниппетов ────────────────────────────────────────
        root.addWidget(self._build_snippet_toolbar())

        # ── 2. Сплиттер: редактор | превью ────────────────────────────
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(5)

        # Левая панель: редактор
        left = QWidget()
        left_lay = QVBoxLayout(left)
        left_lay.setContentsMargins(0, 0, 2, 0)
        left_lay.setSpacing(2)

        editor_label = QLabel("✏️  HTML-редактор")
        editor_label.setStyleSheet("font-weight: bold; font-size: 11px;")
        editor_label.setFixedHeight(18)
        left_lay.addWidget(editor_label)

        self._editor = QTextEdit()
        self._editor.setFont(self._monospace_font())
        self._editor.setPlainText(initial_html)
        self._editor.textChanged.connect(self._on_code_changed)
        left_lay.addWidget(self._editor)

        # Подсветка синтаксиса
        self._highlighter = HtmlHighlighter(
            self._editor.document(), theme=self._theme
        )

        # Правая панель: превью
        right = QWidget()
        right_lay = QVBoxLayout(right)
        right_lay.setContentsMargins(2, 0, 0, 0)
        right_lay.setSpacing(2)

        preview_label = QLabel("👁️  Превью")
        preview_label.setStyleSheet("font-weight: bold; font-size: 11px;")
        preview_label.setFixedHeight(18)
        right_lay.addWidget(preview_label)

        self._preview = QWebEngineView()
        right_lay.addWidget(self._preview)

        splitter.addWidget(left)
        splitter.addWidget(right)
        splitter.setSizes([540, 540])
        root.addWidget(splitter, 1)

        # ── 3. Строка экспорта + кнопки OK/Cancel ─────────────────────
        root.addWidget(self._build_bottom_bar())

        # Первоначальный рендер
        self._update_preview()

    def _build_snippet_toolbar(self) -> QWidget:
        """Тулбар с категориями сниппетов."""
        container = QWidget()
        lay = QHBoxLayout(container)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)

        cat_lbl = QLabel("Вставить:")
        cat_lbl.setStyleSheet("font-weight: bold; font-size: 11px;")
        lay.addWidget(cat_lbl)

        self._cat_combo = QComboBox()
        self._cat_combo.addItems(list(_SNIPPET_CATEGORIES.keys()))
        self._cat_combo.setFixedWidth(110)
        self._cat_combo.setFixedHeight(24)
        self._cat_combo.currentTextChanged.connect(self._refresh_snippet_buttons)
        lay.addWidget(self._cat_combo)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.VLine)
        sep.setFixedWidth(1)
        lay.addWidget(sep)

        # Контейнер для кнопок-сниппетов
        self._snippets_container = QWidget()
        self._snippets_lay = QHBoxLayout(self._snippets_container)
        self._snippets_lay.setContentsMargins(0, 0, 0, 0)
        self._snippets_lay.setSpacing(3)
        lay.addWidget(self._snippets_container)

        lay.addStretch()
        self._refresh_snippet_buttons(self._cat_combo.currentText())
        return container

    def _refresh_snippet_buttons(self, category: str):
        # Удаляем старые кнопки
        while self._snippets_lay.count():
            item = self._snippets_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for label, snippet in _SNIPPET_CATEGORIES.get(category, []):
            btn = QPushButton(label)
            btn.setFixedHeight(24)
            btn.setStyleSheet("padding: 0 6px; font-size: 11px;")
            btn.clicked.connect(
                lambda _checked, s=snippet: self._insert_snippet(s)
            )
            self._snippets_lay.addWidget(btn)

    def _build_bottom_bar(self) -> QWidget:
        """Нижняя полоса: 5 кнопок экспорта + OK/Cancel."""
        container = QWidget()
        lay = QHBoxLayout(container)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)

        export_lbl = QLabel("Скопировать:")
        export_lbl.setStyleSheet("font-weight: bold; font-size: 11px;")
        lay.addWidget(export_lbl)

        for mode_name in _EXPORT_MODES:
            btn = QPushButton(mode_name)
            btn.setFixedHeight(26)
            btn.setToolTip(f"Скопировать HTML в буфер: {mode_name}")
            btn.clicked.connect(
                lambda _checked, m=mode_name: self._copy_html(m)
            )
            lay.addWidget(btn)

        lay.addStretch()

        # OK / Cancel
        btn_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok |
            QDialogButtonBox.StandardButton.Cancel
        )
        btn_box.accepted.connect(self._on_accept)
        btn_box.rejected.connect(self.reject)
        lay.addWidget(btn_box)

        return container

    # ── Вспомогательные методы ────────────────────────────────────────────

    @staticmethod
    def _monospace_font() -> QFont:
        font = QFont("Consolas")
        if not font.exactMatch():
            font = QFont("Courier New")
        font.setPointSize(11)
        return font

    def _insert_snippet(self, text: str):
        cursor = self._editor.textCursor()
        cursor.insertText(text)
        self._editor.setFocus()

    def _on_code_changed(self):
        self._update_preview()

    def _update_preview(self):
        html = self._editor.toPlainText()
        self._preview.setHtml(html, QUrl("about:blank"))

    def _copy_html(self, mode: str):
        raw = self._editor.toPlainText()
        fn = _EXPORT_MODES.get(mode, _html_as_is)
        result = fn(raw)
        QApplication.clipboard().setText(result)
        # Краткое уведомление в заголовке (временно)
        old_title = self.windowTitle()
        self.setWindowTitle(f"✅ Скопировано — {mode}")
        from PyQt6.QtCore import QTimer
        QTimer.singleShot(1500, lambda: self.setWindowTitle(old_title))

    def _on_accept(self):
        self.html_accepted.emit(self._editor.toPlainText())
        self.accept()

    # ── Публичное API ─────────────────────────────────────────────────────

    def get_html(self, mode: str = "Как есть") -> str:
        """
        Возвращает HTML в выбранном формате.

        Параметр mode — одно из:
            "Как есть" | "Без пробелов" | "Без отступов" |
            "Без пробелов и отступов" | "1 строкой"
        """
        raw = self._editor.toPlainText()
        return _EXPORT_MODES.get(mode, _html_as_is)(raw)

    def set_theme(self, theme: str):
        """Обновить тему подсветки без пересоздания диалога."""
        self._theme = theme
        self._highlighter.set_theme(theme)


# ═══════════════════════════════════════════════════════════════════════════
# Хелпер-функция для вызова диалога
# ═══════════════════════════════════════════════════════════════════════════

def open_html_editor_dialog(parent=None, initial_html: str = "",
                            theme: str = "dark") -> str | None:
    """
    Открывает HtmlEditorDialog модально.
    Возвращает HTML-строку (как есть) при нажатии OK, иначе None.

    Пример:
        html = open_html_editor_dialog(self, theme=self.current_theme)
        if html:
            self.editor.insertHtml(html)
    """
    dlg = HtmlEditorDialog(parent=parent, initial_html=initial_html,
                           theme=theme)
    if dlg.exec() == QDialog.DialogCode.Accepted:
        return dlg.get_html()
    return None


# ═══════════════════════════════════════════════════════════════════════════
# Кнопка для RibbonGroup (toolbar.py)
# ═══════════════════════════════════════════════════════════════════════════

def create_html_editor_ribbon_button(
    parent_window,
    ribbon_group,
    theme_getter=None,
):
    """
    Создаёт кнопку «HTML» и добавляет её в ribbon_group (RibbonGroup из toolbar.py).

    Параметры:
        parent_window  — главное окно (передаётся как parent диалога)
        ribbon_group   — экземпляр RibbonGroup, куда добавить кнопку
        theme_getter   — callable() → str, возвращает текущую тему ("dark"/"light"/…)
                         Если None — всегда используется "dark"

    Пример вызова в методе построения тулбара:
        from html_editor import create_html_editor_ribbon_button
        create_html_editor_ribbon_button(self, grp_insert,
                                         theme_getter=lambda: self.settings.get('theme','dark'))
    """
    try:
        from gui_modules.toolbar import RibbonButton
    except ImportError:
        # Fallback: обычная кнопка
        RibbonButton = QPushButton

    btn = RibbonButton("🌐", "HTML", "Открыть HTML-конструктор")

    def _open():
        theme = theme_getter() if callable(theme_getter) else "dark"
        html = open_html_editor_dialog(parent_window, theme=theme)
        if html:
            # Пытаемся вставить в текущую вкладку редактора
            try:
                tab = parent_window.tabs.currentWidget()
                if tab:
                    tab.editor.insertPlainText(html)
            except Exception:
                pass

    btn.clicked.connect(_open)
    ribbon_group.add_button(btn)
    return btn


# ═══════════════════════════════════════════════════════════════════════════
# Быстрый стенд-элон запуск для тестирования
# ═══════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    import sys
    from PyQt6.QtWidgets import QApplication, QMainWindow, QPushButton

    app = QApplication(sys.argv)

    win = QMainWindow()
    win.setWindowTitle("Тест HtmlEditorDialog")
    btn = QPushButton("Открыть HTML-редактор", win)
    btn.setGeometry(100, 100, 200, 40)
    btn.clicked.connect(lambda: open_html_editor_dialog(win, theme="dark"))
    win.resize(400, 300)
    win.show()

    sys.exit(app.exec())