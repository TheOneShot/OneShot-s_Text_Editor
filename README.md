# 📝 OneShot's Text Editor

> A full-featured Markdown editor with live preview, knowledge graph, canvas, Mermaid, LaTeX, and export tools.

---

## 🇬🇧 English

### Overview

**OneShot's Text Editor** is a powerful Markdown editor built for knowledge management. It combines a rich editing experience with live HTML preview, a backlink/graph system, a visual canvas for block-notes, and advanced export capabilities.

---

### Interface

| Area | Description |
|---|---|
| **Ribbon Panel** | Top toolbar with tabs and button groups. Can be collapsed with ▲/▼. |
| **File Panel** | Project file tree on the left. Supports drag & drop, context menu, and filtering. |
| **Editor** | Main editing area with Markdown syntax highlighting, line numbers, bookmarks, and change indicators. |
| **Preview** | Live HTML render on the right. Supports Mermaid, LaTeX, timelines. Can be detached to a separate window. |
| **Status Bar** | Shows cursor position / word count / char count / file size / session / autosave / theme. Position is configurable. |
| **Graph Mini-Panel** | Persistent panel in the ribbon: backlinks, tags, incoming/outgoing links for the current file. |

---

### Modes

- **Editor (Markdown)** — standard mode with live preview.
- **Canvas** — visual map of block-notes (`.json`). Activated via the ribbon button.

---

### Ribbon Tabs

The ribbon includes a **Quick Access Bar** (📁 📂 💾 ↶ ↷) and **6 tabs**. In the top-right corner — **🔍 Command Search** to find any command by name.

| Tab | Groups & Key Elements |
|---|---|
| **🏠 Home** | File: New, Open, Save, Save As, Export · Edit: Undo, Redo, Cut, Copy, Paste, Select All · Headings: H1–H6 · Elements: Table, Image, Formula, Diagram, HTML, YAML, Timeline · Links: Link, Wiki-link, Footnote · Extra: Callout, Color, Timestamp, Details |
| **🔧 Tools** | Generate: Random chars, Random YAML, Front Matter · Colorize: colorize selection (HEX, markers, formatting) · Shuffle: Case, Words, Chars · Spaces: whitespace management |
| **🎨 Format** | Text: Bold, Italic, Code, Strikethrough, Case · Markers: Highlight with color picker · Lists: Bullet, Numbered, Checklist, Quote · Blocks: Code block, Divider, 🧹 Clear formatting |
| **👁️ View** | Display: 💡 Syntax highlighting, 🔍 Find & Replace · File system: Open folder, File's folder, Refresh tree · Export: HTML, PDF, DOCX, EPUB, LaTeX · Help: 📋 Logs, 📊 Stats, ❓ Help |
| **⚙️ Settings** | Theme / Editor: theme selector, font size, syntax highlighting · Interface: status bar position, content alignment, disable preview, word wrap, change indicators, auto-clear indicators · Autosave: on/off + interval · Writer mode: writer mode + canvas width, typewriter mode + key sounds |

---

### Key Features

| Feature | Description |
|---|---|
| **Live Preview** | Instant HTML rendering of Markdown as you type |
| **Mermaid Diagrams** | Flowcharts, sequence diagrams, Gantt, pie charts, class & state diagrams |
| **LaTeX / KaTeX** | Inline `$...$` and block `$$...$$` math formulas |
| **Timelines** | Custom timeline blocks rendered in preview |
| **Canvas** | Visual board of interconnected block-notes (`.json`) |
| **Knowledge Graph** | Backlinks, tags, and incoming/outgoing link tracking per file |
| **Wiki-links** | `[[filename]]` style internal links |
| **YAML Front Matter** | Structured metadata with live preview dialog (`Ctrl+Y`) |
| **Export** | HTML, PDF, DOCX, EPUB, LaTeX |
| **16 Themes** | Light, dark and custom themes |
| **Writer / Typewriter Mode** | Distraction-free writing with optional key sounds |
| **Autosave** | Configurable interval (seconds / minutes / hours) |
| **Command Search** | Instant search across all ribbon commands |

---

### Markdown Support

Full CommonMark syntax plus extensions:

- Headings `# H1` – `###### H6`
- **Bold**, *italic*, ~~strikethrough~~, `inline code`
- Ordered and unordered lists, checklists `- [ ]`
- Tables, blockquotes, horizontal rules
- Fenced code blocks with language highlighting
- Links `[text](url)`, images `![alt](url)`
- Footnotes `[^1]`, callouts, colored text
- Wiki-links `[[page]]`

---

### Mermaid Quick Reference

````markdown
```mermaid
graph TD
    A[Start] --> B{Condition}
    B -->|Yes| C[Action 1]
    B -->|No| D[Action 2]
```
````

