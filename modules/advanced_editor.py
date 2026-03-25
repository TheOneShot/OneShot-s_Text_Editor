import sys
import json
import time
import os
import random as _random
os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "1"
os.environ["QT_SCALE_FACTOR"] = "1"
import re
import logging
import shutil
import getpass
import struct
import wave
import tempfile
from datetime import datetime
from pathlib import Path

from PyQt6.QtWidgets import *
from PyQt6.QtWebEngineCore import *
from PyQt6.QtWebEngineWidgets import *
from PyQt6.QtWebChannel import *
from PyQt6.QtGui import *
from PyQt6.QtCore import *

# ── Звуковой эффект пишущей машинки ──────────────────────────────────────────
class TypewriterSound:
    """
    Генерирует и воспроизводит звук клавиши пишущей машинки.
    Использует QSoundEffect с WAV-файлом, созданным в памяти.
    """
    _instance = None

    @classmethod
    def get(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self):
        self._effects = []         # пул QSoundEffect для полифонии
        self._pool_size = 4
        self._current = 0
        self._wav_path = None
        self._enabled = False
        self._volume = 0.6
        self._wav_path = self._generate_wav()
        self._build_pool()

    # ── Генерация WAV-щелчка в temp-файл ─────────────────────────────
    def _generate_wav(self) -> str:
        """Создаёт короткий WAV-щелчок пишущей машинки."""
        import math, tempfile

        sample_rate = 22050
        duration_ms = 18          # длительность щелчка
        n_samples   = int(sample_rate * duration_ms / 1000)

        samples = []
        for i in range(n_samples):
            t = i / sample_rate
            # Короткий импульс: затухающий шум + слабый высокочастотный тон
            noise = _random.uniform(-1, 1)
            tone  = math.sin(2 * math.pi * 3200 * t)
            decay = math.exp(-t / 0.006)
            val   = (0.65 * noise + 0.35 * tone) * decay * 0.9
            samples.append(max(-1, min(1, val)))

        # Кодируем в 16-bit PCM WAV
        fd, path = tempfile.mkstemp(suffix='.wav')
        with os.fdopen(fd, 'wb') as f:
            with wave.open(f, 'w') as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(sample_rate)
                packed = struct.pack(f'<{n_samples}h',
                                     *[int(s * 32767) for s in samples])
                wf.writeframes(packed)
        return path

    # ── Пул QSoundEffect для полифонии ───────────────────────────────
    def _build_pool(self):
        if not self._wav_path:
            return
        try:
            from PyQt6.QtMultimedia import QSoundEffect
            url = QUrl.fromLocalFile(self._wav_path)
            for _ in range(self._pool_size):
                se = QSoundEffect()
                se.setSource(url)
                se.setVolume(self._volume)
                se.setLoopCount(1)
                self._effects.append(se)
        except Exception as e:
            print(f"⚠ TypewriterSound: QSoundEffect недоступен: {e}")

    def play(self):
        if not self._enabled or not self._effects:
            return
        try:
            se = self._effects[self._current % self._pool_size]
            self._current += 1
            se.play()
        except Exception:
            pass

    def set_enabled(self, enabled: bool):
        self._enabled = enabled

    def set_volume(self, volume: float):
        self._volume = max(0.0, min(1.0, volume))
        for se in self._effects:
            try:
                se.setVolume(self._volume)
            except Exception:
                pass

# ── Цвета индикатора изменений строк (полоска левее номеров строк) ──────────
# Формат: {'тема': ('цвет_изменено', 'цвет_сохранено')}
# Базовые: оранжевый (изменено) и зелёный (сохранено)
CHANGE_INDICATOR_COLORS: dict[str, tuple[str, str]] = {
    'dark':           ('#E5A050', '#4EC94E'),
    'light':          ('#D4860A', '#2E9E2E'),
    'blue':           ('#E07020', '#2E8B2E'),
    'green':          ('#CC8000', '#1A8C1A'),
    'high_contrast':  ('#FFB300', '#00FF7F'),
    'absolute_white': ('#CC7700', '#228B22'),
    'absolute_black': ('#FFA040', '#50D050'),
    'github_light':   ('#D4700A', '#1A7F37'),
    'github_dark':    ('#F0A030', '#3FB950'),
    'sepia':          ('#CB7B16', '#5A8A2A'),
    'nordic':         ('#EBCB8B', '#A3BE8C'),
    'pink':           ('#E0700A', '#43A047'),
    'toxic':          ('#FF9900', '#22FF44'),
    'chaos':          ('#FF8800', '#00FF66'),
    'cosmic':         ('#FFB347', '#7FFF7F'),
    'chaos_ultra':    ('#FF6600', '#00FF00'),
}
# Значения по умолчанию для неизвестных тем
_CHANGE_INDICATOR_DEFAULT = ('#E5A050', '#4EC94E')

# Импорт тем и шаблонов
try:
    from gui_modules.themes import THEMES, SELECTION_COLORS
    from gui_modules.templates import HELP_HTML, MERMAID_HELP_HTML, LATEX_HELP_HTML
    from render_logic import get_full_html_template
    print("✓ Темы и шаблоны загружены успешно")
except ImportError as e:
    print(f"⚠ Ошибка импорта тем/шаблонов: {e}")
    THEMES = {'dark': '', 'light': ''}
    SELECTION_COLORS = {'dark': '#2d2d30', 'light': '#e8e8e8'}
    HELP_HTML = "<h1>Справка недоступна</h1>"
    MERMAID_HELP_HTML = "<h1>Mermaid справка недоступна</h1>"
    LATEX_HELP_HTML = "<h1>LaTeX справка недоступна</h1>"
    def get_full_html_template():
        return "<html><body><div id='content'></div></body></html>"

# Дополнительные библиотеки
try:
    from docx import Document
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False
    
try:
    import html2text
    HTML2TEXT_AVAILABLE = True
except ImportError:
    HTML2TEXT_AVAILABLE = False
    
try:
    import subprocess
    PANDOC_AVAILABLE = True
except ImportError:
    PANDOC_AVAILABLE = False
    
try:
    from modules.timeline_editor import TimelineEditorDialog
    TIMELINE_AVAILABLE = True
except ImportError as e:
    TIMELINE_AVAILABLE = False
    print(f"Timeline module not available: {e}")

try:
    from html_editor import HtmlEditorDialog
    HTML_EDITOR_AVAILABLE = True
    print("✓ HTML-редактор загружен успешно")
except ImportError as e:
    HTML_EDITOR_AVAILABLE = False
    print(f"⚠ HTML editor not available: {e}")
    
try:
    from modules.backlinks import BacklinkDatabase, BacklinkPanel
    BACKLINKS_AVAILABLE = True
except ImportError as e:
    BACKLINKS_AVAILABLE = False
    print(f"⚠ Backlinks module not available: {e}")

# ========== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ==========
def resource_path(relative_path):
    """Получает абсолютный путь к ресурсам (для .exe и для обычного запуска)"""
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

