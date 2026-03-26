# templates.py
# HTML-шаблоны справки для OneShot's Text Editor
# Используются в modules/help_dialog.py (класс HelpDialog)
# и в main.py (HELP_HTML, MERMAID_HELP_HTML, LATEX_HELP_HTML)

# ──────────────────────────────────────────────────────────────────────────────
# Общие стили — применяются во всех вкладках
# ──────────────────────────────────────────────────────────────────────────────
_BASE_CSS = """
<style>
* { box-sizing: border-box; margin: 0; padding: 0; }
body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, sans-serif;
    font-size: 14px;
    line-height: 1.7;
    color: #24292e;
    background: #fff;
    padding: 24px 32px;
    max-width: 860px;
}
h1 { font-size: 24px; color: #0366d6; border-bottom: 2px solid #e1e4e8; padding-bottom: 10px; margin-bottom: 20px; }
h2 { font-size: 18px; color: #0366d6; margin-top: 28px; margin-bottom: 12px; border-bottom: 1px solid #e1e4e8; padding-bottom: 6px; }
h3 { font-size: 15px; color: #24292e; margin-top: 18px; margin-bottom: 8px; }
p  { margin-bottom: 10px; }
ul, ol { padding-left: 24px; margin-bottom: 12px; }
li { margin-bottom: 4px; }
code {
    background: #f6f8fa;
    border: 1px solid #e1e4e8;
    border-radius: 4px;
    padding: 1px 6px;
    font-family: 'Consolas', 'SFMono-Regular', monospace;
    font-size: 13px;
    color: #e36209;
}
pre {
    background: #f6f8fa;
    border: 1px solid #e1e4e8;
    border-radius: 6px;
    padding: 16px;
    overflow-x: auto;
    margin: 12px 0;
    font-family: 'Consolas', 'SFMono-Regular', monospace;
    font-size: 13px;
    line-height: 1.5;
}
pre code { background: none; border: none; padding: 0; color: #24292e; }
table {
    width: 100%;
    border-collapse: collapse;
    margin: 14px 0;
    font-size: 13px;
}
th {
    background: #f6f8fa;
    border: 1px solid #e1e4e8;
    padding: 8px 12px;
    text-align: left;
    font-weight: 600;
    color: #0366d6;
}
td {
    border: 1px solid #e1e4e8;
    padding: 7px 12px;
    vertical-align: top;
}
tr:nth-child(even) td { background: #fafbfc; }
.tip {
    background: #f1f8ff;
    border-left: 4px solid #0366d6;
    padding: 10px 14px;
    border-radius: 0 6px 6px 0;
    margin: 12px 0;
    font-size: 13px;
}
.warn {
    background: #fffbdd;
    border-left: 4px solid #f9c513;
    padding: 10px 14px;
    border-radius: 0 6px 6px 0;
    margin: 12px 0;
    font-size: 13px;
}
.note {
    background: #f0fff4;
    border-left: 4px solid #28a745;
    padding: 10px 14px;
    border-radius: 0 6px 6px 0;
    margin: 12px 0;
    font-size: 13px;
}
kbd {
    display: inline-block;
    background: #f6f8fa;
    border: 1px solid #c8ced3;
    border-bottom: 2px solid #c8ced3;
    border-radius: 4px;
    padding: 1px 7px;
    font-family: 'Consolas', monospace;
    font-size: 12px;
    color: #444d56;
}
a { color: #0366d6; text-decoration: none; }
a:hover { text-decoration: underline; }
hr { border: none; border-top: 1px solid #e1e4e8; margin: 20px 0; }
.badge {
    display: inline-block;
    background: #0366d6;
    color: #fff;
    border-radius: 12px;
    padding: 1px 9px;
    font-size: 11px;
    font-weight: 600;
    margin-left: 4px;
    vertical-align: middle;
}
.badge-green { background: #28a745; }
.badge-orange { background: #e36209; }
</style>
"""

# ══════════════════════════════════════════════════════════════════════════════
# Вкладка 1 — Обзор
# ══════════════════════════════════════════════════════════════════════════════
HELP_OVERVIEW_HTML = _BASE_CSS + """
<h1>📖 OneShot's Text Editor — Обзор возможностей</h1>

<p><strong>OneShot's Text Editor</strong> — полнофункциональный текстовый редактор для Markdown с поддержкой расширенных возможностей для управления знаниями. Он сочетает в себе мощь Markdown с живым предпросмотром, системой обратных ссылок и расширенными инструментами для работы со знаниями.</p>

<h2>Интерфейс</h2>

<table>
  <tr><th>Область</th><th>Описание</th></tr>
  <tr><td><strong>Ribbon-панель</strong></td><td>Верхняя лента инструментов с вкладками и группами кнопок. Скрывается кнопкой ▲/▼.</td></tr>
  <tr><td><strong>Файловая панель</strong></td><td>Дерево проекта слева. Drag &amp; Drop файлов, контекстное меню, фильтр.</td></tr>
  <tr><td><strong>Редактор</strong></td><td>Основная область ввода с подсветкой Markdown, нумерацией строк, закладками, индикаторами изменений.</td></tr>
  <tr><td><strong>Предпросмотр</strong></td><td>Живой HTML-рендер справа. Поддерживает Mermaid, LaTeX, таймлайны. Можно вынести в отдельное окно.</td></tr>
  <tr><td><strong>Статус-бар</strong></td><td>Курсор / слова / символы / размер / сессия / автосохранение / тема. Позиция настраивается.</td></tr>
  <tr><td><strong>Мини-панель графа</strong></td><td>Постоянная панель справа в ribbon: обратные ссылки, теги, входящие/исходящие связи текущего файла.</td></tr>
</table>

<h2>Режимы работы</h2>

<ul>
  <li><strong>Редактор (Markdown)</strong> — стандартный режим с предпросмотром.</li>
  <li><strong>Холст (Canvas)</strong> <span class="badge badge-orange">Legacy</span> — визуальная карта блок-заметок (.json). Отключён по умолчанию. Включается через <strong>⚙️ Настройки → Устаревшие возможности</strong>, после чего кнопка 🎨 появится в активити-баре. Требует перезапуска.</li>
</ul>

<h2>Ribbon-панель: вкладки и группы</h2>

<p>Ribbon содержит <strong>строку быстрого доступа</strong> (📁 📂 💾 ↶ ↷) и <strong>6 вкладок</strong>. В правом верхнем углу — кнопка <strong>🔍 Поиск команд</strong> для быстрого поиска любой команды по названию.</p>

<table>
  <tr><th>Вкладка</th><th>Группы и основные элементы</th></tr>
  <tr>
    <td><strong>🏠 Главная</strong></td>
    <td>
      <b>Файл:</b> Новый, Открыть, Сохранить, Сохр. как, Экспорт<br>
      <b>Правка:</b> Отменить, Повторить, Вырезать, Копировать, Вставить, Выд. всё<br>
      <b>Заголовки:</b> H1 – H6<br>
      <b>Элементы:</b> Таблица, Картинка, Формула, Диаграмма, HTML, YAML, Timeline<br>
      <b>Ссылки:</b> Ссылка, Wiki-ссылка, Сноска<br>
      <b>Дополнительно:</b> Callout, Цвет, Время, Details
    </td>
  </tr>
  <tr>
    <td><strong>🔧 Доп.инструменты</strong></td>
    <td>
      <b>Генерация:</b> Рандом символы, Рандом YAML, Front Matter<br>
      <b>Раскраска:</b> Раскрасить выделение (HEX, маркеры, форматирование)<br>
      <b>Перемешивание:</b> Регистры, Слова, Символы<br>
      <b>Пробелы:</b> Управление пробелами
    </td>
  </tr>
  <tr>
    <td><strong>🎨 Формат</strong></td>
    <td>
      <b>Текст:</b> Жирный, Курсив, Код, Зачёркнутый, Aa Регистр<br>
      <b>Маркеры:</b> Маркер с выбором цвета<br>
      <b>Списки:</b> Маркированный, Нумерованный, Чеклист, Цитата<br>
      <b>Блоки:</b> Код-блок, Разделитель, 🧹 Очистить форматирование
    </td>
  </tr>
  <tr>
    <td><strong>👁️ Вид</strong></td>
    <td>
      <b>Отображение:</b> 💡 Подсветка синтаксиса, 🔍 Поиск и замена<br>
      <b>Файловая система:</b> Открыть папку, Папка файла, Обновить дерево<br>
      <b>Экспорт:</b> HTML, PDF, DOCX, EPUB, LaTeX<br>
      <b>Помощь:</b> 📋 Логи, 📊 Статистика, ❓ Справка
    </td>
  </tr>
  <tr>
    <td><strong>⚙️ Настройки</strong></td>
    <td>
      <b>Тема / Ред.:</b> выбор темы, размер шрифта, подсветка синтаксиса<br>
      <b>Интерфейс:</b> положение статус-бара, выравнивание контента, выкл. превью, перенос строк, индикаторы изменений, авто-очистка индикаторов<br>
      <b>Автосохр.:</b> вкл/выкл + интервал (секунды/минуты/часы)<br>
      <b>Писатель:</b> режим писателя + ширина полотна, пишущая машинка + звук клавиш
    </td>
  </tr>
</table>

<div class="tip">💡 <strong>Поиск команд:</strong> кнопка «🔍 Поиск команд» в правом верхнем углу ribbon открывает всплывающую панель — начните вводить название команды, нажмите <kbd>Enter</kbd> для выполнения. Работает по всем 6 вкладкам ribbon.</div>

<h2>Ключевые возможности</h2>

<table>
  <tr><th>Функция</th><th>Краткое описание</th></tr>
  <tr><td>Мультипанели</td><td>Несколько редакторов рядом, tear-off в отдельное окно, сессия сохраняется.</td></tr>
  <tr><td>Граф знаний</td><td>Автоматический граф wiki-ссылок <code>[[Файл]]</code> с PageRank, YAML-вкладкой и метаданными.</td></tr>
  <tr><td>Таймлайн</td><td>Встроенный визуальный редактор хронологий с живым предпросмотром.</td></tr>
  <tr><td>Плавающие заметки</td><td>Быстрые стикеры поверх других окон, не теряются при переключении.</td></tr>
  <tr><td>Темы</td><td>16 встроенных тем, включая ChaosUltra с динамической перекраской.</td></tr>
  <tr><td>Автосохранение</td><td>Настраиваемый интервал с обратным отсчётом в статус-баре.</td></tr>
  <tr><td>Экспорт</td><td>HTML, PDF, DOCX, EPUB, LaTeX через встроенный рендер и Pandoc.</td></tr>
  <tr><td>Чекбоксы</td><td>Интерактивные — клик в предпросмотре сохраняет состояние в файл.</td></tr>
  <tr><td>Zettelkasten</td><td>Создание заметок с уникальным ID-префиксом и YAML front-matter.</td></tr>
  <tr><td>Импорт</td><td>Конвертация HTML, DOCX, TXT в Markdown.</td></tr>
  <tr><td>Доп. инструменты</td><td>Генератор символов, пословная раскраска HEX-тегами, перемешивание регистров/слов/символов, управление пробелами, YAML front-matter.</td></tr>
  <tr><td>Индикаторы изменений</td><td>Цветная полоска в gutterе: оранжевый — изменено, зелёный — сохранено.</td></tr>
  <tr><td>Режим писателя</td><td>Центрирует полотно текста с настраиваемой шириной. Пишущая машинка удерживает строку по центру.</td></tr>
</table>

<h2>Быстрый старт</h2>

<ol>
  <li>Откройте рабочую папку: <strong>кнопка 📂 → «Открыть папку»</strong>.</li>
  <li>Двойной клик по файлу в дереве — открывает его в новой вкладке.</li>
  <li>Пишите Markdown — предпросмотр обновляется автоматически (задержка 600 мс).</li>
  <li>Сохраняйте: <kbd>Ctrl</kbd>+<kbd>S</kbd>. Автосохранение работает по таймеру.</li>
  <li>Для wiki-ссылок используйте <code>[[Имя заметки]]</code>.</li>
</ol>

<div class="tip">💡 <strong>Совет:</strong> Нажмите <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>I</kbd>, чтобы увидеть подробную статистику текущего документа.</div>
"""

