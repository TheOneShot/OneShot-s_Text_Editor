# modules/settings.py
# Диалог глубоких настроек приложения.
# Горячие настройки — в тулбаре (toolbar.py).
# Здесь будут: кастомный CSS, пресеты, расширенные опции компонентов.

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QScrollArea,
    QWidget, QPushButton,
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
        main_layout = QVBoxLayout(container)
        main_layout.setSpacing(0)
        main_layout.addStretch()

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
        pass

    def get_settings(self) -> dict:
        """Возвращает настройки из диалога."""
        return {}