# ── Подсветка синтаксиса / Syntax highlighting ──
class MarkdownHighlighter(QSyntaxHighlighter):
    def __init__(self, parent=None, theme='dark'):
        super().__init__(parent)
        self.theme = theme
        self.rules = []
        self.update_rules()

    def update_rules(self):
        self.rules = []
        
        # Определяем цветовую палитру для каждой темы
        theme_colors = {
            'dark': {
                'header': "#569cd6", 'link': "#9cdcfe", 'image': "#ce9178",
                'code': "#d7ba7d", 'bold': "#dcdcaa", 'italic': "#dcdcaa",
                'list': "#c586c0", 'quote': "#6a9955", 'tag': "#d19a66",
                'yaml_key': "#e06c75", 'yaml_bg': "#2d2d2d",
                'html_tag': "#808080", 'html_hex': "#d7ba7d",
                'footnote': "#FF9800", 'wiki': "#9C27B0", 'details': "#607D8B",
                'latex': "#FF5722", 'timeline': "#FF6B6B",
                'callouts': {
                    'NOTE': "#007acc", 'WARNING': "#ffa500", 'IMPORTANT': "#ff4500",
                    'TIP': "#32cd32", 'CAUTION': "#dc143c", 'INFO': "#9333ea"
                }
            },
            'light': {
                'header': "#005cc5", 'link': "#032f62", 'image': "#22863a",
                'code': "#6f42c1", 'bold': "#24292e", 'italic': "#24292e",
                'list': "#d73a49", 'quote': "#6a737d", 'tag': "#6f42c1",
                'yaml_key': "#d73a49", 'yaml_bg': "#fdfdfd",
                'html_tag': "#a0a0a0", 'html_hex': "#6f42c1",
                'footnote': "#d73a49", 'wiki': "#6f42c1", 'details': "#586069",
                'latex': "#E64A19", 'timeline': "#e74c3c",
                'callouts': {
                    'NOTE': "#007acc", 'WARNING': "#ffa500", 'IMPORTANT': "#ff4500",
                    'TIP': "#32cd32", 'CAUTION': "#dc143c", 'INFO': "#9333ea"
                }
            },
            'blue': {
                'header': "#0056b3", 'link': "#004080", 'image': "#007acc",
                'code': "#5c2d91", 'bold': "#003d82", 'italic': "#003d82",
                'list': "#0066cc", 'quote': "#006600", 'tag': "#5c2d91",
                'yaml_key': "#0056b3", 'yaml_bg': "#e6f3ff",
                'html_tag': "#6699cc", 'html_hex': "#5c2d91",
                'footnote': "#cc6600", 'wiki': "#5c2d91", 'details': "#4d88b3",
                'latex': "#cc3300", 'timeline': "#cc0066",
                'callouts': {
                    'NOTE': "#007acc", 'WARNING': "#ffa500", 'IMPORTANT': "#ff4500",
                    'TIP': "#32cd32", 'CAUTION': "#dc143c", 'INFO': "#9333ea"
                }
            },
            'green': {
                'header': "#228b22", 'link': "#2e7d32", 'image': "#4caf50",
                'code': "#6f42c1", 'bold': "#1b5e20", 'italic': "#1b5e20",
                'list': "#388e3c", 'quote': "#558b2f", 'tag': "#6f42c1",
                'yaml_key': "#388e3c", 'yaml_bg': "#f0fff0",
                'html_tag': "#81c784", 'html_hex': "#6f42c1",
                'footnote': "#ff6f00", 'wiki': "#7b1fa2", 'details': "#66bb6a",
                'latex': "#d84315", 'timeline': "#e53935",
                'callouts': {
                    'NOTE': "#007acc", 'WARNING': "#ffa500", 'IMPORTANT': "#ff4500",
                    'TIP': "#32cd32", 'CAUTION': "#dc143c", 'INFO': "#9333ea"
                }
            },
            'high_contrast': {
                'header': "#f2cc60", 'link': "#ffff00", 'image': "#00ff00",
                'code': "#ff00ff", 'bold': "#ffffff", 'italic': "#ffffff",
                'list': "#00ffff", 'quote': "#90ee90", 'tag': "#f2cc60",
                'yaml_key': "#ffff00", 'yaml_bg': "#000000",
                'html_tag': "#cccccc", 'html_hex': "#ff00ff",
                'footnote': "#ffa500", 'wiki': "#ff00ff", 'details': "#87ceeb",
                'latex': "#ff6347", 'timeline': "#ff4500",
                'callouts': {
                    'NOTE': "#00ffff", 'WARNING': "#ffff00", 'IMPORTANT': "#ff0000",
                    'TIP': "#00ff00", 'CAUTION': "#ff0000", 'INFO': "#ff00ff"
                }
            },
            'absolute_white': {
                'header': "#000000", 'link': "#0066cc", 'image': "#009900",
                'code': "#660066", 'bold': "#000000", 'italic': "#000000",
                'list': "#cc0000", 'quote': "#666666", 'tag': "#660066",
                'yaml_key': "#cc0000", 'yaml_bg': "#ffffff",
                'html_tag': "#999999", 'html_hex': "#660066",
                'footnote': "#cc6600", 'wiki': "#660066", 'details': "#555555",
                'latex': "#cc3300", 'timeline': "#cc0066",
                'callouts': {
                    'NOTE': "#007acc", 'WARNING': "#ffa500", 'IMPORTANT': "#ff4500",
                    'TIP': "#32cd32", 'CAUTION': "#dc143c", 'INFO': "#9333ea"
                }
            },
            'absolute_black': {
                'header': "#4fc3f7", 'link': "#81d4fa", 'image': "#66bb6a",
                'code': "#ba68c8", 'bold': "#ffffff", 'italic': "#ffffff",
                'list': "#f06292", 'quote': "#81c784", 'tag': "#ffd54f",
                'yaml_key': "#ff8a65", 'yaml_bg': "#000000",
                'html_tag': "#999999", 'html_hex': "#ba68c8",
                'footnote': "#ffb74d", 'wiki': "#ce93d8", 'details': "#78909c",
                'latex': "#ff7043", 'timeline': "#ff6b6b",
                'callouts': {
                    'NOTE': "#007acc", 'WARNING': "#ffa500", 'IMPORTANT': "#ff4500",
                    'TIP': "#32cd32", 'CAUTION': "#dc143c", 'INFO': "#9333ea"
                }
            },
            'github_light': {
                'header': "#0969da", 'link': "#0969da", 'image': "#1a7f37",
                'code': "#953800", 'bold': "#1f2328", 'italic': "#1f2328",
                'list': "#cf222e", 'quote': "#57606a", 'tag': "#8250df",
                'yaml_key': "#cf222e", 'yaml_bg': "#ffffff",
                'html_tag': "#6e7781", 'html_hex': "#953800",
                'footnote': "#bc4c00", 'wiki': "#8250df", 'details': "#6e7781",
                'latex': "#d1242f", 'timeline': "#cf222e",
                'callouts': {
                    'NOTE': "#0969da", 'WARNING': "#bf8700", 'IMPORTANT': "#d1242f",
                    'TIP': "#1a7f37", 'CAUTION': "#cf222e", 'INFO': "#8250df"
                }
            },
            'github_dark': {
                'header': "#58a6ff", 'link': "#58a6ff", 'image': "#3fb950",
                'code': "#ffa657", 'bold': "#e6edf3", 'italic': "#e6edf3",
                'list': "#ff7b72", 'quote': "#8b949e", 'tag': "#d2a8ff",
                'yaml_key': "#ff7b72", 'yaml_bg': "#0d1117",
                'html_tag': "#7d8590", 'html_hex': "#ffa657",
                'footnote': "#f0883e", 'wiki': "#d2a8ff", 'details': "#7d8590",
                'latex': "#ff7b72", 'timeline': "#f85149",
                'callouts': {
                    'NOTE': "#1f6feb", 'WARNING': "#9e6a03", 'IMPORTANT': "#d29922",
                    'TIP': "#238636", 'CAUTION': "#da3633", 'INFO': "#8957e5"
                }
            },
            'sepia': {
                'header': "#b58900", 'link': "#268bd2", 'image': "#859900",
                'code': "#6c71c4", 'bold': "#433422", 'italic': "#433422",
                'list': "#cb4b16", 'quote': "#93a1a1", 'tag': "#6c71c4",
                'yaml_key': "#cb4b16", 'yaml_bg': "#fdf6e3",
                'html_tag': "#93a1a1", 'html_hex': "#6c71c4",
                'footnote': "#cb4b16", 'wiki': "#6c71c4", 'details': "#93a1a1",
                'latex': "#dc322f", 'timeline': "#d33682",
                'callouts': {
                    'NOTE': "#268bd2", 'WARNING': "#b58900", 'IMPORTANT': "#cb4b16",
                    'TIP': "#859900", 'CAUTION': "#dc322f", 'INFO': "#6c71c4"
                }
            },
            'nordic': {
                'header': "#88c0d0", 'link': "#81a1c1", 'image': "#a3be8c",
                'code': "#b48ead", 'bold': "#eceff4",'italic': "#eceff4",
                'list': "#ebcb8b", 'quote': "#d08770", 'tag': "#b48ead",
                'yaml_key': "#81a1c1", 'yaml_bg': "#3b4252",
                'html_tag': "#81a1c1", 'html_hex': "#ebcb8b",
                'footnote': "#5e81ac", 'wiki': "#88c0d0", 'details': "#4c566a",
                'latex': "#b48ead", 'timeline': "#bf616a",
                'callouts': {
                    'NOTE': "#81a1c1", 'WARNING': "#ebcb8b", 'IMPORTANT': "#d08770",
                    'TIP': "#a3be8c", 'CAUTION': "#bf616a", 'INFO': "#b48ead"
                }
            },
            'pink': {
                'header': "#ad1457", 'link': "#0277bd", 'image': "#689f38",
                'code': "#8e24aa", 'bold': "#212121", 'italic': "#4a4a4a",
                'list': "#f06292", 'quote': "#795548", 'tag': "#8e24aa",
                'yaml_key': "#c2185b", 'yaml_bg': "#fff8fb",
                'html_tag': "#c2185b", 'html_hex': "#f06292",
                'footnote': "#6a1b9a", 'wiki': "#ec407a", 'details': "#f48fb1",
                'latex': "#d81b60", 'timeline': "#ff5252",
                'callouts': {
                    'NOTE': "#0288d1", 'WARNING': "#fb8c00", 'IMPORTANT': "#c2185b",
                    'TIP': "#43a047", 'CAUTION': "#e53935", 'INFO': "#8e24aa"
                }
            },
            'toxic': {
                'header': "#22ff00", 'link': "#00ffff", 'image': "#ff00ff",
                'code': "#9d00ff", 'bold': "#ffffff", 'italic': "#22ff00",
                'list': "#ff0099", 'quote': "#00ff95", 'tag': "#9d00ff",
                'yaml_key': "#22ff00", 'yaml_bg': "#0d001a",
                'html_tag': "#9d00ff", 'html_hex': "#22ff00",
                'footnote': "#00b3ff", 'wiki': "#22ff00", 'details': "#4b0082",
                'latex': "#ff00ff", 'timeline': "#ff3c00",
                'callouts': {
                    'NOTE': "#00ffff", 'WARNING': "#ffcc00", 'IMPORTANT': "#ff00ff",
                    'TIP': "#22ff00", 'CAUTION': "#ff0000", 'INFO': "#9d00ff"
                }
            },
            'chaos': {
                'header': "#ffea00", 'link': "#0000ff", 'image': "#7cfc00",
                'code': "#ff00ff", 'bold': "#ffffff", 'italic': "#ff4500",
                'list': "#00ffea", 'quote': "#b8d000", 'tag': "#ff0000",
                'yaml_key': "#00ff00", 'yaml_bg': "#2a004d",
                'html_tag': "#00aaff", 'html_hex': "#ff8800",
                'footnote': "#ff00aa", 'wiki': "#ffffff", 'details': "#33ff33",
                'latex': "#4d0000", 'timeline': "#000000",
                'callouts': {
                    'NOTE': "#ff00ff", 'WARNING': "#000000", 'IMPORTANT': "#ff4500",
                    'TIP': "#00ffff", 'CAUTION': "#ff0000", 'INFO': "#ffff00"
                }
            },
            'cosmic': {
                'header': "#ff6ec7", 'link': "#00d4ff", 'image': "#6ec7ff",
                'code': "#b0e0ff", 'bold': "#ff6ec7", 'italic': "#6ec7ff",
                'list': "#00d4ff", 'quote': "#6ec7ff", 'tag': "#ff6ec7",
                'yaml_key': "#00d4ff", 'yaml_bg': "#0f001a",
                'html_tag': "#6ec7ff", 'html_hex': "#ff6ec7",
                'footnote': "#b0e0ff", 'wiki': "#00d4ff", 'details': "#6ec7ff",
                'latex': "#ff6ec7", 'timeline': "#00d4ff",
                'callouts': {
                    'NOTE': "#6ec7ff", 'WARNING': "#ff6ec7", 'IMPORTANT': "#bd00ff",
                    'TIP': "#00ff9f", 'CAUTION': "#ff0033", 'INFO': "#00d4ff"
                }
            },
            'chaos_ultra': {
                'header':    "#{:06x}".format(_random.randint(0, 0xFFFFFF)),
                'link':      "#{:06x}".format(_random.randint(0, 0xFFFFFF)),
                'image':     "#{:06x}".format(_random.randint(0, 0xFFFFFF)),
                'code':      "#{:06x}".format(_random.randint(0, 0xFFFFFF)),
                'bold':      "#{:06x}".format(_random.randint(0, 0xFFFFFF)),
                'italic':    "#{:06x}".format(_random.randint(0, 0xFFFFFF)),
                'list':      "#{:06x}".format(_random.randint(0, 0xFFFFFF)),
                'quote':     "#{:06x}".format(_random.randint(0, 0xFFFFFF)),
                'tag':       "#{:06x}".format(_random.randint(0, 0xFFFFFF)),
                'yaml_key':  "#{:06x}".format(_random.randint(0, 0xFFFFFF)),
                'yaml_bg':   "#{:06x}".format(_random.randint(0, 0xFFFFFF)),
                'html_tag':  "#{:06x}".format(_random.randint(0, 0xFFFFFF)),
                'html_hex':  "#{:06x}".format(_random.randint(0, 0xFFFFFF)),
                'footnote':  "#{:06x}".format(_random.randint(0, 0xFFFFFF)),
                'wiki':      "#{:06x}".format(_random.randint(0, 0xFFFFFF)),
                'details':   "#{:06x}".format(_random.randint(0, 0xFFFFFF)),
                'latex':     "#{:06x}".format(_random.randint(0, 0xFFFFFF)),
                'timeline':  "#{:06x}".format(_random.randint(0, 0xFFFFFF)),
                'callouts': {
                    'NOTE':    "#{:06x}".format(_random.randint(0, 0xFFFFFF)),
                    'WARNING': "#{:06x}".format(_random.randint(0, 0xFFFFFF)),
                    'IMPORTANT': "#{:06x}".format(_random.randint(0, 0xFFFFFF)),
                    'INFO':    "#{:06x}".format(_random.randint(0, 0xFFFFFF)),
                    'TIP':     "#{:06x}".format(_random.randint(0, 0xFFFFFF)),
                    'CAUTION': "#{:06x}".format(_random.randint(0, 0xFFFFFF)),
                }
            },
        }
        
        # Получаем цвета для текущей темы
        colors = theme_colors.get(self.theme, theme_colors['dark'])
        
        # Форматы
        header_fmt = QTextCharFormat()
        header_fmt.setForeground(QColor(colors['header']))
        header_fmt.setFontWeight(QFont.Weight.Bold)
        header_fmt.setFontPointSize(14)

        link_fmt = QTextCharFormat()
        link_fmt.setForeground(QColor(colors['link']))
        link_fmt.setUnderlineStyle(QTextCharFormat.UnderlineStyle.SingleUnderline)

        image_fmt = QTextCharFormat()
        image_fmt.setForeground(QColor(colors['image']))

        code_fmt = QTextCharFormat()
        code_fmt.setForeground(QColor(colors['code']))
        code_fmt.setFontFamily("Consolas")

        bold_fmt = QTextCharFormat()
        bold_fmt.setForeground(QColor(colors['bold']))
        bold_fmt.setFontWeight(QFont.Weight.Bold)

        italic_fmt = QTextCharFormat()
        italic_fmt.setForeground(QColor(colors['italic']))
        italic_fmt.setFontItalic(True)
        
        list_fmt = QTextCharFormat()
        list_fmt.setForeground(QColor(colors['list']))
        
        quote_fmt = QTextCharFormat()
        quote_fmt.setForeground(QColor(colors['quote']))
        quote_fmt.setFontItalic(True)

        tag_fmt = QTextCharFormat()
        tag_fmt.setForeground(QColor(colors['tag']))
        tag_fmt.setFontWeight(QFont.Weight.Bold)
        
        yaml_key_fmt = QTextCharFormat()
        yaml_key_fmt.setForeground(QColor(colors['yaml_key']))
        
        html_tag_fmt = QTextCharFormat()
        html_tag_fmt.setForeground(QColor(colors['html_tag']))
        html_tag_fmt.setFontFamily("Consolas")
        
        html_hex_fmt = QTextCharFormat()
        html_hex_fmt.setForeground(QColor(colors['html_hex']))
        html_hex_fmt.setFontWeight(QFont.Weight.Bold)
        
        footnote_fmt = QTextCharFormat()
        footnote_fmt.setForeground(QColor(colors['footnote']))
        
        wiki_fmt = QTextCharFormat()
        wiki_fmt.setForeground(QColor(colors['wiki']))
        
        details_fmt = QTextCharFormat()
        details_fmt.setForeground(QColor(colors['details']))
        
        inline_latex_fmt = QTextCharFormat()
        inline_latex_fmt.setForeground(QColor(colors['latex']))
        
        block_latex_fmt = QTextCharFormat()
        block_latex_fmt.setForeground(QColor(colors['latex']))
        
        timeline_fmt = QTextCharFormat()
        timeline_fmt.setForeground(QColor(colors['timeline']))
        
        # Форматы для маркеров по цветам
        marker_colors = {
            'к': '#ff0000',  # красный
            'с': '#0066cc',  # синий
            'з': '#00cc00',  # зелёный
            'р': '#ff69b4',  # розовый
            'ж': '#ffcc00',  # жёлтый
            'г': '#00ccff',  # голубой
            'б': '#808080',  # серый
        }
        marker_fmts = {}
        for letter, hex_color in marker_colors.items():
            fmt = QTextCharFormat()
            fmt.setBackground(QColor(hex_color))
            fmt.setForeground(QColor('#ffffff') if letter in 'кс' else QColor('#000000'))
            fmt.setFontWeight(QFont.Weight.Bold)
            marker_fmts[letter] = fmt
        
        # YAML блок
        yaml_fmt = QTextCharFormat()
        yaml_fmt.setForeground(QColor(colors['yaml_key']))
        yaml_fmt.setBackground(QColor(colors['yaml_bg']))
        yaml_pattern = re.compile(r"^---\s*\n.*?\n---\s*\n", re.DOTALL | re.MULTILINE)
        self.rules.insert(0, (yaml_pattern, yaml_fmt))

        # Правила (Regex)
        self.rules.append((re.compile(r"^#{1,6}\s.*"), header_fmt))
        self.rules.append((re.compile(r"(\*|_){2}.*?(\*|_){2}"), bold_fmt))
        self.rules.append((re.compile(r"(\*|_){1}.*?(\*|_){1}"), italic_fmt))
        self.rules.append((re.compile(r"`[^`]+`"), code_fmt))
        self.rules.append((re.compile(r"^```[\s\S]*?^```", re.MULTILINE), code_fmt))
        self.rules.append((re.compile(r"!\[.*?\]\(.*?\)"), image_fmt))
        self.rules.append((re.compile(r"\[.*?\]\(.*?\)"), link_fmt))
        self.rules.append((re.compile(r"^\s*[-*+]\s+"), list_fmt))
        self.rules.append((re.compile(r"^\s*\d+\.\s+"), list_fmt))
        self.rules.append((re.compile(r"^\s*-\s*\[.\]\s+"), list_fmt))
        self.rules.append((re.compile(r"^>.*"), quote_fmt))
        
        # Callouts
        for typ, color in colors['callouts'].items():
            callout_fmt = QTextCharFormat()
            callout_fmt.setForeground(QColor(color))
            self.rules.append((re.compile(rf"^>\s*\[!{typ}\]"), callout_fmt))
        
        self.rules.append((re.compile(r"\[\^.*?\]"), footnote_fmt))
        self.rules.append((re.compile(r"\[\[.*?\]\]"), wiki_fmt))
        self.rules.append((re.compile(r"<details>[\s\S]*?</details>", re.MULTILINE), details_fmt))
        self.rules.append((re.compile(r"\$.*?\$"), inline_latex_fmt))
        self.rules.append((re.compile(r"\$\$[\s\S]*?\$\$", re.MULTILINE), block_latex_fmt))
        self.rules.append((re.compile(r"^```timeline[\s\S]*?^```", re.MULTILINE), timeline_fmt))
        self.rules.append((re.compile(r"(?<=[\s^])#[a-zA-Z0-9_-]+"), tag_fmt))
        # Топ-уровень: key:
        self.rules.append((re.compile(r"^([a-z0-9_а-яёА-ЯЁ_-]+):"), yaml_key_fmt))
        # Вложенные ключи (с отступом): ␣␣key:
        yaml_subkey_fmt = QTextCharFormat()
        yaml_subkey_fmt.setForeground(QColor(colors['yaml_key']))
        yaml_subkey_fmt.setFontItalic(True)
        self.rules.append((re.compile(r"^\s+([a-z0-9_а-яёА-ЯЁ_-]+):"), yaml_subkey_fmt))
        # Булевые значения в YAML
        yaml_bool_true_fmt = QTextCharFormat()
        yaml_bool_true_fmt.setForeground(QColor('#4ec94e'))
        yaml_bool_true_fmt.setFontWeight(QFont.Weight.Bold)
        yaml_bool_false_fmt = QTextCharFormat()
        yaml_bool_false_fmt.setForeground(QColor('#e06c75'))
        yaml_bool_false_fmt.setFontWeight(QFont.Weight.Bold)
        self.rules.append((re.compile(r"(?<=:\s)\btrue\b"),  yaml_bool_true_fmt))
        self.rules.append((re.compile(r"(?<=:\s)\bfalse\b"), yaml_bool_false_fmt))
        # Числа в YAML: key: 42 или key: 3.14
        yaml_num_fmt = QTextCharFormat()
        yaml_num_fmt.setForeground(QColor('#b5cea8'))
        self.rules.append((re.compile(r"(?<=:\s)-?\d+(?:\.\d+)?(?=\s*$)"), yaml_num_fmt))
        # Null / none / unknown
        yaml_null_fmt = QTextCharFormat()
        yaml_null_fmt.setForeground(QColor('#888888'))
        yaml_null_fmt.setFontItalic(True)
        self.rules.append((re.compile(r"(?<=:\s)(?:null|none|unknown|~)\b", re.IGNORECASE), yaml_null_fmt))
        self.rules.append((re.compile(r'<span style="color:\s*#[0-9a-fA-F]{6}">'), html_tag_fmt))
        self.rules.append((re.compile(r'</span>'), html_tag_fmt))
        self.rules.append((re.compile(r'#[0-9a-fA-F]{6}'), html_hex_fmt))
        
        # Правила для маркеров ==текст==[ц]
        for letter, fmt in marker_fmts.items():
            # Например: ==важный текст==[к] (красный)
            pattern = re.compile(rf"==[^=]+?==\[{re.escape(letter)}\]")
            self.rules.append((pattern, fmt))

    def highlightBlock(self, text):
        for pattern, fmt in self.rules:
            for match in pattern.finditer(text):
                self.setFormat(match.start(), match.end() - match.start(), fmt)

# ── Номера строк / Line numbers ──
class LineNumberArea(QWidget):
    def __init__(self, editor):
        super().__init__(editor)
        self.editor = editor

    def sizeHint(self):
        return QSize(self.editor.line_number_area_width(), 0)

    def paintEvent(self, event):
        self.editor.lineNumberAreaPaintEvent(event)