# ══════════════════════════════════════════════════════════════════════════════
# Вкладка 2 — Markdown-синтаксис
# ══════════════════════════════════════════════════════════════════════════════
HELP_MARKDOWN_HTML = _BASE_CSS + """
<h1>📝 Markdown-синтаксис</h1>

<h2>Заголовки</h2>
<pre><code># Заголовок 1
## Заголовок 2
### Заголовок 3
#### Заголовок 4</code></pre>

<h2>Форматирование текста</h2>
<table>
  <tr><th>Синтаксис</th><th>Результат</th><th>Горячая клавиша / Ribbon</th></tr>
  <tr><td><code>**жирный**</code></td><td><strong>жирный</strong></td><td><kbd>Ctrl</kbd>+<kbd>B</kbd></td></tr>
  <tr><td><code>*курсив*</code></td><td><em>курсив</em></td><td><kbd>Ctrl</kbd>+<kbd>I</kbd></td></tr>
  <tr><td><code>`код`</code></td><td><code>код</code></td><td><kbd>Ctrl</kbd>+<kbd>K</kbd></td></tr>
  <tr><td><code>~~зачёркнутый~~</code></td><td><del>зачёркнутый</del></td><td>Формат → Зачёркнутый</td></tr>
  <tr><td><code>==выделенный==</code></td><td>выделенный (маркер)</td><td>Формат → Маркер</td></tr>
  <tr><td><code>==текст==[к]</code></td><td>красный маркер</td><td>Формат → Маркер (с цветом)</td></tr>
</table>

<p>Коды цвета маркеров: <code>[к]</code> красный, <code>[с]</code> синий, <code>[з]</code> зелёный,
<code>[р]</code> розовый, <code>[ж]</code> жёлтый, <code>[г]</code> голубой, <code>[б]</code> серый.</p>

<h2>Списки</h2>
<pre><code>- Маркированный пункт
* Ещё один
+ И ещё

1. Нумерованный пункт
2. Второй пункт

- [ ] Задача не выполнена
- [x] Задача выполнена</code></pre>

<div class="tip">💡 Чекбоксы в предпросмотре <strong>кликабельны</strong> — состояние автоматически сохраняется в файл.</div>

<h2>Ссылки и изображения</h2>
<pre><code>[Текст ссылки](https://example.com)
![Альтернативный текст](путь/к/картинке.png)
[[Имя заметки]]          ← wiki-ссылка (граф знаний)
[[Имя заметки|Подпись]]  ← с альтернативным текстом
[[Файл#Заголовок]]       ← ссылка на раздел файла</code></pre>

<h2>Блоки кода</h2>
<pre><code>```python
def hello():
    print("Hello, World!")
```

```mermaid
graph TD
    A --> B --> C
```</code></pre>

<h2>Цитаты и Callouts</h2>
<pre><code>&gt; Обычная цитата

&gt; [!NOTE]
&gt; Информационный блок

&gt; [!WARNING]
&gt; Предупреждение

&gt; [!TIP]
&gt; Подсказка

&gt; [!CAUTION]
&gt; Внимание!

&gt; [!INFO]
&gt; Дополнительная информация</code></pre>

<h2>Таблицы</h2>
<pre><code>| Колонка 1 | Колонка 2 | Колонка 3 |
|-----------|:---------:|----------:|
| Лево      | Центр     |     Право |
| Данные    | Данные    |    Данные |</code></pre>

<h2>YAML Front-Matter</h2>
<p>Блок метаданных в начале файла между двумя строками <code>---</code>. Отображается в предпросмотре как красивая интерактивная карточка.</p>
<pre><code>---
file: Великий хаб.md
path: "C:/Projects/MD folder"
author: theon, TheOneShot
created: 2026-02-08 22:09
status: active
tags: [хаб, важно, приоритет_1]
details: это YAML front-matter

# Вложенные секции (любая глубина)
priority:
  index: 4522
  group: pending
  color: value_88

format:
  id: 1989
  mode: true
  category: auto
---

Основной текст документа...</code></pre>

<h3>Поддерживаемые типы значений</h3>
<table>
  <tr><th>Тип</th><th>Примеры</th><th>Отображение в превью</th></tr>
  <tr><td>Строка</td><td><code>active</code>, <code>"C:/path"</code></td><td>Обычный текст, кавычки скрываются</td></tr>
  <tr><td>Булево</td><td><code>true</code>, <code>false</code></td><td><span style="color:#4ec94e">зелёный</span> / <span style="color:#e06c75">красный</span> жирный</td></tr>
  <tr><td>Число</td><td><code>1337</code>, <code>41.53</code></td><td>Голубоватый цвет</td></tr>
  <tr><td>Null</td><td><code>null</code>, <code>none</code>, <code>unknown</code>, <code>~</code></td><td>Серый курсив</td></tr>
  <tr><td>Массив</td><td><code>[тег1, тег2, тег3]</code></td><td>Каждый элемент — отдельная «пилюля»</td></tr>
  <tr><td>Вложенная секция</td><td><code>priority:\n  index: 42</code></td><td>Раскрываемый блок со стрелкой ▶</td></tr>
</table>

<p>Вложенные секции в превью кликабельны — стрелка ▶ сворачивает/разворачивает содержимое. Счётчик в скобках показывает число полей внутри секции.</p>

<div class="tip">💡 YAML-карточка в предпросмотре автоматически окрашивается в цвета активной темы через CSS-переменные — выглядит гармонично в любой из 16 тем.</div>

<h2>Дополнительные элементы</h2>
<pre><code>---          ← горизонтальная линия

[^1]         ← ссылка на сноску
[^1]: Текст сноски

&lt;details&gt;
&lt;summary&gt;Заголовок спойлера&lt;/summary&gt;
Скрытый текст
&lt;/details&gt;

&lt;span style="color: #e36209"&gt;Цветной текст&lt;/span&gt;</code></pre>

<h2>Математика (LaTeX)</h2>
<pre><code>Инлайн: $E = mc^2$

Блок:
$$
\\int_{-\\infty}^{\\infty} e^{-x^2} dx = \\sqrt{\\pi}
$$</code></pre>

<h2>Теги</h2>
<pre><code>#тег   #важное   #проект/подпроект</code></pre>

<h2>Подсветка синтаксиса в редакторе</h2>
<p>Редактор подсвечивает все элементы Markdown в реальном времени. Цвета адаптируются к активной теме (все 16 тем имеют собственную палитру). Элементы подсветки:</p>
<table>
  <tr><th>Элемент</th><th>Визуальное оформление</th></tr>
  <tr><td>Заголовки <code># ## ###</code></td><td>Цвет акцента + жирный</td></tr>
  <tr><td>Жирный <code>**текст**</code></td><td>Жирный</td></tr>
  <tr><td>Курсив <code>*текст*</code></td><td>Курсив</td></tr>
  <tr><td>Инлайн-код <code>`код`</code></td><td>Моноширинный шрифт, оранжевый</td></tr>
  <tr><td>Блоки кода ` ``` `</td><td>Моноширинный шрифт</td></tr>
  <tr><td>Ссылки <code>[текст](url)</code></td><td>Подчёркнутые</td></tr>
  <tr><td>Изображения <code>![alt](url)</code></td><td>Зелёный</td></tr>
  <tr><td>Списки <code>- * 1.</code></td><td>Фиолетовый / красный</td></tr>
  <tr><td>Цитаты <code>&gt;</code> и callouts</td><td>Курсив + цвет по типу callout</td></tr>
  <tr><td>Wiki-ссылки <code>[[файл]]</code></td><td>Фиолетовый</td></tr>
  <tr><td>Сноски <code>[^1]</code></td><td>Оранжевый</td></tr>
  <tr><td>Теги <code>#тег</code></td><td>Жирный оранжевый</td></tr>
  <tr><td>Маркеры <code>==текст==[к]</code></td><td>Цветной фон по коду ([к]=красный и т.д.)</td></tr>
  <tr><td>LaTeX <code>$формула$</code></td><td>Оранжево-красный</td></tr>
  <tr><td>Блоки <code>```timeline</code></td><td>Розово-красный</td></tr>
  <tr><td>YAML front-matter</td><td>Ключи — красный, bool — зелёный/красный, числа — голубой, null — серый курсив, фон — отдельный цвет</td></tr>
  <tr><td>HTML-теги <code>&lt;span&gt;</code>, HEX <code>#ff0000</code></td><td>Серый / желтоватый</td></tr>
  <tr><td><code>&lt;details&gt;</code></td><td>Сине-серый</td></tr>
</table>
<div class="tip">💡 Подсветку можно отключить: Ribbon → Вид → 💡 Подсветка, или через чекбокс «Подсветка» в вкладке ⚙️ Настройки.</div>
"""

