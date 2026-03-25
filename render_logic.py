# render_logic.py
# Модуль содержит JavaScript логику рендеринга Markdown

RENDER_JS_LOGIC = r"""
'use strict';

// ═════════════════════════════════════════════════════════════
// Инициализация Mermaid / Mermaid initialization
// ═════════════════════════════════════════════════════════════
if (typeof mermaid !== 'undefined') {
    mermaid.initialize({
        startOnLoad: false,
        theme: 'default',
        securityLevel: 'loose',
        flowchart: { useMaxWidth: true, htmlLabels: true, curve: 'basis' },
        sequence:   { useMaxWidth: true, actorMargin: 50 },
        gantt:      { useMaxWidth: true, axisFormat: '%Y-%m-%d' },
        er:         { useMaxWidth: true },
        pie:        { useMaxWidth: true },
    });
}

// ═════════════════════════════════════════════════════════════
// Безопасное хранилище / Safe storage
// ═════════════════════════════════════════════════════════════
// Всегда пишет в оба хранилища (localStorage + память) / Always write to both storages
const _memStorage = Object.create(null);

const SafeStorage = {
    getItem(key) {
        try {
            if (typeof localStorage !== 'undefined') {
                const v = localStorage.getItem(key);
                if (v !== null) return v;
            }
        } catch (_) {}
        return _memStorage[key] ?? null;
    },
    setItem(key, value) {
        _memStorage[key] = value;          // сначала в память — всегда
        try {
            if (typeof localStorage !== 'undefined') {
                localStorage.setItem(key, value);
            }
        } catch (e) {
            console.warn('[SafeStorage] localStorage недоступен:', e.message);
        }
    },
};

// ═════════════════════════════════════════════════════════════
// XSS утилиты / XSS utilities
// ═════════════════════════════════════════════════════════════
// Единственная функция создания DOM-нода / Single function for creating DOM node
const _escapeDiv = document.createElement('div');
function escapeHtml(str) {
    _escapeDiv.textContent = String(str ?? '');
    return _escapeDiv.innerHTML;
}

function escapeAttr(str) {
    return escapeHtml(str).replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

// ═════════════════════════════════════════════════════════════
// Парсер таймландов / Timeline parser
// ═════════════════════════════════════════════════════════════
const TimelineParser = {
    parse(text) {
        const lines    = text.split('\n');
        const timeline = { title: '', layout: 'alternate', elements: [] };
        let multiMode    = false;
        let currentMulti = null;
        let autoIndex    = 0;

        for (const rawLine of lines) {
            const l = rawLine.trim();
            if (!l) continue;

            // Метаданные
            if (l.startsWith('title:'))  { timeline.title  = l.slice(6).trim();  continue; }
            if (l.startsWith('layout:')) { timeline.layout = l.slice(7).trim();  continue; }

            // Multi-блок
            if (l.startsWith('[multi {')) {
                multiMode    = true;
                currentMulti = { type: 'multi', events: [] };
                continue;
            }
            if (l === '}]' && multiMode) {
                timeline.elements.push(currentMulti);
                multiMode = false; currentMulti = null;
                continue;
            }

            // Space
            const spaceM = l.match(/^\[space_?(\d+)?\]/i);
            if (spaceM) {
                timeline.elements.push({ type: 'space', size: parseInt(spaceM[1] || '1', 10) });
                continue;
            }

            // Divider: [divider: Текст] или [--- Текст ---]
            const divM = l.match(/^\[divider:\s*(.*?)\]$/i) ?? l.match(/^\[---\s*(.*?)\s*---\]$/);
            if (divM) {
                timeline.elements.push({ type: 'divider', label: divM[1].trim() });
                continue;
            }

            // Note
            const noteM = l.match(/^\[note:\s*(.*?)\]$/i);
            if (noteM) {
                timeline.elements.push({ type: 'note', text: noteM[1].trim() });
                continue;
            }

            // Событие
            if (l.includes(']:')) {
                const event = this._parseEvent(l, autoIndex, timeline.layout);
                if (!event) continue;
                if (event.position !== 'center') autoIndex++;
                if (multiMode) currentMulti.events.push(event);
                else           timeline.elements.push({ type: 'event', ...event });
            }
        }
        return timeline;
    },

    _parseEvent(l, autoIndex, layout) {
        let position = 'auto';
        const posM = l.match(/^\[(l|r|c)\]\s*/i);
        if (posM) {
            position = ({ l: 'left', r: 'right', c: 'center' })[posM[1].toLowerCase()];
            l = l.slice(posM[0].length);
        }

        const dateEnd = l.indexOf(']:');
        if (dateEnd < 0) return null;

        const dateStr = l.slice(1, dateEnd).trim();
        const parts   = l.slice(dateEnd + 2).split('|').map(p => p.trim());

        const ev = {
            position, autoIndex,
            date:        dateStr,
            title:       parts[0] || '',
            description: parts[1] || '',
            color:       '#2196F3',
            icon:        '◆',
            tags:        [],
            image:       null,
            link:        null,
            progress:    null,
            badge:       null,
            group:       null,
            muted:       false,
        };

        for (let i = 2; i < parts.length; i++) {
            const p = parts[i];
            if      (p.startsWith('color:'))    ev.color    = p.slice(6).trim();
            else if (p.startsWith('icon:'))     ev.icon     = p.slice(5).trim();
            else if (p.startsWith('img:'))      ev.image    = p.slice(4).trim();
            else if (p.startsWith('link:'))     ev.link     = p.slice(5).trim();
            else if (p.startsWith('tags:'))     ev.tags     = p.slice(5).split(',').map(t => t.trim()).filter(Boolean);
            else if (p.startsWith('progress:')) ev.progress = Math.min(100, Math.max(0, parseInt(p.slice(9)) || 0));
            else if (p.startsWith('badge:'))    ev.badge    = p.slice(6).trim();
            else if (p.startsWith('group:'))    ev.group    = p.slice(6).trim();
            else if (p.toLowerCase() === 'muted') ev.muted  = true;
        }
        return ev;
    },

    _resolveSide(ev, layout) {
        if (ev.position !== 'auto') return ev.position;
        if (layout === 'left')  return 'right';
        if (layout === 'right') return 'left';
        return ev.autoIndex % 2 === 0 ? 'left' : 'right';
    },

    generateHTML(data) {
        let html = `<div class="timeline-wrapper">`;
        if (data.title) html += `<h2 class="timeline-main-title">${escapeHtml(data.title)}</h2>`;
        html += `<div class="timeline-container"><div class="timeline-line"></div>`;

        data.elements.forEach((el, idx) => {
            if      (el.type === 'space')   html += `<div class="timeline-space" style="height:${el.size * 24}px"></div>`;
            else if (el.type === 'divider') html += `<div class="timeline-divider"><span class="timeline-divider-label">${escapeHtml(el.label)}</span></div>`;
            else if (el.type === 'note')    html += `<div class="timeline-note">${escapeHtml(el.text)}</div>`;
            else if (el.type === 'multi') {
                html += `<div class="timeline-multi-row">`;
                el.events.forEach(ev => { html += this._renderEvent(ev, 'multi', idx); });
                html += `</div>`;
            } else if (el.type === 'event') {
                html += this._renderEvent(el, this._resolveSide(el, data.layout), idx);
            }
        });

        return html + `</div></div>`;
    },

    _renderEvent(ev, side, index) {
        const c  = escapeAttr(ev.color);
        const cs = escapeHtml(ev.color);   // для style-значений

        const groupHTML    = ev.group
            ? `<div class="timeline-group-label">${escapeHtml(ev.group)}</div>` : '';

        const badgeHTML    = ev.badge
            ? `<span class="timeline-badge" style="background:${cs};color:#fff;border-color:${cs}">${escapeHtml(ev.badge)}</span>` : '';

        const progressHTML = ev.progress !== null
            ? `<div class="timeline-progress-wrap">
                 <div class="timeline-progress-bar" style="width:${ev.progress}%;background:${cs}"></div>
               </div>
               <span class="timeline-progress-label">${ev.progress}%</span>` : '';

        const tagsHTML     = ev.tags.length
            ? `<div class="timeline-footer">${ev.tags.map(t =>
                `<span class="timeline-tag" title="${escapeAttr(t)}">${escapeHtml(t)}</span>`
              ).join('')}</div>` : '';

        const linkHTML     = ev.link
            ? `<a href="${escapeAttr(ev.link)}" class="timeline-link" target="_blank" rel="noopener noreferrer">→ подробнее</a>` : '';

        const imgHTML      = ev.image
            ? `<div class="timeline-image-container"><img src="${escapeAttr(ev.image)}" loading="lazy" alt="${escapeAttr(ev.title)}"></div>` : '';

        const descHTML     = ev.description
            ? `<p class="timeline-desc">${escapeHtml(ev.description)}</p>` : '';

        const muted        = ev.muted ? ' tl-muted' : '';

        return `
        <div class="timeline-item item-${side}${muted}" style="animation-delay:${index * 0.07}s">
            ${groupHTML}
            <div class="timeline-marker" style="background:${cs}">
                <span class="marker-icon">${escapeHtml(ev.icon)}</span>
            </div>
            <div class="timeline-content" style="border-top:2px solid ${cs}">
                ${badgeHTML}
                <div class="timeline-header">
                    <span class="timeline-date" style="color:${cs}">${escapeHtml(ev.date)}</span>
                </div>
                ${imgHTML}
                <h3 class="timeline-title">${escapeHtml(ev.title)}</h3>
                ${descHTML}${progressHTML}${tagsHTML}${linkHTML}
            </div>
        </div>`;
    },
};

// ========== MERMAID: АДАПТИВНЫЙ РЕНДЕР ==========
// Возвращает Promise.all чтобы вызывающий мог await-нуть завершение.
async function renderMermaidAdaptive() {
    const elements = [...document.querySelectorAll('.mermaid')];
    if (!elements.length || typeof mermaid === 'undefined') return;

    await Promise.all(elements.map(async (el, index) => {
        // Если SVG уже отрисован — только адаптируем размер
        const existing = el.querySelector('svg');
        if (existing) {
            _applyMermaidSvgStyle(existing);
            return;
        }

        const code = el.getAttribute('data-original');
        if (!code) return;

        try {
            const id       = `mermaid_${Date.now()}_${index}`;
            const { svg }  = await mermaid.render(id, code);
            el.innerHTML   = svg;
            const svgEl    = el.querySelector('svg');
            if (svgEl) {
                _applyMermaidSvgStyle(svgEl);
                svgEl.classList.add('mermaid-svg');
                svgEl.addEventListener('click', e => {
                    if (e.ctrlKey || e.metaKey) svgEl.classList.toggle('mermaid-zoomed');
                });
            }
        } catch (err) {
            console.error('[Mermaid] render error:', err);
            el.innerHTML = `<div class="mermaid-error">
                <strong>Mermaid Error:</strong> ${escapeHtml(err.message)}
                <pre>${escapeHtml(code)}</pre>
            </div>`;
        }
    }));
}

function _applyMermaidSvgStyle(svgEl) {
    Object.assign(svgEl.style, { maxWidth: '100%', width: 'auto', height: 'auto', overflow: 'visible' });
}

// ═════════════════════════════════════════════════════════════
// Обработчик ресайза / Resize handler
// ═════════════════════════════════════════════════════════════
let _resizeTimer = null;
function handleResize() {
    clearTimeout(_resizeTimer);
    _resizeTimer = setTimeout(async () => {
        const elements = [...document.querySelectorAll('.mermaid[data-original]')];
        if (!elements.length) return;
        // Сбрасываем SVG — возвращаем оригинальный код в textContent
        elements.forEach(el => {
            const orig = el.getAttribute('data-original');
            if (orig && el.querySelector('svg')) el.innerHTML = '';
        });
        await renderMermaidAdaptive();
    }, 250);
}

// ═════════════════════════════════════════════════════════════
// Пайплайн обработки Markdown / Markdown processing pipeline
// ═════════════════════════════════════════════════════════════

/** Шаг: защищаем блоки кода перед любыми преобразованиями / Step: protect code blocks before any transformations */
function _protectCodeBlocks(text) {
    const blocks = [];
    const out = text.replace(
        /```\s*(\w+)?\s*\n([\s\S]*?)```/g,
        (_, lang, code) => {
            const id = blocks.length;
            blocks.push(`\`\`\`${lang || ''}\n${code}\`\`\``);
            return `\x02CODE_BLOCK_${id}\x03`;     // используем непечатные символы — не пересекутся с текстом
        }
    );
    return { text: out, blocks };
}

/** Шаг: восстанавливаем блоки кода */
function _restoreCodeBlocks(text, blocks) {
    return text.replace(/\x02CODE_BLOCK_(\d+)\x03/g, (_, i) => blocks[+i]);
}

/** Шаг: вики-ссылки [[текст]] */
function _processWikiLinks(text) {
    return text.replace(/\[\[([^\]]+)\]\]/g, (_, linkText) => {
        const t = linkText.trim();
        return `<span class="wiki-link" title="${escapeAttr('Вики-ссылка: ' + t)}">${escapeHtml(t)}</span>`;
    });
}

// ═════════════════════════════════════════════════════════════
// YAML Front Matter — расширенный парсер / Extended YAML parser
// ═════════════════════════════════════════════════════════════

/**
 * Парсит YAML-текст в дерево узлов.
 * Поддерживает:
 *   - Плоские поля:        key: value
 *   - Вложенные секции:    key:
 *                            sub: value
 *   - Массивы:             tags: [a, b, c]
 *   - Булевы:              flag: true / false
 *   - Числа:               id: 42 / score: 3.14
 *   - Null/None/Unknown:   field: null
 *   - Цитированные строки: path: "C:/foo"
 */
function _parseYamlSimple(yamlText) {
    const lines = yamlText.split('\n');
    const root  = [];
    // стек контекстов: [{indent, children}]
    const stack = [{ indent: -1, children: root }];

    for (const raw of lines) {
        if (!raw.trim()) continue;

        const indent  = raw.match(/^(\s*)/)[1].length;
        const trimmed = raw.trim();

        // Игнорируем YAML-комментарии
        if (trimmed.startsWith('#')) continue;

        const colonIdx = trimmed.indexOf(':');
        if (colonIdx < 0) continue;

        const key    = trimmed.slice(0, colonIdx).trim();
        const valRaw = trimmed.slice(colonIdx + 1).trim();

        // Откатываем стек до нужной глубины
        while (stack.length > 1 && stack[stack.length - 1].indent >= indent) {
            stack.pop();
        }
        const parent = stack[stack.length - 1].children;

        if (valRaw === '') {
            // Нет значения → вложенная секция
            const node = { type: 'section', key, children: [] };
            parent.push(node);
            stack.push({ indent, children: node.children });
        } else {
            parent.push({ type: 'entry', key, value: valRaw });
        }
    }
    return root;
}

/** Форматирует одно YAML-значение в HTML-span с семантическим классом */
function _formatYamlValue(raw) {
    // Boolean
    if (raw === 'true')  return '<span class="yv-bool-true">true</span>';
    if (raw === 'false') return '<span class="yv-bool-false">false</span>';

    // Null / none / unknown / ~
    if (/^(null|none|unknown|~)$/i.test(raw))
        return `<span class="yv-null">${escapeHtml(raw)}</span>`;

    // Число: целое или float
    if (/^-?\d+(\.\d+)?$/.test(raw))
        return `<span class="yv-num">${escapeHtml(raw)}</span>`;

    // Массив [a, b, c, ...]
    if (raw.startsWith('[') && raw.endsWith(']')) {
        const inner = raw.slice(1, -1);
        const items = inner.split(',').map(s => s.trim()).filter(Boolean);
        if (items.length === 0) return '<span class="yv-null">[]</span>';
        const tags = items.map(t => `<span class="yv-tag">${escapeHtml(t)}</span>`).join('');
        return `<span class="yv-array">${tags}</span>`;
    }

    // Строка в кавычках — показываем без кавычек
    const unquoted = raw.replace(/^(["'])(.*)\1$/, '$2');
    return `<span class="yv-str">${escapeHtml(unquoted)}</span>`;
}

/** Рендерит массив узлов в HTML (рекурсивно для вложенных секций) */
function _renderYamlNodes(nodes, depth) {
    depth = depth || 0;
    let html = '';
    for (const node of nodes) {
        if (node.type === 'section') {
            const bodyId = `ys-${Math.random().toString(36).slice(2,8)}`;
            html += `
            <div class="ys">
                <div class="ys-hdr" data-target="${bodyId}">
                    <span class="ys-arrow open">▶</span>
                    <span class="ys-key">${escapeHtml(node.key)}</span>
                    <span class="ys-cnt">${node.children.length}</span>
                </div>
                <div class="ys-body" id="${bodyId}">${_renderYamlNodes(node.children, depth + 1)}</div>
            </div>`;
        } else {
            html += `<div class="yr">
                <span class="yk">${escapeHtml(node.key)}:</span>
                ${_formatYamlValue(node.value)}
            </div>`;
        }
    }
    return html;
}

/** Шаг: YAML front matter — расширенный рендер с вложенными секциями */
function _processYamlFrontMatter(text, yamlContainer) {
    yamlContainer.innerHTML = '';

    // Принимаем как \n--- так и \n---\n (конец файла)
    const m = text.match(/^---[ \t]*\n([\s\S]*?)\n---[ \t]*(\n|$)/);
    if (!m) return text;

    const nodes = _parseYamlSimple(m[1]);
    const div   = document.createElement('div');
    div.className = 'yaml-metadata';
    div.innerHTML = _renderYamlNodes(nodes);
    yamlContainer.appendChild(div);

    // Навешиваем toggle-коллапс на все секции
    div.querySelectorAll('.ys-hdr').forEach(hdr => {
        const body  = hdr.nextElementSibling;
        const arrow = hdr.querySelector('.ys-arrow');
        hdr.addEventListener('click', () => {
            const isOpen = !body.classList.contains('collapsed');
            body.classList.toggle('collapsed', isOpen);
            arrow.classList.toggle('open', !isOpen);
        });
    });

    return text.slice(m[0].length);
}

/** Шаг: специальные блоки (mermaid, timeline, код) → единый массив preservedBlocks */
function _protectSpecialBlocks(text) {
    const blocks = [];

    // Mermaid
    text = text.replace(/```\s*mermaid\s*\n([\s\S]*?)```/g, (_, code) => {
        const safe = escapeAttr(code.trim());
        const id   = blocks.length;
        blocks.push(`<div class="mermaid" data-original="${safe}">${code.trim()}</div>`);
        return `\x02SPECIAL_${id}\x03`;
    });

    // Timeline
    text = text.replace(/```\s*timeline\s*\n([\s\S]*?)```/g, (_, code) => {
        const id   = blocks.length;
        try {
            const data = TimelineParser.parse(code.trim());
            blocks.push(TimelineParser.generateHTML(data));
        } catch (e) {
            blocks.push(`<div class="mermaid-error">Timeline Error: ${escapeHtml(e.message)}</div>`);
        }
        return `\x02SPECIAL_${id}\x03`;
    });

    // Обычный код
    text = text.replace(/```\s*(\w+)?\s*\n([\s\S]*?)```/g, (_, lang, code) => {
        const id     = blocks.length;
        const cls    = lang ? `language-${escapeAttr(lang)}` : '';
        blocks.push(`<pre><code class="${cls}">${escapeHtml(code)}</code></pre>`);
        return `\x02SPECIAL_${id}\x03`;
    });

    return { text, blocks };
}

function _restoreSpecialBlocks(html, blocks) {
    // Одиночный проход — нет O(n²) замен
    return html.replace(/\x02SPECIAL_(\d+)\x03/g, (_, i) => blocks[+i] ?? '');
}

/** Шаг: callouts GitHub-стиля */
function _processCallouts(text) {
    const TYPES = new Set(['NOTE', 'WARNING', 'IMPORTANT', 'TIP', 'CAUTION', 'INFO']);
    const lines     = text.split('\n');
    const out       = [];
    let inCallout   = false;
    let callType    = '';
    let callContent = [];

    const flushCallout = () => {
        out.push(`<div class="callout callout-${callType.toLowerCase()}">
            <div class="callout-title">${callType}</div>
            <div class="callout-content">${callContent.join('\n')}</div>
        </div>`);
        inCallout = false; callType = ''; callContent = [];
    };

    for (const line of lines) {
        const startM = line.match(/^> \[!([\w]+)\](.*)$/);
        if (startM && TYPES.has(startM[1].toUpperCase())) {
            if (inCallout) flushCallout();
            inCallout   = true;
            callType    = startM[1].toUpperCase();
            callContent = [startM[2].trim()];
        } else if (inCallout && line.startsWith('> ')) {
            callContent.push(line.slice(2).trim());
        } else {
            if (inCallout) flushCallout();
            out.push(line);
        }
    }
    if (inCallout) flushCallout();
    return out.join('\n');
}

/** Шаг: маркеры цветового выделения ==текст==[ц] */
function _processMarkers(text) {
    const markerColors = {
        'к': { bg: '#ff0000', fg: '#ffffff' },  // красный
        'с': { bg: '#0066cc', fg: '#ffffff' },  // синий
        'з': { bg: '#00cc00', fg: '#000000' },  // зелёный
        'р': { bg: '#ff69b4', fg: '#ffffff' },  // розовый
        'ж': { bg: '#ffcc00', fg: '#000000' },  // жёлтый
        'г': { bg: '#00ccff', fg: '#000000' },  // голубой
        'б': { bg: '#808080', fg: '#ffffff' },  // серый
    };
    
    return text.replace(/==[^=]+?==\[([ксзржгб])\]/g, (match, colorCode) => {
        const color = markerColors[colorCode];
        if (!color) return match;
        
        const innerText = match.slice(2, match.lastIndexOf('=='));
        return `<mark class="marker-${colorCode}" style="background-color: ${color.bg}; color: ${color.fg}; padding: 2px 6px; border-radius: 3px; font-weight: bold;">${escapeHtml(innerText)}</mark>`;
    });
}

/** Шаг: чекбоксы задач */
function _processCheckboxes(text, docHash) {
    let cbIdx = 0;
    return text.replace(
        /^(\s*)[-*+] \[([ xX])\] (.+)$/gm,
        (_, indent, marker, taskText) => {
            const checked = marker.toLowerCase() === 'x';
            const id      = `cb_${docHash}_${cbIdx}`;
            const idx     = cbIdx++;
            return `${indent}<div class="task-item${checked ? ' task-done' : ''}">` +
                   `<label class="task-label" onclick="void(0)">` +
                   `<input type="checkbox" class="task-cb"${checked ? ' checked' : ''} ` +
                   `data-id="${escapeAttr(id)}" data-idx="${idx}" data-title="${escapeAttr(taskText.trim())}">` +
                   `<span class="task-checkmark"></span>` +
                   `<span class="task-text">${taskText}</span>` +
                   `</label></div>`;
        }
    );
}

/** Шаг: сноски */
function _processFootnotes(text) {
    const defs  = Object.create(null);
    const refs  = [];

    // Собираем определения и удаляем их из текста
    text = text.replace(/^\[\^(\w+)\]:\s*(.+)$/gm, (_, id, val) => {
        defs[id] = val;
        return '';
    });

    // Заменяем ссылки на сноски
    text = text.replace(/\[\^(\w+)\]/g, (_, id) => {
        if (!refs.includes(id)) refs.push(id);
        const n = refs.indexOf(id) + 1;
        return `<sup><a href="#fn${id}" id="fnref${id}">[${n}]</a></sup>`;
    });

    return { text, defs, refs };
}

/** Шаг: LaTeX через KaTeX */
function _processLatex(html) {
    if (typeof katex === 'undefined') return html;

    // Блочные: $$...$$ (НЕ внутри тегов)
    html = html.replace(/\$\$([\s\S]*?)\$\$/g, (_, f) => {
        try {
            return `<div class="katex-block">${katex.renderToString(f.trim(), { displayMode: true })}</div>`;
        } catch (e) {
            return `<div class="katex-error">LaTeX: ${escapeHtml(e.message)}</div>`;
        }
    });

    // Инлайн: $...$ — только если не выглядит как денежная сумма (цифра сразу после $)
    html = html.replace(/\$(?!\d)((?:[^$\n]|\\.)+?)\$/g, (_, f) => {
        try {
            return katex.renderToString(f.trim());
        } catch (e) {
            return `<span class="katex-error">LaTeX: ${escapeHtml(e.message)}</span>`;
        }
    });

    return html;
}

// ═════════════════════════════════════════════════════════════
// Навешивание чекбоксов / Checkbox attachment
// ═════════════════════════════════════════════════════════════
function _attachCheckboxHandlers() {
    document.querySelectorAll('.task-cb').forEach(cb => {
        const id    = cb.dataset.id;
        const idx   = parseInt(cb.dataset.idx, 10);
        const title = cb.dataset.title;

        // Восстанавливаем из хранилища
        const saved = SafeStorage.getItem(id);
        if (saved !== null) cb.checked = (saved === 'true');

        const item = cb.closest('.task-item');
        if (item) item.classList.toggle('task-done', cb.checked);

        cb.addEventListener('change', function () {
            const checked = this.checked;
            this.closest('.task-item')?.classList.toggle('task-done', checked);
            SafeStorage.setItem(id, String(checked));
            window.callPyBridge?.('on_checkbox_changed', [{
                id, idx, title, checked, timestamp: new Date().toISOString(),
            }]);
        });
    });
}

// ═════════════════════════════════════════════════════════════
// Настройка Marked renderer / Build marked renderer
// ═════════════════════════════════════════════════════════════
function _buildMarkedRenderer() {
    const renderer = new marked.Renderer();

    // Совместимость marked v4 (args) и v5+ (token object)
    function unpack(hrefOrToken, title, text) {
        if (hrefOrToken && typeof hrefOrToken === 'object') {
            return { href: hrefOrToken.href || '', title: hrefOrToken.title || '', text: hrefOrToken.text || '' };
        }
        return { href: hrefOrToken || '', title: title || '', text: text || '' };
    }

    renderer.link = function (...args) {
        const { href, title, text } = unpack(...args);
        const tAttr = title ? ` title="${escapeAttr(title)}"` : '';
        return `<a href="${escapeAttr(href)}"${tAttr} target="_blank" rel="noopener noreferrer">${text}</a>`;
    };

    renderer.image = function (...args) {
        const { href, title, text } = unpack(...args);
        const tAttr = title ? ` title="${escapeAttr(title)}"` : '';
        const aAttr = text  ? ` alt="${escapeAttr(text)}"`   : '';
        const cap   = text  ? `<figcaption class="md-figcaption">${escapeHtml(text)}</figcaption>` : '';
        // onerror в инлайн-атрибуте — допустимо, данные уже экранированы выше
        return `<figure class="md-figure">
            <img src="${escapeAttr(href)}"${aAttr}${tAttr} class="md-image" loading="lazy"
                 onclick="this.closest('figure').classList.toggle('md-figure-zoomed')"
                 onerror="this.style.display='none';this.insertAdjacentHTML('afterend','<span class=\\'md-img-fallback\\'>🖼 ${escapeHtml(text || 'Image')}</span>')">
            ${cap}
        </figure>`;
    };

    return renderer;
}

// ═════════════════════════════════════════════════════════════
// Главная функция рендера / Main render function
// ═════════════════════════════════════════════════════════════
async function render(text, mode, theme) {
    console.log('[render] mode=%s theme=%s len=%d', mode, theme, text.length);
    const content       = document.getElementById('content');
    const yamlContainer = document.getElementById('yaml-container');

    if (!content)       { console.error('[render] #content не найден');        return; }
    if (!yamlContainer) { console.error('[render] #yaml-container не найден'); return; }

    try {
        yamlContainer.innerHTML = '';
        document.body.className = theme || 'light';

        if (mode !== 'markdown') {
            content.innerHTML = `<pre>${escapeHtml(text)}</pre>`;
            return;
        }

        // ── 1. Защищаем блоки кода (чтобы вики-ссылки не трогали их) ──
        const { text: t1, blocks: codeBlocks } = _protectCodeBlocks(text);

        // ── 2. Вики-ссылки ──
        const t2 = _processWikiLinks(t1);

        // ── 3. Возвращаем блоки кода ──
        const t3 = _restoreCodeBlocks(t2, codeBlocks);

        // ── 4. YAML front matter ──
        const t4 = _processYamlFrontMatter(t3, yamlContainer);

        // ── 5. Специальные блоки: mermaid / timeline / code ──
        const { text: t5, blocks: specialBlocks } = _protectSpecialBlocks(t4);

        // ── 6. Callouts ──
        const t6 = _processCallouts(t5);

        // ── 7. Маркеры цветового выделения ──
        const t7_markers = _processMarkers(t6);

        // ── 8. Чекбоксы ──
        const docHash = Math.abs(text.length ^ (text.charCodeAt(0) || 0)).toString(36);
        const t7 = _processCheckboxes(t7_markers, docHash);

        // ── 9. Сноски ──
        const { text: t8, defs: footnoteDefs, refs: footnoteRefs } = _processFootnotes(t7);

        // ── 10. Marked ──
        if (typeof marked === 'undefined') throw new Error('Marked.js не загружен');
        let html = marked.parse(t8, { renderer: _buildMarkedRenderer() });

        // ── 11. Восстанавливаем специальные блоки (единый проход) ──
        html = _restoreSpecialBlocks(html, specialBlocks);

        // ── 11. LaTeX ──
        html = _processLatex(html);

        // ── 12. Сноски в конец ──
        if (footnoteRefs.length > 0) {
            html += '<hr><section class="footnotes"><ol>';
            footnoteRefs.forEach(id => {
                const text = footnoteDefs[id] ?? `[не найдено: ${escapeHtml(id)}]`;
                html += `<li id="fn${id}">${text} <a href="#fnref${id}" class="footnote-back">↩</a></li>`;
            });
            html += '</ol></section>';
        }

        // ── 13. Рендер в DOM ──
        content.innerHTML = html;

        // ── 14. Пост-обработка ──
        await renderMermaidAdaptive();

        if (typeof hljs !== 'undefined') {
            document.querySelectorAll('pre code').forEach(el => {
                if (!el.closest('.mermaid')) hljs.highlightElement(el);
            });
        }

        _attachCheckboxHandlers();

        window.removeEventListener('resize', handleResize);
        window.addEventListener('resize', handleResize);

    } catch (err) {
        console.error('[render] ошибка:', err);
        if (content) {
            content.innerHTML = `<div class="render-error">
                <h3>Ошибка рендеринга</h3>
                <p>${escapeHtml(err.message)}</p>
                <pre>${escapeHtml(err.stack)}</pre>
            </div>`;
        }
    }
}

// ── Регистрируем глобально ──
window.render = render;
console.log('[render_logic] window.render зарегистрирована');
"""


def get_full_html_template():
    """Возвращает полный HTML шаблон со встроенной логикой рендера."""
    from gui_modules.themes import HTML_TEMPLATE
    return HTML_TEMPLATE.replace("{render_logic_here}", RENDER_JS_LOGIC)