# ── Улучшенный редактор кода / Enhanced code editor ──
class CodeEditor(QPlainTextEdit):
    def __init__(self, parent=None, theme='dark'):
        super().__init__(parent)
        self.current_theme = theme  # Сохраняем текущую тему
        self.highlight_current_line()
        self.line_number_area = LineNumberArea(self)

        # ── Режим писателя / Writer mode ──
        self.writer_mode = False
        self.writer_canvas_width = 800  # ширина полотна в пикселях

        # ── Эффект пишущей машинки / Typewriter effect ──
        self.typewriter_mode = False    # вертикальное центрирование строки
        self.typewriter_sound = False   # звуковой щелчок

        # ── Индикатор изменений строк (как в VS Code / Notepad++ / Kate) ──────
        # Множество номеров блоков (0-based): строки, изменённые с момента сохранения
        self._modified_blocks: set[int] = set()
        # Строки, которые были изменены и потом сохранены (зелёный индикатор)
        self._saved_blocks: set[int] = set()
        # Флаг включения/выключения индикаторов изменений
        self._change_indicators_enabled: bool = True
        # Флаг подавления трекинга во время форматных изменений (не текстовых)
        self._suppress_change_tracking: bool = False

        # Сигналы
        self.blockCountChanged.connect(self.update_line_number_area_width)
        self.updateRequest.connect(self.update_line_number_area)
        self.cursorPositionChanged.connect(self.handle_cursor_changed)
        self.document().contentsChange.connect(self._on_contents_change)

        self.update_line_number_area_width(0)
        
        # Настройки
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth) 
        self.setTabStopDistance(self.fontMetrics().horizontalAdvance(' ') * 4)
        
    def apply_theme_palette(self, theme_name):
        pal = self.palette()
        
        if theme_name == 'chaos_ultra':
            # Абсолютно случайные цвета фона, текста и выделения
            bg_color   = QColor("#{:06x}".format(_random.randint(0, 0xFFFFFF)))
            text_color = QColor("#{:06x}".format(_random.randint(0, 0xFFFFFF)))
            sel_color  = QColor("#{:06x}".format(_random.randint(0, 0xFFFFFF)))
        elif "dark" in theme_name or "black" in theme_name or "nordic" in theme_name:
            bg_color = QColor("#1e1e1e")
            text_color = QColor("#d4d4d4")
            sel_color = QColor(SELECTION_COLORS.get(theme_name, "#2d2d30"))
        else:
            bg_color = QColor("#ffffff")
            text_color = QColor("#000000")
            sel_color = QColor(SELECTION_COLORS.get(theme_name, "#e8e8e8"))
            
        pal.setColor(QPalette.ColorRole.Base, bg_color)
        pal.setColor(QPalette.ColorRole.Text, text_color)
        pal.setColor(QPalette.ColorRole.Highlight, sel_color)
        self.setPalette(pal)

    def set_theme(self, theme):
        self.current_theme = theme
        # Для chaos_ultra перекрашиваем палитру редактора случайными цветами
        self.apply_theme_palette(theme)
        # Обязательно вызываем перерисовку выделения
        self.highlight_current_line()
        # Принудительно обновляем область номеров строк
        self.update_line_number_area_width(0)
        self.line_number_area.update()

    # ── Индикатор изменений строк ─────────────────────────────────────────────

    def _on_contents_change(self, position: int, chars_removed: int, chars_added: int):
        """Отслеживает изменённые блоки документа и помечает их оранжевым."""
        # Игнорируем форматные изменения (например, setFrameFormat в typewriter-режиме)
        if self._suppress_change_tracking:
            return
        doc = self.document()
        # Определяем диапазон затронутых блоков
        block_start = doc.findBlock(position)
        block_end   = doc.findBlock(max(0, position + max(chars_added, chars_removed) - 1))
        if not block_start.isValid():
            return
        n = block_start.blockNumber()
        n_end = block_end.blockNumber() if block_end.isValid() else n
        for bn in range(n, n_end + 1):
            self._modified_blocks.add(bn)
            # Убираем из «сохранённых» если снова отредактировали
            self._saved_blocks.discard(bn)

    def mark_lines_saved(self):
        """
        Вызывается после сохранения файла.
        Переводит все оранжевые (изменённые) строки в зелёные (сохранённые).
        """
        self._saved_blocks.update(self._modified_blocks)
        self._modified_blocks.clear()
        self.line_number_area.update()

    def clear_change_indicators(self):
        """
        Сбрасывает все индикаторы (при загрузке файла или создании нового).
        """
        self._modified_blocks.clear()
        self._saved_blocks.clear()
        self.line_number_area.update()

    def clear_saved_indicators(self):
        """
        Сбрасывает только зелёные (сохранённые) индикаторы.
        Оранжевые (изменённые) остаются нетронутыми.
        Используется таймером авто-очистки.
        """
        self._saved_blocks.clear()
        self.line_number_area.update()

    def set_change_indicators_enabled(self, enabled: bool):
        """
        Включает или отключает отображение индикаторов изменений строк.
        При выключении полоска полностью скрывается и ширина нумерации уменьшается.
        """
        self._change_indicators_enabled = enabled
        self.update_line_number_area_width(0)
        self.line_number_area.update()

    def _change_indicator_colors(self) -> tuple[str, str]:
        """Возвращает (цвет_изменено, цвет_сохранено) для текущей темы."""
        return CHANGE_INDICATOR_COLORS.get(self.current_theme, _CHANGE_INDICATOR_DEFAULT)
        
    def showEvent(self, event):
        super().showEvent(event)

    def handle_cursor_changed(self):
        """Подсветка строки."""
        self.highlight_current_line()

    def resizeEvent(self, event):
        """При изменении размера перецентрируем"""
        super().resizeEvent(event)
        
        # Обновляем отступы для номеров строк
        cr = self.contentsRect()
        self.line_number_area.setGeometry(
            QRect(cr.left(), cr.top(), self.line_number_area_width(), cr.height())
        )
        
        if self.writer_mode:
            self._recalc_writer_margins()
        
        # Пересчитываем нижний отступ документа при изменении размера окна
        if self.typewriter_mode:
            self._update_typewriter_bottom_margin()


    # ── Логика номеров строк / Line numbers logic ──
    # Ширина полоски индикатора изменений (px)
    _INDICATOR_WIDTH = 4
    # Зазор между полоской и цифрами (px)
    _INDICATOR_GAP   = 3

    def line_number_area_width(self):
        digits = len(str(max(1, self.blockCount())))
        space = 30 + self.fontMetrics().horizontalAdvance('9') * digits
        # + полоска индикатора + зазор (только если индикаторы включены)
        if self._change_indicators_enabled:
            space += self._INDICATOR_WIDTH + self._INDICATOR_GAP
        return space

    # ── Режим писателя / Writer mode ──

    def set_writer_mode(self, enabled: bool, canvas_width: int = None):
        """Включить/выключить режим писателя с центрированием полотна"""
        self.writer_mode = enabled
        if canvas_width is not None:
            self.writer_canvas_width = canvas_width
        self._recalc_writer_margins()

    def set_writer_canvas_width(self, canvas_width: int):
        """Обновить только ширину полотна"""
        self.writer_canvas_width = canvas_width
        if self.writer_mode:
            self._recalc_writer_margins()

    # ── Эффект пишущей машинки ────────────────────────────────────────────
    def set_typewriter_mode(self, enabled: bool, sound: bool = None):
        """
        Включить/выключить режим пишущей машинки.
        enabled — вертикальное центрирование строки при наборе.
        sound   — звуковой щелчок при нажатии клавиши.
        """
        self.typewriter_mode = enabled
        if sound is not None:
            self.typewriter_sound = sound
        TypewriterSound.get().set_enabled(self.typewriter_sound)
        # Обновляем нижний отступ документа: включили — добавляем, выключили — убираем
        self._update_typewriter_bottom_margin()

    def set_word_wrap(self, enabled: bool):
        """
        Включить/выключить автоперенос строк.
        enabled=True  → WidgetWidth (текст переносится по ширине виджета)
        enabled=False → NoWrap     (горизонтальная прокрутка, строки не переносятся)
        """
        mode = (QPlainTextEdit.LineWrapMode.WidgetWidth
                if enabled
                else QPlainTextEdit.LineWrapMode.NoWrap)
        self.setLineWrapMode(mode)

    def _update_typewriter_bottom_margin(self):
        """Добавляет виртуальный отступ снизу документа размером в полэкрана.
        
        Без него скроллбар упирается в максимум раньше, чем успевает
        центрировать последние строки документа.
        """
        fmt = self.document().rootFrame().frameFormat()
        if self.typewriter_mode:
            margin = self.viewport().height() / 2
        else:
            margin = 0.0
        fmt.setBottomMargin(margin)
        # setFrameFormat вызывает contentsChange для всего документа —
        # это форматное изменение, а не редактирование текста.
        # Подавляем трекинг, чтобы индикаторы не появлялись на всех строках.
        self._suppress_change_tracking = True
        try:
            self.document().rootFrame().setFrameFormat(fmt)
        finally:
            self._suppress_change_tracking = False

    def _center_current_line(self):
        """Прокручивает viewport так, чтобы текущая строка была по центру.

        ВАЖНО: вертикальный scrollbar QPlainTextEdit работает в единицах СТРОК,
        а не пикселей. Поэтому пиксельную дельту нужно делить на высоту строки.
        """
        cursor_rect = self.cursorRect()          # координаты в px, viewport-space
        vp_h        = self.viewport().height()
        line_h      = max(1, cursor_rect.height())
        current_top = cursor_rect.top()          # px от верха viewport до строки
        desired_top = (vp_h - line_h) // 2      # px — хотим строку по центру
        delta_px    = current_top - desired_top  # насколько надо сдвинуть (в px)
        if abs(delta_px) < line_h // 2:          # уже близко к центру — не дёргаем
            return
        # Переводим пиксели в строки (единицы scrollbar)
        delta_lines = delta_px / line_h
        vbar = self.verticalScrollBar()
        vbar.setValue(round(vbar.value() + delta_lines))

    def ensureCursorVisible(self):
        super().ensureCursorVisible()

    def keyPressEvent(self, event):
        super().keyPressEvent(event)

    def mousePressEvent(self, event):
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        super().mouseReleaseEvent(event)

    def wheelEvent(self, event):
        super().wheelEvent(event)

    def insertPlainText(self, text):
        super().insertPlainText(text)

    def paste(self):
        super().paste()

    def _recalc_writer_margins(self):
        """Пересчитывает viewport-отступы с учётом режима писателя"""
        ln = self.line_number_area_width()
        if not self.writer_mode:
            self.setViewportMargins(ln, 0, 0, 0)
            return

        w = self.width()
        # Сколько места доступно под текст после области номеров строк
        available = w - ln
        canvas = min(self.writer_canvas_width, available)
        # Симметричные отступы слева и справа от полотна
        side = max(0, (available - canvas) // 2)
        self.setViewportMargins(ln + side, 0, side, 0)

    def update_line_number_area_width(self, _):
        # Обновляем геометрию панели номеров строк (ширина зависит от шрифта)
        cr = self.contentsRect()
        self.line_number_area.setGeometry(
            QRect(cr.left(), cr.top(), self.line_number_area_width(), cr.height())
        )
        self._recalc_writer_margins()

    def update_line_number_area(self, rect, dy):
        if dy:
            self.line_number_area.scroll(0, dy)
        else:
            self.line_number_area.update(0, rect.y(), self.line_number_area.width(), rect.height())
        if rect.contains(self.viewport().rect()):
            self.update_line_number_area_width(0)

    # ── Визуал и стиль / Visuals and styling ──
    def highlight_current_line(self, color_str=None):
        if self.isReadOnly(): return
        
        # Безопасное получение цвета
        theme_key = self.current_theme
        if theme_key not in SELECTION_COLORS:
            theme_key = 'light' # Резервный вариант
            
        color_hex = color_str or SELECTION_COLORS.get(theme_key, "#2d2d30")
        
        selection = QTextEdit.ExtraSelection()
        selection.format.setBackground(QColor(color_hex))
        selection.format.setProperty(QTextFormat.Property.FullWidthSelection, True)
        selection.cursor = self.textCursor()
        selection.cursor.clearSelection()
        self.setExtraSelections([selection])

    def lineNumberAreaPaintEvent(self, event):
        """Отрисовка номеров строк + полоска индикатора изменений с учетом темы"""
        painter = QPainter(self.line_number_area)
        painter.fillRect(event.rect(), self.palette().color(QPalette.ColorRole.Window))

        # Используем шрифт редактора — цифры масштабируются вместе с текстом
        painter.setFont(self.font())

        block = self.firstVisibleBlock()
        block_number = block.blockNumber()
        top = self.blockBoundingGeometry(block).translated(self.contentOffset()).top()
        bottom = top + self.blockBoundingRect(block).height()

        # Цвет номеров строк зависит от темы
        is_dark = self.palette().color(QPalette.ColorRole.Base).lightness() < 128
        number_color = QColor("#858585" if is_dark else "#6e7781")

        line_height = self.fontMetrics().height()

        # Цвета индикатора изменений для текущей темы
        modified_color_str, saved_color_str = self._change_indicator_colors()
        modified_color = QColor(modified_color_str)
        saved_color    = QColor(saved_color_str)

        # Ширина полоски и её позиция (крайний левый край)
        ind_w = self._INDICATOR_WIDTH if self._change_indicators_enabled else 0

        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                number = str(block_number + 1)
                painter.setPen(number_color)
                # Рисуем номер строки (сдвигаем вправо на ширину полоски + зазор)
                gap = (self._INDICATOR_GAP if self._change_indicators_enabled else 0)
                painter.drawText(
                    ind_w + gap, int(top),
                    self.line_number_area.width() - ind_w - gap - 5,
                    line_height,
                    Qt.AlignmentFlag.AlignRight, number
                )

                # ── Полоска индикатора изменений ──
                if self._change_indicators_enabled:
                    if block_number in self._modified_blocks:
                        painter.fillRect(0, int(top), ind_w, line_height, modified_color)
                    elif block_number in self._saved_blocks:
                        painter.fillRect(0, int(top), ind_w, line_height, saved_color)

            block = block.next()
            top = bottom
            bottom = top + self.blockBoundingRect(block).height()
            block_number += 1

    # ── Основная обработка клавиш / Key event handling ──
    def keyPressEvent(self, event: QKeyEvent):
        cursor = self.textCursor()
        char_input = event.text()
        key = event.key()
        
        pairs = {
            '(': ')', '[': ']', '{': '}', 
            '"': '"', "'": "'", 
            '`': '`', '*': '*'
        }
        
        # ── Проверка контекста / Context check ──
        next_char = self.get_char_at_cursor()

        # ── Обработка Enter (умные списки) / Smart lists ──
        if key == Qt.Key.Key_Return or key == Qt.Key.Key_Enter:
            line_text = cursor.block().text().strip()
            
            # 1. Маркированный список (- , * , + )
            bullet_match = re.match(r'^([\-\*\+]\s)(.*)', line_text)
            # 2. Нумерованный список (1. , 1) )
            digit_match = re.match(r'^(\d+)([\.\)])\s(.*)', line_text)
            # 3. Чек-листы (- [ ] , - [x])
            todo_match = re.match(r'^([\-\*\+]\s\[[ xX]\]\s)(.*)', line_text)

            cursor.beginEditBlock()
            
            # Логика: если строка пустая (только префикс), то при Enter удаляем префикс (выход из списка)
            if todo_match and not todo_match.group(2):
                cursor.select(QTextCursor.SelectionType.BlockUnderCursor)
                cursor.removeSelectedText()
                cursor.insertBlock()
            elif bullet_match and not bullet_match.group(2):
                cursor.select(QTextCursor.SelectionType.BlockUnderCursor)
                cursor.removeSelectedText()
                cursor.insertBlock()
            elif digit_match and not digit_match.group(3):
                cursor.select(QTextCursor.SelectionType.BlockUnderCursor)
                cursor.removeSelectedText()
                cursor.insertBlock()
            
            # Если строка заполнена, продолжаем список
            elif todo_match:
                prefix = todo_match.group(1).replace('x', ' ').replace('X', ' ')
                cursor.insertBlock()
                cursor.insertText(prefix)
            elif bullet_match:
                cursor.insertBlock()
                cursor.insertText(bullet_match.group(1))
            elif digit_match:
                num = int(digit_match.group(1))
                separator = digit_match.group(2)
                cursor.insertBlock()
                cursor.insertText(f"{num + 1}{separator} ")
            else:
                cursor.insertBlock()
            
            cursor.endEditBlock()
            self.ensureCursorVisible()
            self._apply_typewriter_effect(event)
            return

        # --- ОБРАБОТКА ВЫДЕЛЕНИЯ (WRAPPING) ---
        if char_input in pairs and cursor.hasSelection():
            char_start = char_input
            char_end = pairs[char_start]
            selected_text = cursor.selectedText()
            
            cursor.beginEditBlock()
            cursor.insertText(f"{char_start}{selected_text}{char_end}")
            new_cursor = self.textCursor()
            new_cursor.setPosition(cursor.selectionStart() + len(char_start))
            new_cursor.setPosition(new_cursor.position() + len(selected_text), QTextCursor.MoveMode.KeepAnchor)
            self.setTextCursor(new_cursor)
            cursor.endEditBlock()
            return

        # --- 1. УМНОЕ УДАЛЕНИЕ ПАРОЙ (BACKSPACE) ---
        if key == Qt.Key.Key_Backspace and not cursor.hasSelection():
            pos = cursor.position()
            if pos > 0 and not cursor.atEnd():
                cursor.movePosition(QTextCursor.MoveOperation.Left, QTextCursor.MoveMode.KeepAnchor)
                char_before = cursor.selectedText()
                cursor.setPosition(pos)
                cursor.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.KeepAnchor)
                char_after = cursor.selectedText()
                cursor.setPosition(pos)

                if char_before in pairs and pairs[char_before] == char_after:
                    cursor.beginEditBlock()
                    cursor.deleteChar()
                    cursor.deletePreviousChar()
                    cursor.endEditBlock()
                    return

        # --- 2. УМНЫЙ ПРОПУСК ЗАКРЫВАЮЩЕГО СИМВОЛА ---
        if char_input in pairs.values() and next_char == char_input:
            cursor.movePosition(QTextCursor.MoveOperation.Right)
            self.setTextCursor(cursor)
            return

        # ── 3. Автозакрытие с проверкой правой стороны / Auto-close with right side check ──
        if char_input in pairs:
            if next_char and (next_char.isalnum() or next_char in "([{*`'\""):
                # Сначала обрабатываем событие стандартным способом
                super().keyPressEvent(event)
                return

            if char_input == '*' and self.get_char_before_cursor() == '*':
                cursor.insertText("**")
                cursor.movePosition(QTextCursor.MoveOperation.Left, QTextCursor.MoveMode.MoveAnchor, 1)
                self.setTextCursor(cursor)
                return

            cursor.insertText(char_input + pairs[char_input])
            cursor.movePosition(QTextCursor.MoveOperation.Left)
            self.setTextCursor(cursor)
            return

        # --- 4. ОБРАБОТКА ТАБА ---
        if key == Qt.Key.Key_Tab:
            if cursor.hasSelection(): 
                self.indent_selection(False)
            else: 
                self.insertPlainText("    ")
            self._apply_typewriter_effect(event)
            return

        # ── 5. Обработка Back-Tab / Back-Tab (Shift+Tab) handling ──
        if key == Qt.Key.Key_Backtab:
            self.indent_selection(True)
            self._apply_typewriter_effect(event)
            return

        super().keyPressEvent(event)
        self._apply_typewriter_effect(event)

    def _apply_typewriter_effect(self, event: QKeyEvent):
        """Вызывается после каждого нажатия клавиши — звук + вертикальное центрирование."""
        key = event.key()
        # Игнорируем чисто навигационные и управляющие клавиши
        nav_keys = {
            Qt.Key.Key_Up, Qt.Key.Key_Down, Qt.Key.Key_Left, Qt.Key.Key_Right,
            Qt.Key.Key_Home, Qt.Key.Key_End, Qt.Key.Key_PageUp, Qt.Key.Key_PageDown,
            Qt.Key.Key_Shift, Qt.Key.Key_Control, Qt.Key.Key_Alt, Qt.Key.Key_Meta,
            Qt.Key.Key_CapsLock, Qt.Key.Key_NumLock, Qt.Key.Key_ScrollLock,
            Qt.Key.Key_Escape,
        }
        if key in nav_keys:
            return

        # ── Звук ─────────────────────────────────────────────────────
        if self.typewriter_sound:
            TypewriterSound.get().play()

        # ── Вертикальное центрирование ───────────────────────────────
        if self.typewriter_mode:
            QTimer.singleShot(0, self._center_current_line)

    def mousePressEvent(self, event):
        """Обработка кликов мыши"""
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        """Обработка отпускания мыши"""
        super().mouseReleaseEvent(event)

    def get_char_at_cursor(self):
        cursor = self.textCursor()
        if cursor.atEnd(): return ""
        cursor.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.KeepAnchor)
        return cursor.selectedText()

    def get_char_before_cursor(self):
        cursor = self.textCursor()
        if cursor.atStart(): return ""
        cursor.movePosition(QTextCursor.MoveOperation.Left, QTextCursor.MoveMode.KeepAnchor)
        return cursor.selectedText()

    # ── Вспомогательные методы / Helper methods ──
    def get_char_at_cursor(self):
        cursor = self.textCursor()
        if cursor.atEnd(): return ""
        cursor.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.KeepAnchor)
        return cursor.selectedText()

    def get_char_before_cursor(self):
        cursor = self.textCursor()
        if cursor.atStart(): return ""
        cursor.movePosition(QTextCursor.MoveOperation.Left, QTextCursor.MoveMode.KeepAnchor)
        return cursor.selectedText()

    def get_char_at_cursor(self):
        cursor = self.textCursor()
        if cursor.atEnd(): return ""
        cursor.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.KeepAnchor)
        return cursor.selectedText()
    
    def indent_selection(self, reverse=False):
        cursor = self.textCursor()
        start = cursor.selectionStart()
        end = cursor.selectionEnd()
        
        cursor.setPosition(start)
        start_block = cursor.blockNumber()
        cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
        end_block = cursor.blockNumber()
        
        cursor.beginEditBlock()
        for i in range(start_block, end_block + 1):
            cursor.setPosition(self.document().findBlockByNumber(i).position())
            if not reverse:
                cursor.insertText("    ")
            else:
                line_text = cursor.block().text()
                if line_text.startswith("    "):
                    cursor.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.KeepAnchor, 4)
                    cursor.removeSelectedText()
                elif line_text.startswith("\t"):
                    cursor.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.KeepAnchor, 1)
                    cursor.removeSelectedText()
        cursor.endEditBlock()
        
    def insert_smart_yaml(self, file_path=""):
        dialog = YamlConstructorDialog(file_path, self)
        if dialog.exec():
            new_yaml = dialog.get_yaml_data()
            full_text = self.toPlainText()
            
            # Регулярное выражение ищет блок в самом начале файла
            # ^---[\s\S]*?---
            yaml_pattern = re.compile(r'^---\s*\n.*?\n---\s*\n', re.DOTALL)
            
            if yaml_pattern.match(full_text):
                reply = QMessageBox.question(
                    self, "Внимание", 
                    "В документе уже найден YAML-блок. Заменить его?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                )
                
                if reply == QMessageBox.StandardButton.Yes:
                    updated_text = yaml_pattern.sub(new_yaml, full_text)
                    self.setPlainText(updated_text)
            else:
                # Если блока нет, вставляем в начало
                cursor = self.textCursor()
                cursor.movePosition(QTextCursor.MoveOperation.Start)
                cursor.insertText(new_yaml + "\n")

    def insert_html(self, theme: str = "dark"):
        """
        Открывает HtmlEditorDialog (HTML-конструктор).
        При нажатии OK вставляет HTML в позицию курсора.

        Вызывается обработчиком действия 'insert_html' из Panel.action_triggered.
        Пример подключения в главном окне::

            def handle_action(self, action, args=None):
                ...
                elif action == "insert_html":
                    tab = self.tabs.currentWidget()
                    if tab:
                        tab.editor.insert_html(
                            theme=self.settings.get('theme', 'dark')
                        )
        """
        if not HTML_EDITOR_AVAILABLE:
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.warning(
                self, "HTML-редактор",
                "Модуль html_editor.py не найден.\n"
                "Убедитесь, что файл находится рядом с advanced_editor.py."
            )
            return

        dlg = HtmlEditorDialog(
            parent=self.window(),
            initial_html="",
            theme=theme,
        )
        if dlg.exec() == QDialog.DialogCode.Accepted:
            html = dlg.get_html()          # «Как есть»
            cursor = self.textCursor()
            cursor.insertText(html)
            self.setFocus()
        
class CustomEntry(QWidget):
    """Вспомогательный виджет для одной строки 'Ключ: Значение'"""
    def __init__(self, on_change_callback, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)

        self.key_edit = QLineEdit()
        self.key_edit.setPlaceholderText("Ключ")
        self.key_edit.textChanged.connect(on_change_callback)

        self.val_edit = QLineEdit()
        self.val_edit.setPlaceholderText("Значение")
        self.val_edit.textChanged.connect(on_change_callback)

        self.btn_del = QPushButton("✕")
        self.btn_del.setFixedSize(24, 24)
        self.btn_del.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_del.setStyleSheet("color: #cc0000; font-weight: bold; border: none;")
        
        layout.addWidget(self.key_edit)
        layout.addWidget(QLabel(":"))
        layout.addWidget(self.val_edit)
        layout.addWidget(self.btn_del)

class YamlConstructorDialog(QDialog):
    def __init__(self, file_path, parent=None):
        super().__init__(parent)
        self.file_path = file_path
        self.custom_entries = []
        self.setWindowTitle("Конструктор YAML Front Matter")
        self.resize(850, 550)
        self.setup_ui()
        self.update_preview()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # ── Левая панель / Left panel ──
        settings_container = QWidget()
        settings_layout = QVBoxLayout(settings_container)
        settings_layout.setContentsMargins(0, 0, 0, 0)

        # 1. Группа "Файл"
        file_group = QGroupBox("Файл")
        file_lay = QFormLayout(file_group)
        self.cb_name_mode = QComboBox()
        self.cb_name_mode.addItems(["Не добавлять", "Только имя", "Имя + расширение", "Расширение"])
        self.check_dir = QCheckBox("Путь к файлу")
        self.check_size = QCheckBox("Размер файла")
        
        file_lay.addRow("Название:", self.cb_name_mode)
        file_lay.addRow(self.check_dir)
        file_lay.addRow(self.check_size)
        settings_layout.addWidget(file_group)

        # 2. Группа "Автор"
        author_group = QGroupBox("Авторство")
        author_lay = QFormLayout(author_group)
        self.line_author = QLineEdit()
        self.line_author.setPlaceholderText(f"Напр: {getpass.getuser()}") 
        author_lay.addRow("Автор:", self.line_author)
        settings_layout.addWidget(author_group)

        # 3. Метаданные
        meta_group = QGroupBox("Метаданные")
        meta_lay = QFormLayout(meta_group)
        self.cb_time_mode = QComboBox()
        self.cb_time_mode.addItems(["Дата + Время", "Дата", "Время", "Нет"])
        self.cb_status = QComboBox()
        self.cb_status.addItems(["активно", "остановлено", "завершено"])
        self.line_tags = QLineEdit()
        self.line_tags.setPlaceholderText("теги через запятую")
        
        meta_lay.addRow("Время:", self.cb_time_mode)
        meta_lay.addRow("Статус:", self.cb_status)
        meta_lay.addRow("Теги:", self.line_tags)
        settings_layout.addWidget(meta_group)

        # 4. Произвольные поля
        custom_group = QGroupBox("Произвольные поля")
        custom_vbox = QVBoxLayout(custom_group)
        
        btn_add_custom = QPushButton("+ Добавить поле")
        btn_add_custom.clicked.connect(self.add_custom_field)
        custom_vbox.addWidget(btn_add_custom)
        
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_content = QWidget()
        self.scroll_layout = QVBoxLayout(self.scroll_content)
        self.scroll_layout.addStretch() 
        self.scroll_area.setWidget(self.scroll_content)
        
        custom_vbox.addWidget(self.scroll_area)
        settings_layout.addWidget(custom_group)

        splitter.addWidget(settings_container)

        # ── Правая панель в просмотр / Right preview panel ──
        preview_container = QWidget()
        preview_vbox = QVBoxLayout(preview_container)
        preview_vbox.addWidget(QLabel("<b>Предпросмотр:</b>"))
        self.preview_area = QPlainTextEdit()
        self.preview_area.setReadOnly(True)
        self.preview_area.setStyleSheet("""
            QPlainTextEdit {
                font-family: 'Consolas', 'Monospace';
                font-size: 13px;
                background-color: #2b2b2b;
                color: #a9b7c6;
                border-radius: 4px;
            }
        """)
        preview_vbox.addWidget(self.preview_area)
        splitter.addWidget(preview_container)

        splitter.setSizes([400, 450])
        main_layout.addWidget(splitter)

        # Кнопки
        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        main_layout.addWidget(btns)

        # Сигналы
        self.cb_name_mode.currentIndexChanged.connect(self.update_preview)
        self.cb_time_mode.currentIndexChanged.connect(self.update_preview)
        self.cb_status.currentIndexChanged.connect(self.update_preview)
        self.check_dir.toggled.connect(self.update_preview)
        self.check_size.toggled.connect(self.update_preview)
        self.line_tags.textChanged.connect(self.update_preview)
        self.line_author.textChanged.connect(self.update_preview)

    def add_custom_field(self):
        entry = CustomEntry(on_change_callback=self.update_preview)
        entry.btn_del.clicked.connect(lambda: self.remove_custom_field(entry))
        self.scroll_layout.insertWidget(self.scroll_layout.count() - 1, entry)
        self.custom_entries.append(entry)
        self.update_preview()

    def remove_custom_field(self, entry):
        if entry in self.custom_entries:
            self.custom_entries.remove(entry)
            entry.deleteLater()
            # Обновляем после удаления
            from PyQt6.QtCore import QTimer
            QTimer.singleShot(10, self.update_preview)

    def generate_yaml_string(self):
        data = ["---"]
        filename = os.path.basename(self.file_path) if self.file_path else "Untitled"

        # Блок файла
        m = self.cb_name_mode.currentText()
        if m == "Только имя": data.append(f"title: {os.path.splitext(filename)[0]}")
        elif m == "Имя + расширение": data.append(f"file: {filename}")
        elif m == "Расширение": data.append(f"ext: {os.path.splitext(filename)[1].lstrip('.')}")

        if self.check_dir.isChecked():
            path = os.path.dirname(self.file_path) if self.file_path else "Memory"
            data.append(f"path: \"{path.replace('\\', '/')}\"")
        if self.check_size.isChecked() and self.file_path and os.path.exists(self.file_path):
            size = os.path.getsize(self.file_path) / 1024
            data.append(f"size: {size:.2f} KB")

        author = self.line_author.text().strip()
        if author:
            data.append(f"author: {author}")

        # Блок времени
        now = datetime.now()
        tm = self.cb_time_mode.currentText()
        if tm == "Дата + Время": data.append(f"created: {now.strftime('%Y-%m-%d %H:%M')}")
        elif tm == "Дата": data.append(f"date: {now.strftime('%Y-%m-%d')}")
        elif tm == "Время": data.append(f"time: {now.strftime('%H:%M')}")

        # Мета
        data.append(f"status: {self.cb_status.currentText()}")
        tags = [t.strip() for t in self.line_tags.text().split(',') if t.strip()]
        if tags: data.append(f"tags: [{', '.join(tags)}]")

        # Произвольные поля
        for entry in self.custom_entries:
            key = entry.key_edit.text().strip()
            val = entry.val_edit.text().strip()
            if key:
                data.append(f"{key}: {val}")

        data.append("---")
        return "\n".join(data)

    def update_preview(self):
        self.preview_area.setPlainText(self.generate_yaml_string())

    def get_yaml_data(self):
        return self.preview_area.toPlainText()


class SearchDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Поиск и замена")
        self.setModal(False)
        layout = QVBoxLayout()
        
        search_layout = QHBoxLayout()
        search_layout.addWidget(QLabel("Найти:"))
        self.search_input = QLineEdit()
        search_layout.addWidget(self.search_input)
        layout.addLayout(search_layout)
        
        replace_layout = QHBoxLayout()
        replace_layout.addWidget(QLabel("Заменить:"))
        self.replace_input = QLineEdit()
        replace_layout.addWidget(self.replace_input)
        layout.addLayout(replace_layout)
        
        self.case_sensitive = QCheckBox("Учитывать регистр")
        layout.addWidget(self.case_sensitive)
        
        btn_layout = QHBoxLayout()
        find_btn = QPushButton("Найти")
        find_btn.clicked.connect(self.find_next)
        find_all_btn = QPushButton("Найти все")
        find_all_btn.clicked.connect(self.find_all)
        replace_btn = QPushButton("Заменить")
        replace_btn.clicked.connect(self.replace_current)
        replace_all_btn = QPushButton("Заменить все")
        replace_all_btn.clicked.connect(self.replace_all)
        
        btn_layout.addWidget(find_btn)
        btn_layout.addWidget(find_all_btn)
        btn_layout.addWidget(replace_btn)
        btn_layout.addWidget(replace_all_btn)
        layout.addLayout(btn_layout)
        self.setLayout(layout)
        
    def find_next(self):
        self.parent().find_text(self.search_input.text(), self.case_sensitive.isChecked())
    
    def replace_current(self):
        self.parent().replace_text(self.replace_input.text())

    def find_all(self):
        text = self.search_input.text()
        if not text: return
        tab = self.parent().tabs.currentWidget()
        if not tab: return
        content = tab.get_text()
        flags = re.IGNORECASE if not self.case_sensitive.isChecked() else 0
        matches = list(re.finditer(re.escape(text), content, flags))
        if matches:
            QMessageBox.information(self, "Найдено", f"Найдено {len(matches)} совпадений.")
        else:
            QMessageBox.information(self, "Не найдено", "Совпадений не найдено.")

    def replace_all(self):
        text = self.search_input.text()
        replace = self.replace_input.text()
        if not text: return
        tab = self.parent().tabs.currentWidget()
        if not tab: return
        content = tab.get_text()
        flags = re.IGNORECASE if not self.case_sensitive.isChecked() else 0
        new_content, count = re.subn(re.escape(text), replace, content, flags=flags)
        if count:
            tab.set_text(new_content)
            QMessageBox.information(self, "Заменено", f"Заменено {count} совпадений.")
        else:
            QMessageBox.information(self, "Не найдено", "Совпадений не найдено.")

class DiagramEditorDialog(QDialog):
    def __init__(self, parent=None, initial_code=""):
        super().__init__(parent)
        self.setWindowTitle("Редактор диаграмм")
        self.setModal(True)
        self.resize(800, 600)
        
        layout = QVBoxLayout()
        
        # Заголовок с кнопкой справки
        header_layout = QHBoxLayout()
        header_layout.addWidget(QLabel("Mermaid код:"))
        header_layout.addStretch()
        help_btn = QPushButton("❓ Справка")
        help_btn.setMaximumWidth(100)
        help_btn.clicked.connect(self.show_help)
        header_layout.addWidget(help_btn)
        layout.addLayout(header_layout)

        # ── Тулбар вставки компонентов / Component insertion toolbar ──
        toolbar = QHBoxLayout()
        toolbar.setSpacing(4)

        # Типы диаграмм
        diagram_types = [
            ("Граф ↓",     "graph TD\n    A --> B\n    B --> C\n"),
            ("Граф →",     "flowchart LR\n    A --> B --> C\n"),
            ("Sequence",   "sequenceDiagram\n    Alice->>Bob: Привет!\n    Bob-->>Alice: Привет!\n"),
            ("Class",      "classDiagram\n    class Animal {\n        +String name\n        +move()\n    }\n"),
            ("ER",         "erDiagram\n    CUSTOMER ||--o{ ORDER : places\n    ORDER ||--|{ LINE-ITEM : contains\n"),
            ("Gantt",      "gantt\n    title Мой план\n    dateFormat  YYYY-MM-DD\n    section Фаза 1\n    Задача 1 :a1, 2024-01-01, 7d\n"),
            ("Pie",        'pie title Распределение\n    "Блок A" : 40\n    "Блок B" : 35\n    "Блок C" : 25\n'),
            ("Mindmap",    "mindmap\n  root((Идея))\n    Ветка 1\n      Подветка\n    Ветка 2\n"),
        ]
        lbl = QLabel("Тип:")
        lbl.setStyleSheet("font-weight: bold; margin-right: 2px;")
        toolbar.addWidget(lbl)
        for label, snippet in diagram_types:
            btn = QPushButton(label)
            btn.setFixedHeight(24)
            btn.setStyleSheet("padding: 0 6px; font-size: 11px;")
            btn.clicked.connect(lambda checked, s=snippet: self._replace_content(s))
            toolbar.addWidget(btn)

        toolbar.addWidget(self._vline())

        # Элементы-вставки
        snippets = [
            ("-->",    " --> "),
            ("- ->",   " -->> "),
            ("---|",   "\n    |Да| "),
            ("%%",     "\n    %% комментарий"),
            ("subgraph", "\nsubgraph Название\n    A --> B\nend\n"),
            ("style",  "\n    style A fill:#f9f,stroke:#333\n"),
        ]
        lbl2 = QLabel("Вставить:")
        lbl2.setStyleSheet("font-weight: bold; margin-right: 2px;")
        toolbar.addWidget(lbl2)
        for label, snippet in snippets:
            btn = QPushButton(label)
            btn.setFixedHeight(24)
            btn.setStyleSheet("padding: 0 6px; font-size: 11px;")
            btn.clicked.connect(lambda checked, s=snippet: self._insert_at_cursor(s))
            toolbar.addWidget(btn)

        toolbar.addStretch()
        layout.addLayout(toolbar)
        
        self.code_edit = QTextEdit()
        self.code_edit.setPlainText(initial_code or "graph TD;\n    A-->B;")
        self.code_edit.textChanged.connect(self.update_preview)
        layout.addWidget(self.code_edit)
        
        self.preview = QWebEngineView()
        layout.addWidget(QLabel("Превью:"))
        layout.addWidget(self.preview)
        
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
        
        self.setLayout(layout)
        self.update_preview()
    
    def show_help(self):
        """Показать справку по Mermaid"""
        help_dialog = QDialog(self)
        help_dialog.setWindowTitle("Справка по Mermaid")
        help_dialog.resize(1000, 800)
        help_dialog.setModal(True)
        
        layout = QVBoxLayout()
        browser = QTextBrowser()
        browser.setHtml(MERMAID_HELP_HTML)
        browser.setOpenExternalLinks(True)
        layout.addWidget(browser)
        
        close_btn = QPushButton("Закрыть")
        close_btn.clicked.connect(help_dialog.close)
        layout.addWidget(close_btn)
        
        help_dialog.setLayout(layout)
        help_dialog.exec()
    
    def update_preview(self):
        code = self.code_edit.toPlainText()
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <script src="https://cdn.jsdelivr.net/npm/mermaid/dist/mermaid.min.js"></script>
        </head>
        <body>
            <div class="mermaid">{code}</div>
            <script>
                mermaid.initialize({{ startOnLoad: true, theme: 'default' }});
            </script>
        </body>
        </html>
        """
        self.preview.setHtml(html)
    
    def _vline(self):
        line = QFrame()
        line.setFrameShape(QFrame.Shape.VLine)
        line.setFrameShadow(QFrame.Shadow.Sunken)
        return line

    def _replace_content(self, text):
        self.code_edit.setPlainText(text)
        self.code_edit.setFocus()

    def _insert_at_cursor(self, text, cursor_back=0):
        cursor = self.code_edit.textCursor()
        cursor.insertText(text)
        if cursor_back > 0:
            cursor.setPosition(cursor.position() - cursor_back)
            self.code_edit.setTextCursor(cursor)
        self.code_edit.setFocus()

    def get_code(self):
        return self.code_edit.toPlainText()


class MathEditorDialog(QDialog):
    def __init__(self, parent=None, initial_formula=""):
        super().__init__(parent)
        self.setWindowTitle("Математический редактор")
        self.setModal(True)
        self.resize(800, 600)
        
        layout = QVBoxLayout()
        
        # Заголовок с кнопкой справки
        header_layout = QHBoxLayout()
        header_layout.addWidget(QLabel("LaTeX формула:"))
        header_layout.addStretch()
        help_btn = QPushButton("❓ Справка")
        help_btn.setMaximumWidth(100)
        help_btn.clicked.connect(self.show_help)
        header_layout.addWidget(help_btn)
        layout.addLayout(header_layout)

        # ── Тулбар вставки LaTeX компонентов / LaTeX insertion toolbar ──
        # Категории через QComboBox + кнопки, меняющиеся динамически / Categories via QComboBox + dynamic buttons
        self._latex_categories = {
            "Структура": [
                ("x/y",          r"\frac{}{}", 1),
                ("√",            r"\sqrt{}", 1),
                ("ⁿ√",           r"\sqrt[n]{}", 1),
                ("xⁿ",           r"^{}", 1),
                ("xₙ",           r"_{}", 1),
                ("(  )",         r"\left( \right)", 8),
                ("{  }",         r"\left\{ \right\}", 8),
                ("[  ]",         r"\left[ \right]", 8),
            ],
            "Греческие": [
                ("α", r"\alpha"), ("β", r"\beta"), ("γ", r"\gamma"),
                ("δ", r"\delta"), ("ε", r"\epsilon"), ("θ", r"\theta"),
                ("λ", r"\lambda"), ("μ", r"\mu"), ("π", r"\pi"),
                ("σ", r"\sigma"), ("φ", r"\phi"), ("ω", r"\omega"),
                ("Γ", r"\Gamma"), ("Δ", r"\Delta"), ("Σ", r"\Sigma"),
                ("Ω", r"\Omega"),
            ],
            "Операторы": [
                ("∫",   r"\int_{a}^{b} ", 0),
                ("∬",   r"\iint ", 0),
                ("∑",   r"\sum_{i=1}^{n} ", 0),
                ("∏",   r"\prod_{i=1}^{n} ", 0),
                ("lim", r"\lim_{x \to \infty} ", 0),
                ("∂",   r"\partial ", 0),
                ("∇",   r"\nabla ", 0),
                ("∞",   r"\infty", 0),
            ],
            "Стрелки": [
                ("→",  r"\to "), ("←",  r"\leftarrow "), ("⇒",  r"\Rightarrow "),
                ("⇔",  r"\Leftrightarrow "), ("↦",  r"\mapsto "), ("↑",  r"\uparrow "),
                ("↓",  r"\downarrow "), ("⟹",  r"\implies "),
            ],
            "Матрицы": [
                ("Matrix",   "\\begin{pmatrix}\na & b \\\\\nc & d\n\\end{pmatrix}", 0),
                ("bMatrix",  "\\begin{bmatrix}\na & b \\\\\nc & d\n\\end{bmatrix}", 0),
                ("Cases",    "\\begin{cases}\nx & \\text{если } x > 0 \\\\\n-x & \\text{иначе}\n\\end{cases}", 0),
                ("Align",    "\\begin{align}\na &= b + c \\\\\n  &= d + e\n\\end{align}", 0),
            ],
            "Логика": [
                ("∈",  r"\in "), ("∉",  r"\notin "), ("⊂",  r"\subset "),
                ("⊆",  r"\subseteq "), ("∪",  r"\cup "), ("∩",  r"\cap "),
                ("∀",  r"\forall "), ("∃",  r"\exists "), ("¬",  r"\neg "),
                ("∧",  r"\land "), ("∨",  r"\lor "),
            ],
        }

        toolbar_widget = QWidget()
        toolbar_v = QVBoxLayout(toolbar_widget)
        toolbar_v.setContentsMargins(0, 0, 0, 2)
        toolbar_v.setSpacing(3)

        # Строка 1: выбор категории
        row1 = QHBoxLayout()
        row1.setSpacing(4)
        lbl = QLabel("Категория:")
        lbl.setStyleSheet("font-weight: bold;")
        row1.addWidget(lbl)
        self._cat_combo = QComboBox()
        self._cat_combo.addItems(list(self._latex_categories.keys()))
        self._cat_combo.setFixedWidth(110)
        self._cat_combo.currentTextChanged.connect(self._update_latex_toolbar)
        row1.addWidget(self._cat_combo)
        row1.addStretch()
        toolbar_v.addLayout(row1)

        # Строка 2: кнопки текущей категории
        self._snippets_row = QHBoxLayout()
        self._snippets_row.setSpacing(3)
        toolbar_v.addLayout(self._snippets_row)

        layout.addWidget(toolbar_widget)

        self.formula_edit = QTextEdit()
        self.formula_edit.setPlainText(initial_formula or "2H_2O -> H_2 + O_2")
        self.formula_edit.textChanged.connect(self.update_preview)
        layout.addWidget(self.formula_edit)
        
        self.preview = QWebEngineView()
        layout.addWidget(QLabel("Превью:"))
        layout.addWidget(self.preview)
        
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
        
        self.setLayout(layout)
        self._update_latex_toolbar(self._cat_combo.currentText())
        self.update_preview()

    def _update_latex_toolbar(self, category):
        # Очищаем предыдущие кнопки
        while self._snippets_row.count():
            item = self._snippets_row.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        snippets = self._latex_categories.get(category, [])
        for item in snippets:
            label = item[0]
            snippet = item[1]
            cursor_back = item[2] if len(item) > 2 else 0

            btn = QPushButton(label)
            btn.setFixedHeight(24)
            btn.setStyleSheet("padding: 0 5px; font-size: 12px;")
            btn.clicked.connect(lambda checked, s=snippet, cb=cursor_back: self._insert_latex(s, cb))
            self._snippets_row.addWidget(btn)
        self._snippets_row.addStretch()

    def _insert_latex(self, text, cursor_back=0):
        cursor = self.formula_edit.textCursor()
        cursor.insertText(text)
        if cursor_back > 0:
            cursor.setPosition(cursor.position() - cursor_back)
            self.formula_edit.setTextCursor(cursor)
        self.formula_edit.setFocus()

    def show_help(self):
        """Показать справку по LaTeX"""
        help_dialog = QDialog(self)
        help_dialog.setWindowTitle("Справка по LaTeX")
        help_dialog.resize(1000, 800)
        help_dialog.setModal(True)
        
        layout = QVBoxLayout()
        browser = QTextBrowser()
        browser.setHtml(LATEX_HELP_HTML)
        browser.setOpenExternalLinks(True)
        layout.addWidget(browser)
        
        close_btn = QPushButton("Закрыть")
        close_btn.clicked.connect(help_dialog.close)
        layout.addWidget(close_btn)
        
        help_dialog.setLayout(layout)
        help_dialog.exec()
    
    def update_preview(self):
        formula = self.formula_edit.toPlainText()
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.css">
            <script src="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.js"></script>
        </head>
        <body>
            <div id="math"></div>
            <script>
                try {{
                    katex.render("{formula.replace('"', '\\"')}", document.getElementById('math'), {{displayMode: true}});
                }} catch(e) {{
                    document.getElementById('math').innerText = 'Ошибка: ' + e.message;
                }}
            </script>
        </body>
        </html>
        """
        self.preview.setHtml(html)
    
    def get_formula(self):
        return self.formula_edit.toPlainText()

class TableEditorDialog(QDialog):
    def __init__(self, parent=None, initial_table=None):
        super().__init__(parent)
        self.setWindowTitle("Редактор таблиц")
        self.setModal(True)
        self.resize(600, 400)
        
        layout = QVBoxLayout()
        
        self.table = QTableWidget()
        self.table.setRowCount(3)
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(["Header 1", "Header 2", "Header 3"])
        self.table.setVerticalHeaderLabels(["Row 1", "Row 2", "Row 3"])
        
        if initial_table:
            self.load_table(initial_table)
        
        layout.addWidget(self.table)
        
        btn_layout = QHBoxLayout()
        add_row_btn = QPushButton("Добавить строку")
        add_row_btn.clicked.connect(self.add_row)
        btn_layout.addWidget(add_row_btn)
        
        add_col_btn = QPushButton("Добавить столбец")
        add_col_btn.clicked.connect(self.add_column)
        btn_layout.addWidget(add_col_btn)
        
        remove_row_btn = QPushButton("Удалить строку")
        remove_row_btn.clicked.connect(self.remove_row)
        btn_layout.addWidget(remove_row_btn)
        
        remove_col_btn = QPushButton("Удалить столбец")
        remove_col_btn.clicked.connect(self.remove_column)
        btn_layout.addWidget(remove_col_btn)
        
        layout.addLayout(btn_layout)
        
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
        
        self.setLayout(layout)
    
    def add_row(self):
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setVerticalHeaderItem(row, QTableWidgetItem(f"Row {row+1}"))
    
    def add_column(self):
        col = self.table.columnCount()
        self.table.insertColumn(col)
        self.table.setHorizontalHeaderItem(col, QTableWidgetItem(f"Header {col+1}"))
    
    def remove_row(self):
        if self.table.rowCount() > 1:
            self.table.removeRow(self.table.rowCount() - 1)
    
    def remove_column(self):
        if self.table.columnCount() > 1:
            self.table.removeColumn(self.table.columnCount() - 1)
    
    def load_table(self, md_table):
        lines = md_table.strip().split('\n')
        if len(lines) < 2: return
        headers = [h.strip() for h in lines[0].split('|')[1:-1]]
        data_lines = lines[2:]  # Пропускаем заголовки и разделитель
        
        self.table.setColumnCount(len(headers))
        self.table.setHorizontalHeaderLabels(headers)
        self.table.setRowCount(len(data_lines))
        
        for r, line in enumerate(data_lines):
            cells = [c.strip() for c in line.split('|')[1:-1]]
            for c, cell in enumerate(cells):
                if c < len(headers):
                    self.table.setItem(r, c, QTableWidgetItem(cell))
    
    def get_markdown(self):
        headers = []
        for c in range(self.table.columnCount()):
            header = self.table.horizontalHeaderItem(c)
            headers.append(header.text() if header else f"Header {c+1}")
        
        md = "| " + " | ".join(headers) + " |\n"
        md += "| " + " | ".join(["-" * len(h) for h in headers]) + " |\n"
        
        for r in range(self.table.rowCount()):
            row = []
            for c in range(self.table.columnCount()):
                item = self.table.item(r, c)
                row.append(item.text() if item else "")
            md += "| " + " | ".join(row) + " |\n"
        
        return md

class EditorTab(QWidget):
    textChanged = pyqtSignal()
    
    def __init__(self, file_path=None, theme='dark'):
        super().__init__()
        self.file_path = file_path
        self.is_modified = False
        self.last_saved_content = ""
        self.theme = theme
        self.enable_highlighting = True
        
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        
        self.editor = CodeEditor(theme=theme)
        self.editor.textChanged.connect(self.on_text_changed)
        
        self.highlighter = MarkdownHighlighter(self.editor.document(), theme=theme)
        
        layout.addWidget(self.editor)
        self.setLayout(layout)
        
        if file_path and os.path.exists(file_path):
            self.load_file(file_path)

    # ── Вспомогательные методы для снятия шерифы редактора / Helper methods for editor access ──
    def get_text(self): 
        """Возвращает текст из редактора (нужен для превью и backlinks)"""
        return self.editor.toPlainText()

    def set_text(self, text): 
        """Устанавливает текст в редактор"""
        self.editor.setPlainText(text)
        self.editor.set_theme(self.theme) 
        self.editor.highlight_current_line()
        # Новый текст = чистое состояние, сбрасываем индикаторы
        self.editor.clear_change_indicators()

    def update_theme(self, theme):
        self.theme = theme
        self.highlighter.theme = theme
        if self.enable_highlighting:
            self.highlighter.update_rules()
            self.highlighter.rehighlight()
        self.editor.highlight_current_line()

    def on_text_changed(self):
        current_content = self.editor.toPlainText()
        self.is_modified = (current_content != self.last_saved_content)
        self.textChanged.emit()
    
    def load_file(self, path):
        try:
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
                self.editor.setPlainText(content)
                self.last_saved_content = content
                self.file_path = path
                self.is_modified = False
            # Сбрасываем индикаторы: только что загруженный файл чист
            self.editor.clear_change_indicators()
        except Exception as e:
            QMessageBox.warning(self, "Ошибка", f"Не удалось открыть файл:\n{e}")
    
    def save_file(self, path=None):
        if path: self.file_path = path
        if not self.file_path: return False
        try:
            with open(self.file_path, 'w', encoding='utf-8') as f:
                content = self.editor.toPlainText()
                f.write(content)
                self.last_saved_content = content
                self.is_modified = False
            
            # Переводим оранжевые индикаторы изменений в зелёные (сохранённые)
            self.editor.mark_lines_saved()
            
            # Излучаем сигнал, чтобы обновить таб-текст (удалить звездочку)
            self.textChanged.emit()
            
            # --- МОДЕРНИЗАЦИЯ: Уведомляем главное окно и обновляем Backlinks ---
            main_win = self.window() 
            if hasattr(main_win, 'backlink_db') and main_win.backlink_db:
                # Ускорение: сканируем только один файл / Fast: scan only single file
                main_win.backlink_db.scan_directory(only_file=self.file_path)
                
                # Ускоренное обновление / Fast update
                if hasattr(main_win, 'sync_backlinks_panel'):
                    main_win.sync_backlinks_panel()
            
            return True
        except Exception as e:
            QMessageBox.warning(self, "Ошибка", f"Не удалось сохранить:\n{e}")
            return False

class BacklinksBridge(QObject):
    """Мост между Python и JavaScript для передачи данных backlinks"""
    
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
    
    @pyqtSlot(result=str)
    def getBacklinks(self) -> str:
        """Возвращает данные backlinks в JSON формате"""
        try:
            data = self.main_window.get_current_backlinks_data()
            return json.dumps(data, ensure_ascii=False)
        except Exception as e:
            logging.error(f"Ошибка получения backlinks: {e}")
            return json.dumps({'incoming': [], 'outgoing': [], 'current_file': ''})
    
    @pyqtSlot(str)
    def openFile(self, file_path: str):
        """Открывает файл по запросу из JavaScript"""
        try:
            if os.path.exists(file_path):
                self.main_window.open_file_path(file_path)
            else:
                logging.warning(f"Файл не найден: {file_path}")
        except Exception as e:
            logging.error(f"Ошибка открытия файла {file_path}: {e}")


class CheckboxBridge(QObject):
    """Мост между JavaScript и Python для обработки интерактивных чекбоксов"""
    
    # Сигнал для уведомления об изменении чекбокса
    checkbox_changed = pyqtSignal(str, str, bool)  # id, title, checked
    
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.checkbox_history = {}  # История изменений чекбоксов
    
    @pyqtSlot(dict)
    def on_checkbox_changed(self, data: dict):
        """Обработчик изменения чекбокса из JavaScript"""
        try:
            # Убедимся, что data - это словарь
            if isinstance(data, str):
                import json as json_module
                try:
                    data = json_module.loads(data)
                except:
                    logging.warning(f"Не удалось распарсить JSON: {data}")
                    return
            
            checkbox_id = data.get('id', '')
            title = data.get('title', '')
            checked = data.get('checked', False)
            timestamp = data.get('timestamp', '')
            
            # Сохраняем в историю
            self.checkbox_history[checkbox_id] = {
                'title': title,
                'checked': checked,
                'timestamp': timestamp
            }
            
            # Испускаем сигнал для обновления статус-бара или других элементов
            self.checkbox_changed.emit(checkbox_id, title, checked)
            
            # Логирование
            status = "✓" if checked else "○"
            logging.info(f"Чекбокс {status}: [{title}] (ID: {checkbox_id})")
            
        except Exception as e:
            logging.error(f"Ошибка обработки изменения чекбокса: {e}")
            import traceback
            traceback.print_exc()
    
    @pyqtSlot(str, str, bool, str)
    def onCheckboxChanged(self, checkbox_id: str, title: str, checked: bool, timestamp: str):
        """Альтернативный обработчик с раздельными параметрами"""
        try:
            self.checkbox_history[checkbox_id] = {
                'title': title,
                'checked': checked,
                'timestamp': timestamp
            }
            self.checkbox_changed.emit(checkbox_id, title, checked)
            
            status = "✓" if checked else "○"
            logging.info(f"Чекбокс {status}: [{title}]")
        except Exception as e:
            logging.error(f"Ошибка обработки checkboxChanged: {e}")
    
    @pyqtSlot(result=str)
    def get_checkboxes_state(self) -> str:
        """Возвращает текущее состояние всех чекбоксов в JSON"""
        return json.dumps(self.checkbox_history, ensure_ascii=False)
    
    @pyqtSlot()
    def clear_history(self):
        """Очищает историю чекбоксов"""
        self.checkbox_history.clear()
        logging.info("История чекбоксов очищена")

# ═════════════════════════════════════════════════════════════════
# Дополнительные инструменты (Extra Tools)
# Логика, диалоги, утилиты — вызываются из gui.py
# ═════════════════════════════════════════════════════════════════

import string as _et_str

# ── Стиль диалогов ───────────────────────────────────────────────
_ET_STYLE = """
    QDialog {
        background: #f8f8f8;
    }
    QLabel#sectionLabel {
        font-size: 11px;
        font-weight: 700;
        color: #333;
        padding-top: 4px;
    }
    QLabel#hintLabel {
        font-size: 10px;
        color: #888;
    }
    QCheckBox {
        font-size: 11px;
        spacing: 5px;
        color: #222;
        background: transparent;
    }
    QCheckBox::indicator {
        width: 15px; height: 15px;
        border-radius: 3px;
        border: 1px solid #bbb;
        background: #fff;
    }
    QCheckBox::indicator:checked {
        background-color: #0078d4;
        border-color: #0078d4;
    }
    QRadioButton {
        font-size: 11px;
        spacing: 5px;
        color: #222;
        background: transparent;
    }
    QPushButton#applyBtn {
        background-color: #0078d4;
        color: white;
        border: none;
        border-radius: 5px;
        padding: 6px 20px;
        font-size: 12px;
        font-weight: 600;
    }
    QPushButton#applyBtn:hover  { background-color: #005fa3; }
    QPushButton#applyBtn:pressed{ background-color: #004f8a; }
    QPushButton#cancelBtn {
        background-color: #e8e8e8;
        color: #333;
        border: 1px solid #ccc;
        border-radius: 5px;
        padding: 6px 16px;
        font-size: 12px;
    }
    QPushButton#cancelBtn:hover { background-color: #d8d8d8; }
    QPushButton#pickBtn {
        background: #f0f0f0;
        border: 1px solid #ccc;
        border-radius: 4px;
        padding: 3px 8px;
        font-size: 11px;
    }
    QPushButton#pickBtn:hover { background: #e0e0e0; }
    QSpinBox, QComboBox, QLineEdit {
        border: 1px solid #c0c0c0;
        border-radius: 4px;
        padding: 3px 6px;
        font-size: 11px;
        background: #fff;
    }
    QSpinBox:focus, QComboBox:focus, QLineEdit:focus { border-color: #0078d4; }
    QFrame#sep {
        background: #ddd;
        max-height: 1px;
        margin: 4px 0;
    }
"""


def _et_section(text: str) -> QLabel:
    lbl = QLabel(text)
    lbl.setObjectName("sectionLabel")
    return lbl


def _et_sep() -> QFrame:
    f = QFrame()
    f.setObjectName("sep")
    f.setFrameShape(QFrame.Shape.HLine)
    return f


def _et_ok_cancel(dialog, ok_text="Применить"):
    row = QHBoxLayout()
    ok = QPushButton(ok_text)
    ok.setObjectName("applyBtn")
    cancel = QPushButton("Отмена")
    cancel.setObjectName("cancelBtn")
    ok.clicked.connect(dialog._apply)
    cancel.clicked.connect(dialog.reject)
    row.addStretch()
    row.addWidget(cancel)
    row.addWidget(ok)
    return row


def _et_get_selection(editor) -> str | None:
    """Возвращает выделенный текст (нормализует \u2029 → \n) или None если пусто."""
    if not editor:
        return None
    cursor = editor.textCursor()
    text = cursor.selectedText().replace('\u2029', '\n')
    return text if text else None


def _et_replace_selection(editor, text: str):
    """Заменяет выделение в редакторе на text."""
    cursor = editor.textCursor()
    cursor.insertText(text)
    editor.setTextCursor(cursor)


# ─────────────────────────────────────────────────────────────────
# 1. Диалог: Случайные символы
# ─────────────────────────────────────────────────────────────────

class ExtraRandomCharsDialog(QDialog):
    """Вставить набор случайных символов с выбором алфавита и количества."""

    def __init__(self, editor, parent=None):
        super().__init__(parent)
        self._editor = editor
        self.setWindowTitle("🎲 Случайные символы")
        self.setMinimumWidth(310)
        self.setStyleSheet(_ET_STYLE)
        self._build()

    def _build(self):
        lay = QVBoxLayout(self)
        lay.setSpacing(7)
        lay.setContentsMargins(14, 14, 14, 12)

        lay.addWidget(_et_section("Набор символов:"))
        self._chk_eng = QCheckBox("Латиница (a–z, A–Z)")
        self._chk_rus = QCheckBox("Кириллица (а–я, А–Я)")
        self._chk_num = QCheckBox("Цифры (0–9)")
        self._chk_sym = QCheckBox("Символы (!@#$%…)")
        self._chk_eng.setChecked(True)
        for c in (self._chk_eng, self._chk_rus, self._chk_num, self._chk_sym):
            lay.addWidget(c)

        lay.addWidget(_et_sep())

        row = QHBoxLayout()
        row.addWidget(_et_section("Количество символов:"))
        self._spin = QSpinBox()
        self._spin.setRange(1, 10_000)
        self._spin.setValue(32)
        self._spin.setFixedWidth(80)
        row.addWidget(self._spin)
        row.addStretch()
        lay.addLayout(row)

        lay.addSpacing(4)
        lay.addLayout(_et_ok_cancel(self, "Вставить"))

    def _apply(self):
        pool = ""
        if self._chk_eng.isChecked():
            pool += _et_str.ascii_letters
        if self._chk_rus.isChecked():
            pool += ("абвгдеёжзийклмнопрстуфхцчшщъыьэюя"
                     "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ")
        if self._chk_num.isChecked():
            pool += _et_str.digits
        if self._chk_sym.isChecked():
            pool += r"!@#$%^&*()_+-=[]{}|;:',.<>?/~`\""
        if not pool:
            QMessageBox.warning(self, "Ошибка",
                                "Выберите хотя бы один набор символов!")
            return
        result = "".join(_random.choice(pool) for _ in range(self._spin.value()))
        cursor = self._editor.textCursor()
        cursor.insertText(result)
        self._editor.setTextCursor(cursor)
        self.accept()


# ─────────────────────────────────────────────────────────────────
# 2. Диалог: Раскраска выделения
# ─────────────────────────────────────────────────────────────────

class ExtraColorizeDialog(QDialog):
    """
    Оборачивает выделенный текст:
    • HEX-тег <font color="…">…</font>
    • Каждое слово — уникальный цвет (рандомный HEX или из палитры маркеров)
    • Маркеры ==текст==[к/с/з/р/ж/г/б]
    • Форматирование: жирный / курсив / жирный курсив / зачёркнутый
    Опции комбинируются в любом сочетании.
    """

    _MARKERS = [
        ("[к]", "#FF4444", "🔴 Красный"),
        ("[с]", "#4488FF", "🔵 Синий"),
        ("[з]", "#44BB44", "🟢 Зелёный"),
        ("[р]", "#FF88BB", "🩷 Розовый"),
        ("[ж]", "#FFD700", "🟡 Жёлтый"),
        ("[г]", "#44CCEE", "🩵 Голубой"),
        ("[б]", "#AAAAAA", "⬜ Серый"),
    ]

    # Расширенная палитра для пословной раскраски (яркие, читаемые)
    _WORD_PALETTE = [
        "#E53935", "#D81B60", "#8E24AA", "#5E35B1", "#1E88E5",
        "#00897B", "#43A047", "#F4511E", "#FB8C00", "#F9A825",
        "#6D4C41", "#546E7A", "#00ACC1", "#7CB342", "#C0CA33",
        "#FF7043", "#AB47BC", "#42A5F5", "#26A69A", "#D4E157",
    ]

    def __init__(self, editor, parent=None):
        super().__init__(parent)
        self._editor = editor
        self._hex    = "#FF0000"
        self.setWindowTitle("🎨 Раскраска выделения")
        self.setMinimumWidth(380)
        self.setStyleSheet(_ET_STYLE)
        self._build()

    def _build(self):
        # ── Скролл-область (диалог может быть длинным) ──────────────
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        container = QWidget()
        lay = QVBoxLayout(container)
        lay.setSpacing(6)
        lay.setContentsMargins(14, 10, 14, 6)

        # ── 1. HEX одним цветом ─────────────────────────────────────
        lay.addWidget(_et_section("HEX-тег <font color> (весь текст):"))
        self._chk_hex = QCheckBox("Использовать HEX-цвет")
        lay.addWidget(self._chk_hex)

        hex_row = QHBoxLayout()
        self._hex_preview = QLabel()
        self._hex_preview.setFixedSize(22, 22)
        self._hex_preview.setStyleSheet(
            f"background:{self._hex};border-radius:3px;border:1px solid #ccc;")
        self._hex_edit = QLineEdit(self._hex)
        self._hex_edit.setFixedWidth(90)
        self._hex_edit.textChanged.connect(self._on_hex_changed)
        pick_btn = QPushButton("🎨 Выбрать")
        pick_btn.setObjectName("pickBtn")
        pick_btn.setFixedHeight(24)
        pick_btn.clicked.connect(self._pick_color)
        hex_row.addSpacing(18)
        hex_row.addWidget(self._hex_preview)
        hex_row.addWidget(self._hex_edit)
        hex_row.addWidget(pick_btn)
        hex_row.addStretch()
        lay.addLayout(hex_row)

        lay.addWidget(_et_sep())

        # ── 2. Каждое слово — свой цвет ─────────────────────────────
        lay.addWidget(_et_section("Каждое слово — уникальный цвет:"))
        self._chk_word_color = QCheckBox("Раскрасить каждое слово")
        lay.addWidget(self._chk_word_color)

        # Источник цветов
        src_row = QHBoxLayout()
        src_row.addSpacing(18)
        self._rb_word_random  = QRadioButton("Случайные HEX")
        self._rb_word_palette = QRadioButton("Палитра маркеров")
        self._rb_word_random.setChecked(True)
        src_row.addWidget(self._rb_word_random)
        src_row.addWidget(self._rb_word_palette)
        src_row.addStretch()
        lay.addLayout(src_row)

        # Опции: пробелы и знаки пунктуации тоже красить?
        opts_row = QHBoxLayout()
        opts_row.addSpacing(18)
        self._chk_word_punct = QCheckBox("Знаки пунктуации — тот же цвет, что слово")
        opts_row.addWidget(self._chk_word_punct)
        opts_row.addStretch()
        lay.addLayout(opts_row)

        # Связываем активность подопций с главным чекбоксом
        def _toggle_word_opts(checked):
            for w in (self._rb_word_random, self._rb_word_palette,
                      self._chk_word_punct):
                w.setEnabled(checked)

        self._chk_word_color.toggled.connect(_toggle_word_opts)
        _toggle_word_opts(False)

        lay.addWidget(_et_sep())

        # ── 3. Маркеры ──────────────────────────────────────────────
        lay.addWidget(_et_section("Маркеры (==текст==[?]):"))
        self._marker_chks = []
        for tag, color, label in self._MARKERS:
            chk = QCheckBox(f"{label}  {tag}")
            chk.setProperty("tag", tag)
            self._marker_chks.append(chk)
            lay.addWidget(chk)

        lay.addWidget(_et_sep())

        # ── 4. Форматирование ────────────────────────────────────────
        lay.addWidget(_et_section("Форматирование:"))
        self._chk_bold   = QCheckBox("**Жирный**")
        self._chk_italic = QCheckBox("*Курсив*")
        self._chk_bi     = QCheckBox("***Жирный курсив***")
        self._chk_strike = QCheckBox("~~Зачёркнутый~~")
        for c in (self._chk_bold, self._chk_italic, self._chk_bi, self._chk_strike):
            lay.addWidget(c)

        scroll.setWidget(container)

        # ── Основной layout диалога ──────────────────────────────────
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 10)
        root.setSpacing(0)
        root.addWidget(scroll)

        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(14, 4, 14, 0)
        ok = QPushButton("Применить"); ok.setObjectName("applyBtn")
        cancel = QPushButton("Отмена"); cancel.setObjectName("cancelBtn")
        ok.clicked.connect(self._apply)
        cancel.clicked.connect(self.reject)
        btn_row.addStretch()
        btn_row.addWidget(cancel)
        btn_row.addWidget(ok)
        root.addLayout(btn_row)

        self.setMaximumHeight(620)

    # ── Утилиты ───────────────────────────────────────────────────

    def _on_hex_changed(self, text: str):
        color = text.strip()
        if not color.startswith("#"):
            color = "#" + color
        if len(color) in (4, 7):
            self._hex = color
            self._hex_preview.setStyleSheet(
                f"background:{color};border-radius:3px;border:1px solid #ccc;")

    def _pick_color(self):
        color = QColorDialog.getColor(QColor(self._hex), self, "Выберите цвет")
        if color.isValid():
            self._hex = color.name()
            self._hex_edit.setText(self._hex)

    def _next_word_color(self, used: list) -> str:
        """Возвращает следующий уникальный цвет для слова."""
        if self._rb_word_palette.isChecked():
            palette = [c for _, c, _ in self._MARKERS]
        else:
            palette = self._WORD_PALETTE
        # Берём цвет которого ещё не было, потом по кругу
        for color in palette:
            if color not in used:
                return color
        # Все использованы — генерируем случайный HEX чтобы не повторяться
        while True:
            c = "#{:06x}".format(_random.randint(0x303030, 0xEEEEEE))
            if c not in used:
                return c

    def _colorize_words(self, text: str) -> str:
        """
        Разбивает text на токены (слова + пробелы/переносы),
        оборачивает каждое слово (и опционально примыкающую пунктуацию)
        в <font color="…">…</font>.
        """
        import re as _re
        used_colors: list = []

        # Токены: слово (буквы+цифры), пунктуация, пробелы/переносы
        token_re = _re.compile(r'(\w+|[^\w\s]+|\s+)', _re.UNICODE)
        tokens   = token_re.findall(text)

        result_parts = []
        pending_word_color = None  # цвет последнего слова для пунктуации

        for tok in tokens:
            if _re.match(r'\w+', tok, _re.UNICODE):
                # Слово — назначаем новый цвет
                color = self._next_word_color(used_colors)
                used_colors.append(color)
                pending_word_color = color
                result_parts.append(f'<font color="{color}">{tok}</font>')
            elif _re.match(r'\s+', tok):
                # Пробел/перенос — без тега
                pending_word_color = None
                result_parts.append(tok)
            else:
                # Пунктуация
                if self._chk_word_punct.isChecked() and pending_word_color:
                    result_parts.append(
                        f'<font color="{pending_word_color}">{tok}</font>')
                else:
                    result_parts.append(tok)

        return "".join(result_parts)

    # ── Применение ────────────────────────────────────────────────

    def _apply(self):
        sel = _et_get_selection(self._editor)
        if sel is None:
            QMessageBox.warning(self, "Нет выделения",
                                "Выделите текст перед применением.")
            return

        result = sel

        # ── Пословная раскраска (применяется первой, к «сырому» тексту) ──
        if self._chk_word_color.isChecked():
            result = self._colorize_words(result)

        # ── HEX одним цветом (оборачивает весь блок) ──────────────
        if self._chk_hex.isChecked():
            result = f'<font color="{self._hex}">{result}</font>'

        # ── Маркеры ────────────────────────────────────────────────
        for chk in self._marker_chks:
            if chk.isChecked():
                tag = chk.property("tag")
                result = f"=={result}=={tag}"

        # ── Форматирование ─────────────────────────────────────────
        if self._chk_bi.isChecked():
            result = f"***{result}***"
        elif self._chk_bold.isChecked():
            result = f"**{result}**"
        elif self._chk_italic.isChecked():
            result = f"*{result}*"
        if self._chk_strike.isChecked():
            result = f"~~{result}~~"

        _et_replace_selection(self._editor, result)
        self.accept()


