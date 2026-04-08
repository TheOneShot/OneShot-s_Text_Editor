# modules/settings.py
# Диалог глубоких настроек приложения.
# Горячие настройки — в тулбаре (toolbar.py).
# Здесь будут: кастомный CSS, пресеты, расширенные опции компонентов.

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QScrollArea,
    QWidget, QPushButton, QLabel, QCheckBox, QFrame,
)
from PyQt6.QtCore import Qt


class SettingsDialog(QDialog):
    """
    Диалог расширенных настроек MD Editor.

    Планируется:
        - Кастомный CSS для превью
        - Сохранение / загрузка пресетов
        - Расширенные настройки каждого модуля
    """

    def __init__(self, parent=None, embedded: bool = False):
        """
        embedded=False — обычный модальный диалог.
        embedded=True  — встроенный виджет в _right_stack (без рамки диалога,
                         без кнопок OK/Отмена, применяет настройки живо).
        """
        super().__init__(parent)
        self._embedded = embedded
        if not embedded:
            self.setWindowTitle("Настройки")
            self.setModal(True)
            self.setMinimumSize(500, 600)
        self.main_window = parent

        # ── Скроллируемая область ────────────────────────────────────
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        container = QWidget()
        self._main_layout = QVBoxLayout(container)
        self._main_layout.setSpacing(0)

        # ── Секция «Устаревшие возможности» ──────────────────────────
        self._build_legacy_section()

        self._main_layout.addStretch()

        scroll.setWidget(container)

        # ── Кнопки (только в диалоговом режиме) ─────────────────────
        final_layout = QVBoxLayout(self)
        final_layout.addWidget(scroll)

        if not embedded:
            btn_row = QHBoxLayout()
            self.btn_apply = QPushButton("Применить")
            self.btn_apply.clicked.connect(self._apply)
            self.btn_ok = QPushButton("OK")
            self.btn_ok.clicked.connect(self.accept)
            self.btn_cancel = QPushButton("Отмена")
            self.btn_cancel.clicked.connect(self.reject)
            btn_row.addWidget(self.btn_apply)
            btn_row.addStretch()
            btn_row.addWidget(self.btn_ok)
            btn_row.addWidget(self.btn_cancel)
            final_layout.addLayout(btn_row)

    # ─────────────────────────────────────────────────────────────────
    # Секция Legacy
    # ─────────────────────────────────────────────────────────────────

    def _build_legacy_section(self):
        """Строит секцию «Устаревшие возможности» с флажком Canvas."""
        # Разделитель
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setFrameShadow(QFrame.Shadow.Sunken)
        self._main_layout.addWidget(line)

        # Контейнер секции
        section = QWidget()
        vbox = QVBoxLayout(section)
        vbox.setContentsMargins(12, 10, 12, 10)
        vbox.setSpacing(6)

        # Заголовок
        title = QLabel("🗄️  Устаревшие возможности (Legacy)")
        title.setStyleSheet("font-weight: bold; font-size: 13px;")
        vbox.addWidget(title)

        # Пояснение
        hint = QLabel(
            "Функции ниже находятся в режиме легаси и по умолчанию отключены.\n"
            "Изменения вступают в силу после перезапуска приложения."
        )
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #888; font-size: 11px;")
        vbox.addWidget(hint)

        # Флажок Canvas
        mw = self.main_window
        current_val = mw.settings.get('canvas_legacy_enabled', False) if mw else False
        self._cb_canvas = QCheckBox("Включить Бесконечный Холст (Canvas)")
        self._cb_canvas.setChecked(current_val)
        self._cb_canvas.setToolTip(
            "Включает модуль Canvas из каталога legacy/.\n"
            "Требует перезапуска приложения."
        )
        self._cb_canvas.stateChanged.connect(self._on_canvas_legacy_toggled)
        vbox.addWidget(self._cb_canvas)

        self._main_layout.addWidget(section)

    def _on_canvas_legacy_toggled(self, state: int):
        """Сохраняет флаг canvas_legacy_enabled в настройках."""
        mw = self.main_window
        if not mw:
            return
        enabled = bool(state)
        mw.settings['canvas_legacy_enabled'] = enabled
        if hasattr(mw, 'save_settings'):
            mw.save_settings()
        msg = (
            "✅ Canvas (legacy) будет включён после перезапуска."
            if enabled else
            "🚫 Canvas (legacy) будет отключён после перезапуска."
        )
        if hasattr(mw, 'status') and mw.status:
            mw.status.showMessage(msg, 5000)
        print(msg)

    # ─────────────────────────────────────────────────────────────────
    # Внутренние методы
    # ─────────────────────────────────────────────────────────────────

    def _apply(self):
        """Применяет настройки без закрытия диалога."""
        if self.main_window:
            self.main_window.apply_settings_changes(self.get_settings())

    # ─────────────────────────────────────────────────────────────────
    # Публичный API (для совместимости с main.py)
    # ─────────────────────────────────────────────────────────────────

    def set_settings(self, settings: dict):
        """Внешняя загрузка настроек (вызывается из main.py)."""
        val = settings.get('canvas_legacy_enabled')
        if val is not None and hasattr(self, '_cb_canvas'):
            self._cb_canvas.blockSignals(True)
            self._cb_canvas.setChecked(bool(val))
            self._cb_canvas.blockSignals(False)

    def get_settings(self) -> dict:
        """Возвращает настройки из диалога."""
        result = {}
        if hasattr(self, '_cb_canvas'):
            result['canvas_legacy_enabled'] = self._cb_canvas.isChecked()
        return result