Supported diagram types: `graph`, `sequenceDiagram`, `gantt`, `pie`, `classDiagram`, `stateDiagram-v2`

Full docs: https://mermaid.js.org

---

### LaTeX / KaTeX Quick Reference

```
Inline:  $E = mc^2$
Block:   $$\int_{-\infty}^{\infty} e^{-x^2} dx = \sqrt{\pi}$$
```

Full docs: https://katex.org/docs/supported.html

---

### Keyboard Shortcuts

| Shortcut | Action |
|---|---|
| `Ctrl+N` | New file |
| `Ctrl+O` | Open file |
| `Ctrl+S` | Save |
| `Ctrl+Shift+S` | Save As |
| `Ctrl+Z` / `Ctrl+Y` | Undo / Redo |
| `Ctrl+F` | Find & Replace |
| `Ctrl+Y` | YAML Front Matter dialog |
| `F1` | Open Help |

---

### Export Formats

| Format | Notes |
|---|---|
| **HTML** | Self-contained file with styles |
| **PDF** | Print-quality export |
| **DOCX** | Microsoft Word compatible |
| **EPUB** | E-reader format |
| **LaTeX** | `.tex` source file |

---

### YAML Front Matter

Press `Ctrl+Y` to open the Front Matter dialog. Available fields:

| Field | Description |
|---|---|
| `file` | Filename (auto-filled if saved) |
| `path` | Folder path (auto-filled) |
| `author` | Author(s), comma-separated. Auto-fills with system username. |
| `created` | Date and/or time |
| `status` | `active`, `draft`, `archived`, `review`, `done`, `wip`, or custom |
| `tags` | Comma-separated → `[tag1, tag2]` |
| `details` | Arbitrary description string |

Custom fields and nested sections can be added via **+ Field** and **+ Section** buttons. The YAML preview updates in real time.

---

---

## 🇷🇺 Русский

### Обзор

**OneShot's Text Editor** — полнофункциональный текстовый редактор для Markdown с поддержкой управления знаниями. Сочетает в себе мощный редактор с живым HTML-предпросмотром, систему обратных ссылок и графа знаний, визуальный холст для блок-заметок и расширенные инструменты экспорта.

---

### Интерфейс

| Область | Описание |
|---|---|
| **Ribbon-панель** | Верхняя лента инструментов с вкладками и группами кнопок. Скрывается кнопкой ▲/▼. |
| **Файловая панель** | Дерево проекта слева. Поддерживает Drag & Drop, контекстное меню и фильтрацию. |
| **Редактор** | Основная область ввода с подсветкой синтаксиса Markdown, нумерацией строк, закладками и индикаторами изменений. |
| **Предпросмотр** | Живой HTML-рендер справа. Поддерживает Mermaid, LaTeX, таймлайны. Можно вынести в отдельное окно. |
| **Статус-бар** | Курсор / слова / символы / размер / сессия / автосохранение / тема. Позиция настраивается. |
| **Мини-панель графа** | Постоянная панель в ribbon: обратные ссылки, теги, входящие/исходящие связи текущего файла. |

---

### Режимы работы

- **Редактор (Markdown)** — стандартный режим с живым предпросмотром.
- **Холст (Canvas)** — визуальная карта блок-заметок (`.json`). Активируется кнопкой в ribbon.

---

### Вкладки Ribbon

Ribbon включает **строку быстрого доступа** (📁 📂 💾 ↶ ↷) и **6 вкладок**. В правом верхнем углу — **🔍 Поиск команд** для быстрого поиска любой команды по названию.

| Вкладка | Группы и основные элементы |
|---|---|
| **🏠 Главная** | Файл: Новый, Открыть, Сохранить, Сохр. как, Экспорт · Правка: Отменить, Повторить, Вырезать, Копировать, Вставить, Выд. всё · Заголовки: H1–H6 · Элементы: Таблица, Картинка, Формула, Диаграмма, HTML, YAML, Timeline · Ссылки: Ссылка, Wiki-ссылка, Сноска · Дополнительно: Callout, Цвет, Время, Details |
| **🔧 Доп.инструменты** | Генерация: Рандом символы, Рандом YAML, Front Matter · Раскраска: Раскрасить выделение (HEX, маркеры, форматирование) · Перемешивание: Регистры, Слова, Символы · Пробелы: управление пробелами |
| **🎨 Формат** | Текст: Жирный, Курсив, Код, Зачёркнутый, Регистр · Маркеры: Маркер с выбором цвета · Списки: Маркированный, Нумерованный, Чеклист, Цитата · Блоки: Код-блок, Разделитель, 🧹 Очистить форматирование |
| **👁️ Вид** | Отображение: 💡 Подсветка синтаксиса, 🔍 Поиск и замена · Файловая система: Открыть папку, Папка файла, Обновить дерево · Экспорт: HTML, PDF, DOCX, EPUB, LaTeX · Помощь: 📋 Логи, 📊 Статистика, ❓ Справка |
| **⚙️ Настройки** | Тема / Редактор: выбор темы, размер шрифта, подсветка синтаксиса · Интерфейс: положение статус-бара, выравнивание контента, выкл. превью, перенос строк, индикаторы изменений, авто-очистка индикаторов · Автосохр.: вкл/выкл + интервал (секунды/минуты/часы) · Писатель: режим писателя + ширина полотна, пишущая машинка + звук клавиш |