# ─────────────────────────────────────────────────────────────────
# 3. Утилита: Перемешать регистры (без диалога)
# ─────────────────────────────────────────────────────────────────

def extra_mix_registers(editor):
    """Случайно меняет регистр каждой буквы в выделении."""
    sel = _et_get_selection(editor)
    if sel is None:
        QMessageBox.information(editor, "Нет выделения",
                                "Выделите текст для перемешивания регистров.")
        return
    result = "".join(
        ch.upper() if (ch.isalpha() and _random.random() > 0.5) else ch.lower()
        for ch in sel
    )
    _et_replace_selection(editor, result)


# ─────────────────────────────────────────────────────────────────
# 4. Утилита: Перемешать слова (без диалога)
# ─────────────────────────────────────────────────────────────────

def extra_mix_words(editor):
    """Перемешивает слова в выделении, сохраняя структуру строк."""
    sel = _et_get_selection(editor)
    if sel is None:
        QMessageBox.information(editor, "Нет выделения",
                                "Выделите текст для перемешивания слов.")
        return
    lines = sel.split('\n')
    shuffled = []
    for line in lines:
        words = line.split(' ')
        _random.shuffle(words)
        shuffled.append(' '.join(words))
    _et_replace_selection(editor, '\n'.join(shuffled))