# ══════════════════════════════════════════════════════════════════════════════
# Вкладка 3 — Специальные возможности
# ══════════════════════════════════════════════════════════════════════════════
HELP_SPECIAL_HTML = _BASE_CSS + """
<h1>✨ Специальные возможности</h1>

<h2>🗂️ Таймлайн</h2>
<p>Вставляется через <strong>Ribbon → Главная → Timeline</strong>, которая открывает визуальный редактор (1000×800 px) с живым предпросмотром. Таймлайн также можно редактировать вручную прямо в блоке кода.</p>

<h3>Редактор таймлайна</h3>
<p>Диалог состоит из:</p>
<ul>
  <li><strong>Выпадающий список шаблонов</strong> — быстрый старт: «Пустой таймлайн», «История проекта», «Биография», «Расписание», «Исследование»</li>
  <li><strong>Панель кнопок «Блоки»</strong> — вставляет структурные элементы: <code>[l]</code> <code>[r]</code> <code>[c]</code> <code>auto</code> <code>multi</code> <code>space</code> <code>space×2</code> <code>divider</code> <code>note</code></li>
  <li><strong>Панель кнопок «Атрибуты»</strong> — дописывает атрибуты к текущей строке: <code>color</code> <code>icon</code> <code>tags</code> <code>link</code> <code>img</code> <code>progress</code> <code>badge</code> <code>group</code> <code>muted</code></li>
  <li><strong>Редактор кода</strong> (Consolas/Cascadia Code) с автообновлением</li>
  <li><strong>Живой предпросмотр</strong> через WebEngine — обновляется при каждом изменении</li>
  <li><strong>❓ Справка</strong> — встроенная краткая документация синтаксиса</li>
</ul>

<p>Вставляется через <strong>Ribbon → Главная → Timeline</strong> или редактируется вручную в блоке кода:</p>
<pre><code>```timeline
title: История проекта
layout: alternate

[2023-01]: Начало разработки | Первая версия редактора
[r][2023-06]: Релиз v1.0 | color: #28a745 | icon: 🚀 | badge: Новое
[l][2024-01]: Версия v2.0 | Добавлены backlinks | tags: граф, ссылки
[2024-06]: Холст | Визуальный режим работы | color: #9b4dff

[divider: Планы]
[2025]: Будущие возможности | progress: 40

[space_2]
[note: Все даты приблизительные]
```</code></pre>

<h3>Позиции карточек</h3>
<table>
  <tr><th>Префикс</th><th>Расположение</th></tr>
  <tr><td><code>[l]</code></td><td>Слева от линии</td></tr>
  <tr><td><code>[r]</code></td><td>Справа от линии</td></tr>
  <tr><td><code>[c]</code></td><td>По центру (без линии)</td></tr>
  <tr><td>(без префикса)</td><td>Авто-чередование</td></tr>
</table>

<h3>Атрибуты событий (через |)</h3>
<table>
  <tr><th>Атрибут</th><th>Пример</th><th>Описание</th></tr>
  <tr><td><code>color:</code></td><td><code>color: #e91e8c</code></td><td>Цвет маркера и акцента</td></tr>
  <tr><td><code>icon:</code></td><td><code>icon: 🔥</code></td><td>Иконка внутри маркера</td></tr>
  <tr><td><code>img:</code></td><td><code>img: path/img.png</code></td><td>Изображение в карточке</td></tr>
  <tr><td><code>link:</code></td><td><code>link: https://...</code></td><td>Ссылка «→ подробнее»</td></tr>
  <tr><td><code>tags:</code></td><td><code>tags: python, v2</code></td><td>Теги под карточкой</td></tr>
  <tr><td><code>progress:</code></td><td><code>progress: 75</code></td><td>Прогресс-бар (0–100)</td></tr>
  <tr><td><code>badge:</code></td><td><code>badge: Новинка</code></td><td>Бейдж в углу карточки</td></tr>
  <tr><td><code>group:</code></td><td><code>group: Этап 1</code></td><td>Метка секции над карточкой</td></tr>
  <tr><td><code>muted</code></td><td><code>muted</code></td><td>Затемнить карточку</td></tr>
</table>

<h3>Специальные элементы</h3>
<table>
  <tr><th>Синтаксис</th><th>Описание</th></tr>
  <tr><td><code>[space_N]</code></td><td>Вертикальный отступ (N × высота карточки)</td></tr>
  <tr><td><code>[divider: Текст]</code></td><td>Горизонтальный разделитель секций</td></tr>
  <tr><td><code>[--- Текст ---]</code></td><td>То же, что divider</td></tr>
  <tr><td><code>[note: Текст]</code></td><td>Встроенная заметка без маркера</td></tr>
  <tr><td><code>[multi { ... }]</code></td><td>Горизонтальная группа карточек</td></tr>
</table>

<hr>

<h2>🎨 Холст (Canvas) <span class="badge badge-orange">Legacy</span></h2>

<div class="warn">⚠️ <strong>Холст находится в режиме легаси</strong> и по умолчанию отключён. Чтобы его включить:<br>
1. Откройте <strong>⚙️ Настройки</strong> (кнопка в нижней части активити-бара)<br>
2. В секции <strong>«Устаревшие возможности»</strong> поставьте флажок <em>«Включить Бесконечный Холст (Canvas)»</em><br>
3. Перезапустите приложение — кнопка 🎨 появится в активити-баре<br>
Модуль хранится в <code>legacy/canvas.py</code>.
</div>

<p>Режим визуальной карты блок-заметок. Файлы холста — формат <code>.json</code>.</p>
<ul>
  <li><strong>Создать:</strong> правый клик на папке → «Создать → Холст (.json)» или кнопка ＋ в тулбаре холста</li>
  <li><strong>Открыть:</strong> двойной клик по <code>.json</code> файлу в дереве (только в режиме холста). В режиме редактора <code>.json</code> открывается как обычный текст.</li>
</ul>

<h3>Тулбар холста (два ряда)</h3>
<p><strong>Ряд 1</strong> — вкладки холстов (с закрытием и перетаскиванием) + управление файлом и зумом:</p>
<table>
  <tr><th>Элемент</th><th>Действие / горячая клавиша</th></tr>
  <tr><td>＋ Новый холст</td><td>Создать пустой .json</td></tr>
  <tr><td>📂 Открыть</td><td>Открыть существующий .json</td></tr>
  <tr><td>💾 Сохранить</td><td><kbd>Ctrl</kbd>+<kbd>S</kbd></td></tr>
  <tr><td>↩ / ↪ Undo / Redo</td><td><kbd>Ctrl</kbd>+<kbd>Z</kbd> / <kbd>Ctrl</kbd>+<kbd>Y</kbd></td></tr>
  <tr><td>− / + зум · метка %</td><td>Клик по метке — сброс в 100% (<kbd>Ctrl</kbd>+<kbd>0</kbd>)</td></tr>
  <tr><td>⊡ Вписать всё</td><td><kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>F</kbd></td></tr>
</table>

<p><strong>Ряд 2</strong> — быстрые инструменты:</p>
<table>
  <tr><th>Кнопка</th><th>Действие</th></tr>
  <tr><td>➕ Блок</td><td>Добавить блок-заметку в центр видимой области</td></tr>
  <tr><td>📝 Текст</td><td>Добавить свободный текст в центр</td></tr>
  <tr><td>🖼 Картинка</td><td>Вставить изображение (диалог выбора файла)</td></tr>
  <tr><td>⚙ Сетка</td><td>Настройки сетки — тип (dots/lines/none), шаг 8–128 px, привязка к сетке, привязка к блокам</td></tr>
  <tr><td>🏷 Теги</td><td>Показать/скрыть плавающую панель фильтра по тегам</td></tr>
  <tr><td>⬚ Все / ✕ Снять</td><td>Выделить всё (<kbd>Ctrl</kbd>+<kbd>A</kbd>) / снять выделение (<kbd>Esc</kbd>)</td></tr>
  <tr><td>📸 PNG</td><td>Экспортировать холст в PNG/JPEG/BMP (обрезается по содержимому)</td></tr>
  <tr><td>Статус (правый край)</td><td>🔲 N · ↗ N · 📝 N · 🖼 N — количество блоков/стрелок/текстов/картинок</td></tr>
</table>

<h3>Элементы холста</h3>

<p><strong>🔲 Блок-заметка (NoteBlock)</strong> — прямоугольник с заголовком (жирный, 9 pt) и телом текста. Оба поля редактируются двойным кликом. Минимальный размер 160×110 px. На каждой из 4 граней — точки-коннекторы для соединений. Число точек на грани настраивается.</p>

<p><strong>Правый клик по блоку:</strong></p>
<table>
  <tr><th>Пункт</th><th>Действие</th></tr>
  <tr><td>🎨 Цвет окантовки…</td><td>Изменить цвет рамки блока</td></tr>
  <tr><td>🔒 Зафиксировать / 🔓 Разблокировать</td><td>Блокирует/разблокирует перемещение и редактирование</td></tr>
  <tr><td>👁 Прозрачность…</td><td>Установить прозрачность блока (0–100%)</td></tr>
  <tr><td>🗂 Слой → ▲ Выше / ▼ Ниже / ⬆ На передний / ⬇ На задний</td><td>Управление порядком отрисовки</td></tr>
  <tr><td>🗂 Слой → ⛓ Отцепить от родителя</td><td>Разорвать sticky-связь с родительским блоком</td></tr>
  <tr><td>🔵 Узлы на гранях → сторона → N</td><td>Изменить число коннекторов на указанной грани</td></tr>
  <tr><td>🗑️ Удалить блок</td><td>Удалить блок и все его соединения</td></tr>
</table>

<p><strong>📝 Свободный текст (FreeTextItem)</strong> — текст вне блока. Правый клик: 🎨 Цвет · A+ / A- шрифт · B Жирный · I Курсив · 🗑️ Удалить.</p>

<p><strong>🖼 Изображение (CanvasImage)</strong> — масштабируемая картинка. Правый клик: 🔄 Заменить · ↩ Сбросить размер · 🗑️ Удалить.</p>

<h3>Стрелки-соединения (ConnectionArrow)</h3>
<p>Создаются перетаскиванием с точки-коннектора на другой блок. <strong>Правый клик по стрелке:</strong></p>
<table>
  <tr><th>Пункт</th><th>Действие</th></tr>
  <tr><td>✏️ Название стрелки…</td><td>Добавить/изменить метку стрелки</td></tr>
  <tr><td>Направление (→ / ↔ / ←)</td><td>Сменить направление стрелки</td></tr>
  <tr><td>〜 Сглаженный изгиб (Безье)</td><td>Плавная кривая с ручками Безье</td></tr>
  <tr><td>⌐ Острый изгиб (ломаная)</td><td>Ломаная линия</td></tr>
  <tr><td>↩ Сбросить изгиб</td><td>Вернуть прямую линию</td></tr>
  <tr><td>〰 Стиль линии</td><td>─── Сплошная · - - - Пунктирная · -·-·- Штрихпунктирная · ▶▶▶ Мини-стрелки</td></tr>
  <tr><td>⚡ Анимация</td><td>Включить/выключить бегущую анимацию на линии</td></tr>
  <tr><td>⚓ Добавить якорь / ❌ Удалить якорь</td><td>Промежуточные точки на стрелке для кастомных изгибов</td></tr>
  <tr><td>🌈 Градиент (авто)</td><td>Цвет: градиент от блока-источника к блоку-цели</td></tr>
  <tr><td>🎨 Свой цвет…</td><td>Выбрать произвольный цвет линии</td></tr>
  <tr><td>🗑️ Удалить соединение</td><td>Удалить стрелку</td></tr>
</table>

<h3>Горячие клавиши холста</h3>
<table>
  <tr><th>Клавиша</th><th>Действие</th></tr>
  <tr><td>Двойной клик на пустом месте</td><td>Создать новый блок</td></tr>
  <tr><td>Перетащить с коннектора</td><td>Начать соединение</td></tr>
  <tr><td>Колёсико мыши</td><td>Зум (от 8% до 800%)</td></tr>
  <tr><td>Трекпад (двухпальцевый скролл)</td><td>Плавное панорамирование</td></tr>
  <tr><td>Трекпад (щипок pinch)</td><td>Зум (нативный жест)</td></tr>
  <tr><td>Средняя кнопка мыши / <kbd>Alt</kbd>+ЛКМ</td><td>Панорамирование</td></tr>
  <tr><td><kbd>Пробел</kbd> (зажать)</td><td>Временный режим руки — панорамирование</td></tr>
  <tr><td><kbd>Стрелки</kbd></td><td>Двигать выделенные элементы на 1 px</td></tr>
  <tr><td><kbd>Shift</kbd>+<kbd>Стрелки</kbd></td><td>Двигать выделенные элементы на 24 px (шаг сетки)</td></tr>
  <tr><td><kbd>Ctrl</kbd>+<kbd>A</kbd></td><td>Выделить всё</td></tr>
  <tr><td><kbd>Ctrl</kbd>+<kbd>D</kbd></td><td>Дублировать выделенные блоки</td></tr>
  <tr><td><kbd>Ctrl</kbd>+<kbd>C</kbd> / <kbd>Ctrl</kbd>+<kbd>V</kbd></td><td>Копировать / Вставить</td></tr>
  <tr><td><kbd>Ctrl</kbd>+<kbd>Z</kbd> / <kbd>Ctrl</kbd>+<kbd>Y</kbd></td><td>Undo / Redo (до 60 шагов, debounce 350 мс)</td></tr>
  <tr><td><kbd>Delete</kbd> / <kbd>Backspace</kbd></td><td>Удалить выделенное</td></tr>
  <tr><td><kbd>Esc</kbd></td><td>Снять выделение / отменить начатое соединение</td></tr>
  <tr><td><kbd>Ctrl</kbd>+<kbd>0</kbd></td><td>Сбросить зум в 100%</td></tr>
  <tr><td><kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>F</kbd></td><td>Вписать все объекты в экран</td></tr>
  <tr><td>Резиновое выделение (ЛКМ на пустом)</td><td>Выделить группу объектов прямоугольником</td></tr>
</table>

<h3>Контекстное меню пустого холста</h3>
<p>Правый клик на свободном месте: <strong>➕ Новая блок-заметка</strong> · <strong>📝 Текст на холсте</strong> · <strong>🖼️ Картинка…</strong> · <strong>⚙️ Настройки сетки…</strong></p>

<h3>Sticky-блоки (родитель / дочерний)</h3>
<p>При перетаскивании блок «прилипает» к другому блоку, с которым перекрывается. Дочерние блоки следуют за родителем при его перемещении. Отцепить: правый клик → Слой → ⛓ Отцепить от родителя.</p>

<h3>Фильтр по тегам 🏷</h3>
<p>Кнопка «🏷 Теги» показывает плавающую панель (200 px шириной). Теги собираются из текста блоков по шаблону <code>@тег</code> или <code>$тег</code>. Клик по тегу — фильтр: блоки без выбранного тега приглушаются. Несколько тегов выбираются одновременно. Кнопка «✕ Сбросить фильтр» снимает все фильтры. Панель сворачивается кнопкой ▲/▼.</p>

<h3>Экспорт холста</h3>
<p>Кнопка <strong>📸 PNG</strong> экспортирует всё содержимое холста в PNG, JPEG или BMP. Изображение обрезается по содержимому с отступом 50 px. Фон холста сохраняется.</p>

<div class="note">✅ Сессия холста (открытые вкладки и активный индекс) сохраняется при закрытии приложения и восстанавливается при следующем запуске — <strong>только если холст включён</strong> (legacy-флаг активен).</div>

<hr>

<h2>📊 Mermaid-диаграммы</h2>
<pre><code>```mermaid
graph TD
    A[Начало] --> B{Условие}
    B -->|Да| C[Действие]
    B -->|Нет| D[Завершение]
```</code></pre>

<p>Поддерживаемые типы: <code>graph</code>, <code>flowchart</code>, <code>sequenceDiagram</code>,
<code>classDiagram</code>, <code>stateDiagram</code>, <code>gantt</code>, <code>pie</code>, <code>erDiagram</code>, <code>mindmap</code></p>

<h3>Редактор диаграмм (Ribbon → Главная → Диаграмма)</h3>
<p>Диалог 800×600 с живым Mermaid-предпросмотром. Тулбар «Тип» заменяет всё содержимое редактора шаблоном:</p>
<table>
  <tr><th>Кнопка</th><th>Тип диаграммы</th></tr>
  <tr><td>Граф ↓</td><td>Вертикальный flowchart (<code>graph TD</code>)</td></tr>
  <tr><td>Граф →</td><td>Горизонтальный flowchart (<code>flowchart LR</code>)</td></tr>
  <tr><td>Sequence</td><td>Диаграмма последовательности</td></tr>
  <tr><td>Class</td><td>Диаграмма классов</td></tr>
  <tr><td>ER</td><td>ER-диаграмма сущность-связь</td></tr>
  <tr><td>Gantt</td><td>Диаграмма Ганта с датами</td></tr>
  <tr><td>Pie</td><td>Круговая диаграмма</td></tr>
  <tr><td>Mindmap</td><td>Карта мыслей</td></tr>
</table>
<p>Тулбар «Вставить» добавляет сниппеты в позицию курсора: <code>--></code> <code>-->></code> метка <code>|Да|</code> комментарий <code>%%</code> блок <code>subgraph</code> стиль узла <code>style</code>.</p>
<p>Кнопка <strong>❓ Справка</strong> открывает встроенный справочник Mermaid с примерами.</p>

<hr>

<h2>🔢 Математические формулы</h2>
<pre><code>Инлайн: $\\alpha + \\beta = \\gamma$

Блочная формула:
$$
\\sum_{i=1}^{n} x_i = \\frac{n(n+1)}{2}
$$</code></pre>

<h3>Редактор формул (Ribbon → Главная → Формула)</h3>
<p>Диалог 800×600 с живым KaTeX-предпросмотром. Категории LaTeX-сниппетов переключаются комбобоксом, кнопки меняются динамически:</p>
<table>
  <tr><th>Категория</th><th>Содержимое</th></tr>
  <tr><td>Структура</td><td>Дробь, корень, n-й корень, степень, индекс, скобки ( ), { }, [ ]</td></tr>
  <tr><td>Греческие</td><td>α β γ δ ε θ λ μ π σ φ ω Γ Δ Σ Ω</td></tr>
  <tr><td>Операторы</td><td>∫ ∬ ∑ ∏ lim ∂ ∇ ∞</td></tr>
  <tr><td>Стрелки</td><td>→ ← ⇒ ⇔ ↦ ↑ ↓ ⟹</td></tr>
  <tr><td>Матрицы</td><td>pmatrix, bmatrix, cases, align</td></tr>
  <tr><td>Логика</td><td>∈ ∉ ⊂ ⊆ ∪ ∩ ∀ ∃ ¬ ∧ ∨</td></tr>
</table>
<p>После вставки сниппетов с заполнителями (дробь, корень) курсор автоматически позиционируется внутри первого аргумента. Кнопка <strong>❓ Справка</strong> открывает встроенный справочник KaTeX.</p>

<hr>

<h2>📐 Редактор таблиц</h2>
<p>Ribbon → <strong>Главная → Таблица</strong> открывает визуальный редактор таблиц.</p>
<ul>
  <li>Стартовая сетка 3×3 с редактируемыми заголовками</li>
  <li>Кнопки: <strong>Добавить строку</strong>, <strong>Добавить столбец</strong>, <strong>Удалить строку</strong>, <strong>Удалить столбец</strong></li>
  <li>Нажмите <strong>OK</strong> — таблица вставляется в курсор как корректный Markdown</li>
</ul>
<pre><code>| Header 1 | Header 2 | Header 3 |
| -------- | -------- | -------- |
|          |          |          |</code></pre>

<hr>

<h2>🖼️ Изображения</h2>
<ul>
  <li>Относительные пути: <code>![alt](images/photo.png)</code></li>
  <li>Абсолютные пути и URL тоже поддерживаются</li>
  <li>Локальные изображения автоматически встраиваются в base64 для корректного отображения</li>
  <li>Вставка через Ribbon → <strong>Главная → Картинка</strong></li>
</ul>

<hr>

<h2>🗒️ Zettelkasten</h2>
<p>Создаёт заметку с уникальным ID-префиксом формата <code>YYYYMMDDHHMM</code>:</p>
<pre><code>202401151030_Название заметки.md</code></pre>
<p>YAML front-matter генерируется автоматически:</p>
<pre><code>---
id: 202401151030
date: 2024-01-15 10:30
---

# Название заметки
</code></pre>
<p>Создание: правый клик на папке → <strong>Создать → Zettelkasten заметка</strong></p>

<hr>

<h2>💬 HTML-конструктор</h2>
<p>Ribbon → <strong>Главная → HTML</strong> открывает диалог с полным HTML-редактором.</p>

<h3>Структура диалога</h3>
<ul>
  <li><strong>Редактор кода</strong> — с подсветкой синтаксиса HTML/CSS/JS (адаптируется к теме)</li>
  <li><strong>Живой предпросмотр</strong> — QWebEngineView справа, обновляется при каждом символе</li>
  <li><strong>Панель сниппетов</strong> — категория выбирается комбобоксом, кнопки вставляют готовый HTML</li>
</ul>

<h3>Категории сниппетов</h3>
<table>
  <tr><th>Категория</th><th>Доступные сниппеты</th></tr>
  <tr><td>Структура</td><td>DOCTYPE, div, section, article, header, footer, nav, main</td></tr>
  <tr><td>Текст</td><td>h1, h2, h3, p, span, strong, em, blockquote</td></tr>
  <tr><td>Списки</td><td>ul, ol, li, dl (с dt/dd)</td></tr>
  <tr><td>Медиа</td><td>img, video, audio, figure (с figcaption), iframe, svg</td></tr>
  <tr><td>Таблицы</td><td>table (с thead/tbody), tr/td, th</td></tr>
  <tr><td>Формы</td><td>form, input, label, select, textarea, button, checkbox</td></tr>
  <tr><td>Мета/Линк</td><td>meta, link css, script, style, charset, viewport, og:title</td></tr>
</table>

<h3>Форматы копирования (нижняя панель)</h3>
<table>
  <tr><th>Кнопка</th><th>Результат в буфере</th></tr>
  <tr><td>Как есть</td><td>HTML без изменений</td></tr>
  <tr><td>Без пробелов</td><td>Убирает лишние пробелы и переносы</td></tr>
  <tr><td>Без отступов</td><td>Убирает ведущие пробелы и табуляции в начале строк</td></tr>
  <tr><td>Без пробелов и отступов</td><td>Комбинация двух предыдущих</td></tr>
  <tr><td>1 строкой</td><td>Весь HTML без переносов строк и лишних пробелов вокруг тегов</td></tr>
</table>
<p>При копировании заголовок диалога на 1.5 секунды показывает «✅ Скопировано — режим». Кнопка <strong>OK</strong> вставляет HTML напрямую в позицию курсора в редакторе.</p>

<hr>

<h2>🕒 Вставка временной метки</h2>
<p>Ribbon → <strong>Главная → Время</strong> открывает меню выбора формата. Текущая дата/время вставляется в позицию курсора.</p>

<h3>Форматы вставки</h3>
<table>
  <tr><th>Пункт меню</th><th>Пример результата</th></tr>
  <tr><td>Просто текст</td><td><code>2026-02-08 22:09</code></td></tr>
  <tr><td>Курсив _..._</td><td><code>_2026-02-08 22:09_</code></td></tr>
  <tr><td>Жирный **...**</td><td><code>**2026-02-08 22:09**</code></td></tr>
  <tr><td>Код `...`</td><td><code>`2026-02-08 22:09`</code></td></tr>
  <tr><td>H1 / H2 / H3</td><td><code># 2026-02-08 22:09</code></td></tr>
  <tr><td>[NOTE] / [TIP] / [WARNING] / [CAUTION] / [INFO]</td><td>Callout-блок с датой</td></tr>
  <tr><td>Цитата &gt;</td><td><code>&gt; 2026-02-08 22:09</code></td></tr>
  <tr><td>Блок кода ```</td><td>Тройные обратные кавычки с датой</td></tr>
</table>

<hr>

<h2>🎨 Цветной текст (inline)</h2>
<p>Ribbon → <strong>Главная → Цвет</strong> — вставляет HTML-тег <code>&lt;span&gt;</code> с выбранным цветом.</p>
<ul>
  <li><strong>Если текст выделен:</strong> оборачивает его в тег цвета</li>
  <li><strong>Если ничего не выделено:</strong> запрашивает текст вводом, затем вставляет</li>
</ul>
<pre><code>&lt;span style="color: #E53935"&gt;красный текст&lt;/span&gt;</code></pre>
<p>Цвет выбирается через системный диалог выбора цвета. Отличается от HEX-тега в Доп.инструментах тем, что использует <code>style</code> атрибут вместо <code>&lt;font color&gt;</code>.</p>

<hr>

<h2>🗒️ Плавающие заметки</h2>
<p>Быстрые стикеры поверх всех окон. Кнопка <strong>📌</strong> находится в правом нижнем углу интерфейса (activity bar).</p>

<h3>Поведение окна</h3>
<table>
  <tr><th>Действие</th><th>Результат</th></tr>
  <tr><td>Навести мышь на 📌</td><td>Окно появляется через 300 мс с fade-анимацией</td></tr>
  <tr><td>Увести мышь с окна и кнопки</td><td>Окно скрывается через 600 мс с fade-анимацией</td></tr>
  <tr><td>Клик по 📌</td><td>Toggle видимости окна</td></tr>
  <tr><td>Перетащить за шапку</td><td>Перемещение окна, позиция сохраняется</td></tr>
  <tr><td>📌 → Закрепить</td><td>Окно не скрывается при уходе мыши (иконка меняется на 📍)</td></tr>
  <tr><td>📍 → Открепить</td><td>Возврат к автоскрытию</td></tr>
</table>

<p>Окно появляется <strong>без захвата фокуса</strong> — можно продолжать печатать в редакторе. Позиционируется справа от кнопки с учётом границ экрана. Поддерживает несколько мониторов.</p>

<h3>Интерфейс окна (620×400)</h3>
<p>Горизонтальный сплиттер: список заметок слева (280 px) и просмотрщик справа (320 px).</p>

<h3>Кнопка + (добавить)</h3>
<ul>
  <li><strong>📄 Новая .txt заметка</strong> — создаёт файл <code>note_YYYYMMDD_HHMMSS.txt</code> и открывает его в редакторе</li>
  <li><strong>📝 Новая .md заметка</strong> — создаёт файл с автозаголовком <code># Заметка от ДД.ММ.ГГГГ ЧЧ:ММ</code> и открывает в редакторе</li>
  <li><strong>➕ Добавить существующий файл</strong> — диалог выбора .txt/.md, файл копируется в папку заметок</li>
</ul>

<h3>Контекстное меню заметки (правый клик)</h3>
<ul>
  <li><strong>📖 Открыть в редакторе</strong> — открывает файл в основном редакторе как новую вкладку</li>
  <li><strong>🏷️ Переименовать</strong> — диалог ввода нового имени (с расширением)</li>
  <li><strong>🗑️ Удалить</strong> — удаляет файл с подтверждением</li>
</ul>

<div class="tip">💡 Клик по заметке в списке показывает её содержимое в правой панели (только чтение). Для редактирования — правый клик → «Открыть в редакторе».</div>

<div class="note">✅ Папка для заметок создаётся автоматически. Поддерживаются форматы <code>.txt</code> и <code>.md</code>. Состояние (закреплено/позиция) сохраняется между сессиями. Тема синхронизируется с главным окном в реальном времени.</div>
"""