---

### Ключевые возможности

| Функция | Описание |
|---|---|
| **Живой предпросмотр** | Мгновенный HTML-рендер Markdown по мере ввода |
| **Диаграммы Mermaid** | Блок-схемы, sequence, Gantt, pie, class, state-диаграммы |
| **LaTeX / KaTeX** | Инлайн `$...$` и блочные `$$...$$` математические формулы |
| **Таймлайны** | Пользовательские блоки таймлайна в предпросмотре |
| **Холст (Canvas)** | Визуальная доска взаимосвязанных блок-заметок (`.json`) |
| **Граф знаний** | Обратные ссылки, теги, отслеживание входящих/исходящих связей |
| **Wiki-ссылки** | Внутренние ссылки в стиле `[[имя файла]]` |
| **YAML Front Matter** | Структурированные метаданные с живым предпросмотром (`Ctrl+Y`) |
| **Экспорт** | HTML, PDF, DOCX, EPUB, LaTeX |
| **16 тем** | Светлые, тёмные и пользовательские темы |
| **Режим писателя / машинки** | Режим без отвлечений с опциональными звуками клавиш |
| **Автосохранение** | Настраиваемый интервал (секунды / минуты / часы) |
| **Поиск команд** | Мгновенный поиск по всем командам ribbon |

---

### Поддержка Markdown

Полный синтаксис CommonMark плюс расширения:

- Заголовки `# H1` – `###### H6`
- **Жирный**, *курсив*, ~~зачёркнутый~~, `инлайн-код`
- Маркированные и нумерованные списки, чеклисты `- [ ]`
- Таблицы, цитаты, горизонтальные разделители
- Блоки кода с подсветкой синтаксиса
- Ссылки `[текст](url)`, изображения `![alt](url)`
- Сноски `[^1]`, callout-блоки, цветной текст
- Wiki-ссылки `[[страница]]`

---

### Краткий справочник Mermaid

````markdown
```mermaid
graph TD
    A[Начало] --> B{Условие}
    B -->|Да| C[Действие 1]
    B -->|Нет| D[Действие 2]
```
````

Поддерживаемые типы: `graph`, `sequenceDiagram`, `gantt`, `pie`, `classDiagram`, `stateDiagram-v2`

Полная документация: https://mermaid.js.org

---

### Краткий справочник LaTeX / KaTeX

```
Инлайн:  $E = mc^2$
Блочный: $$\int_{-\infty}^{\infty} e^{-x^2} dx = \sqrt{\pi}$$
```

Полная документация: https://katex.org/docs/supported.html

---

### Горячие клавиши

| Клавиша | Действие |
|---|---|
| `Ctrl+N` | Новый файл |
| `Ctrl+O` | Открыть файл |
| `Ctrl+S` | Сохранить |
| `Ctrl+Shift+S` | Сохранить как |
| `Ctrl+Z` / `Ctrl+Y` | Отменить / Повторить |
| `Ctrl+F` | Поиск и замена |
| `Ctrl+Y` | Диалог YAML Front Matter |
| `F1` | Открыть справку |

---

### Форматы экспорта

| Формат | Примечание |
|---|---|
| **HTML** | Самодостаточный файл со стилями |
| **PDF** | Экспорт в полиграфическом качестве |
| **DOCX** | Совместимость с Microsoft Word |
| **EPUB** | Формат для электронных книг |
| **LaTeX** | Исходный файл `.tex` |

---

### YAML Front Matter

Нажмите `Ctrl+Y` для открытия диалога Front Matter. Доступные поля:

| Поле | Описание |
|---|---|
| `file` | Имя файла (автозаполнение при сохранённом файле) |
| `path` | Путь к папке (автозаполнение) |
| `author` | Автор(ы) через запятую. Автозаполняется именем системного пользователя. |
| `created` | Дата и/или время |
| `status` | `active`, `draft`, `archived`, `review`, `done`, `wip` или произвольное |
| `tags` | Теги через запятую → `[тег1, тег2]` |
| `details` | Произвольная строка описания |

Пользовательские поля и вложенные секции добавляются кнопками **+ Поле** и **+ Секция**. Предпросмотр YAML обновляется в реальном времени.

---

*OneShot's Text Editor — made with ❤️*