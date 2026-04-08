from PyQt6.QtWidgets import *
from PyQt6.QtWebEngineCore import *
from PyQt6.QtWebEngineWidgets import *
from PyQt6.QtGui import *
from PyQt6.QtCore import *
import json

# Импортируем шаблон рендера — с фоллбэком если модуль недоступен
# Import render template — with fallback if module is unavailable
try:
    from src.core.render import get_full_html_template
except ImportError:
    def get_full_html_template():
        return "<html><body><div id='content'></div></body></html>"


class TimelineEditorDialog(QDialog):
    """
    Диалог визуального редактора таймлайна с живым предпросмотром.
    Visual timeline editor dialog with live preview.
    """

    def __init__(self, parent=None, initial_code=""):
        super().__init__(parent)
        self.setWindowTitle("Редактор таймлайна")
        self.setModal(True)
        self.resize(1000, 800)

        layout = QVBoxLayout(self)

        # ── Основная панель шаблонов / Template selector toolbar ───
        toolbar = QHBoxLayout()
        toolbar.addWidget(QLabel("<b>Шаблоны:</b>"))

        self.templates_combo = QComboBox()
        self.templates_combo.addItems([
            "Пустой таймлайн",
            "История проекта",
            "Биография",
            "Расписание",
            "Исследование",
        ])
        self.templates_combo.currentTextChanged.connect(self.load_template)
        toolbar.addWidget(self.templates_combo)

        toolbar.addStretch()

        help_btn = QPushButton("❓ Справка")
        help_btn.setFixedWidth(100)
        help_btn.clicked.connect(self.show_example)
        toolbar.addWidget(help_btn)

        layout.addLayout(toolbar)

        # ─────────────────────────────────────────────────────────────
        # Панель вставки блоков / Block insertion toolbar
        # ─────────────────────────────────────────────────────────────

        # Строка 1: структурные блоки / Row 1: structural blocks
        comp_row1 = QHBoxLayout()
        comp_row1.setSpacing(4)

        lbl1 = QLabel("Блоки:")
        lbl1.setStyleSheet("font-weight: bold; min-width: 44px;")
        comp_row1.addWidget(lbl1)

        # Пары (метка, сниппет) для блочных элементов
        # (label, snippet) pairs for block-level elements
        block_snippets = [
            ("[l]",      "[l] [Дата]: Заголовок | Описание | color: #3498db\n"),
            ("[r]",      "[r] [Дата]: Заголовок | Описание | color: #2ecc71\n"),
            ("[c]",      "[c] [Дата]: Заголовок | Описание | icon: 🔥\n"),
            ("auto",     "[Дата]: Заголовок | Описание\n"),
            ("multi",    (
                "[multi {\n"
                "  [l] [Дата]: Левый блок | Описание | color: #9b59b6\n"
                "  [r] [Дата]: Правый блок | Описание | color: #e67e22\n"
                "}]\n"
            )),
            ("space",    "[space_1]\n"),
            ("space×2",  "[space_2]\n"),
            ("divider",  "[--- Название секции ---]\n"),
            ("note",     "[note: Текст встроенной заметки]\n"),
        ]
        for label, snippet in block_snippets:
            btn = QPushButton(label)
            btn.setFixedHeight(24)
            btn.setStyleSheet("padding: 0 6px; font-size: 11px;")
            btn.clicked.connect(lambda checked, s=snippet: self._insert_block(s))
            comp_row1.addWidget(btn)

        comp_row1.addStretch()
        layout.addLayout(comp_row1)

        # Строка 2: атрибуты / Row 2: inline attributes (appended to current line)
        comp_row2 = QHBoxLayout()
        comp_row2.setSpacing(4)

        lbl2 = QLabel("Атрибуты:")
        lbl2.setStyleSheet("font-weight: bold; min-width: 44px;")
        comp_row2.addWidget(lbl2)

        # Пары (метка, сниппет) для инлайн-атрибутов через пайп
        # (label, snippet) pairs for inline pipe attributes
        inline_snippets = [
            ("color",    " | color: #"),
            ("icon",     " | icon: 📌"),
            ("tags",     " | tags: тег1, тег2"),
            ("link",     " | link: https://"),
            ("img",      " | img: https://"),
            ("progress", " | progress: 50"),
            ("badge",    " | badge: new"),
            ("group",    " | group: Название секции"),
            ("muted",    " | muted"),
        ]
        for label, snippet in inline_snippets:
            btn = QPushButton(label)
            btn.setFixedHeight(24)
            btn.setStyleSheet("padding: 0 6px; font-size: 11px;")
            btn.clicked.connect(lambda checked, s=snippet: self._insert_inline(s))
            comp_row2.addWidget(btn)

        comp_row2.addStretch()
        layout.addLayout(comp_row2)

        # ─────────────────────────────────────────────────────────────
        # Основная область: редактор + превью / Main area: editor + preview
        # ─────────────────────────────────────────────────────────────

        self.splitter = QSplitter(Qt.Orientation.Vertical)

        # ── Редактор кода / Code editor ────────────────────────────
        self.code_edit = QTextEdit()
        font = QFont("Cascadia Code", 10)
        if not QFontInfo(font).exactMatch():
            font = QFont("Consolas", 10)  # фоллбэк / fallback
        self.code_edit.setFont(font)

        initial_text = initial_code if initial_code.strip() else self.get_default_template()
        self.code_edit.setPlainText(initial_text)
        self.code_edit.textChanged.connect(self.update_preview)

        # ── Контейнер превью / Preview container ───────────────────
        preview_widget = QWidget()
        preview_layout = QVBoxLayout(preview_widget)
        preview_layout.setContentsMargins(0, 5, 0, 0)
        preview_layout.addWidget(QLabel("<b>Предпросмотр:</b>"))

        self.preview_view = QWebEngineView()
        # Загружаем базовый шаблон один раз — рендер вызывается через JS
        # Load the base template once — rendering is invoked via JS
        self.preview_view.setHtml(get_full_html_template())
        preview_layout.addWidget(self.preview_view)

        self.splitter.addWidget(self.code_edit)
        self.splitter.addWidget(preview_widget)
        self.splitter.setSizes([300, 500])

        layout.addWidget(self.splitter)

        # ── Кнопки диалога / Dialog buttons ────────────────────────
        button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok |
            QDialogButtonBox.StandardButton.Cancel
        )
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)

        # ── Таймер задержки рендера / Debounce timer for preview ───
        # Обновляем не чаще чем раз в 300 мс, чтобы не тормозило при печати
        # Throttle updates to 300 ms to avoid re-rendering on every keystroke
        self.update_timer = QTimer()
        self.update_timer.setSingleShot(True)
        self.update_timer.timeout.connect(self._run_render)

        # Первичный рендер запускается после полной загрузки страницы
        # Initial render fires after the page finishes loading
        self.preview_view.loadFinished.connect(lambda: self.update_preview())

    # ─────────────────────────────────────────────────────────────
    # Шаблоны / Templates
    # ─────────────────────────────────────────────────────────────

    def get_default_template(self) -> str:
        """
        Возвращает стартовый шаблон для нового таймлайна.
        Returns the default template for a new timeline.
        """
        return (
            "```timeline\n"
            "title: Новый таймлайн\n"
            "layout: alternate\n\n"
            "[c] [Начало]: Добро пожаловать | Используйте этот редактор | icon: 🚀 | color: #3498db | badge: старт\n\n"
            "[--- Основные шаги ---]\n\n"
            "[l] [Шаг 1]: Пишите код | Слева вы видите исходный текст | color: #9b59b6 | progress: 33\n"
            "[r] [Шаг 2]: Смотрите превью | Справа результат рендеринга | color: #2ecc71 | progress: 66\n\n"
            "[note: Все изменения обновляются автоматически]\n\n"
            "[c] [Финал]: Готово | Нажмите OK для сохранения | color: #e74c3c | progress: 100\n"
            "```"
        )

    def load_template(self, name: str):
        """
        Загружает выбранный шаблон в редактор.
        Loads the selected template into the editor.
        """
        templates = {
            # ── История проекта / Project history ──────────────────
            "История проекта": (
                "```timeline\n"
                "title: Разработка MVP\n"
                "layout: alternate\n\n"
                "[c] [2023]: Инициация | Формирование команды | icon: 👥 | color: #8e44ad | badge: старт\n\n"
                "[--- Проектирование ---]\n\n"
                "[multi {\n"
                "  [l] [Янв]: Дизайн | Работа над UI/UX | color: #9b59b6 | group: Спринт 1 | progress: 100\n"
                "  [r] [Янв]: Архитектура | Проектирование БД | color: #34495e | group: Спринт 1 | progress: 100\n"
                "}]\n\n"
                "[--- Разработка ---]\n\n"
                "[l] [Фев]: Frontend | Разработка интерфейса | tags: React, TS | color: #2980b9 | progress: 80\n"
                "[r] [Март]: Backend | Реализация API | tags: Python, FastAPI | color: #27ae60 | progress: 60\n\n"
                "[note: Параллельная разработка — синхронизация каждые 2 недели]\n\n"
                "[space_1]\n\n"
                "[c] [Апрель]: Релиз v1.0 | Публичный запуск | icon: 🔥 | color: #e74c3c | badge: shipped | link: https://example.com\n"
                "```"
            ),
            # ── Биография / Biography ───────────────────────────────
            "Биография": (
                "```timeline\n"
                "title: Жизненный путь\n"
                "layout: left\n\n"
                "[--- Детство и юность ---]\n\n"
                "[1995]: Рождение | Начало истории | icon: 👶 | color: #e74c3c | badge: старт\n"
                "[space_1]\n"
                "[2012]: Школа | Окончание среднего образования | icon: 📚 | color: #3498db | progress: 25\n\n"
                "[--- Образование ---]\n\n"
                "[2017]: ВУЗ | Получение диплома магистра | icon: 🎓 | tags: IT, Software | color: #9b59b6 | progress: 50\n\n"
                "[note: 4 года учёбы, 2 стажировки, дипломная с отличием]\n\n"
                "[--- Карьера ---]\n\n"
                "[2019]: Первая работа | Junior Developer | color: #27ae60 | progress: 65 | group: Карьера\n"
                "[2022]: Рост | Senior Developer | color: #2ecc71 | progress: 80 | group: Карьера | badge: +1\n"
                "[space_1]\n"
                "[c] [Сегодня]: Текущий статус | Продолжаю расти | color: #f1c40f | icon: 💻 | progress: 100\n"
                "```"
            ),
            # ── Расписание / Schedule ───────────────────────────────
            "Расписание": (
                "```timeline\n"
                "title: Рабочий день\n"
                "layout: alternate\n\n"
                "[c] [07:00]: Подъём | Утренние ритуалы | icon: ☀️ | color: #f39c12\n\n"
                "[--- Утро ---]\n\n"
                "[multi {\n"
                "  [l] [09:00]: Почта | Проверка входящих | color: #3498db | group: Параллельно\n"
                "  [r] [09:00]: Stand-up | Командный созвон | icon: 📞 | color: #9b59b6 | group: Параллельно\n"
                "}]\n\n"
                "[l] [10:00]: Фокус-блок | Глубокая работа | color: #2ecc71 | progress: 0 | tags: Deep Work\n\n"
                "[--- Обед ---]\n\n"
                "[c] [13:00]: Обед | Перерыв и отдых | icon: 🍕 | color: #e67e22 | muted\n\n"
                "[--- День ---]\n\n"
                "[r] [14:00]: Ревью | Code review и PR | color: #1abc9c | tags: GitHub\n"
                "[l] [16:00]: 1-on-1 | Встреча с командой | icon: 💬 | color: #8e44ad | muted\n\n"
                "[note: Последний час — только документация]\n\n"
                "[c] [18:00]: Итоги | Планирование завтра | icon: ✅ | color: #27ae60 | badge: done\n"
                "```"
            ),
            # ── Исследование / Research ─────────────────────────────
            "Исследование": (
                "```timeline\n"
                "title: Научное исследование\n"
                "layout: alternate\n\n"
                "[c] [Q1 2024]: Тема | Формулировка гипотезы и целей | icon: 🔬 | color: #2980b9 | badge: старт\n\n"
                "[--- Подготовка ---]\n\n"
                "[l] [Янв]: Обзор литературы | 47 источников, 3 метаанализа | color: #8e44ad | progress: 100 | tags: Literature\n"
                "[r] [Фев]: Методология | Разработка протокола эксперимента | color: #2980b9 | progress: 100 | tags: Methods\n\n"
                "[--- Эксперимент ---]\n\n"
                "[note: Основной эксперимент — 12 недель, n=84]\n\n"
                "[multi {\n"
                "  [l] [Март]: Сбор данных | Контрольная группа | color: #27ae60 | group: Группы | progress: 85\n"
                "  [r] [Март]: Сбор данных | Экспериментальная группа | color: #e67e22 | group: Группы | progress: 72\n"
                "}]\n\n"
                "[--- Анализ ---]\n\n"
                "[l] [Май]: Статистика | ANOVA, p<0.05 | color: #c0392b | progress: 60 | tags: Stats, R\n"
                "[r] [Июнь]: Интерпретация | Обсуждение результатов | color: #16a085 | progress: 30\n\n"
                "[c] [Q3 2024]: Публикация | Подача в рецензируемый журнал | icon: 📄 | color: #f1c40f | badge: pending | progress: 10\n"
                "```"
            ),
        }
        if name in templates:
            self.code_edit.setPlainText(templates[name])

    # ─────────────────────────────────────────────────────────────
    # Справка / Help
    # ─────────────────────────────────────────────────────────────

    def show_example(self):
        """
        Показывает диалог со справкой по синтаксису таймлайна.
        Shows the timeline syntax reference dialog.
        """
        msg = QMessageBox(self)
        msg.setWindowTitle("Справка по Timeline")
        msg.setTextFormat(Qt.TextFormat.MarkdownText)
        msg.setText("""
### 📅 Справка по Timeline

**Базовая структура строки:**
`[позиция] [Дата]: Заголовок | Описание | атрибуты`

---

#### 📍 Позиционирование
* `[l]` — карточка слева
* `[r]` — карточка справа
* `[c]` — по центру оси (веха)
* *Без префикса* — авто-чередование (змейка)

#### ⚙️ Глобальные параметры
* `title: Текст` — заголовок над хронологией
* `layout: alternate` — змейка (по умолчанию)
* `layout: left` — все карточки слева
* `layout: right` — все карточки справа

---

#### 📦 Спецэлементы
* `[space_N]` — вертикальный промежуток (N = 1, 2, 3…)
* `[--- Текст ---]` — горизонтальный разделитель секции
* `[divider: Текст]` — то же самое, альтернативный синтаксис
* `[note: Текст]` — встроенная заметка без маркера
* `[multi { ... }]` — группа карточек в одну строку

#### 🎨 Атрибуты карточки (через `|`)
* `color: #hex` — цвет маркера и акцентов
* `icon: 🔥` — эмодзи или символ в маркере
* `img: url` — изображение в карточке
* `tags: a, b` — теги внизу карточки
* `link: url` — ссылка «→ подробнее»
* `progress: 0-100` — прогресс-бар под описанием
* `badge: текст` — цветной бейдж в углу карточки
* `group: текст` — маленькая подпись над карточкой
* `muted` — затемнить карточку (для фоновых событий)
        """)
        msg.exec()

    # ─────────────────────────────────────────────────────────────
    # Рендер и превью / Rendering and preview
    # ─────────────────────────────────────────────────────────────

    def update_preview(self):
        """
        Перезапускает таймер дебаунса; реальный рендер запустит _run_render.
        Restarts the debounce timer; actual rendering is done by _run_render.
        """
        # 300 мс задержка — компромисс между отзывчивостью и нагрузкой
        # 300 ms delay — balance between responsiveness and render load
        self.update_timer.start(300)

    def _run_render(self):
        """
        Вызывает JS-функцию render() в WebEngine для обновления превью.
        Calls the JS render() function in WebEngine to refresh the preview.
        """
        code    = self.code_edit.toPlainText()
        js_code = f"render({json.dumps(code)}, 'markdown', 'light');"
        self.preview_view.page().runJavaScript(js_code)

    # ─────────────────────────────────────────────────────────────
    # Вставка сниппетов в редактор / Snippet insertion into editor
    # ─────────────────────────────────────────────────────────────

    def get_code(self) -> str:
        """
        Возвращает текущий текст редактора.
        Returns the current editor text.
        """
        return self.code_edit.toPlainText()

    def _insert_block(self, text: str):
        """
        Вставляет блок (новая строка) на позицию курсора.
        Inserts a block snippet (new line) at the cursor position.
        """
        cursor = self.code_edit.textCursor()

        # Если курсор не в начале строки — переходим на следующую
        # If cursor is not at line start, move to end of block first
        if not cursor.atBlockStart():
            cursor.movePosition(QTextCursor.MoveOperation.EndOfBlock)
            cursor.insertText("\n")

        cursor.insertText(text)
        self.code_edit.setTextCursor(cursor)
        self.code_edit.setFocus()

    def _insert_inline(self, text: str):
        """
        Вставляет атрибут в конец текущей строки (перед переносом).
        Appends an inline attribute to the end of the current line.
        """
        cursor = self.code_edit.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.EndOfBlock)
        cursor.insertText(text)
        self.code_edit.setTextCursor(cursor)
        self.code_edit.setFocus()