# ══════════════════════════════════════════════════════════════════════════════
# Вкладка 4 — Горячие клавиши
# ══════════════════════════════════════════════════════════════════════════════
HELP_SHORTCUTS_HTML = _BASE_CSS + """
<h1>⌨️ Горячие клавиши</h1>

<h2>Файлы</h2>
<table>
  <tr><th>Действие</th><th>Горячая клавиша</th></tr>
  <tr><td>Новая вкладка</td><td><kbd>Ctrl</kbd>+<kbd>N</kbd></td></tr>
  <tr><td>Открыть файл</td><td><kbd>Ctrl</kbd>+<kbd>O</kbd></td></tr>
  <tr><td>Сохранить</td><td><kbd>Ctrl</kbd>+<kbd>S</kbd></td></tr>
  <tr><td>Сохранить как</td><td><kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>S</kbd></td></tr>
  <tr><td>Закрыть вкладку</td><td><kbd>Ctrl</kbd>+<kbd>W</kbd></td></tr>
</table>

<h2>Правка</h2>
<table>
  <tr><th>Действие</th><th>Горячая клавиша</th></tr>
  <tr><td>Отменить</td><td><kbd>Ctrl</kbd>+<kbd>Z</kbd></td></tr>
  <tr><td>Повторить</td><td><kbd>Ctrl</kbd>+<kbd>Y</kbd> / <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>Z</kbd></td></tr>
  <tr><td>Вырезать</td><td><kbd>Ctrl</kbd>+<kbd>X</kbd></td></tr>
  <tr><td>Копировать</td><td><kbd>Ctrl</kbd>+<kbd>C</kbd></td></tr>
  <tr><td>Вставить</td><td><kbd>Ctrl</kbd>+<kbd>V</kbd></td></tr>
  <tr><td>Выделить всё</td><td><kbd>Ctrl</kbd>+<kbd>A</kbd></td></tr>
</table>

<h2>Форматирование</h2>
<table>
  <tr><th>Действие</th><th>Горячая клавиша / Ribbon</th></tr>
  <tr><td>Жирный</td><td><kbd>Ctrl</kbd>+<kbd>B</kbd></td></tr>
  <tr><td>Курсив</td><td><kbd>Ctrl</kbd>+<kbd>I</kbd></td></tr>
  <tr><td>Инлайн-код</td><td><kbd>Ctrl</kbd>+<kbd>K</kbd></td></tr>
  <tr><td>Вставить YAML front-matter</td><td><kbd>Ctrl</kbd>+<kbd>Y</kbd></td></tr>
  <tr><td>Смена регистра (нижний → ВЕРХНИЙ → Каждое слово)</td><td>Формат → <strong>Aa Регистр</strong></td></tr>
  <tr><td>Очистить Markdown-форматирование</td><td>Формат → <strong>🧹 Очистить</strong></td></tr>
</table>

<div class="tip">💡 <strong>Смена регистра</strong> циклически переключает три режима: всё строчное → ВСЁ ЗАГЛАВНОЕ → Каждое Слово С Большой. Применяется к выделенному тексту.</div>

<div class="warn">⚠️ <strong>Очистить форматирование</strong> запрашивает подтверждение перед удалением всех знаков Markdown из выделенного фрагмента. Удаляет: жирный, курсив, код, зачёркнутый, заголовки, списки, чекбоксы, ссылки (оставляет текст).</div>

<h2>Навигация</h2>
<table>
  <tr><th>Действие</th><th>Горячая клавиша</th></tr>
  <tr><td>Поиск</td><td><kbd>Ctrl</kbd>+<kbd>F</kbd></td></tr>
  <tr><td>Замена</td><td><kbd>Ctrl</kbd>+<kbd>H</kbd></td></tr>
  <tr><td>Перейти к строке</td><td><kbd>Ctrl</kbd>+<kbd>G</kbd></td></tr>
  <tr><td>В начало документа</td><td><kbd>Ctrl</kbd>+<kbd>Home</kbd></td></tr>
  <tr><td>В конец документа</td><td><kbd>Ctrl</kbd>+<kbd>End</kbd></td></tr>
</table>

<h2>Работа со строками</h2>
<table>
  <tr><th>Действие</th><th>Горячая клавиша</th></tr>
  <tr><td>Дублировать строку</td><td><kbd>Ctrl</kbd>+<kbd>D</kbd></td></tr>
  <tr><td>Удалить строку</td><td><kbd>Ctrl</kbd>+<kbd>L</kbd></td></tr>
  <tr><td>Переместить строку вверх</td><td><kbd>Alt</kbd>+<kbd>↑</kbd></td></tr>
  <tr><td>Переместить строку вниз</td><td><kbd>Alt</kbd>+<kbd>↓</kbd></td></tr>
  <tr><td>Увеличить отступ</td><td><kbd>Ctrl</kbd>+<kbd>]</kbd></td></tr>
  <tr><td>Уменьшить отступ</td><td><kbd>Ctrl</kbd>+<kbd>[</kbd></td></tr>
</table>

<h2>Представление</h2>
<table>
  <tr><th>Действие</th><th>Горячая клавиша / Ribbon</th></tr>
  <tr><td>Полный экран</td><td><kbd>F11</kbd></td></tr>
  <tr><td>Статистика документа</td><td><kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>I</kbd></td></tr>
  <tr><td>Подсветка синтаксиса вкл/выкл</td><td>Вид → <strong>💡 Подсветка</strong></td></tr>
  <tr><td>Скрыть/показать Ribbon</td><td>Кнопка <strong>▲ / ▼</strong> под ribbon</td></tr>
  <tr><td>Поиск по справке</td><td><kbd>Ctrl</kbd>+<kbd>F</kbd> (внутри справки)</td></tr>
  <tr><td>Закрыть справку</td><td><kbd>Esc</kbd></td></tr>
</table>

<h2>Дерево файлов (контекстное меню)</h2>
<table>
  <tr><th>Действие</th><th>Способ</th></tr>
  <tr><td>Открыть файл</td><td>Двойной клик</td></tr>
  <tr><td>Создать папку / файл / Zettel / Холст <span class="badge badge-orange">Legacy</span></td><td>Правый клик → Создать (пункт «Холст» виден только при включённом Canvas)</td></tr>
  <tr><td>Переименовать</td><td>Правый клик → Переименовать</td></tr>
  <tr><td>Дублировать файл</td><td>Правый клик → Дублировать</td></tr>
  <tr><td>Удалить (в корзину)</td><td>Правый клик → Удалить</td></tr>
  <tr><td>Показать в системе</td><td>Правый клик → Показать в системе</td></tr>
  <tr><td>Открыть в терминале</td><td>Правый клик → Открыть в терминале</td></tr>
  <tr><td>Перетащить файл</td><td>Drag &amp; Drop в дереве</td></tr>
</table>

<div class="tip">💡 <strong>Поиск в справке:</strong> Нажмите <kbd>Ctrl</kbd>+<kbd>F</kbd> для фокуса на поисковую строку, которая подсвечивает совпадения в текущей вкладке справки.</div>

<h2>Поиск и замена</h2>
<p>Открывается через <kbd>Ctrl</kbd>+<kbd>F</kbd> / <kbd>Ctrl</kbd>+<kbd>H</kbd> или Ribbon → Вид → 🔍 Поиск. Диалог <strong>немодальный</strong> — редактор остаётся активным.</p>
<table>
  <tr><th>Кнопка</th><th>Действие</th></tr>
  <tr><td><strong>Найти</strong></td><td>Переход к следующему совпадению (циклически)</td></tr>
  <tr><td><strong>Найти все</strong></td><td>Показывает количество всех совпадений в документе</td></tr>
  <tr><td><strong>Заменить</strong></td><td>Заменяет текущее выделенное совпадение</td></tr>
  <tr><td><strong>Заменить все</strong></td><td>Заменяет все совпадения, показывает счётчик</td></tr>
  <tr><td>Учитывать регистр</td><td>Checkbox — включает регистрозависимый поиск</td></tr>
</table>

<h2>Умные возможности редактора</h2>

<h3>Автозакрытие скобок и пар</h3>
<p>При вводе открывающего символа редактор автоматически добавляет закрывающий и помещает курсор между ними:</p>
<table>
  <tr><th>Вводите</th><th>Результат</th></tr>
  <tr><td><code>(</code></td><td><code>(│)</code></td></tr>
  <tr><td><code>[</code></td><td><code>[│]</code></td></tr>
  <tr><td><code>{</code></td><td><code>{│}</code></td></tr>
  <tr><td><code>"</code></td><td><code>"│"</code></td></tr>
  <tr><td><code>'</code></td><td><code>'│'</code></td></tr>
  <tr><td>`` ` ``</td><td>`` `│` ``</td></tr>
  <tr><td><code>*</code></td><td><code>*│*</code></td></tr>
  <tr><td><code>**</code></td><td><code>**│**</code></td></tr>
</table>
<p>Backspace между парными символами удаляет оба сразу. Если справа уже стоит закрывающий символ — ввод его же просто перемещает курсор вправо, не дублируя.</p>

<h3>Оборачивание выделения</h3>
<p>Если текст выделен и нажать любой из символов-пар — выделение оборачивается:</p>
<ul>
  <li>Выделить <code>слово</code> → нажать <code>(</code> → получить <code>(слово)</code></li>
  <li>Работает для всех пар: <code>( )</code> <code>[ ]</code> <code>{ }</code> <code>" "</code> <code>' '</code> `` ` ` `` <code>* *</code></li>
</ul>

<h3>Умные списки (Enter)</h3>
<table>
  <tr><th>Текущая строка</th><th>Поведение Enter</th></tr>
  <tr><td><code>- пункт</code></td><td>Новая строка с <code>- </code></td></tr>
  <tr><td><code>* пункт</code></td><td>Новая строка с <code>* </code></td></tr>
  <tr><td><code>1. пункт</code></td><td>Новая строка с <code>2. </code> (автоинкремент)</td></tr>
  <tr><td><code>- [ ] задача</code></td><td>Новая строка с <code>- [ ] </code></td></tr>
  <tr><td><code>- [x] задача</code></td><td>Новая строка с <code>- [ ] </code> (сброс в невыполненное)</td></tr>
  <tr><td><code>- </code> (пустой пункт)</td><td>Выход из списка — удаляет префикс</td></tr>
</table>

<h3>Отступы</h3>
<table>
  <tr><th>Клавиша</th><th>Действие</th></tr>
  <tr><td><kbd>Tab</kbd> без выделения</td><td>Вставляет 4 пробела</td></tr>
  <tr><td><kbd>Tab</kbd> с выделением</td><td>Увеличивает отступ всех выделенных строк</td></tr>
  <tr><td><kbd>Shift</kbd>+<kbd>Tab</kbd></td><td>Уменьшает отступ выделенных строк</td></tr>
</table>
"""