# ─────────────────────────────────────────────────────────────────
# 5. Диалог: Перемешать символы
# ─────────────────────────────────────────────────────────────────

class ExtraMixCharsDialog(QDialog):
    """Перемешивает символы выделения: случайно или со смещением ±n."""

    def __init__(self, editor, parent=None):
        super().__init__(parent)
        self._editor = editor
        self.setWindowTitle("🔀 Перемешать символы")
        self.setMinimumWidth(300)
        self.setStyleSheet(_ET_STYLE)
        self._build()

    def _build(self):
        lay = QVBoxLayout(self)
        lay.setSpacing(7)
        lay.setContentsMargins(14, 14, 14, 12)

        lay.addWidget(_et_section("Режим:"))
        self._rb_random = QRadioButton("Случайный порядок")
        self._rb_shift  = QRadioButton("Смещение на шаг  n")
        self._rb_random.setChecked(True)
        lay.addWidget(self._rb_random)
        lay.addWidget(self._rb_shift)

        shift_row = QHBoxLayout()
        shift_row.addSpacing(20)
        shift_row.addWidget(QLabel("n ="))
        self._spin_n = QSpinBox()
        self._spin_n.setRange(-10_000, 10_000)
        self._spin_n.setValue(3)
        self._spin_n.setFixedWidth(72)
        shift_row.addWidget(self._spin_n)
        hint = QLabel("(+ вперёд / − назад)")
        hint.setObjectName("hintLabel")
        shift_row.addWidget(hint)
        shift_row.addStretch()
        lay.addLayout(shift_row)

        self._rb_random.toggled.connect(
            lambda checked: self._spin_n.setEnabled(not checked))
        self._spin_n.setEnabled(False)

        lay.addSpacing(4)
        lay.addLayout(_et_ok_cancel(self))

    def _apply(self):
        sel = _et_get_selection(self._editor)
        if sel is None:
            QMessageBox.warning(self, "Нет выделения",
                                "Выделите текст для перемешивания символов.")
            return
        chars = list(sel)
        if self._rb_random.isChecked():
            _random.shuffle(chars)
            result = "".join(chars)
        else:
            n = self._spin_n.value()
            ln = len(chars)
            result = "".join(chars[(i - n) % ln] for i in range(ln))
        _et_replace_selection(self._editor, result)
        self.accept()


