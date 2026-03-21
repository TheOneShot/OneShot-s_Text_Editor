# modules/timeline_logic.py
import re
from datetime import datetime


class TimelineParser:
    """
    Парсер таймлайнов из Markdown.
    Parser for Markdown-based timelines.

    Синтаксис строки события / Event line syntax:
        [pos] [Дата]: Заголовок | Описание | attr1 | attr2 ...

    Позиция / Position:
        [l] лево / left   [r] право / right   [c] центр / center
        (без префикса — авто / no prefix — auto)

    Атрибуты (через |) / Attributes (pipe-separated):
        color: #hex       — цвет маркера / marker & accent color
        icon: 🔥          — иконка в маркере / icon inside marker
        img: url          — изображение в карточке / card image
        link: url         — ссылка «→ подробнее» / "→ more" link
        tags: a, b, c     — теги внизу карточки / bottom tags
        progress: 0-100   — прогресс-бар / progress bar
        badge: текст      — бейдж в углу / corner badge
        group: название   — подпись секции над карточкой / section label above card
        muted             — затемнить карточку / dim the card

    Спецэлементы / Special elements:
        [space_N]           — вертикальный промежуток / vertical gap (N × height)
        [divider: Текст]    — горизонтальный разделитель / horizontal section divider
        [--- Текст ---]     — то же самое / same as above
        [note: Текст]       — встроенная заметка без маркера / inline note without marker
        [multi { ... }]     — горизонтальная группа карточек / horizontal card group

    Метаданные (в начале блока) / Metadata (at block start):
        title: Название
        layout: alternate | left | right
    """

    # ─────────────────────────────────────────────────────────────
    # Публичный API / Public API
    # ─────────────────────────────────────────────────────────────

    @staticmethod
    def parse_timeline(text: str) -> dict:
        """
        Парсит текст таймлайна в структурированный словарь.
        Parses timeline text into a structured dictionary.
        """
        lines = text.strip().split('\n')
        timeline = {
            'title':    'Таймлайн',
            'layout':   'alternate',  # alternate | left | right
            'elements': [],           # упорядоченный список элементов / ordered element list
            'events':   [],           # для совместимости со старым API / legacy API compat
        }

        multi_mode    = False
        current_multi = None
        auto_index    = 0  # счётчик для чередования авто-позиции / counter for auto-side alternation

        for raw_line in lines:
            line = raw_line.strip()
            if not line:
                continue

            # ── Метаданные / Metadata ──────────────────────────────────
            if line.startswith('title:'):
                timeline['title'] = line[6:].strip()
                continue
            if line.startswith('layout:'):
                timeline['layout'] = line[7:].strip()
                continue

            # ── Multi-блок / Multi-block ───────────────────────────────
            if line.startswith('[multi {'):
                multi_mode    = True
                current_multi = {'type': 'multi', 'events': []}
                continue
            if line == '}]' and multi_mode:
                timeline['elements'].append(current_multi)
                multi_mode    = False
                current_multi = None
                continue

            # ── Вертикальный промежуток / Vertical space ───────────────
            m = re.match(r'^\[space_?(\d+)?\]$', line, re.IGNORECASE)
            if m:
                size = int(m.group(1)) if m.group(1) else 1
                timeline['elements'].append({'type': 'space', 'size': size})
                continue

            # ── Разделитель секции / Section divider ───────────────────
            m = (re.match(r'^\[divider:\s*(.*?)\]$', line, re.IGNORECASE) or
                 re.match(r'^\[---\s*(.*?)\s*---\]$', line))
            if m:
                timeline['elements'].append({'type': 'divider', 'label': m.group(1).strip()})
                continue

            # ── Встроенная заметка / Inline note ──────────────────────
            m = re.match(r'^\[note:\s*(.*?)\]$', line, re.IGNORECASE)
            if m:
                timeline['elements'].append({'type': 'note', 'text': m.group(1).strip()})
                continue

            # ── Строки событий / Event lines ──────────────────────────
            if ']:' in line:
                event = TimelineParser._parse_event(line, auto_index, timeline['layout'])
                if event is None:
                    continue

                # Увеличиваем счётчик только для позиционированных событий
                # Increment counter only for non-center positioned events
                if event['position'] in ('auto', 'left', 'right'):
                    auto_index += 1

                if multi_mode and current_multi is not None:
                    current_multi['events'].append(event)
                else:
                    timeline['elements'].append({'type': 'event', **event})
                    timeline['events'].append(event)  # совместимость / legacy compat

        # Сортируем events по дате (только для старого API)
        # Sort events by date (legacy API only — elements preserve insertion order)
        timeline['events'].sort(key=lambda e: TimelineParser._parse_date(e.get('date', '')))
        return timeline

    # ─────────────────────────────────────────────────────────────
    # Внутренние методы / Internal methods
    # ─────────────────────────────────────────────────────────────

    @staticmethod
    def _parse_event(line: str, auto_index: int, layout: str) -> dict | None:
        """
        Парсит одну строку события в словарь атрибутов.
        Parses a single event line into an attribute dictionary.
        """
        position = 'auto'

        # ── Явный префикс позиции / Explicit position prefix ──────
        m = re.match(r'^\[(l|r|c)\]\s*', line, re.IGNORECASE)
        if m:
            ch       = m.group(1).lower()
            position = {'l': 'left', 'r': 'right', 'c': 'center'}[ch]
            line     = line[m.end():]

        date_end = line.find(']:')
        if date_end < 0:
            return None

        # ── Разбор заголовка и атрибутов / Parse title and attributes
        date_str = line[1:date_end].strip()
        parts    = [p.strip() for p in line[date_end + 2:].split('|')]

        event = {
            'position':    position,
            'auto_index':  auto_index,
            'date':        date_str,
            'title':       parts[0] if parts else '',
            'description': parts[1] if len(parts) > 1 else '',
            'color':       '#2196F3',
            'icon':        '◆',
            'tags':        [],
            'image':       None,
            'link':        None,
            'progress':    None,
            'badge':       None,
            'group':       None,
            'muted':       False,
        }

        # ── Дополнительные атрибуты / Additional pipe attributes ───
        for part in parts[2:]:
            p = part.strip()
            if   p.startswith('color:'):    event['color']  = p[6:].strip()
            elif p.startswith('icon:'):     event['icon']   = p[5:].strip()
            elif p.startswith('img:'):      event['image']  = p[4:].strip()
            elif p.startswith('link:'):     event['link']   = p[5:].strip()
            elif p.startswith('tags:'):
                event['tags'] = [t.strip() for t in p[5:].split(',') if t.strip()]
            elif p.startswith('progress:'):
                try:
                    event['progress'] = max(0, min(100, int(p[9:].strip())))
                except ValueError:
                    pass
            elif p.startswith('badge:'):   event['badge']  = p[6:].strip()
            elif p.startswith('group:'):   event['group']  = p[6:].strip()
            elif p.lower() == 'muted':     event['muted']  = True

        return event

    @staticmethod
    def _parse_date(date_str: str) -> datetime:
        """
        Парсит дату из строки для сортировки. Возвращает datetime.min при неудаче.
        Parses a date string for sorting purposes. Returns datetime.min on failure.
        """
        s = date_str.strip()
        try:
            parts = s.split('-')
            if len(parts) == 3:
                return datetime.strptime(s, '%Y-%m-%d')
            if len(parts) == 2:
                return datetime.strptime(s, '%Y-%m')
            if s.isdigit() and len(s) == 4:
                return datetime.strptime(s, '%Y')
            if ' to ' in s:
                # Диапазон дат: берём начало / Date range: take start date
                return TimelineParser._parse_date(s.split(' to ')[0])
        except ValueError:
            pass
        return datetime.min

    # ─────────────────────────────────────────────────────────────
    # HTML-генерация (Python-side, для экспорта / для превью)
    # HTML generation  (Python-side, for export / server preview)
    # ─────────────────────────────────────────────────────────────

    @staticmethod
    def generate_html(timeline_data: dict) -> str:
        """
        Генерирует HTML-фрагмент таймлайна (совместимость со старым API).
        Generates an HTML fragment for the timeline (legacy API compatibility).
        """
        title  = timeline_data.get('title', 'Таймлайн')
        events = timeline_data.get('events', [])

        html  = '<div class="timeline-wrapper">'
        html += f'<h2 class="timeline-main-title">{title}</h2>'
        html += '<div class="timeline-container"><div class="timeline-line"></div>'

        for i, ev in enumerate(events):
            # ── Базовые поля / Base fields ─────────────────────────
            color    = ev.get('color', '#2196F3')
            icon     = ev.get('icon',  '◆')
            link     = ev.get('link',  '')
            tags     = ev.get('tags',  [])
            progress = ev.get('progress')
            badge    = ev.get('badge')
            muted    = 'tl-muted ' if ev.get('muted') else ''
            group    = ev.get('group', '')

            # ── Составные HTML-фрагменты / HTML sub-fragments ──────
            group_html    = f'<div class="timeline-group-label">{group}</div>' if group else ''
            badge_html    = f'<span class="timeline-badge">{badge}</span>' if badge else ''
            tags_html     = (
                '<div class="timeline-footer">' +
                ''.join(f'<span class="timeline-tag">{t}</span>' for t in tags) +
                '</div>'
            ) if tags else ''
            link_html     = (
                f'<a href="{link}" class="timeline-link" target="_blank">→ подробнее</a>'
            ) if link else ''
            progress_html = (
                f'<div class="timeline-progress-wrap">'
                f'<div class="timeline-progress-bar" style="width:{progress}%;background:{color}"></div>'
                f'</div><span class="timeline-progress-label">{progress}%</span>'
            ) if progress is not None else ''
            desc_html     = (
                f'<p class="timeline-desc">{ev["description"]}</p>'
            ) if ev.get('description') else ''
            img_html      = (
                f'<div class="timeline-image-container">'
                f'<img src="{ev["image"]}" loading="lazy"></div>'
            ) if ev.get('image') else ''

            # ── Полный блок карточки / Full card block ─────────────
            html += (
                f'<div class="timeline-item item-right {muted}" style="animation-delay:{i * 0.07}s">'
                f'{group_html}'
                f'<div class="timeline-marker" style="background:{color}">'
                f'<span class="marker-icon">{icon}</span></div>'
                f'<div class="timeline-content" style="border-top:2px solid {color}">'
                f'{badge_html}'
                f'<div class="timeline-header">'
                f'<span class="timeline-date" style="color:{color}">{ev["date"]}</span>'
                f'</div>'
                f'{img_html}'
                f'<h3 class="timeline-title">{ev["title"]}</h3>'
                f'{desc_html}{progress_html}{tags_html}{link_html}'
                f'</div></div>'
            )

        html += '</div></div>'
        return html