# ══════════════════════════════════════════════════════════════════════════════
# Вкладка 5 — Граф знаний (Backlinks)
# ══════════════════════════════════════════════════════════════════════════════
HELP_BACKLINKS_HTML = _BASE_CSS + """
<h1>🕸️ Граф знаний и обратные ссылки</h1>

<p>Система backlinks автоматически строит граф связей между заметками на основе wiki-ссылок <code>[[Имя заметки]]</code>. Полная панель — немодальное окно 1200×800, открывается через кнопку <strong>«Открыть граф»</strong> в мини-панели ribbon.</p>

<h2>Wiki-ссылки</h2>
<pre><code>[[Имя заметки]]              ← ссылка на файл "Имя заметки.md"
[[Имя заметки|Подпись]]      ← ссылка с альтернативным текстом
[[Файл#Заголовок]]           ← ссылка на раздел внутри файла</code></pre>

<p>Алиасы из YAML front matter (<code>aliases: [Псевдоним]</code>) распознаются автоматически и учитываются при поиске.</p>

<hr>

<h2>Мини-панель графа (в ribbon, всегда видна)</h2>
<table>
  <tr><th>Поле</th><th>Описание</th></tr>
  <tr><td>🔙 Обр. ссылки</td><td>Количество файлов, ссылающихся на текущий</td></tr>
  <tr><td>🏷️ Теги</td><td>Число тегов + превью (до 6 тегов)</td></tr>
  <tr><td>→ Исходящие</td><td>Превью до 4 исходящих файлов</td></tr>
  <tr><td>← Входящие</td><td>Превью до 4 входящих файлов</td></tr>
  <tr><td>🔄</td><td>Обновить данные текущего файла</td></tr>
  <tr><td>«Открыть граф»</td><td>Открыть полную панель</td></tr>
</table>

<hr>

<h2>Верхняя панель полного окна</h2>
<table>
  <tr><th>Элемент</th><th>Действие</th></tr>
  <tr><td>🔄 Обновить</td><td>Пересканировать базу (полное сканирование каталога)</td></tr>
  <tr><td>🕸️ Граф</td><td>Показать интерактивный vis.js-граф в правой панели</td></tr>
  <tr><td>👁️ Превью</td><td>Показать предпросмотр выбранного файла в правой панели</td></tr>
  <tr><td>🔍 Умный поиск</td><td>Ищет по имени файла (×10), алиасам (×5), тегам (×3), заголовкам (×2). Результаты отсортированы по релевантности, топ-50.</td></tr>
</table>

<hr>

<h2>Интерактивный граф (vis.js)</h2>
<p>Правая панель показывает живой граф на базе vis.js. Узлы соответствуют файлам, рёбра — wiki-ссылкам. Размер узла пропорционален числу связей.</p>
<table>
  <tr><th>Цвет узла</th><th>Значение</th></tr>
  <tr><td>Акцентный цвет темы</td><td>Текущий открытый файл</td></tr>
  <tr><td>Серый</td><td>Файл без связей (сирота)</td></tr>
  <tr><td>Красноватый</td><td>Файл с высоким PageRank (хаб)</td></tr>
</table>
<p>Клик по узлу — подсветка + превью файла. Двойной клик — открыть файл в редакторе. Физика симуляции и внешний вид графа настраиваются во вкладке ⚙️ Настройки.</p>

<hr>

<h2>Вкладки левой панели (7 штук)</h2>

<h3>📄 Текущий</h3>
<p>Метрики и связи открытого файла: входящие (кто ссылается на текущий), исходящие (на кого ссылается текущий), PageRank, число слов и связей. Двойной клик по ссылке открывает файл.</p>

<h3>🗺️ Обзор</h3>
<p>Таблица всех файлов: Входящих / Исходящих / Всего / Слов / PageRank — с сортировкой по любой колонке. Фильтры:</p>
<table>
  <tr><th>Фильтр</th><th>Описание</th></tr>
  <tr><td>📚 Все</td><td>Все файлы</td></tr>
  <tr><td>🏝️ Сироты</td><td>Файлы без единой связи</td></tr>
  <tr><td>🌟 Хабы</td><td>Файлы с ≥5 суммарными связями</td></tr>
  <tr><td>🏆 Top PageRank</td><td>Топ-20 по PageRank</td></tr>
  <tr><td>Слов ≥ N</td><td>Фильтр по объёму текста</td></tr>
</table>

<h3>🏷️ Теги</h3>
<p>Список всех тегов по частоте. При выборе — файлы с этим тегом справа. Теги собираются из <code>#тег</code> в тексте и из поля <code>tags:</code> в YAML.</p>

<h3>📋 YAML</h3>
<p>Собирает и визуализирует YAML front matter из всех .md-файлов. Данные загружаются лениво при первом переходе на вкладку. Три режима просмотра:</p>

<p><strong>📄 По файлу</strong> — дерево файлов с YAML. Клик → все ключи с типами и цветовой подсветкой. Вложенные секции (<code>priority:</code>) раскрываются как дочерние узлы. Правый клик: открыть файл / скопировать YAML-блок.</p>

<p><strong>🔑 По ключу</strong> — список ключей по частоте (зелёный = есть в каждом файле, серый = только в одном). Клик → все файлы с этим ключом, сгруппированные по значению.</p>

<p><strong>📊 Таблица</strong> — матрица файлы × ключи с типовой раскраской ячеек. Фильтры: «Показывать ключи» (через запятую) и «Скрыть пустые строки». Правый клик: открыть файл / скопировать значение / скопировать YAML.</p>

<p>Верхняя панель YAML: 🔄 Пересобрать · 🔍 Поиск · 💾 Экспорт CSV · строка статистики (файлов / ключей / значений).</p>

<h3>📊 Аналитика</h3>
<p>Генерация HTML-отчётов по кнопке:</p>
<table>
  <tr><th>Кнопка</th><th>Содержимое отчёта</th></tr>
  <tr><td>📊 Общая статистика</td><td>Всего файлов, слов (среднее), ссылок (среднее), тегов, сирот, битых ссылок, время сканирования</td></tr>
  <tr><td>🕸️ Сетевой анализ</td><td>Топ-10 по PageRank с числом связей, топ-10 хабов</td></tr>
  <tr><td>📅 Временная шкала</td><td>Активность по месяцам (по дате изменения файла) — последние 12 месяцев в виде горизонтальных баров</td></tr>
  <tr><td>💾 Экспорт данных</td><td>Диалог сохранения графа в <strong>JSON</strong> (vis.js), <strong>CSV</strong> (рёбра Source→Target), <strong>GraphML</strong> (узлы + рёбра + PageRank)</td></tr>
</table>

<h3>⚠️ Проблемы</h3>
<p>Анализ качества базы знаний:</p>
<table>
  <tr><th>Кнопка</th><th>Что делает</th></tr>
  <tr><td>🔍 Проверить проблемы</td><td>Находит и показывает в дереве: <b>❌ Битые ссылки</b> (ссылка на несуществующий файл), <b>🏝️ Файлы-сироты</b> (нет связей, показывается первые 20), <b>📏 Длинные имена</b> (&gt;50 символов, первые 10)</td></tr>
  <tr><td>🔧 Исправить битые</td><td>Для каждой битой ссылки ищет файлы с похожим именем и показывает предложения в панели превью</td></tr>
</table>
<p>Двойной клик по элементу дерева открывает соответствующий файл.</p>

<h3>⚙️ Настройки</h3>
<p>Тонкая настройка vis.js-графа (изменения применяются кнопкой 🔄 Применить):</p>
<table>
  <tr><th>Группа</th><th>Параметры</th></tr>
  <tr><td><b>⚡ Физика</b></td><td>Вкл/выкл · Алгоритм (forceAtlas2Based, barnesHut, repulsion, hierarchicalRepulsion) · Гравитация · Центральная гравитация · Длина пружины · Жёсткость · Демпфирование · Итерации стабилизации</td></tr>
  <tr><td><b>🔗 Рёбра</b></td><td>Тип изгиба (10 вариантов: curvedCW, cubicBezier, straight и др.) · Сила изгиба · Стрелки вкл/выкл · Градиент вкл/выкл</td></tr>
  <tr><td><b>📦 Узлы</b></td><td>Базовый размер · Множитель размера · Размер шрифта · Подписи вкл/выкл</td></tr>
  <tr><td><b>🎨 Тема панели</b></td><td>Выбор темы оформления самой панели backlinks (независимо от темы главного окна)</td></tr>
</table>
<p>Кнопки: <strong>🔄 Применить</strong> — применить к графу · <strong>↺ Сбросить</strong> — вернуть к последним сохранённым · <strong>⭐ По умолчанию</strong> — заводские настройки.</p>

<hr>

<h2>Как работает база данных</h2>
<ul>
  <li>При открытии папки — <strong>полное сканирование</strong> всех .md файлов (с кешированием по чексумме)</li>
  <li>При сохранении — <strong>инкрементальное обновление</strong> только изменённого файла</li>
  <li>Из каждого файла извлекаются: wiki-ссылки, теги, заголовки, YAML, алиасы, дата изменения, число слов</li>
  <li>PageRank вычисляется алгоритмом с damping=0.85, 10 итераций</li>
  <li>Панель синхронизируется с редактором при смене вкладки</li>
  <li>Тема синхронизируется с главным окном в реальном времени</li>
</ul>

<div class="note">✅ Граф знаний особенно полезен в Zettelkasten-методологии. Вкладка «Аналитика» показывает здоровье базы, «Проблемы» — помогает поддерживать её в порядке.</div>
"""