# ─────────────────────────────────────────────────────────────────
# 6. Диалог: Управление пробелами
# ─────────────────────────────────────────────────────────────────

class ExtraSpacesDialog(QDialog):
    """Добавить или удалить пробелы в выделении."""

    def __init__(self, editor, parent=None):
        super().__init__(parent)
        self._editor = editor
        self.setWindowTitle("⎵ Управление пробелами")
        self.setMinimumWidth(310)
        self.setStyleSheet(_ET_STYLE)
        self._build()

    def _build(self):
        lay = QVBoxLayout(self)
        lay.setSpacing(7)
        lay.setContentsMargins(14, 14, 14, 12)

        lay.addWidget(_et_section("Действие:"))
        self._rb_add     = QRadioButton("Добавить пробелы (случайно)")
        self._rb_del     = QRadioButton("Удалить часть пробелов (случайно)")
        self._rb_del_all = QRadioButton("Удалить все пробелы")
        self._rb_add.setChecked(True)
        for rb in (self._rb_add, self._rb_del, self._rb_del_all):
            lay.addWidget(rb)

        # Параметр добавления
        add_row = QHBoxLayout()
        add_row.addSpacing(18)
        add_row.addWidget(QLabel("Добавить (макс.):"))
        self._spin_add = QSpinBox()
        self._spin_add.setRange(1, 500)
        self._spin_add.setValue(10)
        self._spin_add.setFixedWidth(65)
        add_row.addWidget(self._spin_add)
        lbl_add = QLabel("пробелов")
        lbl_add.setObjectName("hintLabel")
        add_row.addWidget(lbl_add)
        add_row.addStretch()
        lay.addLayout(add_row)

        # Параметр удаления
        del_row = QHBoxLayout()
        del_row.addSpacing(18)
        del_row.addWidget(QLabel("Вероятность удаления:"))
        self._spin_pct = QSpinBox()
        self._spin_pct.setRange(1, 100)
        self._spin_pct.setValue(50)
        self._spin_pct.setSuffix("%")
        self._spin_pct.setFixedWidth(72)
        del_row.addWidget(self._spin_pct)
        del_row.addStretch()
        lay.addLayout(del_row)

        def _toggle():
            self._spin_add.setEnabled(self._rb_add.isChecked())
            self._spin_pct.setEnabled(self._rb_del.isChecked())

        for rb in (self._rb_add, self._rb_del, self._rb_del_all):
            rb.toggled.connect(_toggle)
        _toggle()

        lay.addSpacing(4)
        lay.addLayout(_et_ok_cancel(self))

    def _apply(self):
        sel = _et_get_selection(self._editor)
        if sel is None:
            QMessageBox.warning(self, "Нет выделения",
                                "Выделите текст для работы с пробелами.")
            return

        if self._rb_add.isChecked():
            n   = self._spin_add.value()
            lst = list(sel)
            positions = sorted(
                _random.sample(range(len(lst) + 1),
                               min(n, len(lst) + 1)),
                reverse=True
            )
            for pos in positions:
                lst.insert(pos, ' ')
            result = "".join(lst)

        elif self._rb_del.isChecked():
            pct    = self._spin_pct.value() / 100.0
            result = "".join(
                ch for ch in sel
                if ch != ' ' or _random.random() > pct
            )
        else:
            result = sel.replace(' ', '').replace('\t', '')

        _et_replace_selection(self._editor, result)
        self.accept()