# ══════════════════════════════════════════════════════════════════════════════
# Вкладка 6 — Темы и настройки
# ══════════════════════════════════════════════════════════════════════════════
HELP_THEMES_HTML = _BASE_CSS + """
<h1>🎨 Темы и настройки</h1>

<h2>Встроенные темы</h2>
<table>
  <tr><th>Тема</th><th>Иконка</th><th>Описание</th></tr>
  <tr><td><code>dark</code></td><td>🌑</td><td>Тёмная (по умолчанию) — VS Code стиль</td></tr>
  <tr><td><code>light</code></td><td>☀️</td><td>Светлая — классика</td></tr>
  <tr><td><code>sepia</code></td><td>📜</td><td>Сепия — тёплые бежевые тона</td></tr>
  <tr><td><code>github_light</code></td><td>🐙</td><td>GitHub светлая</td></tr>
  <tr><td><code>github_dark</code></td><td>🐙</td><td>GitHub тёмная</td></tr>
  <tr><td><code>nordic</code></td><td>❄️</td><td>Северная — холодные синие тона</td></tr>
  <tr><td><code>cosmic</code></td><td>🌌</td><td>Космическая — тёмно-фиолетовая</td></tr>
  <tr><td><code>pink</code></td><td>🌸</td><td>Розовая — пастельные тона</td></tr>
  <tr><td><code>blue</code></td><td>🔵</td><td>Синяя</td></tr>
  <tr><td><code>green</code></td><td>🟢</td><td>Зелёная</td></tr>
  <tr><td><code>toxic</code></td><td>☢️</td><td>Токсичная — неоново-фиолетовая</td></tr>
  <tr><td><code>chaos</code></td><td>💥</td><td>Хаос — агрессивные цвета</td></tr>
  <tr><td><code>high_contrast</code></td><td>⚡</td><td>Высокий контраст</td></tr>
  <tr><td><code>absolute_black</code></td><td>◼</td><td>Абсолютно чёрная</td></tr>
  <tr><td><code>absolute_white</code></td><td>◻</td><td>Абсолютно белая</td></tr>
  <tr><td><code>chaos_ultra</code></td><td>🌈</td><td>ChaosUltra — случайная перекраска каждые 60 сек</td></tr>
</table>

<div class="warn">⚠️ Тема <strong>ChaosUltra</strong> динамически перекрашивает как интерфейс, так и область предпросмотра (фон, тексты, заголовки, ссылки, таблицы) случайными цветами каждую минуту. Используйте для экспериментов!</div>

<h2>Переключение темы</h2>
<ul>
  <li>Ribbon → вкладка <strong>⚙️ Настройки</strong> → выпадающий список «Тема»</li>
  <li>Кнопка быстрого переключения Dark/Light в статус-баре</li>
</ul>

<hr>

<h2>Вкладка ⚙️ Настройки — полный справочник</h2>

<h3>Группа «Тема / Редактор»</h3>
<table>
  <tr><th>Параметр</th><th>Описание</th></tr>
  <tr><td>Тема</td><td>Выбор одной из 16 тем. Применяется мгновенно.</td></tr>
  <tr><td>Шрифт</td><td>Размер шрифта редактора (8–72 пт). Применяется ко всем открытым вкладкам.</td></tr>
  <tr><td>Подсветка</td><td>Checkbox — вкл/выкл подсветку синтаксиса Markdown для всех вкладок.</td></tr>
</table>

<h3>Группа «Интерфейс»</h3>
<table>
  <tr><th>Параметр</th><th>Значения</th><th>Описание</th></tr>
  <tr><td>Статус</td><td>Под Ribbon / Внизу окна / Скрыть</td><td>Положение статус-бара. «Под Ribbon» — статус-бар встраивается сразу под ribbon. «Внизу окна» — стандартная нижняя строка состояния. «Скрыть» — полностью скрывает статус-бар.</td></tr>
  <tr><td>Контент</td><td>Слева / По центру / Справа</td><td>Выравнивание элементов внутри статус-бара относительно его ширины.</td></tr>
  <tr><td>Выкл. превью</td><td>Checkbox</td><td>Полностью отключает WebEngine-рендер и скрывает панель предпросмотра. Освобождает ресурсы. Состояние сохраняется между сессиями.</td></tr>
  <tr><td>Перенос строк</td><td>Checkbox</td><td>Вкл — текст переносится по ширине окна. Выкл — горизонтальная прокрутка, строки не переносятся.</td></tr>
  <tr><td>Инд. изменений</td><td>Checkbox</td><td>Цветная полоска слева от номеров строк. <span style="color:#e07b39"><b>Оранжевый</b></span> — строка изменена, не сохранена. <span style="color:#6a9955"><b>Зелёный</b></span> — строка изменена и сохранена.</td></tr>
  <tr><td>Авто-очистка</td><td>Checkbox + интервал</td><td>Автоматически сбрасывает зелёные (сохранённые) индикаторы через заданный интервал (секунды/минуты/часы). Оранжевые (несохранённые) остаются.</td></tr>
</table>

<h3>Группа «Автосохр.»</h3>
<table>
  <tr><th>Параметр</th><th>Описание</th></tr>
  <tr><td>Вкл.</td><td>Включить/выключить автосохранение.</td></tr>
  <tr><td>Каждые: N [секунд/минут/часов]</td><td>Интервал автосохранения. По умолчанию — 30 секунд. Единицы измерения выбираются из списка.</td></tr>
</table>
<p>Обратный отсчёт до автосохранения виден в статус-баре (💾 Nс). Краснеет при ≤5 секундах, желтеет при ≤10 секундах.</p>

<h3>Группа «Писатель»</h3>

<h4>Режим писателя</h4>
<table>
  <tr><th>Параметр</th><th>Описание</th></tr>
  <tr><td>Реж: [checkbox]</td><td>Включить режим писателя — центрирует полотно текста в окне редактора.</td></tr>
  <tr><td>Шир: [N px]</td><td>Ширина центрированного полотна (200–2000 пикселей, шаг 50). По умолчанию 800 px.</td></tr>
</table>

<h4>Режим пишущей машинки</h4>
<table>
  <tr><th>Параметр</th><th>Описание</th></tr>
  <tr><td>Машинка [checkbox]</td><td>Текущая строка удерживается по центру экрана — редактор автоматически прокручивается при вводе.</td></tr>
  <tr><td>Звук [checkbox]</td><td>Воспроизводит звук нажатия клавиши при вводе символов. Полифония через пул из 4 звуковых эффектов.</td></tr>
  <tr><td>Громкость</td><td>Слайдер регулировки громкости звука клавиш (0–100%).</td></tr>
</table>

<div class="tip">💡 Режим писателя и режим пишущей машинки независимы — можно включить только звук без центрирования полотна, или центрировать строку без центрирования полотна.</div>

<hr>

<h2>Панель настроек (⚙️ в активити-баре)</h2>
<p>Иконка <strong>⚙️</strong> в самом низу активити-бара открывает встроенную панель настроек (<em>embedded SettingsDialog</em>). Она содержит:</p>

<h3>Секция «Устаревшие возможности (Legacy)»</h3>
<table>
  <tr><th>Параметр</th><th>Описание</th></tr>
  <tr><td>Включить Бесконечный Холст (Canvas)</td><td>Включает модуль <code>legacy/canvas.py</code>. После включения и <strong>перезапуска</strong> в активити-баре появляется кнопка 🎨, а двойной клик по <code>.json</code> переключает в режим холста. По умолчанию — выключено.</td></tr>
</table>
<div class="note">✅ Изменение флажка сохраняется немедленно в конфиге. Вступает в силу после перезапуска приложения.</div>

<hr>

<h2>Предпросмотр</h2>

<h3>Скрытие/показ панели предпросмотра</h3>
<p>Разделитель между редактором и предпросмотром можно перетащить. При перетаскивании до 0 предпросмотр скрывается. Состояние сохраняется между сессиями.</p>

<h3>Вынесение предпросмотра в отдельное окно</h3>
<p>Предпросмотр можно отделить от основного окна в независимый диалог. В плавающем окне есть кнопка «⬅ Вернуть в окно» для возврата к встроенному режиму. Окно минимизируется/максимизируется независимо.</p>

<h3>Синхронизация прокрутки</h3>
<p>Прокрутка редактора синхронизирована с предпросмотром — при прокрутке текста предпросмотр автоматически следует за той же позицией в документе.</p>

<h3>Поведение элементов в предпросмотре</h3>
<table>
  <tr><th>Элемент</th><th>Поведение</th></tr>
  <tr><td>Изображения</td><td>Оборачиваются в <code>&lt;figure&gt;</code>. <strong>Клик по картинке</strong> — зум (увеличить/уменьшить). Alt-текст становится подписью <code>&lt;figcaption&gt;</code> под изображением. При ошибке загрузки показывается эмодзи-заглушка.</td></tr>
  <tr><td>Ссылки</td><td>Все ссылки открываются в <strong>новой вкладке</strong> браузера автоматически.</td></tr>
  <tr><td>Блоки кода</td><td><strong>Подсветка синтаксиса</strong> через highlight.js — автоматически по языку из тройных кавычек. Mermaid-блоки не подсвечиваются (рендерятся как диаграммы).</td></tr>
  <tr><td>Чекбоксы</td><td>Кликабельны — состояние <code>[ ]</code> / <code>[x]</code> немедленно записывается обратно в файл.</td></tr>
  <tr><td>Сноски <code>[^1]</code></td><td>Ссылка превращается в <sup>[1]</sup> в тексте. В конце документа — раздел «Сноски» с текстами и кнопкой <strong>↩</strong> назад к источнику.</td></tr>
  <tr><td>Wiki-ссылки <code>[[Файл]]</code></td><td>Подсвечиваются как кликабельные span. Клик открывает файл в редакторе через Python-мост.</td></tr>
</table>

<hr>

<h2>Мультипанели</h2>
<p>Редактор поддерживает произвольное дерево разбиений — горизонтальные и вертикальные сплиттеры вложены друг в друга.</p>
<p><strong>Правый клик по вкладке</strong> открывает контекстное меню:</p>
<table>
  <tr><th>Пункт меню</th><th>Поведение</th></tr>
  <tr><td><strong>↔ Разделить вправо</strong></td><td>Текущая вкладка <em>переносится</em> в новую панель справа</td></tr>
  <tr><td><strong>↕ Разделить вниз</strong></td><td>Текущая вкладка <em>переносится</em> в новую панель снизу</td></tr>
  <tr><td><strong>⬜ Создать пустую панель</strong> → Слева / Справа / Сверху / Снизу</td><td>Вкладка <em>остаётся</em>, рядом появляется новая пустая панель</td></tr>
  <tr><td><strong>⧉ Открыть в отдельном окне</strong></td><td>Tear-off: вкладка уходит в независимое окно с полным редактором</td></tr>
  <tr><td><strong>→ Переместить в панель N</strong></td><td>Переместить вкладку в другую уже существующую панель (подменю появляется только при наличии ≥2 панелей)</td></tr>
</table>
<p>Активная панель подсвечивается <strong>цветной полоской (3 px) сверху</strong> в цвете акцента темы. Раскладка сохраняется между сессиями. Tear-off окна синхронизируют тему с главным окном.</p>

<hr>

<h2>Статус-бар</h2>
<p>Показывает в реальном времени:</p>
<ul>
  <li><strong>Стр / Кол</strong> — позиция курсора</li>
  <li><strong>Слова / Символы</strong> — статистика текста</li>
  <li><strong>Размер файла</strong> — в байтах/KB/MB</li>
  <li><strong>Время сессии</strong> — ⏱ ЧЧ:ММ:СС</li>
  <li><strong>Автосохранение</strong> — обратный отсчёт (💾 Nс, краснеет при &lt;5с)</li>
  <li><strong>Режим</strong> — MD / MMD / LaTeX / HTML / TXT</li>
  <li><strong>Тема</strong> — иконка и название</li>
  <li><strong>Индикатор изменений</strong> — ● несохранено / ○ сохранено</li>
</ul>

<hr>

<h2>Просмотр логов</h2>
<p>Ribbon → <strong>Вид → 📋 Логи</strong> открывает диалог просмотра журнала <code>markdown_editor.log</code>.</p>
<ul>
  <li>Лог содержит все события: открытие файлов, сохранение, ошибки импорта, смену тем</li>
  <li>Кнопка <strong>«Стереть всё»</strong> — очищает файл лога</li>
  <li>Кнопка <strong>«Закрыть»</strong> — закрывает диалог</li>
</ul>

<hr>

<h2>Сохранение состояния</h2>
<p>Конфиг хранится в <code>~/.markdown_editor_config.json</code>. При перезапуске восстанавливаются:</p>
<ul>
  <li>Все открытые вкладки и их позиции прокрутки</li>
  <li>Раскладка мультипанелей</li>
  <li>Размеры сплиттеров (авто-сохранение при изменении)</li>
  <li>Геометрия и состояние окна (свёрнуто/развёрнуто)</li>
  <li>Рабочая папка, тема, шрифт, автосохранение, перенос строк</li>
  <li>Все настройки вкладки ⚙️ Настройки (режим писателя, ширина, звук и др.)</li>
  <li>Флаг <code>canvas_legacy_enabled</code> — включён ли Холст (Legacy)</li>
</ul>
"""

# ══════════════════════════════════════════════════════════════════════════════
# Вкладка 7 — Экспорт и импорт
# ══════════════════════════════════════════════════════════════════════════════
HELP_EXPORT_HTML = _BASE_CSS + """
<h1>📤 Экспорт и импорт</h1>

<h2>Экспорт</h2>
<p>Все форматы доступны через Ribbon → вкладку <strong>👁️ Вид → Экспорт</strong>.</p>

<table>
  <tr><th>Формат</th><th>Зависимость</th><th>Описание</th></tr>
  <tr>
    <td><strong>HTML</strong></td>
    <td>Встроено</td>
    <td>Полный HTML предпросмотра с CSS и JS</td>
  </tr>
  <tr>
    <td><strong>PDF</strong></td>
    <td>Встроено (WebEngine)</td>
    <td>Печать рендера в PDF через QWebEnginePage</td>
  </tr>
  <tr>
    <td><strong>DOCX</strong></td>
    <td><code>python-docx</code></td>
    <td>Word-документ с базовыми заголовками и абзацами</td>
  </tr>
  <tr>
    <td><strong>EPUB</strong></td>
    <td><code>pandoc</code></td>
    <td>Электронная книга через Pandoc</td>
  </tr>
  <tr>
    <td><strong>LaTeX</strong></td>
    <td><code>pandoc</code></td>
    <td>LaTeX-источник через Pandoc</td>
  </tr>
  <tr>
    <td><strong>Pandoc (произвольно)</strong></td>
    <td><code>pandoc</code></td>
    <td>Любой формат поддерживаемый Pandoc (введите расширение)</td>
  </tr>
</table>

<h2>Импорт</h2>
<p>Ribbon → <strong>Главная → Открыть</strong> поддерживает конвертацию:</p>

<table>
  <tr><th>Формат</th><th>Зависимость</th><th>Описание</th></tr>
  <tr>
    <td><strong>HTML → MD</strong></td>
    <td><code>html2text</code></td>
    <td>Конвертирует HTML-файл в Markdown</td>
  </tr>
  <tr>
    <td><strong>DOCX → MD</strong></td>
    <td><code>python-docx</code></td>
    <td>Извлекает текст параграфов из Word-документа</td>
  </tr>
  <tr>
    <td><strong>TXT → MD</strong></td>
    <td>Встроено</td>
    <td>Открывает текстовый файл как Markdown</td>
  </tr>
</table>

<h2>Установка зависимостей</h2>
<pre><code>pip install PyQt6>=6.4.0 PyQt6-WebEngine>=6.4.0
pip install markdown>=3.4.0 python-markdown-math>=0.8
pip install python-docx>=0.8.11
pip install pypandoc>=1.11
pip install html2text>=2024.1.0
pip install Pillow>=9.0.0</code></pre>

<p>Для Pandoc (бинарный файл): <a href="https://pandoc.org/installing.html">https://pandoc.org/installing.html</a></p>

<h2>Проверка доступности модулей</h2>
<p>При запуске приложение выводит в консоль статус каждого модуля:</p>
<pre><code>✓ Темы и шаблоны загружены успешно
✓ В папке notes находится 42 заметки
✓ Темы доступно:  16
✓ Timeline:       Да
✓ DOCX:           Да
✓ HTML2Text:      Да
✓ Pandoc:         Да</code></pre>

<h2>Автосохранение</h2>
<ul>
  <li>Интервал по умолчанию: <strong>30 секунд</strong></li>
  <li>Сохраняет только <em>изменённые</em> файлы с привязанным путём</li>
  <li>Обратный отсчёт отображается в статус-баре</li>
  <li>Настройка: Настройки → <strong>Автосохр.</strong></li>
</ul>

<div class="note">✅ <strong>Подсказка по PDF:</strong> Для наилучшего качества PDF сначала настройте размер шрифта предпросмотра (слайдер в ribbon), затем экспортируйте в PDF.</div>
"""