# ─────────────────────────────────────────────────────────────────
# 7. Диалог: Случайный YAML-блок
# ─────────────────────────────────────────────────────────────────

class ExtraRandomYamlDialog(QDialog):
    """Генерирует случайный YAML-блок и вставляет в редактор."""

    _RU_KEYS  = ["имя","тип","статус","версия","описание","автор","дата","тег",
                 "цвет","приоритет","язык","формат","источник","размер",
                 "категория","уровень","режим","индекс","группа","ключ"]
    _EN_KEYS  = ["name","type","status","version","description","author","date",
                 "tag","color","priority","language","format","source","size",
                 "category","level","mode","index","group","key","id","ref"]
    _VALS_EN  = ["true","false","null","active","disabled","draft","published",
                 "pending","unknown","auto","manual","default","custom","none"]
    _VALS_RU  = ["активен","отключён","черновик","готов","ожидание","авто",
                 "вручную","неизвестно","по умолчанию","особый"]

    def __init__(self, editor, parent=None):
        super().__init__(parent)
        self._editor = editor
        self.setWindowTitle("📋 Случайный YAML-блок")
        self.setMinimumWidth(340)
        self.setStyleSheet(_ET_STYLE)
        self._build()

    def _build(self):
        lay = QVBoxLayout(self)
        lay.setSpacing(7)
        lay.setContentsMargins(14, 14, 14, 12)

        # Язык ключей
        lay.addWidget(_et_section("Язык ключей:"))
        lang_row = QHBoxLayout()
        self._rb_en  = QRadioButton("English")
        self._rb_ru  = QRadioButton("Русский")
        self._rb_mix = QRadioButton("Микс")
        self._rb_en.setChecked(True)
        for rb in (self._rb_en, self._rb_ru, self._rb_mix):
            lang_row.addWidget(rb)
        lang_row.addStretch()
        lay.addLayout(lang_row)

        lay.addWidget(_et_sep())
        lay.addWidget(_et_section("Параметры блока:"))

        def _spin_row(label, lo, hi, val):
            spin = QSpinBox()
            spin.setRange(lo, hi)
            spin.setValue(val)
            spin.setFixedWidth(65)
            r = QHBoxLayout()
            r.addWidget(QLabel(label))
            r.addWidget(spin)
            r.addStretch()
            lay.addLayout(r)
            return spin

        self._spin_fields = _spin_row("Полей верхнего уровня:", 1, 30, 6)
        self._spin_nest   = _spin_row("Уровней вложенности:",   0,  4, 1)
        self._spin_lst    = _spin_row("Элементов в списках:",   1, 10, 3)

        lay.addWidget(_et_sep())
        lay.addWidget(_et_section("Типы значений:"))
        self._chk_str  = QCheckBox("Строки");  self._chk_str.setChecked(True)
        self._chk_num  = QCheckBox("Числа");   self._chk_num.setChecked(True)
        self._chk_bool = QCheckBox("Булевы (true/false)"); self._chk_bool.setChecked(True)
        self._chk_lst  = QCheckBox("Списки")
        for c in (self._chk_str, self._chk_num, self._chk_bool, self._chk_lst):
            lay.addWidget(c)

        self._chk_fence = QCheckBox("Обернуть в ```yaml … ```")
        self._chk_fence.setChecked(True)
        lay.addWidget(self._chk_fence)

        lay.addSpacing(4)
        lay.addLayout(_et_ok_cancel(self, "Вставить"))

    # ── Генерация ─────────────────────────────────────────────────

    def _rand_key(self, used: set) -> str:
        if self._rb_en.isChecked():
            pool = self._EN_KEYS
        elif self._rb_ru.isChecked():
            pool = self._RU_KEYS
        else:
            pool = self._EN_KEYS + self._RU_KEYS
        available = [k for k in pool if k not in used] or pool
        key = _random.choice(available)
        used.add(key)
        return key

    def _rand_value(self, depth: int = 0):
        types = []
        if self._chk_str.isChecked():              types.append("str")
        if self._chk_num.isChecked():              types.append("num")
        if self._chk_bool.isChecked():             types.append("bool")
        if self._chk_lst.isChecked() and depth==0: types.append("list")
        if not types:
            types = ["str"]
        t = _random.choice(types)

        if t == "num":
            return (str(_random.randint(0, 9999))
                    if _random.random() > 0.4
                    else str(round(_random.uniform(0, 100), 2)))
        if t == "bool":
            return _random.choice(["true", "false"])
        if t == "list":
            return [self._rand_value(depth=1) for _ in range(self._spin_lst.value())]

        # str
        suffix = str(_random.randint(1, 99))
        if self._rb_ru.isChecked():
            return _random.choice(self._VALS_RU + ["значение_" + suffix])
        return _random.choice(self._VALS_EN + ["value_" + suffix])

    def _build_yaml_lines(self, n: int, depth: int, indent: int, used: set) -> list[str]:
        prefix = "  " * indent
        lines  = []
        for _ in range(n):
            key = self._rand_key(used)
            if depth > 0 and _random.random() < 0.35:
                lines.append(f"{prefix}{key}:")
                lines.extend(
                    self._build_yaml_lines(
                        max(1, n - 1), depth - 1, indent + 1, set()
                    )
                )
            else:
                val = self._rand_value()
                if isinstance(val, list):
                    lines.append(f"{prefix}{key}:")
                    for item in val:
                        lines.append(f"{prefix}  - {item}")
                else:
                    lines.append(f"{prefix}{key}: {val}")
        return lines

    def _apply(self):
        lines = self._build_yaml_lines(
            self._spin_fields.value(),
            self._spin_nest.value(),
            0, set()
        )
        yaml_text = "\n".join(lines)
        if self._chk_fence.isChecked():
            yaml_text = "```yaml\n" + yaml_text + "\n```"
        cursor = self._editor.textCursor()
        cursor.insertText(yaml_text)
        self._editor.setTextCursor(cursor)
        self.accept()