# ══════════════════════════════════════════════════════════════════════════════
# Вкладка 8 — Дополнительные инструменты
# ══════════════════════════════════════════════════════════════════════════════
HELP_EXTRA_TOOLS_HTML = _BASE_CSS + """
<h1>🔧 Дополнительные инструменты</h1>

<p>Вкладка <strong>Ribbon → 🔧 Доп.инструменты</strong> содержит инструменты для
генерации текста, раскраски, перемешивания и работы с метаданными.
Большинство операций работают с <strong>выделенным текстом</strong>; генераторы
вставляют результат в позицию курсора или в начало документа.</p>

<hr>

<h2>🎲 Случайные символы</h2>
<p>Вставляет строку случайных символов заданной длины в позицию курсора.</p>

<h3>Наборы символов (можно комбинировать)</h3>
<table>
  <tr><th>Набор</th><th>Символы</th></tr>
  <tr><td>Латиница</td><td><code>a–z, A–Z</code></td></tr>
  <tr><td>Кириллица</td><td><code>а–я, А–Я</code></td></tr>
  <tr><td>Цифры</td><td><code>0–9</code></td></tr>
  <tr><td>Символы</td><td><code>! @ # $ % ^ &amp; * ( ) _ + - = [ ] { } | ; : ' , . &lt; &gt; ? / ~ ` "  </code></td></tr>
</table>

<p>Выберите любую комбинацию наборов и укажите количество символов (1–10 000).
Символы берутся равновероятно из объединённого пула.</p>

<div class="tip">💡 Можно одновременно выбрать все четыре набора — символы будут перемешаны случайно.</div>

<hr>

<h2>🎨 Раскраска выделения</h2>
<p>Оборачивает выделенный текст тегами цвета, маркерами или форматированием.
Все секции независимы и комбинируются в любом сочетании.</p>

<h3>HEX-тег (весь текст одним цветом)</h3>
<p>Оборачивает выделение в <code>&lt;font color="#RRGGBB"&gt;…&lt;/font&gt;</code>.
Цвет вводится вручную или выбирается через системный пикер.</p>
<pre><code>&lt;font color="#E53935"&gt;красный текст&lt;/font&gt;</code></pre>

<h3>Каждое слово — уникальный цвет</h3>
<p>Каждое слово в выделении получает собственный <code>&lt;font color&gt;</code>-тег.
Пробелы и переносы остаются без тегов.</p>
<table>
  <tr><th>Источник цветов</th><th>Описание</th></tr>
  <tr><td>Случайные HEX</td><td>20 насыщенных цветов из встроенной палитры; повторы исключаются, при исчерпании генерируются случайные</td></tr>
  <tr><td>Палитра маркеров</td><td>7 цветов маркеров (<code>[к][с][з][р][ж][г][б]</code>) — циклически</td></tr>
</table>
<p><strong>Знаки пунктуации — тот же цвет, что слово</strong> — запятые, точки и другие знаки,
примыкающие к слову справа, красятся тем же цветом.</p>
<pre><code>&lt;font color="#E53935"&gt;Привет&lt;/font&gt; &lt;font color="#1E88E5"&gt;мир&lt;/font&gt;&lt;font color="#1E88E5"&gt;!&lt;/font&gt;</code></pre>

<h3>Маркеры</h3>
<p>Оборачивает выделение в синтаксис цветных маркеров. Несколько маркеров накладываются друг на друга.</p>
<table>
  <tr><th>Код</th><th>Цвет</th><th>Пример</th></tr>
  <tr><td><code>[к]</code></td><td>🔴 Красный <code>#FF4444</code></td><td><code>==текст==[к]</code></td></tr>
  <tr><td><code>[с]</code></td><td>🔵 Синий <code>#4488FF</code></td><td><code>==текст==[с]</code></td></tr>
  <tr><td><code>[з]</code></td><td>🟢 Зелёный <code>#44BB44</code></td><td><code>==текст==[з]</code></td></tr>
  <tr><td><code>[р]</code></td><td>🩷 Розовый <code>#FF88BB</code></td><td><code>==текст==[р]</code></td></tr>
  <tr><td><code>[ж]</code></td><td>🟡 Жёлтый <code>#FFD700</code></td><td><code>==текст==[ж]</code></td></tr>
  <tr><td><code>[г]</code></td><td>🩵 Голубой <code>#44CCEE</code></td><td><code>==текст==[г]</code></td></tr>
  <tr><td><code>[б]</code></td><td>⬜ Серый <code>#AAAAAA</code></td><td><code>==текст==[б]</code></td></tr>
</table>

<h3>Форматирование</h3>
<table>
  <tr><th>Опция</th><th>Синтаксис</th></tr>
  <tr><td>Жирный</td><td><code>**текст**</code></td></tr>
  <tr><td>Курсив</td><td><code>*текст*</code></td></tr>
  <tr><td>Жирный курсив</td><td><code>***текст***</code></td></tr>
  <tr><td>Зачёркнутый</td><td><code>~~текст~~</code></td></tr>
</table>

<div class="tip">💡 Порядок применения: пословная раскраска → HEX одним цветом → маркеры → форматирование. Каждый слой оборачивает результат предыдущего.</div>

<hr>

<h2>Аа Перемешать регистры</h2>
<p>Применяется мгновенно без диалога. Каждая буква выделения случайно становится
заглавной или строчной с вероятностью 50/50. Не-буквенные символы не затрагиваются.</p>
<pre><code>Входной текст:  Привет Мир
Результат:      пРиВеТ мИр</code></pre>

<div class="note">✅ Отличается от кнопки <strong>Aa Регистр</strong> во вкладке «Формат» — та переключает регистр циклически (строчные → ЗАГЛАВНЫЕ → Каждое Слово), а эта — рандомизирует.</div>

<hr>

<h2>📝 Перемешать слова</h2>
<p>Применяется мгновенно без диалога. Слова внутри каждой строки перемешиваются
случайно (алгоритм Фишера–Йетса). Структура строк сохраняется.</p>
<pre><code>Входной текст:  один два три четыре
Результат:      три один четыре два</code></pre>

<hr>

<h2>🔀 Перемешать символы</h2>
<p>Два режима работы с выделенным текстом:</p>
<table>
  <tr><th>Режим</th><th>Описание</th></tr>
  <tr>
    <td><strong>Случайный порядок</strong></td>
    <td>Все символы выделения (включая пробелы и переносы) перемешиваются в случайном порядке</td>
  </tr>
  <tr>
    <td><strong>Смещение на шаг n</strong></td>
    <td>Каждый символ на позиции <em>i</em> заменяется символом с позиции <em>(i − n) mod длина</em>. Положительный n сдвигает вправо, отрицательный — влево. Строки не разделяются.</td>
  </tr>
</table>
<pre><code>Строка:        А Б В Г Д  (n = 2, смещение +2)
Результат:     Г Д А Б В</code></pre>

<div class="warn">⚠️ При случайном перемешивании переносы строк и пробелы также попадают в пул — итоговый текст может оказаться в одну строку.</div>

<hr>

<h2>⎵ Управление пробелами</h2>
<p>Три режима работы с выделенным текстом:</p>
<table>
  <tr><th>Режим</th><th>Параметр</th><th>Описание</th></tr>
  <tr>
    <td><strong>Добавить пробелы</strong></td>
    <td>Макс. N пробелов</td>
    <td>Вставляет до N пробелов в случайные позиции текста. Проверка орфографии не производится — пробелы ставятся произвольно, в т.ч. внутри слов.</td>
  </tr>
  <tr>
    <td><strong>Удалить часть пробелов</strong></td>
    <td>Вероятность X%</td>
    <td>Каждый существующий пробел удаляется с заданной вероятностью</td>
  </tr>
  <tr>
    <td><strong>Удалить все пробелы</strong></td>
    <td>—</td>
    <td>Удаляет все пробелы и табуляции из выделения</td>
  </tr>
</table>

<hr>

<h2>📋 Случайный YAML-блок</h2>
<p>Генерирует и вставляет в редактор случайный YAML-блок (не front-matter, а произвольный блок данных).</p>

<h3>Параметры</h3>
<table>
  <tr><th>Параметр</th><th>Диапазон</th><th>Описание</th></tr>
  <tr><td>Язык ключей</td><td>English / Русский / Микс</td><td>Пул слов для имён ключей</td></tr>
  <tr><td>Полей верхнего уровня</td><td>1–30</td><td>Количество корневых ключей</td></tr>
  <tr><td>Уровней вложенности</td><td>0–4</td><td>Максимальная глубина вложенных объектов (≈35% ключей становятся объектами)</td></tr>
  <tr><td>Элементов в списках</td><td>1–10</td><td>Длина генерируемых YAML-списков</td></tr>
</table>

<h3>Типы значений</h3>
<table>
  <tr><th>Тип</th><th>Примеры</th></tr>
  <tr><td>Строки</td><td><code>active</code>, <code>value_42</code>, <code>черновик</code></td></tr>
  <tr><td>Числа</td><td><code>1337</code>, <code>3.14</code></td></tr>
  <tr><td>Булевы</td><td><code>true</code>, <code>false</code></td></tr>
  <tr><td>Списки</td><td><code>- active\n- draft\n- pending</code></td></tr>
</table>

<p>Опция <strong>Обернуть в <code>```yaml … ```</code></strong> добавляет ограждение блока кода.</p>

<pre><code>```yaml
name: value_17
status: active
tags:
  - draft
  - pending
config:
  level: true
  mode: auto
```</code></pre>

<hr>

<h2>📄 YAML Front Matter</h2>
<p>Создаёт структурированный YAML-блок метаданных и вставляет его в начало документа.
Диалог разделён на две части: слева — поля ввода, справа — живой предпросмотр.</p>

<h3>Стандартные поля</h3>
<table>
  <tr><th>Поле</th><th>Описание</th></tr>
  <tr><td><code>file</code></td><td>Имя файла. Заполняется автоматически, если файл сохранён на диске.</td></tr>
  <tr><td><code>path</code></td><td>Путь к папке файла в кавычках. Автозаполнение при открытом файле.</td></tr>
  <tr><td><code>author</code></td><td>Автор(ы) через запятую. Автозаполняется именем системного пользователя.</td></tr>
  <tr><td><code>created</code></td><td>Дата и/или время. Режимы: «Дата + время», «Только дата», «Только время», «Не добавлять».</td></tr>
  <tr><td><code>status</code></td><td>Статус. Предустановки: <code>active</code>, <code>draft</code>, <code>archived</code>, <code>review</code>, <code>done</code>, <code>wip</code> и др. Можно ввести своё.</td></tr>
  <tr><td><code>tags</code></td><td>Теги через запятую → список: <code>[тег1, тег2]</code></td></tr>
  <tr><td><code>details</code></td><td>Произвольная строка описания.</td></tr>
</table>

<h3>Дополнительные поля</h3>
<p>Кнопка <strong>+ Поле</strong> добавляет плоское поле <code>ключ: значение</code>.</p>
<p>Кнопка <strong>+ Секция</strong> добавляет вложенную группу с произвольным именем и под-полями:</p>
<pre><code>priority:
  index: 4522
  group: pending
  color: value_88

format:
  id: 1989
  mode: true
  category: auto</code></pre>
<p>Каждую секцию и каждое под-поле можно удалить кнопкой ✕. Предпросмотр обновляется в реальном времени при любом изменении.</p>

<h3>Поведение вставки</h3>
<ul>
  <li>Блок вставляется в <strong>самое начало</strong> документа.</li>
  <li>После закрывающего <code>---</code> автоматически добавляется <strong>пустая строка</strong>.</li>
  <li>Если front-matter уже существует — диалог предложит его <strong>заменить</strong>.</li>
  <li>Незаполненные поля в блок <strong>не попадают</strong>.</li>
</ul>

<div class="tip">💡 Горячая клавиша для быстрого вызова диалога: <kbd>Ctrl</kbd>+<kbd>Y</kbd></div>

<div class="note">✅ Значения в созданном front-matter полностью совместимы с YAML-вкладкой панели обратных ссылок — все типы (bool, числа, массивы, вложенные секции) парсятся и отображаются корректно.</div>
"""

# ══════════════════════════════════════════════════════════════════════════════
# Устаревшие / дополнительные шаблоны — используются в main.py
# ══════════════════════════════════════════════════════════════════════════════

HELP_HTML = _BASE_CSS + """
<h1>📚 Справка — OneShot's Text Editor</h1>
<p>Для полной справки используйте меню <strong>Справка → Открыть справку</strong>
или нажмите <kbd>F1</kbd> / кнопку <strong>❓</strong> в ribbon-панели (Вид → Справка).</p>
<p>Справка содержит 8 вкладок:</p>
<ul>
  <li>📖 <strong>Обзор</strong> — краткое описание всех функций и ribbon-структура</li>
  <li>📝 <strong>Markdown</strong> — полный справочник синтаксиса</li>
  <li>✨ <strong>Специальное</strong> — таймлайны, холст, Mermaid, LaTeX, временные метки, цветной текст</li>
  <li>⌨️ <strong>Клавиши</strong> — все горячие клавиши и действия ribbon</li>
  <li>🕸️ <strong>Граф</strong> — система обратных ссылок, граф знаний и вкладка YAML-метаданных каталога</li>
  <li>🎨 <strong>Темы</strong> — 16 тем, настройки интерфейса, режимы писателя/машинки, индикаторы изменений</li>
  <li>📤 <strong>Экспорт</strong> — форматы экспорта и импорта</li>
  <li>🔧 <strong>Доп.инструменты</strong> — генератор символов, раскраска, перемешивание, YAML front-matter</li>
</ul>
"""

MERMAID_HELP_HTML = _BASE_CSS + """
<h1>📊 Справка по Mermaid</h1>

<h2>Flowchart / Graph</h2>
<pre><code>```mermaid
graph TD
    A[Начало] --> B{Условие}
    B -->|Да| C[Действие 1]
    B -->|Нет| D[Действие 2]
    C --> E[Конец]
    D --> E
```</code></pre>

<h2>Sequence Diagram</h2>
<pre><code>```mermaid
sequenceDiagram
    Alice->>Bob: Привет!
    Bob-->>Alice: Привет, Алиса!
    Alice->>Bob: Как дела?
```</code></pre>

<h2>Gantt</h2>
<pre><code>```mermaid
gantt
    title Расписание проекта
    dateFormat  YYYY-MM-DD
    section Планирование
    Анализ      :a1, 2024-01-01, 7d
    Дизайн      :after a1, 5d
    section Разработка
    Coding      :2024-01-14, 10d
```</code></pre>

<h2>Pie Chart</h2>
<pre><code>```mermaid
pie title Распределение задач
    "Выполнено" : 45
    "В работе"  : 30
    "Ожидание"  : 25
```</code></pre>

<h2>Class Diagram</h2>
<pre><code>```mermaid
classDiagram
    class Animal {
        +String name
        +int age
        +makeSound()
    }
    class Dog {
        +fetch()
    }
    Animal <|-- Dog
```</code></pre>

<h2>State Diagram</h2>
<pre><code>```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Running : start
    Running --> Idle : stop
    Running --> [*] : finish
```</code></pre>

<p>Полная документация: <a href="https://mermaid.js.org">https://mermaid.js.org</a></p>
"""

LATEX_HELP_HTML = _BASE_CSS + """
<h1>🔢 Справка по LaTeX / KaTeX</h1>

<h2>Инлайн-формулы</h2>
<pre><code>$E = mc^2$
$\\alpha + \\beta = \\gamma$
$x = \\frac{-b \\pm \\sqrt{b^2 - 4ac}}{2a}$</code></pre>

<h2>Блочные формулы</h2>
<pre><code>$$
\\int_{-\\infty}^{\\infty} e^{-x^2} dx = \\sqrt{\\pi}
$$

$$
\\sum_{i=1}^{n} i = \\frac{n(n+1)}{2}
$$</code></pre>

<h2>Основные команды</h2>
<table>
  <tr><th>Команда</th><th>Результат</th></tr>
  <tr><td><code>\\frac{a}{b}</code></td><td>Дробь a/b</td></tr>
  <tr><td><code>\\sqrt{x}</code></td><td>Квадратный корень</td></tr>
  <tr><td><code>\\sqrt[n]{x}</code></td><td>Корень n-й степени</td></tr>
  <tr><td><code>x^{2}</code></td><td>Степень</td></tr>
  <tr><td><code>x_{i}</code></td><td>Нижний индекс</td></tr>
  <tr><td><code>\\int_a^b</code></td><td>Интеграл от a до b</td></tr>
  <tr><td><code>\\sum_{i=0}^n</code></td><td>Сумма</td></tr>
  <tr><td><code>\\prod_{i=1}^n</code></td><td>Произведение</td></tr>
  <tr><td><code>\\lim_{x \\to 0}</code></td><td>Предел</td></tr>
  <tr><td><code>\\infty</code></td><td>∞</td></tr>
  <tr><td><code>\\partial</code></td><td>∂ (частная производная)</td></tr>
  <tr><td><code>\\nabla</code></td><td>∇ (оператор набла)</td></tr>
</table>

<h2>Греческие буквы</h2>
<table>
  <tr><th>Команда</th><th>Буква</th><th>Команда</th><th>Буква</th></tr>
  <tr><td><code>\\alpha</code></td><td>α</td><td><code>\\nu</code></td><td>ν</td></tr>
  <tr><td><code>\\beta</code></td><td>β</td><td><code>\\xi</code></td><td>ξ</td></tr>
  <tr><td><code>\\gamma</code></td><td>γ</td><td><code>\\pi</code></td><td>π</td></tr>
  <tr><td><code>\\delta</code></td><td>δ</td><td><code>\\rho</code></td><td>ρ</td></tr>
  <tr><td><code>\\epsilon</code></td><td>ε</td><td><code>\\sigma</code></td><td>σ</td></tr>
  <tr><td><code>\\theta</code></td><td>θ</td><td><code>\\tau</code></td><td>τ</td></tr>
  <tr><td><code>\\lambda</code></td><td>λ</td><td><code>\\phi</code></td><td>φ</td></tr>
  <tr><td><code>\\mu</code></td><td>μ</td><td><code>\\omega</code></td><td>ω</td></tr>
</table>

<h2>Матрицы</h2>
<pre><code>$$
\\begin{pmatrix}
  a & b \\\\
  c & d
\\end{pmatrix}
$$</code></pre>

<p>Полная документация KaTeX: <a href="https://katex.org/docs/supported.html">https://katex.org/docs/supported.html</a></p>
"""