# ─────────────────────────────────────────────────────────────────
# 8. Диалог: YAML Front Matter — вставка в начало документа
# ─────────────────────────────────────────────────────────────────

class ExtraFrontmatterDialog(QDialog):
    """
    Диалог для создания YAML Front Matter.
    Генерирует блок вида:
        ---
        file: Имя файла.md
        path: "C:/путь/к/папке"
        author: автор1, автор2
        created: 2026-01-01 12:00
        status: active
        tags: [тег1, тег2]
        details: произвольный текст
        ---

    Вставляет блок в начало документа, после закрывающего --- добавляет
    пустую строку. Если frontmatter уже есть — предлагает заменить.
    """

    _STATUSES = ["active", "draft", "archived", "review", "done",
                 "inactive", "pending", "wip"]

    def __init__(self, editor, file_path: str = "", parent=None):
        super().__init__(parent)
        self._editor    = editor
        self._file_path = file_path or ""
        self.setWindowTitle("📄 YAML Front Matter")
        self.setMinimumWidth(700)
        self.resize(820, 540)
        self.setStyleSheet(_ET_STYLE + """
            QPlainTextEdit#preview {
                font-family: Consolas, 'Courier New', monospace;
                font-size: 12px;
                background: #1e1e1e;
                color: #d4d4d4;
                border: 1px solid #444;
                border-radius: 4px;
            }
            QGroupBox {
                font-size: 10px;
                font-weight: 600;
                border: 1px solid #ddd;
                border-radius: 5px;
                margin-top: 8px;
                padding-top: 4px;
                color: #555;
                background: transparent;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 8px;
                padding: 0 4px;
            }
            QLabel { background: transparent; font-size: 11px; }
        """)
        self._build()
        self._refresh_preview()

    # ── Построение UI ────────────────────────────────────────────

    def _build(self):
        root = QVBoxLayout(self)
        root.setSpacing(6)
        root.setContentsMargins(10, 10, 10, 10)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # ── Левая панель: поля ────────────────────────────────────
        left = QWidget()
        left_lay = QVBoxLayout(left)
        left_lay.setContentsMargins(0, 0, 4, 0)
        left_lay.setSpacing(6)

        # ── Группа: Файл ──
        g_file = QGroupBox("Файл")
        fl = QFormLayout(g_file)
        fl.setSpacing(4)
        fl.setContentsMargins(8, 14, 8, 6)

        self._edit_file = QLineEdit()
        self._edit_file.setPlaceholderText("Имя файла.md")
        if self._file_path:
            self._edit_file.setText(os.path.basename(self._file_path))
        self._edit_file.textChanged.connect(self._refresh_preview)

        self._edit_path = QLineEdit()
        self._edit_path.setPlaceholderText("Путь к папке (необязательно)")
        if self._file_path:
            self._edit_path.setText(
                os.path.dirname(self._file_path).replace("\\", "/"))
        self._edit_path.textChanged.connect(self._refresh_preview)

        fl.addRow("file:", self._edit_file)
        fl.addRow("path:", self._edit_path)
        left_lay.addWidget(g_file)

        # ── Группа: Авторство ──
        g_author = QGroupBox("Авторство")
        al = QFormLayout(g_author)
        al.setSpacing(4)
        al.setContentsMargins(8, 14, 8, 6)

        self._edit_author = QLineEdit()
        self._edit_author.setPlaceholderText("автор1, автор2")
        try:
            import getpass as _gp
            self._edit_author.setText(_gp.getuser())
        except Exception:
            pass
        self._edit_author.textChanged.connect(self._refresh_preview)
        al.addRow("author:", self._edit_author)
        left_lay.addWidget(g_author)

        # ── Группа: Метаданные ──
        g_meta = QGroupBox("Метаданные")
        ml = QFormLayout(g_meta)
        ml.setSpacing(4)
        ml.setContentsMargins(8, 14, 8, 6)

        # created
        self._cb_time = QComboBox()
        self._cb_time.addItems(["Дата + время", "Только дата", "Только время", "Не добавлять"])
        self._cb_time.currentIndexChanged.connect(self._refresh_preview)
        ml.addRow("created:", self._cb_time)

        # status
        self._cb_status = QComboBox()
        self._cb_status.addItems(self._STATUSES)
        self._cb_status.setEditable(True)
        self._cb_status.currentTextChanged.connect(self._refresh_preview)
        ml.addRow("status:", self._cb_status)

        # tags
        self._edit_tags = QLineEdit()
        self._edit_tags.setPlaceholderText("тег1, тег2, тег3")
        self._edit_tags.textChanged.connect(self._refresh_preview)
        ml.addRow("tags:", self._edit_tags)

        left_lay.addWidget(g_meta)

        # ── Группа: Описание ──
        g_details = QGroupBox("Описание")
        dl = QVBoxLayout(g_details)
        dl.setContentsMargins(8, 14, 8, 6)

        self._edit_details = QLineEdit()
        self._edit_details.setPlaceholderText("Краткое описание документа")
        self._edit_details.textChanged.connect(self._refresh_preview)
        dl.addWidget(self._edit_details)
        left_lay.addWidget(g_details)

        # ── Доп. поля (плоские + вложенные секции) ──
        g_custom = QGroupBox("Дополнительные поля")
        cv = QVBoxLayout(g_custom)
        cv.setContentsMargins(8, 14, 8, 6)
        cv.setSpacing(4)

        # Кнопки добавления
        btn_row_custom = QHBoxLayout()
        add_flat_btn = QPushButton("+ Поле")
        add_flat_btn.setObjectName("cancelBtn")
        add_flat_btn.setFixedHeight(24)
        add_flat_btn.setToolTip("Добавить плоское поле key: value")
        add_flat_btn.clicked.connect(self._add_custom_field)

        add_group_btn = QPushButton("+ Секция")
        add_group_btn.setObjectName("cancelBtn")
        add_group_btn.setFixedHeight(24)
        add_group_btn.setToolTip("Добавить вложенную секцию с под-полями")
        add_group_btn.clicked.connect(self._add_custom_group)

        btn_row_custom.addWidget(add_flat_btn)
        btn_row_custom.addWidget(add_group_btn)
        btn_row_custom.addStretch()
        cv.addLayout(btn_row_custom)

        self._custom_scroll = QScrollArea()
        self._custom_scroll.setWidgetResizable(True)
        self._custom_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._custom_scroll.setFixedHeight(130)
        self._custom_container = QWidget()
        self._custom_layout = QVBoxLayout(self._custom_container)
        self._custom_layout.setContentsMargins(0, 0, 0, 0)
        self._custom_layout.setSpacing(3)
        self._custom_layout.addStretch()
        self._custom_scroll.setWidget(self._custom_container)
        cv.addWidget(self._custom_scroll)

        # Структура: список записей вида
        #   ('flat',  key_edit, val_edit)
        #   ('group', name_edit, [(key_edit, val_edit), ...])
        self._custom_entries: list = []
        left_lay.addWidget(g_custom)
        left_lay.addStretch()

        splitter.addWidget(left)

        # ── Правая панель: предпросмотр ───────────────────────────
        right = QWidget()
        right_lay = QVBoxLayout(right)
        right_lay.setContentsMargins(4, 0, 0, 0)
        right_lay.setSpacing(4)

        preview_lbl = QLabel("Предпросмотр:")
        preview_lbl.setObjectName("sectionLabel")
        right_lay.addWidget(preview_lbl)

        self._preview = QPlainTextEdit()
        self._preview.setObjectName("preview")
        self._preview.setReadOnly(True)
        right_lay.addWidget(self._preview)

        splitter.addWidget(right)
        splitter.setSizes([370, 420])
        root.addWidget(splitter, 1)

        # ── Кнопки ────────────────────────────────────────────────
        btn_row = QHBoxLayout()
        insert_btn = QPushButton("Вставить в начало")
        insert_btn.setObjectName("applyBtn")
        cancel_btn = QPushButton("Отмена")
        cancel_btn.setObjectName("cancelBtn")
        insert_btn.clicked.connect(self._apply)
        cancel_btn.clicked.connect(self.reject)
        btn_row.addStretch()
        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(insert_btn)
        root.addLayout(btn_row)

    # ── Доп. поля — плоские ─────────────────────────────────────

    def _add_custom_field(self, container_layout=None, entries_list=None):
        """Добавляет плоскую строку key: value.
        Если container_layout/entries_list — добавляет как под-поле секции,
        иначе в основной список."""
        target_layout  = container_layout or self._custom_layout
        target_entries = entries_list      # None → корневой список

        row_w = QWidget()
        row_h = QHBoxLayout(row_w)
        row_h.setContentsMargins(0, 0, 0, 0)
        row_h.setSpacing(4)

        key_e = QLineEdit(); key_e.setPlaceholderText("ключ")
        val_e = QLineEdit(); val_e.setPlaceholderText("значение")
        del_btn = QPushButton("✕")
        del_btn.setFixedSize(22, 22)
        del_btn.setStyleSheet(
            "color:#cc0000;font-weight:bold;border:none;background:transparent;")

        key_e.textChanged.connect(self._refresh_preview)
        val_e.textChanged.connect(self._refresh_preview)

        entry = ('flat', key_e, val_e)

        def _remove():
            if target_entries is not None:
                if entry in target_entries:
                    target_entries.remove(entry)
            else:
                if entry in self._custom_entries:
                    self._custom_entries.remove(entry)
            row_w.deleteLater()
            QTimer.singleShot(10, self._refresh_preview)

        del_btn.clicked.connect(_remove)

        row_h.addWidget(key_e, 2)
        row_h.addWidget(QLabel(":"), 0)
        row_h.addWidget(val_e, 3)
        row_h.addWidget(del_btn, 0)

        # Вставляем перед stretch-ом
        idx = target_layout.count() - 1
        target_layout.insertWidget(idx, row_w)

        if target_entries is not None:
            target_entries.append(entry)
        else:
            self._custom_entries.append(entry)

        self._refresh_preview()

    # ── Доп. поля — вложенные секции ────────────────────────────

    def _add_custom_group(self):
        """Добавляет вложенную секцию с произвольным числом под-полей."""
        group_entries: list = []    # ('flat', key_e, val_e)

        outer = QWidget()
        outer.setStyleSheet(
            "QWidget#groupOuter{border:1px solid rgba(128,128,128,0.35);"
            "border-radius:5px;background:rgba(128,128,128,0.04);}")
        outer.setObjectName("groupOuter")

        outer_v = QVBoxLayout(outer)
        outer_v.setContentsMargins(6, 6, 6, 6)
        outer_v.setSpacing(3)

        # ── Заголовок секции ──
        hdr = QHBoxLayout()
        name_e = QLineEdit()
        name_e.setPlaceholderText("имя секции")
        name_e.textChanged.connect(self._refresh_preview)

        del_group_btn = QPushButton("✕ Секция")
        del_group_btn.setFixedHeight(22)
        del_group_btn.setStyleSheet(
            "color:#cc0000;font-size:10px;border:none;background:transparent;font-weight:bold;")

        hdr.addWidget(QLabel("Секция:"))
        hdr.addWidget(name_e, 1)
        hdr.addWidget(del_group_btn)
        outer_v.addLayout(hdr)

        # ── Под-поля ──
        sub_container = QWidget()
        sub_layout = QVBoxLayout(sub_container)
        sub_layout.setContentsMargins(4, 0, 0, 0)
        sub_layout.setSpacing(2)
        sub_layout.addStretch()
        outer_v.addWidget(sub_container)

        # Кнопка добавить под-поле
        add_sub_btn = QPushButton("  + под-поле")
        add_sub_btn.setFixedHeight(20)
        add_sub_btn.setStyleSheet("font-size:10px;border:none;background:transparent;color:#888;")
        add_sub_btn.clicked.connect(
            lambda: self._add_custom_field(sub_layout, group_entries))
        outer_v.addWidget(add_sub_btn)

        group_entry = ('group', name_e, group_entries)

        def _remove_group():
            if group_entry in self._custom_entries:
                self._custom_entries.remove(group_entry)
            outer.deleteLater()
            QTimer.singleShot(10, self._refresh_preview)

        del_group_btn.clicked.connect(_remove_group)

        idx = self._custom_layout.count() - 1
        self._custom_layout.insertWidget(idx, outer)
        self._custom_entries.append(group_entry)
        self._refresh_preview()

    def _remove_custom_field(self, widget, entry_pair):
        """Устаревший метод — оставлен для совместимости."""
        if entry_pair in self._custom_entries:
            self._custom_entries.remove(entry_pair)
        widget.deleteLater()
        QTimer.singleShot(10, self._refresh_preview)

    # ── Генерация YAML ───────────────────────────────────────────

    def _generate(self) -> str:
        lines = ["---"]

        # file
        fname = self._edit_file.text().strip()
        if fname:
            lines.append(f"file: {fname}")

        # path
        path = self._edit_path.text().strip()
        if path:
            lines.append(f'path: "{path}"')

        # author
        author = self._edit_author.text().strip()
        if author:
            lines.append(f"author: {author}")

        # created
        now = datetime.now()
        time_mode = self._cb_time.currentText()
        if time_mode == "Дата + время":
            lines.append(f"created: {now.strftime('%Y-%m-%d %H:%M')}")
        elif time_mode == "Только дата":
            lines.append(f"created: {now.strftime('%Y-%m-%d')}")
        elif time_mode == "Только время":
            lines.append(f"created: {now.strftime('%H:%M')}")

        # status
        status = self._cb_status.currentText().strip()
        if status:
            lines.append(f"status: {status}")

        # tags
        raw_tags = self._edit_tags.text().strip()
        if raw_tags:
            tags = [t.strip() for t in raw_tags.split(',') if t.strip()]
            lines.append(f"tags: [{', '.join(tags)}]")

        # details
        details = self._edit_details.text().strip()
        if details:
            lines.append(f"details: {details}")

        # custom entries (flat + nested groups)
        for entry in self._custom_entries:
            if entry[0] == 'flat':
                _, key_e, val_e = entry
                k = key_e.text().strip()
                v = val_e.text().strip()
                if k:
                    lines.append(f"{k}: {v}")
            elif entry[0] == 'group':
                _, name_e, sub_entries = entry
                name = name_e.text().strip()
                if not name:
                    continue
                lines.append(f"{name}:")
                for sub in sub_entries:
                    if sub[0] == 'flat':
                        _, sk, sv = sub
                        k = sk.text().strip()
                        v = sv.text().strip()
                        if k:
                            lines.append(f"  {k}: {v}")

        lines.append("---")
        return "\n".join(lines)

    def _refresh_preview(self):
        self._preview.setPlainText(self._generate())

    # ── Вставка ──────────────────────────────────────────────────

    def _apply(self):
        yaml_block = self._generate()
        # После закрывающего --- — пустая строка перед остальным текстом
        insert_text = yaml_block + "\n\n"

        full_text = self._editor.toPlainText()

        # Проверяем, есть ли уже frontmatter в начале
        fm_pattern = re.compile(r'^---\s*\n.*?\n---[ \t]*(\n|$)', re.DOTALL)
        if fm_pattern.match(full_text):
            reply = QMessageBox.question(
                self, "Front Matter уже существует",
                "В документе уже есть YAML Front Matter.\n\nЗаменить его?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply != QMessageBox.StandardButton.Yes:
                return
            # Заменяем существующий блок
            new_text = fm_pattern.sub(insert_text, full_text, count=1)
            self._editor.setPlainText(new_text)
        else:
            # Вставляем в самое начало
            cursor = self._editor.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.Start)
            cursor.insertText(insert_text)
            self._editor.setTextCursor(cursor)

        self.accept()