"""
canvas.py — Визуальный холст блок-заметок для MD-Editor.
Файлы холста хранятся в формате .json.

Структура .json (v2):
{
    "version": 2,
    "grid": {"type": "dots", "scale": 24, "snap": true, "snap_blocks": true},
    "blocks": [{id, x, y, w, h, z_layer, title, body, border_color, nodes}],
    "arrows": [{id, from_node, to_node, direction, bend_type,
                cp1_dx, cp1_dy, cp2_dx, cp2_dy, label, color_mode, color}],
    "texts":  [{id, text, x, y, color, font_size}],
    "images": [{id, x, y, w, h, path, b64}]
}
"""

import base64
import json
import math
import os
import re
import uuid

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QPushButton, QLabel,
    QGraphicsScene, QGraphicsView, QGraphicsItem, QGraphicsEllipseItem,
    QGraphicsPathItem, QGraphicsTextItem, QGraphicsLineItem,
    QMenu, QDialog, QFormLayout, QSpinBox, QSlider, QLineEdit,
    QDialogButtonBox, QTabBar, QApplication, QMessageBox, QSizePolicy,
    QSplitter, QStatusBar, QInputDialog, QFileDialog, QComboBox,
    QCheckBox, QRadioButton, QButtonGroup, QStackedWidget, QGraphicsPixmapItem,
    QGraphicsRectItem, QFrame
)
from PyQt6.QtCore import (
    Qt, QRectF, QPointF, QSizeF, QSize, QTimer, pyqtSignal, QObject,
    QSettings, QLineF, QByteArray
)
try:
    from PyQt6.QtGui import QNativeGestureEvent as _QNativeGestureEvent
    _HAS_NATIVE_GESTURE = True
except ImportError:
    _HAS_NATIVE_GESTURE = False
from PyQt6.QtGui import (
    QPainter, QPainterPath, QPainterPathStroker, QColor, QPen, QBrush, QFont,
    QLinearGradient, QPalette, QFontMetrics, QPolygonF, QTransform,
    QPixmap, QKeySequence, QShortcut
)

# ──────────────────────────────────────────────────────────────────
# Константы
# ──────────────────────────────────────────────────────────────────

SIDES = ('top', 'right', 'bottom', 'left')

CANVAS_JSON_TEMPLATE = {
    "version": 2,
    "grid": {"type": "dots", "scale": 24, "snap": True, "snap_blocks": True},
    "blocks": [],
    "arrows": [],
    "texts": [],
    "images": []
}

SNAP_BLOCK_DIST = 14   # px — дистанция притяжения к другим блокам
STICKY_THRESHOLD = 0.45  # доля площади перекрытия для «прилипания»


def _gen_id():
    return str(uuid.uuid4())[:8]


# Теги используют @ или $ (не #, чтобы не конфликтовать с Markdown/JSON)
TAG_RE = re.compile(r'(?<![A-Za-z0-9_])[@$]([A-Za-z0-9_а-яА-ЯёЁ]+)')


def extract_tags(text: str) -> list[str]:
    """Извлечь теги вида @tag или $tag из текста."""
    return [m.lower() for m in TAG_RE.findall(text)]


# ──────────────────────────────────────────────────────────────────
# Диалог выбора цвета (RGB / HEX / CMYK)
# ──────────────────────────────────────────────────────────────────

class ColorPickerDialog(QDialog):
    """Выбор цвета через RGB, HEX или CMYK."""

    def __init__(self, initial_color=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Выбор цвета")
        self.setFixedSize(360, 380)
        self._color = QColor(initial_color) if initial_color else QColor("#4a90d9")
        self._blocked = False
        self._build_ui()
        self._sync_from_color()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setSpacing(8)

        self.preview = QLabel()
        self.preview.setFixedHeight(36)
        self.preview.setAutoFillBackground(True)
        root.addWidget(self.preview)

        tabs = QTabWidget()
        root.addWidget(tabs)

        # ── RGB ──
        rw = QWidget(); rl = QFormLayout(rw)
        self.sliders = {}; self.spins = {}
        for ch, label in [('r', 'R'), ('g', 'G'), ('b', 'B')]:
            sl = QSlider(Qt.Orientation.Horizontal); sl.setRange(0, 255)
            sp = QSpinBox(); sp.setRange(0, 255)
            row = QWidget(); row_l = QHBoxLayout(row); row_l.setContentsMargins(0, 0, 0, 0)
            row_l.addWidget(sl); row_l.addWidget(sp)
            rl.addRow(label, row)
            self.sliders[ch] = sl; self.spins[ch] = sp
            sl.valueChanged.connect(lambda v, c=ch: (
                self.spins[c].blockSignals(True), self.spins[c].setValue(v),
                self.spins[c].blockSignals(False), self._from_rgb()))
            sp.valueChanged.connect(lambda v, c=ch: (
                self.sliders[c].blockSignals(True), self.sliders[c].setValue(v),
                self.sliders[c].blockSignals(False), self._from_rgb()))
        tabs.addTab(rw, "RGB")

        # ── HEX ──
        hw = QWidget(); hl = QFormLayout(hw)
        self.hex_edit = QLineEdit(); self.hex_edit.setPlaceholderText("#RRGGBB")
        self.hex_edit.editingFinished.connect(self._from_hex)
        hl.addRow("HEX:", self.hex_edit)
        tabs.addTab(hw, "HEX")

        # ── CMYK ──
        cw = QWidget(); cl = QFormLayout(cw)
        self.cmyk_spins = {}
        for ch, lbl in [('c', 'C'), ('m', 'M'), ('y', 'Y'), ('k', 'K')]:
            sp = QSpinBox(); sp.setRange(0, 100); sp.setSuffix("%")
            cl.addRow(lbl, sp)
            self.cmyk_spins[ch] = sp
            sp.valueChanged.connect(self._from_cmyk)
        tabs.addTab(cw, "CMYK")

        btns = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        root.addWidget(btns)

    def _sync_from_color(self):
        if self._blocked:
            return
        self._blocked = True
        c = self._color
        for ch, val in [('r', c.red()), ('g', c.green()), ('b', c.blue())]:
            self.sliders[ch].setValue(val)
            self.spins[ch].setValue(val)
        self.hex_edit.setText(c.name())
        r, g, b = c.red() / 255, c.green() / 255, c.blue() / 255
        k = 1 - max(r, g, b)
        if k < 1:
            cv = (1 - r - k) / (1 - k); mv = (1 - g - k) / (1 - k); yv = (1 - b - k) / (1 - k)
        else:
            cv = mv = yv = 0
        for ch, v in [('c', cv), ('m', mv), ('y', yv), ('k', k)]:
            self.cmyk_spins[ch].setValue(int(v * 100))
        pal = self.preview.palette()
        pal.setColor(QPalette.ColorRole.Window, c)
        self.preview.setPalette(pal)
        self._blocked = False

    def _from_rgb(self):
        if self._blocked: return
        self._color = QColor(self.spins['r'].value(), self.spins['g'].value(), self.spins['b'].value())
        self._sync_from_color()

    def _from_hex(self):
        c = QColor(self.hex_edit.text().strip())
        if c.isValid():
            self._color = c
            self._sync_from_color()

    def _from_cmyk(self):
        if self._blocked: return
        c = self.cmyk_spins['c'].value() / 100
        m = self.cmyk_spins['m'].value() / 100
        y = self.cmyk_spins['y'].value() / 100
        k = self.cmyk_spins['k'].value() / 100
        self._color = QColor(int(255*(1-c)*(1-k)), int(255*(1-m)*(1-k)), int(255*(1-y)*(1-k)))
        self._sync_from_color()

    @property
    def color(self):
        return self._color

    @staticmethod
    def get_color(initial=None, parent=None):
        if isinstance(initial, QColor):
            initial = initial.name()
        dlg = ColorPickerDialog(initial, parent)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            return dlg.color
        return None


# ──────────────────────────────────────────────────────────────────
# Диалог настроек сетки
# ──────────────────────────────────────────────────────────────────

class GridSettingsDialog(QDialog):
    def __init__(self, grid_type="dots", grid_scale=24,
                 snap=True, snap_blocks=True, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Настройки сетки")
        self.setFixedSize(280, 220)
        lay = QFormLayout(self)

        self.type_combo = QComboBox()
        self.type_combo.addItems(["dots", "lines", "none"])
        self.type_combo.setCurrentText(grid_type)
        lay.addRow("Тип сетки:", self.type_combo)

        self.scale_spin = QSpinBox()
        self.scale_spin.setRange(8, 128)
        self.scale_spin.setValue(grid_scale)
        self.scale_spin.setSuffix(" px")
        lay.addRow("Масштаб:", self.scale_spin)

        self.snap_check = QCheckBox("Привязка к сетке")
        self.snap_check.setChecked(snap)
        lay.addRow(self.snap_check)

        self.snap_blocks_check = QCheckBox("Привязка к блокам")
        self.snap_blocks_check.setChecked(snap_blocks)
        lay.addRow(self.snap_blocks_check)

        btns = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        lay.addRow(btns)

    @property
    def grid_type(self): return self.type_combo.currentText()
    @property
    def grid_scale(self): return self.scale_spin.value()
    @property
    def snap(self): return self.snap_check.isChecked()
    @property
    def snap_blocks(self): return self.snap_blocks_check.isChecked()


# ──────────────────────────────────────────────────────────────────
# Узел соединения (NodePoint)
# ──────────────────────────────────────────────────────────────────

class NodePoint(QGraphicsEllipseItem):
    """Точка-узел на грани блока для создания соединений."""

    RADIUS      = 5   # визуальный радиус
    HIT_RADIUS  = 10  # расширенная зона клика (чтобы стрелки не блокировали)

    def __init__(self, block, side, index):
        r = self.RADIUS
        super().__init__(-r, -r, r * 2, r * 2)
        self.block = block
        self.side = side
        self.index = index
        self.connections = []

        self.setParentItem(block)
        self.setAcceptHoverEvents(True)
        self.setZValue(30)   # выше стрелок (21) и блоков (5+)
        self.setFlags(QGraphicsItem.GraphicsItemFlag.ItemIgnoresParentOpacity)

        self._pen_normal = QPen(QColor("#7a7a7a"), 1.2)
        self._pen_hover  = QPen(QColor("#ffffff"), 1.8)
        self._brush_normal = QBrush(QColor("#3a3a4a"))
        self._brush_hover  = QBrush(QColor("#007acc"))
        self.setPen(self._pen_normal)
        self.setBrush(self._brush_normal)

    def shape(self):
        """Расширенная зона для событий мыши — больше видимого кружка."""
        hr = self.HIT_RADIUS
        path = QPainterPath()
        path.addEllipse(QRectF(-hr, -hr, hr * 2, hr * 2))
        return path

    @property
    def node_id(self):
        return f"{self.block.block_id}.{self.side}.{self.index}"

    def scene_center(self):
        return self.mapToScene(QPointF(0, 0))

    def hoverEnterEvent(self, e):
        self.setPen(self._pen_hover)
        self.setBrush(self._brush_hover)
        self.setTransformOriginPoint(0, 0)
        self.setScale(1.4)
        if e:
            super().hoverEnterEvent(e)

    def hoverLeaveEvent(self, e):
        self.setPen(self._pen_normal)
        self.setBrush(self._brush_normal)
        self.setScale(1.0)
        if e:
            super().hoverLeaveEvent(e)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            scene = self.scene()
            if isinstance(scene, CanvasScene):
                scene.start_connection(self)
            e.accept()
        else:
            super().mousePressEvent(e)


# ──────────────────────────────────────────────────────────────────
# Блок-заметка (NoteBlock)
# ──────────────────────────────────────────────────────────────────

class NoteBlock(QGraphicsItem):
    """Перемещаемый, масштабируемый блок с заголовком и телом текста."""

    MIN_W = 160
    MIN_H = 110
    TITLE_H = 32
    CORNER = 9
    HANDLE = 10

    def __init__(self, block_id=None, title="Заметка", body="",
                 x=0.0, y=0.0, w=220.0, h=150.0,
                 border_color="#4a90d9", nodes_config=None, z_layer=0):
        super().__init__()
        self.block_id = block_id or _gen_id()
        self._w = max(float(w), self.MIN_W)
        self._h = max(float(h), self.MIN_H)
        self.border_color = QColor(border_color)
        self.z_layer = int(z_layer)

        # ── Новые свойства ──
        self._locked = False          # Блок зафиксирован (нельзя двигать/редактировать)
        self._user_opacity = 1.0      # Пользовательская прозрачность (0.0-1.0)
        self._filter_dim = False      # Приглушён фильтром тегов

        # Parent-child (sticky collisions)
        self._parent_block = None
        self._children: list['NoteBlock'] = []
        self._prev_pos = QPointF(x, y)

        # Body/text theme colors
        self._bg_color = QColor(40, 40, 50)
        self._text_color = QColor(210, 210, 210)
        self._title_text_color = QColor(255, 255, 255)

        self.setPos(x, y)
        self.setFlags(
            QGraphicsItem.GraphicsItemFlag.ItemIsMovable |
            QGraphicsItem.GraphicsItemFlag.ItemIsSelectable |
            QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges
        )
        self.setAcceptHoverEvents(True)
        self._apply_z()

        # ── Текстовые поля ──
        self._title_item = QGraphicsTextItem(self)
        self._title_item.setDefaultTextColor(self._title_text_color)
        self._title_item.setTextInteractionFlags(Qt.TextInteractionFlag.TextEditorInteraction)
        self._title_item.setPlainText(title)
        self._title_item.setZValue(6)
        f = QFont(); f.setBold(True); f.setPointSize(9)
        self._title_item.setFont(f)
        self._title_item.document().contentsChanged.connect(self._on_text_changed)

        self._body_item = QGraphicsTextItem(self)
        self._body_item.setDefaultTextColor(self._text_color)
        self._body_item.setTextInteractionFlags(Qt.TextInteractionFlag.TextEditorInteraction)
        self._body_item.setPlainText(body)
        self._body_item.setZValue(6)
        self._body_item.document().contentsChanged.connect(self._on_text_changed)

        self._update_title_color()

        # ── Узлы ──
        self._nodes_config = nodes_config or {s: 1 for s in SIDES}
        self._node_items: dict[str, NodePoint] = {}
        self._rebuild_nodes()

        # ── Resize state ──
        self._resizing = False
        self._res_start_mouse = QPointF()
        self._res_start_size = (self._w, self._h)

        self._relayout()

    def _apply_z(self):
        self.setZValue(5 + self.z_layer)

    # ── Layout ──────────────────────────────────────────────────

    def _relayout(self):
        w, th = self._w, self.TITLE_H
        self._title_item.document().setTextWidth(w - 16)
        self._title_item.setPos(8, 4)
        self._body_item.document().setTextWidth(w - 16)
        self._body_item.setPos(8, th + 4)
        self._position_nodes()

    def _rebuild_nodes(self):
        for node in list(self._node_items.values()):
            scene = node.scene()
            if scene:
                scene.removeItem(node)
            else:
                node.setParentItem(None)
        self._node_items.clear()

        for side in SIDES:
            count = max(1, self._nodes_config.get(side, 1))
            for i in range(count):
                node = NodePoint(self, side, i)
                self._node_items[node.node_id] = node

        self._position_nodes()

    def _position_nodes(self):
        w, h = self._w, self._h
        for nid, node in self._node_items.items():
            count = max(1, self._nodes_config.get(node.side, 1))
            t = (node.index + 1) / (count + 1)
            if node.side == 'top':
                node.setPos(t * w, 0)
            elif node.side == 'bottom':
                node.setPos(t * w, h)
            elif node.side == 'left':
                node.setPos(0, t * h)
            elif node.side == 'right':
                node.setPos(w, t * h)

    # ── QGraphicsItem overrides ──────────────────────────────────

    def boundingRect(self):
        pad = 6
        return QRectF(-pad, -pad, self._w + pad * 2, self._h + pad * 2)

    def paint(self, painter, option, widget=None):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h, th, cr = self._w, self._h, self.TITLE_H, self.CORNER

        # Shadow
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(0, 0, 0, 45))
        painter.drawRoundedRect(QRectF(3, 3, w, h), cr, cr)

        # Body
        painter.setBrush(QBrush(self._bg_color))
        pen_w = 2.5 if self.isSelected() else 1.8
        painter.setPen(QPen(self.border_color, pen_w))
        painter.drawRoundedRect(QRectF(0, 0, w, h), cr, cr)

        # Title bar gradient
        title_grad = QLinearGradient(0, 0, 0, th)
        tc = QColor(self.border_color); tc.setAlpha(210)
        tc2 = QColor(self.border_color); tc2.setAlpha(120)
        title_grad.setColorAt(0, tc)
        title_grad.setColorAt(1, tc2)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(title_grad))

        clip_path = QPainterPath()
        clip_path.addRoundedRect(QRectF(0, 0, w, h), cr, cr)
        painter.setClipPath(clip_path)
        painter.drawRect(QRectF(0, 0, w, th))
        painter.setClipping(False)

        # Separator
        painter.setPen(QPen(self.border_color.darker(130), 1))
        painter.drawLine(QPointF(0, th), QPointF(w, th))

        # Resize handle
        if self.isSelected() or self._resizing:
            hs = self.HANDLE
            painter.setPen(Qt.PenStyle.NoPen)
            hc = QColor(self.border_color); hc.setAlpha(200)
            painter.setBrush(hc)
            tri = QPolygonF([
                QPointF(w - hs, h),
                QPointF(w, h - hs),
                QPointF(w, h)
            ])
            painter.drawPolygon(tri)

        # Sticky child indicator
        if self._parent_block is not None:
            painter.setPen(QPen(QColor("#ffaa00"), 1.5, Qt.PenStyle.DotLine))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(QRectF(1, 1, w - 2, h - 2), cr - 1, cr - 1)

        # Z-layer badge (if non-zero)
        if self.z_layer != 0:
            painter.setPen(QPen(QColor(self.border_color).lighter(140)))
            painter.setFont(QFont("Arial", 7))
            z_text = f"z{self.z_layer}"
            painter.drawText(QRectF(w - 26, 3, 23, 12),
                             Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                             z_text)

        # Lock icon
        if self._locked:
            painter.setPen(QPen(QColor("#ffcc44"), 1.2))
            painter.setFont(QFont("Arial", 9))
            painter.drawText(QRectF(4, 3, 16, 16),
                             Qt.AlignmentFlag.AlignCenter, "🔒")

        # Tag badges
        tags = self.get_tags()
        if tags:
            tag_font = QFont("Arial", 7)
            tag_font.setBold(True)
            painter.setFont(tag_font)
            fm = QFontMetrics(tag_font)
            x_off = 6.0
            y_off = h - 14.0
            for tag in tags[:6]:  # Не более 6 тегов
                label = f"@{tag}" if not tag.startswith('@') else tag
                tw = fm.horizontalAdvance(label) + 8
                if x_off + tw > w - 6:
                    break
                badge_rect = QRectF(x_off, y_off, tw, 11)
                # Фон бейджа — акцентный цвет блока с прозрачностью
                badge_color = QColor(self.border_color)
                badge_color.setAlpha(180)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QBrush(badge_color))
                painter.drawRoundedRect(badge_rect, 3, 3)
                # Текст бейджа
                lum = 0.299 * badge_color.red() + 0.587 * badge_color.green() + 0.114 * badge_color.blue()
                painter.setPen(QPen(QColor("#1a1a1a") if lum > 130 else QColor("#ffffff")))
                painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, label)
                x_off += tw + 4

    def _handle_rect(self):
        hs = self.HANDLE
        return QRectF(self._w - hs - 2, self._h - hs - 2, hs + 2, hs + 2)

    def hoverMoveEvent(self, e):
        if self._handle_rect().contains(e.pos()):
            self.setCursor(Qt.CursorShape.SizeFDiagCursor)
        else:
            self.setCursor(Qt.CursorShape.SizeAllCursor)

    def hoverLeaveEvent(self, e):
        self.setCursor(Qt.CursorShape.ArrowCursor)
        super().hoverLeaveEvent(e)

    def mousePressEvent(self, e):
        if self._locked:
            e.ignore()
            return
        if e.button() == Qt.MouseButton.LeftButton and self._handle_rect().contains(e.pos()):
            self._resizing = True
            self._res_start_mouse = e.scenePos()
            self._res_start_size = (self._w, self._h)
            e.accept()
            return
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        if self._resizing:
            d = e.scenePos() - self._res_start_mouse
            new_w = max(self.MIN_W, self._res_start_size[0] + d.x())
            new_h = max(self.MIN_H, self._res_start_size[1] + d.y())
            self.prepareGeometryChange()
            self._w, self._h = new_w, new_h
            self._relayout()
            self.update()
            self._notify_connections()
            e.accept()
        else:
            super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):
        if self._resizing:
            self._resizing = False
            sc = self.scene()
            if sc:
                sc.changed_signal.emit()
            e.accept()
        else:
            super().mouseReleaseEvent(e)
            # Check sticky collisions after drop
            self._check_sticky_collision()

    def itemChange(self, change, value):
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionChange:
            value = self._apply_snap(value)

        if change == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged:
            delta = value - self._prev_pos
            self._prev_pos = QPointF(value)
            self._notify_connections()
            # Move children together with parent
            for child in list(self._children):
                if child.scene():
                    child.setPos(child.pos() + delta)

        return super().itemChange(change, value)

    def _apply_snap(self, pos: QPointF) -> QPointF:
        """Применяет snap-to-grid и snap-to-blocks."""
        scene = self.scene()
        if not scene:
            return pos

        # Snap to grid
        if getattr(scene, 'snap_to_grid', False):
            gs = getattr(scene, 'grid_scale', 24)
            if gs and gs > 0 and gs >= 4:  # Защита от деления на ноль
                pos = QPointF(
                    round(pos.x() / gs) * gs,
                    round(pos.y() / gs) * gs
                )

        # Snap to other blocks
        if getattr(scene, 'snap_to_blocks', True):
            snap_x = None
            snap_y = None
            min_dx = SNAP_BLOCK_DIST
            min_dy = SNAP_BLOCK_DIST

            my_right  = pos.x() + self._w
            my_bottom = pos.y() + self._h

            for block in scene._blocks.values():
                if block is self:
                    continue
                br = block.sceneBoundingRect()
                ox_list = [br.left(), br.right()]
                oy_list = [br.top(), br.bottom()]

                for my_x, offset_x in [(pos.x(), 0.0), (my_right, self._w)]:
                    for ox in ox_list:
                        dx = abs(my_x - ox)
                        if dx < min_dx:
                            min_dx = dx
                            snap_x = ox - offset_x

                for my_y, offset_y in [(pos.y(), 0.0), (my_bottom, self._h)]:
                    for oy in oy_list:
                        dy = abs(my_y - oy)
                        if dy < min_dy:
                            min_dy = dy
                            snap_y = oy - offset_y

            if snap_x is not None:
                pos.setX(snap_x)
            if snap_y is not None:
                pos.setY(snap_y)

        return pos

    def _notify_connections(self):
        seen = set()
        for node in self._node_items.values():
            for conn in node.connections:
                if id(conn) not in seen:
                    conn.update_path()
                    seen.add(id(conn))

    # ── Sticky collisions ────────────────────────────────────────

    def _check_sticky_collision(self):
        """После перетаскивания проверяем прилипание к другим блокам."""
        scene = self.scene()
        if not scene:
            return

        my_rect = self.sceneBoundingRect()
        my_area = my_rect.width() * my_rect.height()
        if my_area <= 0:
            return  # Защита от нулевой площади

        # Отцепляемся, если уехали от родителя
        if self._parent_block is not None:
            parent_rect = self._parent_block.sceneBoundingRect()
            intersect = my_rect.intersected(parent_rect)
            overlap_area = (intersect.width() * intersect.height()
                            if not intersect.isEmpty() else 0.0)
            if overlap_area < my_area * 0.25:
                if self in self._parent_block._children:
                    self._parent_block._children.remove(self)
                self._parent_block = None

        if self._parent_block is not None:
            return

        best_block = None
        best_overlap = 0.0

        for block in scene._blocks.values():
            # Защита от циклических зависимостей
            if block is self or block in self._children or (self._parent_block and block is self._parent_block):
                continue
            other_rect = block.sceneBoundingRect()
            intersect = my_rect.intersected(other_rect)
            if intersect.isEmpty():
                continue
            overlap_area = intersect.width() * intersect.height()
            if overlap_area <= 0:  # Защита от нулевого пересечения
                continue
            overlap_pct = overlap_area / my_area if my_area > 0 else 0
            if overlap_pct > STICKY_THRESHOLD and overlap_area > best_overlap:
                best_overlap = overlap_area
                best_block = block

        if best_block is not None:
            # Кто выше по Z — тот дочерний
            if self.z_layer >= best_block.z_layer:
                self._parent_block = best_block
                if self not in best_block._children:
                    best_block._children.append(self)
            else:
                # Защита: не создаём циклы
                if best_block._parent_block is None and best_block not in self._children:
                    best_block._parent_block = self
                    if best_block not in self._children:
                        self._children.append(best_block)
            scene.changed_signal.emit()

    def detach_from_parent(self):
        if self._parent_block:
            if self in self._parent_block._children:
                self._parent_block._children.remove(self)
            self._parent_block = None
            sc = self.scene()
            if sc:
                sc.changed_signal.emit()

    # ── Context menu ──────────────────────────────────────────────

    def contextMenuEvent(self, e):
        menu = QMenu()
        act_color = menu.addAction("🎨 Цвет окантовки…")

        # Блокировка
        act_lock = menu.addAction("🔒 Зафиксировать" if not self._locked else "🔓 Разблокировать")

        # Прозрачность
        act_opacity = menu.addAction(f"👁 Прозрачность… ({int(self._user_opacity * 100)}%)")

        menu.addSeparator()
        layer_menu = menu.addMenu("🗂 Слой")
        act_layer_up   = layer_menu.addAction("▲ Выше")
        act_layer_down = layer_menu.addAction("▼ Ниже")
        layer_menu.addSeparator()
        act_layer_top  = layer_menu.addAction("⬆ На передний план")
        act_layer_bot  = layer_menu.addAction("⬇ На задний план")
        layer_menu.addSeparator()
        act_detach = layer_menu.addAction("⛓ Отцепить от родителя")
        act_detach.setEnabled(self._parent_block is not None)

        # Узлы
        nodes_menu = menu.addMenu("🔵 Узлы на гранях")
        side_actions = {}
        for side in SIDES:
            sm = nodes_menu.addMenu(f"  {side.capitalize()}")
            side_actions[side] = {}
            for n in [1, 2, 3, 4, 5, 6, 8]:
                a = sm.addAction(str(n))
                side_actions[side][a] = n

        menu.addSeparator()
        act_del = menu.addAction("🗑️ Удалить блок")

        action = menu.exec(e.screenPos())
        if not action:
            return

        if action == act_color:
            c = ColorPickerDialog.get_color(self.border_color)
            if c:
                self.border_color = c
                self._update_title_color()
                self.update()
                sc = self.scene()
                if sc: sc.changed_signal.emit()
        elif action == act_lock:
            self._locked = not self._locked
            # Включить/выключить перемещение
            self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, not self._locked)
            self._title_item.setTextInteractionFlags(
                Qt.TextInteractionFlag.NoTextInteraction if self._locked
                else Qt.TextInteractionFlag.TextEditorInteraction)
            self._body_item.setTextInteractionFlags(
                Qt.TextInteractionFlag.NoTextInteraction if self._locked
                else Qt.TextInteractionFlag.TextEditorInteraction)
            self.update()
            sc = self.scene()
            if sc: sc.changed_signal.emit()
        elif action == act_opacity:
            val, ok = QInputDialog.getInt(
                None, "Прозрачность блока",
                "Непрозрачность (0 = полностью прозрачный, 100 = непрозрачный):",
                int(self._user_opacity * 100), 10, 100, 5)
            if ok:
                self._user_opacity = val / 100.0
                self._update_opacity()
                sc = self.scene()
                if sc: sc.changed_signal.emit()
        elif action == act_layer_up:
            self.z_layer += 1
            self._apply_z(); self.update()
            sc = self.scene()
            if sc: sc.changed_signal.emit()
        elif action == act_layer_down:
            self.z_layer -= 1
            self._apply_z(); self.update()
            sc = self.scene()
            if sc: sc.changed_signal.emit()
        elif action == act_layer_top:
            scene = self.scene()
            if scene:
                max_z = max((b.z_layer for b in scene._blocks.values()), default=0)
                self.z_layer = max_z + 1
                self._apply_z(); self.update()
                scene.changed_signal.emit()
        elif action == act_layer_bot:
            scene = self.scene()
            if scene:
                min_z = min((b.z_layer for b in scene._blocks.values()), default=0)
                self.z_layer = min_z - 1
                self._apply_z(); self.update()
                scene.changed_signal.emit()
        elif action == act_detach:
            self.detach_from_parent()
        elif action == act_del:
            self._delete_self()
        else:
            for side, acts in side_actions.items():
                if action in acts:
                    count = acts[action]
                    # Проверяем, будут ли удалены соединения
                    connections_to_remove = []
                    for nid, node in list(self._node_items.items()):
                        if node.side == side and count < self._nodes_config.get(side, 1):
                            for conn in list(node.connections):
                                if conn not in connections_to_remove:
                                    connections_to_remove.append(conn)
                    
                    # Предупреждаем пользователя если соединения будут удалены
                    if connections_to_remove:
                        r = QMessageBox.question(
                            None, "Удаление узлов",
                            f"При уменьшении количества узлов на грани '{side}' будут удалены {len(connections_to_remove)} соединение(ния).\nПродолжить?",
                            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                        )
                        if r == QMessageBox.StandardButton.No:
                            return
                    
                    # Удаляем соединения
                    for conn in connections_to_remove:
                        conn._delete_self()
                    
                    # Обновляем конфиг
                    self._nodes_config[side] = count
                    self._rebuild_nodes()
                    self._relayout()
                    sc = self.scene()
                    if sc: sc.changed_signal.emit()
                    break

    def _delete_self(self):
        # Detach parent-child
        self.detach_from_parent()
        for child in list(self._children):
            child._parent_block = None
        self._children.clear()

        for node in list(self._node_items.values()):
            for conn in list(node.connections):
                conn._delete_self()
            node.connections.clear()

        sc = self.scene()
        if sc:
            if hasattr(sc, 'remove_block'):
                sc.remove_block(self)
            else:
                sc.removeItem(self)

    # ── Tags & Filter ─────────────────────────────────────────────

    def _on_text_changed(self):
        """Вызывается при изменении текста — уведомляем сцену (для обновления тегов)."""
        sc = self.scene()
        if sc and hasattr(sc, 'changed_signal'):
            sc.changed_signal.emit()
        self.update()  # Перерисовать бейджи тегов

    def get_tags(self) -> list[str]:
        """Вернуть все теги (@tag / $tag) из заголовка и тела блока."""
        title = self._title_item.toPlainText()
        body  = self._body_item.toPlainText()
        seen  = set()
        result = []
        for t in extract_tags(title) + extract_tags(body):
            if t not in seen:
                seen.add(t)
                result.append(t)
        return result

    def set_filter_dim(self, dim: bool):
        """Приглушить блок (фильтр тегов) или восстановить."""
        if self._filter_dim != dim:
            self._filter_dim = dim
            self._update_opacity()

    def _update_opacity(self):
        effective = self._user_opacity * (0.2 if self._filter_dim else 1.0)
        self.setOpacity(effective)

    # ── Theme ──────────────────────────────────────────────────────

    def _update_title_color(self):
        c = self.border_color
        lum = 0.299 * c.red() + 0.587 * c.green() + 0.114 * c.blue()
        self._title_text_color = QColor("#1a1a1a") if lum > 160 else QColor("#ffffff")
        self._title_item.setDefaultTextColor(self._title_text_color)

    def apply_theme(self, bg_color, text_color: str):
        self._bg_color = QColor(bg_color) if isinstance(bg_color, str) else bg_color
        tc = QColor(text_color) if isinstance(text_color, str) else text_color
        bg_lum = 0.299*self._bg_color.red() + 0.587*self._bg_color.green() + 0.114*self._bg_color.blue()
        tc_lum = 0.299*tc.red() + 0.587*tc.green() + 0.114*tc.blue()
        contrast = abs(bg_lum - tc_lum)
        if contrast < 60:
            self._text_color = QColor("#1a1a1a") if bg_lum > 128 else QColor("#e8e8e8")
        else:
            self._text_color = tc
        self._body_item.setDefaultTextColor(self._text_color)
        self._update_title_color()
        self.update()

    # ── Serialization ──────────────────────────────────────────────

    def to_dict(self):
        p = self.pos()
        return {
            'id':           self.block_id,
            'x':            p.x(), 'y': p.y(),
            'w':            self._w, 'h': self._h,
            'z_layer':      self.z_layer,
            'title':        self._title_item.toPlainText(),
            'body':         self._body_item.toPlainText(),
            'border_color': self.border_color.name(),
            'nodes':        dict(self._nodes_config),
            'locked':       self._locked,
            'opacity':      self._user_opacity,
        }

    @classmethod
    def from_dict(cls, d):
        block = cls(
            block_id=d.get('id'),
            title=d.get('title', 'Заметка'),
            body=d.get('body', ''),
            x=d.get('x', 0), y=d.get('y', 0),
            w=d.get('w', 220), h=d.get('h', 150),
            border_color=d.get('border_color', '#4a90d9'),
            nodes_config=d.get('nodes'),
            z_layer=d.get('z_layer', 0)
        )
        block._locked = d.get('locked', False)
        block._user_opacity = float(d.get('opacity', 1.0))
        if block._locked:
            block.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, False)
            block._title_item.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
            block._body_item.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        block._update_opacity()
        return block


# ──────────────────────────────────────────────────────────────────
# Свободный текстовый блок (FreeTextItem)
# ──────────────────────────────────────────────────────────────────

class FreeTextItem(QGraphicsTextItem):
    """Текстовое поле прямо на холсте (вне блоков)."""

    def __init__(self, text="Текст", x=0.0, y=0.0, item_id=None,
                 color=None, font_size=13, custom_color=False, bg_opacity=180):
        super().__init__()
        self.item_id = item_id or _gen_id()
        # True → пользователь сам выбрал цвет; False → следовать теме сцены
        self._custom_color: bool = custom_color
        self._bg_opacity = bg_opacity  # 0-255, прозрачность фона
        self.setPlainText(text)
        self.setPos(x, y)
        if color:
            self.setDefaultTextColor(QColor(color))
        # Если color=None — цвет будет выставлен через apply_theme сцены
        f = QFont(); f.setPointSize(font_size)
        self.setFont(f)
        self.setFlags(
            QGraphicsItem.GraphicsItemFlag.ItemIsMovable |
            QGraphicsItem.GraphicsItemFlag.ItemIsSelectable |
            QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges
        )
        self.setTextInteractionFlags(Qt.TextInteractionFlag.TextEditorInteraction)
        self.setZValue(10)
        self.document().contentsChanged.connect(self._on_text_changed)
        self.setAcceptHoverEvents(True)
        self._highlight = False

    def _on_text_changed(self):
        self.update()  # Обновляем фон при изменении текста
        sc = self.scene()
        if sc and hasattr(sc, 'changed_signal'):
            sc.changed_signal.emit()

    def hoverEnterEvent(self, e):
        self._highlight = True
        self.update()
        super().hoverEnterEvent(e)

    def hoverLeaveEvent(self, e):
        self._highlight = False
        self.update()
        super().hoverLeaveEvent(e)

    def boundingRect(self):
        """Включает фоновый прямоугольник + запас для антиалиасинга."""
        doc = self.document()
        w = doc.idealWidth() + 8
        h = doc.size().height() + 4
        # +2px запас по всем сторонам чтобы Qt точно очищал фон
        return QRectF(-2, -2, w + 4, h + 4)

    def paint(self, painter, option, widget):
        """Рисуем фон и текст."""
        # Получаем размеры текста
        doc = self.document()
        text_rect = QRectF(0, 0, doc.idealWidth() + 8, doc.size().height() + 4)
        
        # Рисуем фон
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Определяем цвет фона на основе цвета текста для контраста
        text_color = self.defaultTextColor()
        text_lum = 0.299 * text_color.red() + 0.587 * text_color.green() + 0.114 * text_color.blue()
        
        # Если текст светлый - чёрный фон, если тёмный - белый
        if text_lum > 160:
            bg_color = QColor(30, 30, 35)
        else:
            bg_color = QColor(250, 250, 250)
        
        bg_color.setAlpha(self._bg_opacity)
        
        # Рисуем закруглённый прямоугольник как фон
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(bg_color))
        painter.drawRoundedRect(text_rect, 4, 4)
        
        # Если выбран - рисуем бордер
        if self.isSelected():
            painter.setPen(QPen(self.defaultTextColor(), 1.5))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(text_rect, 4, 4)
        
        # Рисуем обычный текст
        super().paint(painter, option, widget)

    def contextMenuEvent(self, e):
        menu = QMenu()
        act_color = menu.addAction("🎨 Цвет текста…")
        act_size_up = menu.addAction("A+ Увеличить шрифт")
        act_size_dn = menu.addAction("A- Уменьшить шрифт")
        act_bold = menu.addAction("B Жирный")
        act_italic = menu.addAction("I Курсив")
        menu.addSeparator()
        act_del = menu.addAction("🗑️ Удалить")
        action = menu.exec(e.screenPos())
        if not action:
            return
        if action == act_del:
            sc = self.scene()
            if sc:
                if hasattr(sc, 'remove_text'):
                    sc.remove_text(self)
                else:
                    sc.removeItem(self)
        elif action == act_color:
            c = ColorPickerDialog.get_color(self.defaultTextColor())
            if c:
                self._custom_color = True   # пользователь явно выбрал цвет
                self.setDefaultTextColor(c)
                sc = self.scene()
                if sc: sc.changed_signal.emit()
        elif action == act_size_up:
            f = self.font(); f.setPointSize(max(6, min(72, f.pointSize() + 1)))
            self.setFont(f)
            sc = self.scene()
            if sc: sc.changed_signal.emit()
        elif action == act_size_dn:
            f = self.font(); f.setPointSize(max(6, f.pointSize() - 1))
            self.setFont(f)
            sc = self.scene()
            if sc: sc.changed_signal.emit()
        elif action == act_bold:
            f = self.font(); f.setBold(not f.bold())
            self.setFont(f)
            sc = self.scene()
            if sc: sc.changed_signal.emit()
        elif action == act_italic:
            f = self.font(); f.setItalic(not f.italic())
            self.setFont(f)
            sc = self.scene()
            if sc: sc.changed_signal.emit()

    def to_dict(self):
        p = self.pos()
        return {
            'id':           self.item_id,
            'text':         self.toPlainText(),
            'x':            p.x(), 'y': p.y(),
            'color':        self.defaultTextColor().name(),
            'font_size':    self.font().pointSize(),
            'custom_color': self._custom_color,
        }

    @classmethod
    def from_dict(cls, d):
        return cls(
            text=d.get('text', ''),
            x=d.get('x', 0), y=d.get('y', 0),
            item_id=d.get('id'),
            color=d.get('color') if d.get('custom_color') else None,
            font_size=d.get('font_size', 13),
            custom_color=d.get('custom_color', False),
        )


# ──────────────────────────────────────────────────────────────────
# Картинка на холсте (CanvasImage)
# ──────────────────────────────────────────────────────────────────

class CanvasImage(QGraphicsItem):
    """Изображение, размещённое прямо на холсте."""

    MIN_SIZE = 40
    HANDLE = 12

    def __init__(self, image_path=None, image_b64=None,
                 x=0.0, y=0.0, w=200.0, h=150.0, item_id=None):
        super().__init__()
        self.item_id = item_id or _gen_id()
        self.image_path = image_path
        self._w = max(float(w), self.MIN_SIZE)
        self._h = max(float(h), self.MIN_SIZE)
        self._pixmap: QPixmap | None = None
        self._resizing = False
        self._res_start_mouse = QPointF()
        self._res_start_size = (self._w, self._h)

        self.setPos(x, y)
        self.setFlags(
            QGraphicsItem.GraphicsItemFlag.ItemIsMovable |
            QGraphicsItem.GraphicsItemFlag.ItemIsSelectable |
            QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges
        )
        self.setAcceptHoverEvents(True)
        self.setZValue(4)

        self._load_pixmap(image_path, image_b64)

    def _load_pixmap(self, path=None, b64=None):
        if b64:
            try:
                data = base64.b64decode(b64)
                pmap = QPixmap()
                pmap.loadFromData(QByteArray(data))
                if not pmap.isNull():
                    # Масштабируем большие изображения для экономии памяти
                    if pmap.width() > 2000 or pmap.height() > 2000:
                        pmap = pmap.scaledToWidth(min(2000, pmap.width()), Qt.TransformationMode.SmoothTransformation)
                    self._pixmap = pmap
                    return
            except Exception as ex:
                print(f"[Canvas] Base64 image load error: {ex}")
        if path and os.path.isfile(path):
            try:
                pmap = QPixmap(path)
                if not pmap.isNull():
                    # Масштабируем большие изображения
                    if pmap.width() > 2000 or pmap.height() > 2000:
                        pmap = pmap.scaledToWidth(min(2000, pmap.width()), Qt.TransformationMode.SmoothTransformation)
                    self._pixmap = pmap
            except Exception as ex:
                print(f"[Canvas] Image load error: {ex}")

    def boundingRect(self):
        return QRectF(-1, -1, self._w + 2, self._h + 2)

    def paint(self, painter, option, widget=None):
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        rect = QRectF(0, 0, self._w, self._h)

        if self._pixmap and not self._pixmap.isNull():
            painter.drawPixmap(rect.toRect(), self._pixmap)
        else:
            painter.setBrush(QBrush(QColor(55, 55, 75)))
            painter.setPen(QPen(QColor(100, 100, 150), 1.5))
            painter.drawRect(rect)
            painter.setPen(QPen(QColor(160, 160, 190)))
            f = QFont(); f.setPointSize(11)
            painter.setFont(f)
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "🖼️")
            f2 = QFont(); f2.setPointSize(8)
            painter.setFont(f2)
            painter.drawText(QRectF(0, self._h * 0.6, self._w, self._h * 0.4),
                             Qt.AlignmentFlag.AlignCenter,
                             os.path.basename(self.image_path or "нет файла"))

        if self.isSelected():
            pen = QPen(QColor("#007acc"), 2, Qt.PenStyle.DashLine)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(rect)

        # Resize handle
        if self.isSelected() or self._resizing:
            hs = self.HANDLE
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(QColor("#007acc")))
            painter.drawRect(QRectF(self._w - hs, self._h - hs, hs, hs))

    def _handle_rect(self):
        hs = self.HANDLE
        return QRectF(self._w - hs - 2, self._h - hs - 2, hs + 4, hs + 4)

    def hoverMoveEvent(self, e):
        self.setCursor(Qt.CursorShape.SizeFDiagCursor
                       if self._handle_rect().contains(e.pos())
                       else Qt.CursorShape.SizeAllCursor)

    def hoverLeaveEvent(self, e):
        self.setCursor(Qt.CursorShape.ArrowCursor)
        super().hoverLeaveEvent(e)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and self._handle_rect().contains(e.pos()):
            self._resizing = True
            self._res_start_mouse = e.scenePos()
            self._res_start_size = (self._w, self._h)
            e.accept(); return
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        if self._resizing:
            d = e.scenePos() - self._res_start_mouse
            self.prepareGeometryChange()
            self._w = max(self.MIN_SIZE, self._res_start_size[0] + d.x())
            self._h = max(self.MIN_SIZE, self._res_start_size[1] + d.y())
            self.update(); e.accept()
        else:
            super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):
        if self._resizing:
            self._resizing = False
            sc = self.scene()
            if sc: sc.changed_signal.emit()
            e.accept()
        else:
            super().mouseReleaseEvent(e)

    def contextMenuEvent(self, e):
        menu = QMenu()
        act_replace = menu.addAction("🔄 Заменить изображение…")
        act_reset   = menu.addAction("↩ Сбросить размер")
        menu.addSeparator()
        act_del = menu.addAction("🗑️ Удалить картинку")
        action = menu.exec(e.screenPos())
        if not action: return
        if action == act_del:
            sc = self.scene()
            if sc:
                if hasattr(sc, 'remove_image'):
                    sc.remove_image(self)
                else:
                    sc.removeItem(self)
        elif action == act_replace:
            path, _ = QFileDialog.getOpenFileName(
                None, "Выбрать изображение", "",
                "Images (*.png *.jpg *.jpeg *.bmp *.gif *.webp);;All Files (*)")
            if path:
                self.image_path = path
                self._load_pixmap(path)
                self.update()
                sc = self.scene()
                if sc: sc.changed_signal.emit()
        elif action == act_reset:
            if self._pixmap and not self._pixmap.isNull():
                self.prepareGeometryChange()
                self._w = float(self._pixmap.width())
                self._h = float(self._pixmap.height())
                self.update()
                sc = self.scene()
                if sc: sc.changed_signal.emit()

    def to_dict(self):
        p = self.pos()
        d: dict = {
            'id':   self.item_id,
            'x':    p.x(), 'y': p.y(),
            'w':    self._w, 'h': self._h,
            'path': self.image_path or ''
        }
        # Embed as base64 so file is self-contained
        if self.image_path and os.path.isfile(self.image_path):
            try:
                file_size = os.path.getsize(self.image_path)
                with open(self.image_path, 'rb') as f:
                    img_data = f.read()
                # Если файл больше 5MB, пытаемся сжать
                if file_size > 5 * 1024 * 1024 and self._pixmap:
                    try:
                        pmap = self._pixmap
                        if pmap.width() > 1200 or pmap.height() > 1200:
                            # Создаём временный файл с меньшим размером
                            import tempfile
                            with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp:
                                scaled = pmap.scaledToWidth(1200, Qt.TransformationMode.SmoothTransformation)
                                scaled.save(tmp.name, 'JPEG', 85)
                                tmp.flush()
                                with open(tmp.name, 'rb') as tmp_f:
                                    img_data = tmp_f.read()
                                os.unlink(tmp.name)
                    except Exception:
                        pass  # Используем оригинальные данные если не получилось сжать
                d['b64'] = base64.b64encode(img_data).decode()
            except Exception as ex:
                print(f"[Canvas] Image encoding error: {ex}")
        return d

    @classmethod
    def from_dict(cls, d):
        return cls(
            image_path=d.get('path') or None,
            image_b64=d.get('b64') or None,
            x=d.get('x', 0), y=d.get('y', 0),
            w=d.get('w', 200), h=d.get('h', 150),
            item_id=d.get('id')
        )


# ──────────────────────────────────────────────────────────────────
# Временная стрелка при перетаскивании
# ──────────────────────────────────────────────────────────────────

class TempArrow(QGraphicsPathItem):
    """Пунктирная стрелка-превью, пока пользователь тянет соединение."""

    def __init__(self):
        super().__init__()
        pen = QPen(QColor("#7ec8e3"), 1.8, Qt.PenStyle.DashLine)
        pen.setDashPattern([6, 4])
        self.setPen(pen)
        self.setZValue(100)
        self._from_pt = QPointF()
        self._to_pt   = QPointF()

    def set_points(self, fr: QPointF, to: QPointF):
        self._from_pt = fr
        self._to_pt   = to
        self._rebuild()

    def _rebuild(self):
        path = QPainterPath(self._from_pt)
        dx = self._to_pt.x() - self._from_pt.x()
        dy = self._to_pt.y() - self._from_pt.y()
        path.cubicTo(
            self._from_pt + QPointF(dx * 0.5, 0),
            self._to_pt   - QPointF(dx * 0.5, 0),
            self._to_pt
        )
        self.setPath(path)


# ──────────────────────────────────────────────────────────────────
# Ручка Безье (BezierHandle)
# ──────────────────────────────────────────────────────────────────

class BezierHandle(QGraphicsEllipseItem):
    """Перетаскиваемая контрольная точка кривой Безье стрелки."""

    RADIUS = 5

    def __init__(self, arrow: 'ConnectionArrow', index: int):
        r = self.RADIUS
        super().__init__(-r, -r, r * 2, r * 2)
        self.arrow = arrow
        self.index = index  # 0 = cp1, 1 = cp2
        self.setParentItem(arrow)
        self.setFlags(
            QGraphicsItem.GraphicsItemFlag.ItemIsMovable |
            QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges
        )
        self.setZValue(50)
        self.setAcceptHoverEvents(True)
        self.setPen(QPen(QColor("#ffffff"), 1.5))
        self.setBrush(QBrush(QColor("#ff8c00")))
        self.setVisible(False)
        self.setCursor(Qt.CursorShape.CrossCursor)

    def hoverEnterEvent(self, e):
        self.setScale(1.4)
        super().hoverEnterEvent(e)

    def hoverLeaveEvent(self, e):
        self.setScale(1.0)
        super().hoverLeaveEvent(e)

    def itemChange(self, change, value):
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged:
            self.arrow._on_handle_moved()
        return super().itemChange(change, value)


# ──────────────────────────────────────────────────────────────────
# Якорь на стрелке (AnchorHandle)
# ──────────────────────────────────────────────────────────────────

class AnchorHandle(QGraphicsEllipseItem):
    """Перемещаемый якорь на пути стрелки для изменения её геометрии."""

    RADIUS = 4

    def __init__(self, arrow: 'ConnectionArrow', anchor_idx: int):
        r = self.RADIUS
        super().__init__(-r, -r, r * 2, r * 2)
        self.arrow = arrow
        self.anchor_idx = anchor_idx  # Индекс якоря в _anchors
        
        self.setParentItem(arrow)
        self.setFlags(
            QGraphicsItem.GraphicsItemFlag.ItemIsMovable |
            QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges |
            QGraphicsItem.GraphicsItemFlag.ItemIsSelectable
        )
        self.setZValue(51)  # Выше BezierHandle
        self.setAcceptHoverEvents(True)
        self.setPen(QPen(QColor("#ff6600"), 1.8))
        self.setBrush(QBrush(QColor("#ffaa00")))
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def hoverEnterEvent(self, e):
        self.setScale(1.5)
        self.setPen(QPen(QColor("#ff3300"), 2.5))
        super().hoverEnterEvent(e)

    def hoverLeaveEvent(self, e):
        self.setScale(1.0)
        self.setPen(QPen(QColor("#ff6600"), 1.8))
        super().hoverLeaveEvent(e)

    def itemChange(self, change, value):
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged:
            # Вычисляем новый параметр t якоря на основе движения мыши
            self.arrow._on_anchor_moved(self.anchor_idx, value)
        return super().itemChange(change, value)

    def contextMenuEvent(self, e):
        menu = QMenu()
        act_delete = menu.addAction("❌ Удалить якорь")
        act_insert_before = menu.addAction("⚓ Вставить якорь перед")
        act_insert_after = menu.addAction("⚓ Вставить якорь после")
        
        action = menu.exec(e.screenPos())
        if action == act_delete:
            self.arrow._remove_anchor(self.anchor_idx)
        elif action == act_insert_before:
            # Новый якорь между предыдущим и текущим
            if self.anchor_idx > 0:
                new_t = (self.arrow._anchors[self.anchor_idx - 1] + self.arrow._anchors[self.anchor_idx]) / 2
            else:
                new_t = self.arrow._anchors[self.anchor_idx] / 2
            self.arrow._add_anchor(new_t)
        elif action == act_insert_after:
            # Новый якорь между текущим и следующим
            if self.anchor_idx < len(self.arrow._anchors) - 1:
                new_t = (self.arrow._anchors[self.anchor_idx] + self.arrow._anchors[self.anchor_idx + 1]) / 2
            else:
                new_t = (self.arrow._anchors[self.anchor_idx] + 1.0) / 2
            self.arrow._add_anchor(new_t)


# ──────────────────────────────────────────────────────────────────
# Стрелка-соединение (ConnectionArrow)
# ──────────────────────────────────────────────────────────────────

class ConnectionArrow(QGraphicsPathItem):
    """Соединение между двумя узлами. Поддерживает Безье, якоря, форму изгиба."""

    def __init__(self, arrow_id=None, from_node: NodePoint = None,
                 to_node: NodePoint = None,
                 direction="one_way", label="",
                 color_mode="auto", color="#888888",
                 bend_type="cubic",
                 cp1_dx=0.0, cp1_dy=0.0,
                 cp2_dx=0.0, cp2_dy=0.0):
        super().__init__()
        self.arrow_id   = arrow_id or _gen_id()
        self.from_node  = from_node
        self.to_node    = to_node
        self.direction  = direction   # "one_way" | "two_way"
        self.label      = label
        self.color_mode = color_mode  # "auto" | "custom"
        self._custom_color = QColor(color)
        self.bend_type  = bend_type   # "cubic" | "sharp"
        self.line_style = "solid"     # "solid" | "dashed" | "dash_dot" | "mini_arrows"
        self._animated  = False       # Анимированные дефисы (марширующие муравьи)
        self._anim_offset = 0.0       # Текущий сдвиг анимации
        self._filter_dim = False      # Приглушён фильтром тегов

        # User-controlled delta from default control points
        self._cp1_dx = float(cp1_dx)
        self._cp1_dy = float(cp1_dy)
        self._cp2_dx = float(cp2_dx)
        self._cp2_dy = float(cp2_dy)

        # Якоря на соединении (промежуточные точки пути)
        self._anchors: list[float] = []  # Параметры t (0.0-1.0) якорей на пути
        self._anchor_handles: list[AnchorHandle] = []  # Визуальные ручки якорей

        # Z-value выше NodePoint (которые имеют 20) чтобы кончик стрелки был виден
        self.setZValue(21)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, True)
        self.setAcceptHoverEvents(True)

        # Label
        self._label_item = QGraphicsTextItem(self)
        self._label_color = QColor("#d4d4d4")
        self._label_item.setDefaultTextColor(self._label_color)
        f = QFont(); f.setPointSize(8); f.setBold(True)
        self._label_item.setFont(f)
        self._label_item.setPlainText(label)
        self._label_item.setZValue(4)
        self._label_item.setTextInteractionFlags(Qt.TextInteractionFlag.TextEditorInteraction)

        # Bezier handles
        self._h1 = BezierHandle(self, 0)
        self._h2 = BezierHandle(self, 1)

        if from_node:
            from_node.connections.append(self)
        if to_node:
            to_node.connections.append(self)

        self.update_path()

    # ── Control point calculation ─────────────────────────────────

    def _default_cps(self, fr: QPointF, to: QPointF):
        """Вычисляет базовые контрольные точки, масштабируя по расстоянию."""
        dist = math.hypot(to.x() - fr.x(), to.y() - fr.y())
        tension = max(40.0, min(dist * 0.45, 200.0))

        def side_vec(side):
            if side == 'top':    return QPointF(0, -tension)
            if side == 'bottom': return QPointF(0,  tension)
            if side == 'left':   return QPointF(-tension, 0)
            if side == 'right':  return QPointF( tension, 0)
            return QPointF(0, -tension)

        cp1 = fr + side_vec(self.from_node.side if self.from_node else 'top')
        cp2 = to + side_vec(self.to_node.side   if self.to_node   else 'bottom')
        return cp1, cp2

    def _actual_cps(self):
        """Контрольные точки с учётом пользовательских дельт."""
        if not self.from_node or not self.to_node:
            return QPointF(), QPointF()
        fr = self.from_node.scene_center()
        to = self.to_node.scene_center()
        cp1_base, cp2_base = self._default_cps(fr, to)
        cp1 = cp1_base + QPointF(self._cp1_dx, self._cp1_dy)
        cp2 = cp2_base + QPointF(self._cp2_dx, self._cp2_dy)
        return cp1, cp2

    # ── Path ──────────────────────────────────────────────────────

    def update_path(self):
        """Перестраивает путь. Вызывается при движении блоков."""
        if not self.from_node or not self.to_node:
            self.setVisible(False)  # Скрыть стрелку, если нет узлов
            return
        
        # Map to local (item at pos 0,0)
        cp1, cp2 = self._actual_cps()
        self._h1.setPos(cp1)
        self._h2.setPos(cp2)
        
        # Пересчитать путь с якорями
        self._rebuild_path_with_anchors()
        self.setVisible(True)  # Показать стрелку, если всё OK

        # Draw guide lines between handle and endpoint
        self._update_pen()

        # Обновляем позиции якорь-хендлов (здесь, а не в paint(), 
        # чтобы избежать бесконечного цикла перерисовки)
        self._update_anchor_handles()

    def _rebuild_path_with_anchors(self):
        """Пересчитать путь с учётом якорей как промежуточных узлов."""
        if not self.from_node or not self.to_node:
            return
        
        fr_pt = self.from_node.scene_center()
        to_pt = self.to_node.scene_center()
        cp1 = self._h1.pos()
        cp2 = self._h2.pos()
        
        # Если якорей нет - обычный путь
        if not self._anchors:
            path = QPainterPath(fr_pt)
            if self.bend_type == "sharp":
                path.lineTo(cp1)
                path.lineTo(cp2)
                path.lineTo(to_pt)
            else:
                path.cubicTo(cp1, cp2, to_pt)
        else:
            # С якорями - создаём путь через них как промежуточные узлы
            # Интерполируем точки якорей на основе параметров t
            path = QPainterPath(fr_pt)
            
            # Собираем отсортированные якоря
            sorted_anchors = sorted(self._anchors)
            prev_t = 0.0
            
            for anchor_t in sorted_anchors:
                # Вычисляем позицию якоря - линейная интерполяция между начало и конец
                anchor_pt = QPointF(
                    fr_pt.x() + (to_pt.x() - fr_pt.x()) * anchor_t,
                    fr_pt.y() + (to_pt.y() - fr_pt.y()) * anchor_t
                )
                
                if self.bend_type == "sharp":
                    path.lineTo(anchor_pt)
                else:
                    # Кубический Безье через якорь
                    mid_cp_x = (fr_pt.x() + anchor_pt.x()) / 2
                    mid_cp_y = (fr_pt.y() + anchor_pt.y()) / 2
                    path.cubicTo(
                        QPointF(mid_cp_x + (cp1.x() - fr_pt.x()) * 0.3, mid_cp_y + (cp1.y() - fr_pt.y()) * 0.3),
                        QPointF(mid_cp_x + (cp2.x() - to_pt.x()) * 0.3, mid_cp_y + (cp2.y() - to_pt.y()) * 0.3),
                        anchor_pt
                    )
                
                prev_t = anchor_t
            
            # От последнего якоря к концу
            if self.bend_type == "sharp":
                path.lineTo(to_pt)
            else:
                # Последний сегмент до конца
                last_anchor_pt = QPointF(
                    fr_pt.x() + (to_pt.x() - fr_pt.x()) * prev_t,
                    fr_pt.y() + (to_pt.y() - fr_pt.y()) * prev_t
                )
                mid_cp_x = (last_anchor_pt.x() + to_pt.x()) / 2
                mid_cp_y = (last_anchor_pt.y() + to_pt.y()) / 2
                path.cubicTo(
                    QPointF(mid_cp_x + (cp1.x() - fr_pt.x()) * 0.3, mid_cp_y + (cp1.y() - fr_pt.y()) * 0.3),
                    cp2,
                    to_pt
                )
        
        self.setPath(path)
        self._reposition_label(path)

    def _reposition_label(self, path: QPainterPath):
        """Позиционирует лейбл перпендикулярно касательной кривой в t=0.5,
        всегда «над» кривой, с центрированием по ширине/высоте текста."""
        if not self.label:
            self._label_item.setPos(QPointF(0, 0))
            return

        mid = path.pointAtPercent(0.5)

        # Касательная: берём две точки рядом с серединой
        pt_a = path.pointAtPercent(0.47)
        pt_b = path.pointAtPercent(0.53)
        tdx = pt_b.x() - pt_a.x()
        tdy = pt_b.y() - pt_a.y()
        tlen = math.hypot(tdx, tdy)

        if tlen > 0.001:
            # Нормаль = перпендикуляр к касательной
            nx, ny = -tdy / tlen, tdx / tlen
            # Нормаль всегда «вверх» (в экранных координатах y вниз,
            # поэтому переворачиваем если ny > 0)
            if ny > 0:
                nx, ny = -nx, -ny
        else:
            nx, ny = 0.0, -1.0  # фоллбэк: прямо вверх

        OFFSET = 16  # px от кривой до центра текста
        br = self._label_item.boundingRect()
        lw, lh = br.width(), br.height()

        self._label_item.setPos(
            mid.x() + nx * OFFSET - lw * 0.5,
            mid.y() + ny * OFFSET - lh * 0.5
        )

    def _on_handle_moved(self):
        """Вызывается при перетаскивании ручки."""
        if not self.from_node or not self.to_node:
            return
        fr = self.from_node.scene_center()
        to = self.to_node.scene_center()
        cp1_base, cp2_base = self._default_cps(fr, to)

        self._cp1_dx = self._h1.pos().x() - cp1_base.x()
        self._cp1_dy = self._h1.pos().y() - cp1_base.y()
        self._cp2_dx = self._h2.pos().x() - cp2_base.x()
        self._cp2_dy = self._h2.pos().y() - cp2_base.y()

        # Пересчитать путь с учётом якорей
        self._rebuild_path_with_anchors()

        sc = self.scene()
        if sc and hasattr(sc, 'changed_signal'):
            sc.changed_signal.emit()

    def reset_handles(self):
        """Сброс ручек в позицию по умолчанию."""
        self._cp1_dx = self._cp1_dy = 0.0
        self._cp2_dx = self._cp2_dy = 0.0
        self.update_path()
        sc = self.scene()
        if sc and hasattr(sc, 'changed_signal'):
            sc.changed_signal.emit()

    def _update_pen(self):
        if not self.from_node or not self.to_node:
            return
        fr = self.from_node.scene_center()
        to = self.to_node.scene_center()
        width = 3.5 if self.isSelected() else 2.5  # Немного увеличил толщину

        if self.color_mode == "auto":
            c1 = self.from_node.block.border_color
            c2 = self.to_node.block.border_color
            grad = QLinearGradient(fr, to)
            grad.setColorAt(0, c1)
            grad.setColorAt(1, c2)
            pen = QPen(QBrush(grad), width)
        else:
            col = self._custom_color.lighter(140) if self.isSelected() else self._custom_color
            pen = QPen(col, width)

        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)

        # Применяем стиль линии
        if self.line_style == "dashed":
            pen.setStyle(Qt.PenStyle.DashLine)
            pen.setDashPattern([8, 5])
            pen.setDashOffset(self._anim_offset)
        elif self.line_style == "dash_dot":
            pen.setStyle(Qt.PenStyle.DashDotLine)
            pen.setDashOffset(self._anim_offset)
        elif self.line_style == "mini_arrows":
            pen.setStyle(Qt.PenStyle.NoPen)  # Линия рисуется вручную в paint()
        else:  # solid
            pen.setStyle(Qt.PenStyle.SolidLine)

        self.setPen(pen)

    # ── Painting ──────────────────────────────────────────────────

    def boundingRect(self):
        """Расширяем bbox чтобы включать хендлы Безье, якоря и направляющие."""
        base = super().boundingRect()
        if hasattr(self, '_h1') and hasattr(self, '_h2'):
            h1, h2 = self._h1.pos(), self._h2.pos()
            base = base.united(QRectF(h1.x() - 8, h1.y() - 8, 16, 16))
            base = base.united(QRectF(h2.x() - 8, h2.y() - 8, 16, 16))
            if self.isSelected() and self.from_node and self.to_node:
                fr = self.mapFromScene(self.from_node.scene_center())
                to = self.mapFromScene(self.to_node.scene_center())
                base = base.united(QRectF(fr.x() - 2, fr.y() - 2, 4, 4))
                base = base.united(QRectF(to.x() - 2, to.y() - 2, 4, 4))
        return base.adjusted(-16, -16, 16, 16)

    def paint(self, painter, option, widget=None):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._update_pen()

        if self.line_style == "mini_arrows":
            self._draw_mini_arrows_path(painter)
        else:
            super().paint(painter, option, widget)

        self._draw_arrowheads(painter)

        # Draw handle guide lines when selected
        if self.isSelected() and self.from_node and self.to_node:
            guide_pen = QPen(QColor(255, 140, 0, 120), 1, Qt.PenStyle.DashLine)
            painter.setPen(guide_pen)
            fr = self.from_node.scene_center()
            to = self.to_node.scene_center()
            cp1 = self._h1.pos()
            cp2 = self._h2.pos()
            painter.drawLine(fr, cp1)
            painter.drawLine(to, cp2)

    def _draw_mini_arrows_path(self, painter):
        """Рисует мини-стрелки вдоль пути."""
        path = self.path()
        if path.isEmpty():
            return

        length = path.length()
        if length < 1:
            return

        # Определяем цвет
        if self.color_mode == "auto" and self.from_node and self.to_node:
            c1 = self.from_node.block.border_color
            c2 = self.to_node.block.border_color
            color = QColor(
                (c1.red() + c2.red()) // 2,
                (c1.green() + c2.green()) // 2,
                (c1.blue() + c2.blue()) // 2
            )
        else:
            color = QColor(self._custom_color)
        if self.isSelected():
            color = color.lighter(140)

        # Тонкая базовая линия
        line_pen = QPen(color, 1.2)
        line_pen.setStyle(Qt.PenStyle.DotLine)
        painter.setPen(line_pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)

        # Мини-стрелки вдоль пути
        spacing = 28.0
        arrow_sz = 7.0
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(color))

        offset_in_path = ((-self._anim_offset) % spacing) if spacing > 0 else 0
        dist = offset_in_path
        while dist < length:
            t = dist / length
            pt = path.pointAtPercent(t)
            t2 = min((dist + 2.0) / length, 1.0)
            pt2 = path.pointAtPercent(t2)
            dx, dy = pt2.x() - pt.x(), pt2.y() - pt.y()
            if abs(dx) + abs(dy) > 0.01:
                angle = math.atan2(dy, dx)
                a1 = angle + math.pi * 0.75
                a2 = angle - math.pi * 0.75
                p1 = pt + QPointF(math.cos(a1) * arrow_sz, math.sin(a1) * arrow_sz)
                p2 = pt + QPointF(math.cos(a2) * arrow_sz, math.sin(a2) * arrow_sz)
                painter.drawPolygon(QPolygonF([pt, p1, p2]))
            dist += spacing

    def _draw_arrowheads(self, painter):
        path = self.path()
        if path.isEmpty():
            return
        painter.setPen(Qt.PenStyle.NoPen)

        def draw_head(point, angle_rad):
            size = 10
            angle1 = angle_rad + math.pi * 0.8
            angle2 = angle_rad - math.pi * 0.8
            p1 = point + QPointF(math.cos(angle1) * size, math.sin(angle1) * size)
            p2 = point + QPointF(math.cos(angle2) * size, math.sin(angle2) * size)
            tri = QPolygonF([point, p1, p2])
            if self.color_mode == "auto":
                painter.setBrush(QBrush(self.pen().brush()))
            else:
                painter.setBrush(QBrush(self._custom_color))
            painter.drawPolygon(tri)

        # Forward arrowhead
        pt_end  = path.pointAtPercent(1.0)
        pt_near = path.pointAtPercent(0.97)
        dx = pt_end.x() - pt_near.x()
        dy = pt_end.y() - pt_near.y()
        if abs(dx) + abs(dy) > 0.1:
            draw_head(pt_end, math.atan2(dy, dx))

        # Backward arrowhead (two_way)
        if self.direction == "two_way":
            pt_start = path.pointAtPercent(0.0)
            pt_near2 = path.pointAtPercent(0.03)
            dx2 = pt_start.x() - pt_near2.x()
            dy2 = pt_start.y() - pt_near2.y()
            if abs(dx2) + abs(dy2) > 0.1:
                draw_head(pt_start, math.atan2(dy2, dx2))

    def itemChange(self, change, value):
        if change == QGraphicsItem.GraphicsItemChange.ItemSelectedHasChanged:
            selected = bool(value)
            self._h1.setVisible(selected)
            self._h2.setVisible(selected)
            # Показываем/скрываем якорь-хендлы
            for handle in self._anchor_handles:
                handle.setVisible(selected)
        return super().itemChange(change, value)

    # ── Context menu ──────────────────────────────────────────────

    def _find_nearest_anchor(self, scene_pos: QPointF) -> int | None:
        """Найти ближайший якорь к позиции. Возвращает индекс якоря или None."""
        if not self._anchors:
            return None
        path = self.path()
        min_dist = 15  # Расстояние в пиксельях
        nearest_idx = None
        
        for i, anchor_t in enumerate(self._anchors):
            pt = path.pointAtPercent(anchor_t)
            dist = (scene_pos - pt).manhattanLength()
            if dist < min_dist:
                min_dist = dist
                nearest_idx = i
        return nearest_idx

    def _update_anchor_handles(self):
        """Синхронизируем позиции якорь-хендлов с текущим путём."""
        if not self._anchors or not self.isSelected():
            return
        
        path = self.path()
        if path.isEmpty():
            return
        
        # Убедимся что есть достаточно хендлов
        while len(self._anchor_handles) < len(self._anchors):
            handle = AnchorHandle(self, len(self._anchor_handles))
            self._anchor_handles.append(handle)
        
        # Удаляем лишние хендлы
        while len(self._anchor_handles) > len(self._anchors):
            handle = self._anchor_handles.pop()
            if handle.scene():
                self.scene().removeItem(handle)
        
        # Обновляем позиции хендлов
        for i, anchor_t in enumerate(self._anchors):
            if 0 <= anchor_t <= 1:
                pt = path.pointAtPercent(anchor_t)
                self._anchor_handles[i].setPos(pt)
                self._anchor_handles[i].anchor_idx = i

    def _on_anchor_moved(self, anchor_idx: int, new_pos: QPointF):
        """Обработчик движения якоря - пересчитываем его параметр t на пути и геометрию."""
        if not self.from_node or not self.to_node:
            return
        
        fr_pt = self.from_node.scene_center()
        to_pt = self.to_node.scene_center()
        
        # Вычисляем параметр t (0.0-1.0) как долю расстояния
        dx_total = to_pt.x() - fr_pt.x()
        dy_total = to_pt.y() - fr_pt.y()
        total_dist = math.sqrt(dx_total*dx_total + dy_total*dy_total)
        
        if total_dist > 0:
            dx_to_anchor = new_pos.x() - fr_pt.x()
            dy_to_anchor = new_pos.y() - fr_pt.y()
            t_value = (dx_to_anchor * dx_total + dy_to_anchor * dy_total) / (total_dist * total_dist)
            t_value = max(0.01, min(0.99, t_value))
        else:
            t_value = 0.5
        
        # Обновляем якорь и пересчитываем путь
        if 0 <= anchor_idx < len(self._anchors):
            self._anchors[anchor_idx] = t_value
            self._anchors.sort()
            self._rebuild_path_with_anchors()
        
        # Уведомляем сцену
        sc = self.scene()
        if sc and hasattr(sc, 'changed_signal'):
            sc.changed_signal.emit()

    def _add_anchor(self, t: float):
        """Добавить новый якорь с параметром t (0.0-1.0)."""
        if 0 <= t <= 1:
            self._anchors.append(t)
            self._anchors.sort()
            self._rebuild_anchor_handles()
            self.update()
            sc = self.scene()
            if sc and hasattr(sc, 'changed_signal'):
                sc.changed_signal.emit()

    def _remove_anchor(self, anchor_idx: int):
        """Удалить якорь по индексу."""
        if 0 <= anchor_idx < len(self._anchors):
            self._anchors.pop(anchor_idx)
            self._rebuild_anchor_handles()
            self.update()
            sc = self.scene()
            if sc and hasattr(sc, 'changed_signal'):
                sc.changed_signal.emit()

    def _rebuild_anchor_handles(self):
        """Пересчитать все якорь-хендлы."""
        # Удаляем старые
        for handle in self._anchor_handles:
            if handle.scene():
                self.scene().removeItem(handle)
        self._anchor_handles.clear()
        
        # Создаём новые
        for i in range(len(self._anchors)):
            handle = AnchorHandle(self, i)
            self._anchor_handles.append(handle)
            if self.isSelected():
                handle.setVisible(True)
                # Обновляем позицию
                path = self.path()
                if not path.isEmpty():
                    t = self._anchors[i]
                    pt = path.pointAtPercent(t)
                    handle.setPos(pt)

    def contextMenuEvent(self, e):
        # Проверяем, кликнули ли мы на якорь
        nearest_anchor_idx = self._find_nearest_anchor(e.scenePos())
        
        menu = QMenu()
        act_label = menu.addAction("✏️ Название стрелки…")
        act_dir   = menu.addAction(
            "↔️ Двустороннее" if self.direction == "one_way" else "→ Одностороннее")
        menu.addSeparator()
        
        # Опции якорей
        if nearest_anchor_idx is not None:
            act_delete_anchor = menu.addAction("❌ Удалить якорь")
            menu.addSeparator()
        else:
            act_add_anchor = menu.addAction("⚓ Добавить якорь")
            menu.addSeparator()
        
        act_bend_cubic = menu.addAction("〜 Сглаженный изгиб (Безье)")
        act_bend_sharp = menu.addAction("⌐ Острый изгиб (ломаная)")
        act_bend_cubic.setCheckable(True); act_bend_cubic.setChecked(self.bend_type == "cubic")
        act_bend_sharp.setCheckable(True); act_bend_sharp.setChecked(self.bend_type == "sharp")
        act_reset_cp = menu.addAction("↩ Сбросить изгиб")

        # Стиль линии
        style_menu = menu.addMenu("〰 Стиль линии")
        act_style_solid      = style_menu.addAction("─── Сплошная")
        act_style_dashed     = style_menu.addAction("- - - Пунктирная")
        act_style_dash_dot   = style_menu.addAction("-·-·- Штрихпунктирная")
        act_style_miniarrows = style_menu.addAction("▶▶▶ Мини-стрелки")
        for a, s in [(act_style_solid, "solid"), (act_style_dashed, "dashed"),
                     (act_style_dash_dot, "dash_dot"), (act_style_miniarrows, "mini_arrows")]:
            a.setCheckable(True); a.setChecked(self.line_style == s)

        act_animate = menu.addAction("⚡ Анимация" + (" ✓" if self._animated else ""))
        act_animate.setCheckable(True); act_animate.setChecked(self._animated)
        
        # Опция очистки якорей если они есть
        if self._anchors:
            menu.addSeparator()
            act_clear_anchors = menu.addAction("⚓ Очистить все якоря")
        
        menu.addSeparator()
        act_color_auto   = menu.addAction("🌈 Градиент (авто)")
        act_color_custom = menu.addAction("🎨 Свой цвет…")
        menu.addSeparator()
        act_del = menu.addAction("🗑️ Удалить соединение")

        action = menu.exec(e.screenPos())
        if not action:
            return

        if action == act_label:
            text, ok = QInputDialog.getText(None, "Название", "Текст:", text=self.label)
            if ok:
                self.label = text
                self._label_item.setPlainText(text)
                sc = self.scene()
                if sc: sc.changed_signal.emit()
        elif 'act_add_anchor' in locals() and action == act_add_anchor:
            # Добавить якорь в позицию клика
            path = self.path()
            if not path.isEmpty():
                # Найти параметр t для точки клика
                # Используем простое приближение: вычисляем точку на пути ближе всего к клику
                nearest_t = 0.5
                min_dist = float('inf')
                
                for t_sample in [i / 100.0 for i in range(101)]:
                    pt = path.pointAtPercent(t_sample)
                    dist = (e.scenePos() - pt).manhattanLength()
                    if dist < min_dist:
                        min_dist = dist
                        nearest_t = t_sample
                
                # Добавляем якорь, если его ещё нет рядом
                if not any(abs(t - nearest_t) < 0.05 for t in self._anchors):
                    self._add_anchor(nearest_t)
        elif 'act_delete_anchor' in locals() and action == act_delete_anchor:
            # Удалить ближайший якорь
            if nearest_anchor_idx is not None:
                self._remove_anchor(nearest_anchor_idx)
        elif 'act_clear_anchors' in locals() and action == act_clear_anchors:
            # Удалить все якоря
            if QMessageBox.question(None, "Очистить якоря?", 
                    "Вы уверены, что хотите удалить все якоря на этом соединении?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
                self._anchors.clear()
                self._rebuild_anchor_handles()
                self.update()
                sc = self.scene()
                if sc: sc.changed_signal.emit()
        elif action == act_dir:
            self.direction = "two_way" if self.direction == "one_way" else "one_way"
            self.update()
            sc = self.scene()
            if sc: sc.changed_signal.emit()
        elif action == act_bend_cubic:
            self.bend_type = "cubic"
            self.update_path()
            sc = self.scene()
            if sc: sc.changed_signal.emit()
        elif action == act_bend_sharp:
            self.bend_type = "sharp"
            self.update_path()
            sc = self.scene()
            if sc: sc.changed_signal.emit()
        elif action == act_reset_cp:
            self.reset_handles()
        elif action in (act_style_solid, act_style_dashed, act_style_dash_dot, act_style_miniarrows):
            style_map = {act_style_solid: "solid", act_style_dashed: "dashed",
                         act_style_dash_dot: "dash_dot", act_style_miniarrows: "mini_arrows"}
            self.line_style = style_map[action]
            self.update_path()
            sc = self.scene()
            if sc: sc.changed_signal.emit()
        elif action == act_animate:
            self._animated = not self._animated
            # Убедимся, что стиль не solid (анимация не видна на solid)
            if self._animated and self.line_style == "solid":
                self.line_style = "dashed"
            self.update_path()
            sc = self.scene()
            if sc:
                sc.changed_signal.emit()
                sc._ensure_anim_timer()
        elif action == act_color_auto:
            self.color_mode = "auto"
            self._update_pen(); self.update()
            sc = self.scene()
            if sc: sc.changed_signal.emit()
        elif action == act_color_custom:
            c = ColorPickerDialog.get_color(self._custom_color)
            if c:
                self._custom_color = c
                self.color_mode = "custom"
                self._update_pen(); self.update()
                sc = self.scene()
                if sc: sc.changed_signal.emit()
        elif action == act_del:
            self._delete_self()

    def _delete_self(self):
        if self.from_node and self in self.from_node.connections:
            self.from_node.connections.remove(self)
        if self.to_node and self in self.to_node.connections:
            self.to_node.connections.remove(self)
        sc = self.scene()
        if sc:
            if hasattr(sc, 'remove_arrow'):
                sc.remove_arrow(self)
            else:
                sc.removeItem(self)

    def shape(self):
        stroker = QPainterPathStroker()
        stroker.setWidth(14)
        stroker.setCapStyle(Qt.PenCapStyle.RoundCap)
        return stroker.createStroke(self.path())

    def hoverEnterEvent(self, e):
        self._update_pen(); self.update()
        super().hoverEnterEvent(e)

    def hoverLeaveEvent(self, e):
        self._update_pen(); self.update()
        super().hoverLeaveEvent(e)

    # ── Theme ──────────────────────────────────────────────────────

    def apply_theme(self, text_color: str):
        tc = QColor(text_color) if isinstance(text_color, str) else text_color
        lum = 0.299 * tc.red() + 0.587 * tc.green() + 0.114 * tc.blue()
        self._label_color = QColor("#1a1a1a") if lum > 160 else QColor("#ffffff")
        self._label_item.setDefaultTextColor(self._label_color)
        self._update_pen(); self.update()

    def tick_animation(self, step: float = 2.5):
        """Сдвинуть анимацию на шаг. Вызывается из таймера сцены."""
        if self._animated and self.line_style in ("dashed", "dash_dot", "mini_arrows"):
            # Уменьшаем offset: Qt двигает паттерн назад при увеличении,
            # поэтому чтобы штрихи летели вперёд (→) — нужно уменьшать.
            self._anim_offset -= step
            self._update_pen()
            self.update()

    def set_filter_dim(self, dim: bool):
        """Приглушить стрелку (фильтр тегов) или восстановить."""
        if self._filter_dim != dim:
            self._filter_dim = dim
            self.setOpacity(0.15 if dim else 1.0)

    # ── Serialization ──────────────────────────────────────────────

    def to_dict(self):
        return {
            'id':         self.arrow_id,
            'from_node':  self.from_node.node_id if self.from_node else "",
            'to_node':    self.to_node.node_id   if self.to_node   else "",
            'direction':  self.direction,
            'bend_type':  self.bend_type,
            'cp1_dx':     self._cp1_dx, 'cp1_dy': self._cp1_dy,
            'cp2_dx':     self._cp2_dx, 'cp2_dy': self._cp2_dy,
            'label':      self.label,
            'color_mode': self.color_mode,
            'color':      self._custom_color.name(),
            'anchors':    self._anchors,
            'line_style': self.line_style,
            'animated':   self._animated,
        }


# ──────────────────────────────────────────────────────────────────
# Сцена холста (CanvasScene)
# ──────────────────────────────────────────────────────────────────

class CanvasScene(QGraphicsScene):
    changed_signal = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.grid_type    = "dots"
        self.grid_scale   = 24
        self.snap_to_grid = True
        self.snap_to_blocks = True
        self._temp_arrow: TempArrow | None = None
        self._conn_from: NodePoint | None  = None
        self.setSceneRect(-4000, -4000, 8000, 8000)

        self._blocks: dict[str, NoteBlock]       = {}
        self._arrows: dict[str, ConnectionArrow] = {}
        self._texts:  dict[str, FreeTextItem]    = {}
        self._images: dict[str, CanvasImage]     = {}

        self._bg_color   = QColor(28, 28, 36)
        self._grid_color = QColor(58, 58, 74)
        self._text_color = QColor(212, 212, 212)
        
        # Кэш для оптимизации отрисовки
        self._background_pixmap = None
        self._last_grid_params = None

        # ── Undo / Redo ───────────────────────────────────────────
        self._snapshots: list[str] = []   # JSON-снимки состояния
        self._snap_pos: int = -1
        self._in_undo_redo = False
        self._snapshot_timer = QTimer()
        self._snapshot_timer.setSingleShot(True)
        self._snapshot_timer.setInterval(350)
        self._snapshot_timer.timeout.connect(self._push_snapshot)
        self.changed_signal.connect(self._schedule_snapshot)

        # ── Clipboard ─────────────────────────────────────────────
        self._clipboard: list[dict] = []  # Скопированные блоки

        # ── Animation timer ───────────────────────────────────────
        self._anim_timer: QTimer | None = None

    # ── Grid ──────────────────────────────────────────────────────

    def drawBackground(self, painter, rect):
        painter.fillRect(rect, QBrush(self._bg_color))
        gs = getattr(self, 'grid_scale', 24)
        if not gs or gs <= 0 or gs < 4 or self.grid_type == "none":
            return

        left   = int(rect.left())  - (int(rect.left())  % gs if gs > 0 else 0)
        top    = int(rect.top())   - (int(rect.top())   % gs if gs > 0 else 0)
        right  = int(rect.right()) + gs
        bottom = int(rect.bottom()) + gs

        grid_color = self._grid_color

        if self.grid_type == "lines":
            painter.setPen(QPen(grid_color, 0.5))
            for x in range(left, right, gs):
                painter.drawLine(x, int(rect.top()), x, int(rect.bottom()))
            for y in range(top, bottom, gs):
                painter.drawLine(int(rect.left()), y, int(rect.right()), y)
        else:  # dots
            painter.setPen(QPen(grid_color, 1.5))
            for x in range(left, right, gs):
                for y in range(top, bottom, gs):
                    painter.drawPoint(x, y)

    def apply_theme(self, bg_color, text_color: str, grid_color: str):
        self._bg_color   = QColor(bg_color)   if isinstance(bg_color,   str) else bg_color
        self._grid_color = QColor(grid_color) if isinstance(grid_color, str) else grid_color
        self._text_color = QColor(text_color) if isinstance(text_color, str) else text_color
        for block in self._blocks.values():
            block.apply_theme(self._bg_color, self._text_color)
        for arrow in self._arrows.values():
            arrow.apply_theme(self._text_color.name())
        for txt in self._texts.values():
            if not txt._custom_color:
                txt.setDefaultTextColor(self._text_color)
        self.update()

    # ── Undo / Redo ───────────────────────────────────────────────

    def _schedule_snapshot(self):
        """Запланировать снимок состояния через 350мс (debounce)."""
        if not self._in_undo_redo:
            self._snapshot_timer.start()

    def _push_snapshot(self):
        if self._in_undo_redo:
            return
        snap = json.dumps(self.to_dict(), ensure_ascii=False)
        # Не дублировать одинаковые снимки
        if self._snapshots and self._snapshots[self._snap_pos] == snap:
            return
        # Обрезать redo-ветку
        self._snapshots = self._snapshots[:self._snap_pos + 1]
        self._snapshots.append(snap)
        if len(self._snapshots) > 60:
            self._snapshots.pop(0)
        self._snap_pos = len(self._snapshots) - 1

    def undo(self):
        if self._snap_pos <= 0:
            return
        self._snap_pos -= 1
        self._in_undo_redo = True
        try:
            self.load_dict(json.loads(self._snapshots[self._snap_pos]))
        finally:
            self._in_undo_redo = False

    def redo(self):
        if self._snap_pos >= len(self._snapshots) - 1:
            return
        self._snap_pos += 1
        self._in_undo_redo = True
        try:
            self.load_dict(json.loads(self._snapshots[self._snap_pos]))
        finally:
            self._in_undo_redo = False

    def can_undo(self) -> bool:
        return self._snap_pos > 0

    def can_redo(self) -> bool:
        return self._snap_pos < len(self._snapshots) - 1

    # ── Animation timer ───────────────────────────────────────────

    def _ensure_anim_timer(self):
        """Запустить таймер анимации если ещё не запущен."""
        if self._anim_timer is None:
            self._anim_timer = QTimer()
            self._anim_timer.setInterval(50)  # 20 fps
            self._anim_timer.timeout.connect(self._tick_animations)
        if not self._anim_timer.isActive():
            self._anim_timer.start()

    def _tick_animations(self):
        try:
            has_animated = False
            for arrow in self._arrows.values():
                if arrow._animated:
                    arrow.tick_animation(2.5)
                    has_animated = True
            if not has_animated and self._anim_timer:
                self._anim_timer.stop()
        except KeyboardInterrupt:
            if self._anim_timer:
                self._anim_timer.stop()

    # ── Connection drag ──────────────────────────────────────────

    def start_connection(self, node: NodePoint):
        self._conn_from = node
        self._temp_arrow = TempArrow()
        self.addItem(self._temp_arrow)
        pt = node.scene_center()
        self._temp_arrow.set_points(pt, pt)

    def update_temp_arrow(self, scene_pos: QPointF):
        if self._temp_arrow and self._conn_from:
            self._temp_arrow.set_points(self._conn_from.scene_center(), scene_pos)

    def cancel_connection(self):
        if self._temp_arrow:
            self.removeItem(self._temp_arrow)
            self._temp_arrow = None
        self._conn_from = None

    def finish_connection(self, to_node: NodePoint):
        if not self._conn_from or to_node is self._conn_from:
            self.cancel_connection()
            return
        if self._temp_arrow:
            self.removeItem(self._temp_arrow)
            self._temp_arrow = None

        arrow = ConnectionArrow(from_node=self._conn_from, to_node=to_node)
        arrow.apply_theme(self._text_color.name())
        self.addItem(arrow)
        self._arrows[arrow.arrow_id] = arrow
        self._conn_from = None
        self.changed_signal.emit()

    def mouseMoveEvent(self, e):
        if self._conn_from:
            self.update_temp_arrow(e.scenePos())
            for item in self.items(e.scenePos()):
                if isinstance(item, NodePoint) and item is not self._conn_from:
                    item.hoverEnterEvent(None)
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):
        if self._conn_from and e.button() == Qt.MouseButton.LeftButton:
            for item in self.items(e.scenePos()):
                if isinstance(item, NodePoint) and item is not self._conn_from:
                    self.finish_connection(item)
                    e.accept()
                    return
            self.cancel_connection()
        super().mouseReleaseEvent(e)

    # ── Context menu (on empty space) ───────────────────────────

    def contextMenuEvent(self, e):
        items_at = [i for i in self.items(e.scenePos())
                    if not isinstance(i, TempArrow)]
        if items_at:
            super().contextMenuEvent(e)
            return

        menu = QMenu()
        act_add_block = menu.addAction("➕ Новая блок-заметка")
        act_add_text  = menu.addAction("📝 Текст на холсте")
        act_add_img   = menu.addAction("🖼️ Картинка…")
        menu.addSeparator()
        act_grid = menu.addAction("⚙️ Настройки сетки…")
        action = menu.exec(e.screenPos())

        if action == act_add_block:
            self.add_block_at(e.scenePos())
        elif action == act_add_text:
            self.add_text_at(e.scenePos())
        elif action == act_add_img:
            self.add_image_at(e.scenePos())
        elif action == act_grid:
            dlg = GridSettingsDialog(
                self.grid_type, self.grid_scale,
                self.snap_to_grid, self.snap_to_blocks
            )
            if dlg.exec():
                self.grid_type      = dlg.grid_type
                self.grid_scale     = dlg.grid_scale
                self.snap_to_grid   = dlg.snap
                self.snap_to_blocks = dlg.snap_blocks
                self.update()
                self.changed_signal.emit()

    # ── Block factory ────────────────────────────────────────────

    def add_block_at(self, pos: QPointF) -> NoteBlock:
        # Snap initial position to grid
        x, y = pos.x() - 110, pos.y() - 75
        if self.snap_to_grid and self.grid_scale >= 4:
            gs = self.grid_scale
            x = round(x / gs) * gs
            y = round(y / gs) * gs
        block = NoteBlock(x=x, y=y)
        if hasattr(self, '_bg_color'):
            block.apply_theme(self._bg_color, self._text_color)
        self.addItem(block)
        self._blocks[block.block_id] = block
        self.changed_signal.emit()
        return block

    def remove_block(self, block: NoteBlock):
        self._blocks.pop(block.block_id, None)
        self.removeItem(block)
        self.changed_signal.emit()

    def remove_arrow(self, arrow: ConnectionArrow):
        self._arrows.pop(arrow.arrow_id, None)
        self.removeItem(arrow)
        self.changed_signal.emit()

    # ── Text factory ─────────────────────────────────────────────

    def add_text_at(self, pos: QPointF) -> FreeTextItem:
        txt = FreeTextItem(x=pos.x(), y=pos.y())
        txt.setDefaultTextColor(self._text_color)
        self.addItem(txt)
        self._texts[txt.item_id] = txt
        self.changed_signal.emit()
        return txt

    def remove_text(self, txt: FreeTextItem):
        self._texts.pop(txt.item_id, None)
        self.removeItem(txt)
        self.changed_signal.emit()

    # ── Image factory ────────────────────────────────────────────

    def add_image_at(self, pos: QPointF) -> CanvasImage | None:
        path, _ = QFileDialog.getOpenFileName(
            None, "Выбрать изображение", "",
            "Images (*.png *.jpg *.jpeg *.bmp *.gif *.webp);;All Files (*)")
        if not path:
            return None
        img = CanvasImage(image_path=path, x=pos.x(), y=pos.y())
        if img._pixmap and not img._pixmap.isNull():
            img._h = float(img._pixmap.height() * 200 / max(img._pixmap.width(), 1))
            img._w = 200.0
        self.addItem(img)
        self._images[img.item_id] = img
        self.changed_signal.emit()
        return img

    def remove_image(self, img: CanvasImage):
        self._images.pop(img.item_id, None)
        self.removeItem(img)
        self.changed_signal.emit()

    # ── Serialization ────────────────────────────────────────────

    def to_dict(self):
        return {
            'version': 2,
            'grid': {
                'type':        self.grid_type,
                'scale':       self.grid_scale,
                'snap':        self.snap_to_grid,
                'snap_blocks': self.snap_to_blocks
            },
            'blocks': [b.to_dict() for b in self._blocks.values()],
            'arrows': [a.to_dict() for a in self._arrows.values()],
            'texts':  [t.to_dict() for t in self._texts.values()],
            'images': [i.to_dict() for i in self._images.values()],
        }

    def load_dict(self, data: dict):
        self.clear()
        self._blocks.clear()
        self._arrows.clear()
        self._texts.clear()
        self._images.clear()

        cfg = data.get('grid', {})
        self.grid_type      = cfg.get('type',        'dots')
        self.grid_scale     = cfg.get('scale',       24)
        self.snap_to_grid   = cfg.get('snap',        True)
        self.snap_to_blocks = cfg.get('snap_blocks', True)

        node_map: dict[str, NodePoint] = {}

        for bd in data.get('blocks', []):
            block = NoteBlock.from_dict(bd)
            block.apply_theme(self._bg_color, self._text_color)
            self.addItem(block)
            self._blocks[block.block_id] = block
            for nid, node in block._node_items.items():
                node_map[nid] = node

        for ad in data.get('arrows', []):
            fn = node_map.get(ad.get('from_node', ''))
            tn = node_map.get(ad.get('to_node', ''))
            if fn and tn:
                arrow = ConnectionArrow(
                    arrow_id=ad.get('id'),
                    from_node=fn, to_node=tn,
                    direction=ad.get('direction', 'one_way'),
                    label=ad.get('label', ''),
                    color_mode=ad.get('color_mode', 'auto'),
                    color=ad.get('color', '#888888'),
                    bend_type=ad.get('bend_type', 'cubic'),
                    cp1_dx=ad.get('cp1_dx', 0.0), cp1_dy=ad.get('cp1_dy', 0.0),
                    cp2_dx=ad.get('cp2_dx', 0.0), cp2_dy=ad.get('cp2_dy', 0.0),
                )
                # Загружаем якоря если они были сохранены
                if 'anchors' in ad and ad['anchors']:
                    arrow._anchors = list(ad['anchors'])
                    arrow._rebuild_anchor_handles()
                # Загружаем стиль и анимацию
                arrow.line_style = ad.get('line_style', 'solid')
                arrow._animated  = ad.get('animated', False)
                arrow.apply_theme(self._text_color.name())
                self.addItem(arrow)
                self._arrows[arrow.arrow_id] = arrow

        for td in data.get('texts', []):
            txt = FreeTextItem.from_dict(td)
            # Применяем цвет темы, если пользователь не задал свой
            if not txt._custom_color:
                txt.setDefaultTextColor(self._text_color)
            self.addItem(txt)
            self._texts[txt.item_id] = txt

        for imd in data.get('images', []):
            img = CanvasImage.from_dict(imd)
            self.addItem(img)
            self._images[img.item_id] = img

        # Запустить таймер анимации если нужно
        if any(a._animated for a in self._arrows.values()):
            self._ensure_anim_timer()

        self.update()

        # Начальный снимок для undo после загрузки
        if not self._in_undo_redo:
            snap = json.dumps(self.to_dict(), ensure_ascii=False)
            if not self._snapshots or self._snapshots[-1] != snap:
                self._snapshots = self._snapshots[:self._snap_pos + 1]
                self._snapshots.append(snap)
                self._snap_pos = len(self._snapshots) - 1


# ──────────────────────────────────────────────────────────────────
# Вид холста (CanvasView)
# ──────────────────────────────────────────────────────────────────

class CanvasView(QGraphicsView):
    """
    Вид холста с поддержкой:
    - Трекпад: двухпальцевый скролл → плавное панорамирование камеры
    - Трекпад: щипок (pinch) → зум (нативный жест ОС / Qt Gesture)
    - Трекпад: Ctrl + двухпальцевый скролл → зум (альтернатива)
    - Мышь: колёсико → зум, средняя кнопка / Alt+ЛКМ → панорамирование
    - Пробел → временный режим руки (pan mode)
    - Ctrl+A → выбрать всё
    - Ctrl+D → дублировать выбранные блоки
    - Escape → снять выделение / отменить соединение
    - Стрелки → двигать выбранные элементы (Shift → крупный шаг)
    - Ctrl+0 → сбросить зум
    - Ctrl+Shift+F → вписать всё в экран
    - Delete / Backspace → удалить выбранное
    """

    # Сигнал для обновления индикатора зума во внешнем тулбаре
    zoom_changed = pyqtSignal(float)

    ZOOM_MIN = 0.08
    ZOOM_MAX = 8.0
    ZOOM_STEP_WHEEL  = 1.12   # колёсико мыши
    ZOOM_STEP_PINCH  = 1.003  # трекпад-щипок (на пиксель)
    NUDGE_SMALL = 1           # пиксель
    NUDGE_LARGE = 24          # шаг сетки

    def __init__(self, scene: CanvasScene):
        super().__init__(scene)
        self.setRenderHints(
            QPainter.RenderHint.Antialiasing |
            QPainter.RenderHint.SmoothPixmapTransform |
            QPainter.RenderHint.TextAntialiasing
        )
        self.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
        # Полная перерисовка viewport при любом изменении сцены.
        # Устраняет фантомные артефакты от хендлов Безье, якорей,
        # анимированных пунктиров и FreeTextItem с нестандартным фоном.
        self.setViewportUpdateMode(
            QGraphicsView.ViewportUpdateMode.FullViewportUpdate
        )
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        # Трекпад: принимаем нативные жесты (щипок)
        self.grabGesture(Qt.GestureType.PinchGesture)
        self.viewport().setAttribute(Qt.WidgetAttribute.WA_AcceptTouchEvents, True)

        self._panning = False
        self._pan_start = QPointF()
        self._zoom = 1.0

        # Space-bar pan mode
        self._space_pan = False
        self._space_pan_start = QPointF()

        # Накопитель трекпад-скролла для более плавного зума
        self._trackpad_zoom_accum = 0.0

        # Плавное панорамирование: накопитель субпиксельных смещений
        self._pan_accum_x = 0.0
        self._pan_accum_y = 0.0

        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    # ── Зум ─────────────────────────────────────────────────────────

    def _apply_zoom(self, factor: float):
        """Применить множитель зума с ограничением диапазона."""
        new_zoom = self._zoom * factor
        new_zoom = max(self.ZOOM_MIN, min(self.ZOOM_MAX, new_zoom))
        actual_factor = new_zoom / self._zoom
        if abs(actual_factor - 1.0) < 1e-6:
            return
        self.scale(actual_factor, actual_factor)
        self._zoom = new_zoom
        self.zoom_changed.emit(self._zoom)

    def reset_zoom(self):
        self.resetTransform()
        self._zoom = 1.0
        self.zoom_changed.emit(self._zoom)

    def fit_to_content(self):
        """Вписать все объекты сцены в видимую область."""
        sc = self.scene()
        if not sc:
            return
        items = sc.items()
        if not items:
            return
        rect = QRectF()
        for item in items:
            rect = rect.united(item.mapToScene(item.boundingRect()).boundingRect())
        if rect.isNull() or rect.isEmpty():
            return
        rect.adjust(-40, -40, 40, 40)
        self.fitInView(rect, Qt.AspectRatioMode.KeepAspectRatio)
        # Сохраним реальный зум
        t = self.transform()
        self._zoom = (t.m11() + t.m22()) / 2.0
        self.zoom_changed.emit(self._zoom)

    # ── Плавное панорамирование камеры ─────────────────────────────

    def _pan_by(self, dx: float, dy: float):
        """
        Сдвинуть камеру на (dx, dy) пикселей вьюпорта.
        Использует субпиксельное накопление для плавности.
        Работает независимо от размера scene rect.
        """
        self._pan_accum_x += dx
        self._pan_accum_y += dy
        ix = int(self._pan_accum_x)
        iy = int(self._pan_accum_y)
        if ix == 0 and iy == 0:
            return
        self._pan_accum_x -= ix
        self._pan_accum_y -= iy
        self.horizontalScrollBar().setValue(self.horizontalScrollBar().value() - ix)
        self.verticalScrollBar().setValue(self.verticalScrollBar().value() - iy)

    # ── wheelEvent: трекпад + мышь ──────────────────────────────────

    def wheelEvent(self, e):
        pd = e.pixelDelta()
        ad = e.angleDelta()
        ctrl = bool(e.modifiers() & Qt.KeyboardModifier.ControlModifier)

        # ── Детектируем источник ─────────────────────────────────────
        # Трекпад: pixelDelta ненулевой (macOS, Linux) ИЛИ
        #          angleDelta не кратен 120 (Windows Precision Touchpad).
        # Мышь: pixelDelta пустой И angleDelta строго кратен 120.
        has_pixel = not pd.isNull()
        ad_y = ad.y()
        ad_x = ad.x()
        is_trackpad = has_pixel or (
            not ad.isNull() and (
                (ad_y != 0 and ad_y % 120 != 0) or
                (ad_x != 0 and ad_x % 120 != 0)
            )
        )

        # ── Трекпад ─────────────────────────────────────────────────
        if is_trackpad:
            # Используем pixelDelta если есть, иначе angleDelta (Windows)
            dx = pd.x() if has_pixel else ad_x // 4
            dy = pd.y() if has_pixel else ad_y // 4
            if ctrl:
                # Ctrl + скролл → зум
                raw = pd.y() if has_pixel else ad_y
                self._trackpad_zoom_accum += raw * (1.0 if has_pixel else 0.1)
                while abs(self._trackpad_zoom_accum) >= 1:
                    step = 1 if self._trackpad_zoom_accum > 0 else -1
                    self._apply_zoom(self.ZOOM_STEP_PINCH ** step)
                    self._trackpad_zoom_accum -= step
            else:
                # Двухпальцевый скролл → панорамирование камеры
                self._pan_by(dx, dy)
            e.accept()
            return

        # ── Мышь: angleDelta кратен 120 ─────────────────────────────
        if ad.isNull():
            return

        if ctrl:
            # Ctrl + колёсико → зум
            factor = self.ZOOM_STEP_WHEEL if ad_y > 0 else 1.0 / self.ZOOM_STEP_WHEEL
            self._apply_zoom(factor)
        else:
            # Колёсико без Ctrl → зум
            if ad_y != 0:
                factor = self.ZOOM_STEP_WHEEL if ad_y > 0 else 1.0 / self.ZOOM_STEP_WHEEL
                self._apply_zoom(factor)
            elif ad_x != 0:
                # Горизонтальный скролл (Shift+колёсико)
                self._pan_by(ad_x // 4, 0)
        e.accept()

    # ── Нативные жесты (pinch на macOS / Windows Precision) ─────────

    def event(self, ev):
        from PyQt6.QtCore import QEvent

        # ── QNativeGestureEvent — нативный пинч (macOS / WinPrecision) ──
        # Это самый точный способ получить жест щипка напрямую от ОС.
        if _HAS_NATIVE_GESTURE and isinstance(ev, _QNativeGestureEvent):
            gtype = ev.gestureType()
            # ZoomNativeGesture: ev.value() — относительный дельта зума
            # (например, 0.02 = +2%, -0.015 = -1.5%)
            if gtype == Qt.NativeGestureType.ZoomNativeGesture:
                factor = 1.0 + ev.value()
                if factor > 0.05:  # защита от мусорных значений
                    self._apply_zoom(factor)
                ev.accept()
                return True
            # PanNativeGesture — на большинстве систем уже покрывается wheelEvent,
            # но обрабатываем как запасной вариант
            if gtype == Qt.NativeGestureType.PanNativeGesture:
                self._pan_by(ev.value(), 0.0)
                ev.accept()
                return True

        # ── Qt Gesture framework — резервный pinch (когда нет нативных событий) ──
        try:
            if ev.type() == QEvent.Type.Gesture:
                from PyQt6.QtWidgets import QGestureEvent
                ge = QGestureEvent(ev)  # type: ignore
                pg = ge.gesture(Qt.GestureType.PinchGesture)
                if pg:
                    from PyQt6.QtWidgets import QPinchGesture  # type: ignore
                    sf = pg.scaleFactor()  # type: ignore
                    if sf and abs(sf - 1.0) > 1e-4:
                        self._apply_zoom(sf)
                    ge.accept()
                    return True
        except Exception:
            pass

        return super().event(ev)

    # ── Мышь: панорамирование ────────────────────────────────────────

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.MiddleButton or (
                e.button() == Qt.MouseButton.LeftButton and
                e.modifiers() & Qt.KeyboardModifier.AltModifier):
            self._panning = True
            self._pan_start = e.position()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            e.accept()
            return
        if self._space_pan and e.button() == Qt.MouseButton.LeftButton:
            self._panning = True
            self._pan_start = e.position()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            e.accept()
            return
        # Кликнули — снимаем фокус с текстовых элементов (убирает висящее выделение)
        if e.button() == Qt.MouseButton.LeftButton:
            sc = self.scene()
            if sc:
                fi = sc.focusItem()
                if isinstance(fi, QGraphicsTextItem):
                    # Снять выделение курсором
                    cursor = fi.textCursor()
                    cursor.clearSelection()
                    fi.setTextCursor(cursor)
                    fi.clearFocus()
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        if self._panning:
            delta = e.position() - self._pan_start
            self._pan_start = e.position()
            self.horizontalScrollBar().setValue(
                self.horizontalScrollBar().value() - int(delta.x()))
            self.verticalScrollBar().setValue(
                self.verticalScrollBar().value() - int(delta.y()))
            e.accept()
            return
        if isinstance(self.scene(), CanvasScene):
            self.scene().update_temp_arrow(self.mapToScene(e.position().toPoint()))
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):
        if self._panning and (
                e.button() == Qt.MouseButton.MiddleButton or
                e.button() == Qt.MouseButton.LeftButton):
            self._panning = False
            # Восстановить курсор: пробел — рука, иначе — стрелка
            self.setCursor(Qt.CursorShape.OpenHandCursor
                           if self._space_pan else Qt.CursorShape.ArrowCursor)
            e.accept()
            return
        super().mouseReleaseEvent(e)

    # ── Клавиатура ───────────────────────────────────────────────────

    def keyPressEvent(self, e):
        key = e.key()
        mods = e.modifiers()
        ctrl  = bool(mods & Qt.KeyboardModifier.ControlModifier)
        shift = bool(mods & Qt.KeyboardModifier.ShiftModifier)
        
        # Проверяем, в фокусе ли текстовый элемент
        sc = self.scene()
        focus_item = sc.focusItem() if sc else None
        is_text_item = isinstance(focus_item, QGraphicsTextItem)

        # Space → режим панорамирования (но не если в текстовом элементе)
        if key == Qt.Key.Key_Space and not e.isAutoRepeat() and not is_text_item:
            self._space_pan = True
            self.setCursor(Qt.CursorShape.OpenHandCursor)
            self.setDragMode(QGraphicsView.DragMode.NoDrag)
            e.accept()
            return

        # Escape → снять выделение / отменить соединение
        if key == Qt.Key.Key_Escape:
            if isinstance(sc, CanvasScene) and sc._conn_from:
                sc.cancel_connection()
            else:
                if sc:
                    sc.clearSelection()
            e.accept()
            return

        # Delete / Backspace → удалить выбранное (но не если в текстовом элементе)
        if key in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace) and not is_text_item:
            self._delete_selected()
            e.accept()
            return

        # Ctrl+Z → Undo
        if ctrl and not shift and key == Qt.Key.Key_Z:
            sc = self.scene()
            if isinstance(sc, CanvasScene):
                sc.undo()
            e.accept()
            return

        # Ctrl+Y or Ctrl+Shift+Z → Redo
        if (ctrl and key == Qt.Key.Key_Y) or (ctrl and shift and key == Qt.Key.Key_Z):
            sc = self.scene()
            if isinstance(sc, CanvasScene):
                sc.redo()
            e.accept()
            return

        # Ctrl+C → Копировать выбранное
        if ctrl and key == Qt.Key.Key_C and not is_text_item:
            self._copy_selected()
            e.accept()
            return

        # Ctrl+V → Вставить
        if ctrl and key == Qt.Key.Key_V and not is_text_item:
            self._paste_clipboard()
            e.accept()
            return

        # Ctrl+0 → сбросить зум
        if ctrl and key == Qt.Key.Key_0:
            self.reset_zoom()
            e.accept()
            return

        # Ctrl+Shift+F → вписать в экран
        if ctrl and shift and key == Qt.Key.Key_F:
            self.fit_to_content()
            e.accept()
            return

        # Ctrl+A → выбрать всё
        if ctrl and key == Qt.Key.Key_A:
            sc = self.scene()
            if sc:
                for item in sc.items():
                    item.setSelected(True)
            e.accept()
            return

        # Ctrl+D → дублировать выбранные блоки
        if ctrl and key == Qt.Key.Key_D:
            self._duplicate_selected()
            e.accept()
            return

        # Стрелки → двигать выбранные элементы
        ARROW_KEYS = {
            Qt.Key.Key_Left:  (-1,  0),
            Qt.Key.Key_Right: ( 1,  0),
            Qt.Key.Key_Up:    ( 0, -1),
            Qt.Key.Key_Down:  ( 0,  1),
        }
        if key in ARROW_KEYS and not is_text_item:
            dx, dy = ARROW_KEYS[key]
            step = self.NUDGE_LARGE if shift else self.NUDGE_SMALL
            sc = self.scene()
            if sc:
                for item in sc.selectedItems():
                    if isinstance(item, (NoteBlock, FreeTextItem, CanvasImage)):
                        item.setPos(item.pos() + QPointF(dx * step, dy * step))
                if sc.selectedItems():
                    sc.changed_signal.emit()
            e.accept()
            return

        # Ctrl+= / Ctrl+- → зум клавиатурой
        if ctrl and key in (Qt.Key.Key_Equal, Qt.Key.Key_Plus):
            self._apply_zoom(self.ZOOM_STEP_WHEEL)
            e.accept()
            return
        if ctrl and key == Qt.Key.Key_Minus:
            self._apply_zoom(1.0 / self.ZOOM_STEP_WHEEL)
            e.accept()
            return

        super().keyPressEvent(e)

    def keyReleaseEvent(self, e):
        if e.key() == Qt.Key.Key_Space and not e.isAutoRepeat():
            self._space_pan = False
            self._panning = False
            self.setCursor(Qt.CursorShape.ArrowCursor)
            self.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
            e.accept()
            return
        super().keyReleaseEvent(e)

    # ── Вспомогательные ─────────────────────────────────────────────

    def _delete_selected(self):
        sc = self.scene()
        if not sc:
            return
        for item in list(sc.selectedItems()):
            if isinstance(item, NoteBlock):
                item._delete_self()
            elif isinstance(item, ConnectionArrow):
                item._delete_self()
            elif isinstance(item, FreeTextItem):
                if hasattr(sc, 'remove_text'):
                    sc.remove_text(item)
                else:
                    sc.removeItem(item)
            elif isinstance(item, CanvasImage):
                if hasattr(sc, 'remove_image'):
                    sc.remove_image(item)
                else:
                    sc.removeItem(item)

    def _duplicate_selected(self):
        """Дублировать выбранные блоки со смещением."""
        sc = self.scene()
        if not sc or not isinstance(sc, CanvasScene):
            return
        OFFSET = 24
        new_items = []
        for item in list(sc.selectedItems()):
            if isinstance(item, NoteBlock):
                d = item.to_dict()
                new_block = NoteBlock(
                    block_id=_gen_id(),
                    title=d['title'], body=d['body'],
                    x=d['x'] + OFFSET, y=d['y'] + OFFSET,
                    w=d['w'], h=d['h'],
                    border_color=d['border_color'],
                    nodes_config=d.get('nodes', {s: 1 for s in SIDES}),
                    z_layer=d.get('z_layer', 0)
                )
                new_block.apply_theme(sc._bg_color, sc._text_color)
                sc.addItem(new_block)
                sc._blocks[new_block.block_id] = new_block
                new_items.append(new_block)
            elif isinstance(item, FreeTextItem):
                d = item.to_dict()
                txt = FreeTextItem(
                    item_id=_gen_id(),
                    text=d['text'],
                    x=d['x'] + OFFSET, y=d['y'] + OFFSET,
                    color=d.get('color', '#d4d4d4'),
                    font_size=d.get('font_size', 12)
                )
                txt.setDefaultTextColor(sc._text_color)
                sc.addItem(txt)
                sc._texts[txt.item_id] = txt
                new_items.append(txt)

        # Переключить выделение на новые элементы
        sc.clearSelection()
        for it in new_items:
            it.setSelected(True)

        if new_items:
            sc.changed_signal.emit()

    def _copy_selected(self):
        """Скопировать выбранные блоки в буфер сцены."""
        sc = self.scene()
        if not sc or not isinstance(sc, CanvasScene):
            return
        sc._clipboard = []
        for item in sc.selectedItems():
            if isinstance(item, NoteBlock):
                sc._clipboard.append(('block', item.to_dict()))
            elif isinstance(item, FreeTextItem):
                sc._clipboard.append(('text', item.to_dict()))

    def _paste_clipboard(self):
        """Вставить из буфера сцены со смещением."""
        sc = self.scene()
        if not sc or not isinstance(sc, CanvasScene) or not sc._clipboard:
            return
        OFFSET = 30
        sc.clearSelection()
        for kind, d in sc._clipboard:
            nd = dict(d)
            nd['id'] = _gen_id()
            nd['x'] = nd.get('x', 0) + OFFSET
            nd['y'] = nd.get('y', 0) + OFFSET
            if kind == 'block':
                block = NoteBlock.from_dict(nd)
                block.apply_theme(sc._bg_color, sc._text_color)
                sc.addItem(block)
                sc._blocks[block.block_id] = block
                block.setSelected(True)
            elif kind == 'text':
                txt = FreeTextItem.from_dict(nd)
                if not txt._custom_color:
                    txt.setDefaultTextColor(sc._text_color)
                sc.addItem(txt)
                sc._texts[txt.item_id] = txt
                txt.setSelected(True)
        sc.changed_signal.emit()


# ──────────────────────────────────────────────────────────────────
# Панель тегов (TagFilterPanel)
# ──────────────────────────────────────────────────────────────────

class TagFilterPanel(QFrame):
    """Плавающая сворачиваемая панель фильтрации по тегам (@tag / $tag).
    Растёт динамически по высоте под количество тегов."""

    filter_changed = pyqtSignal(list)  # список активных тегов

    BTN_H    = 26   # высота одной кнопки тега
    BTN_GAP  = 4    # расстояние между кнопками
    PANEL_W  = 200  # фиксированная ширина панели

    def __init__(self, parent=None):
        super().__init__(parent)
        self._collapsed   = False
        self._active_tags: set[str] = set()
        self._all_tags:    list[str] = []
        self._tag_buttons: dict[str, QPushButton] = {}

        self.setObjectName("tag_panel")
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setFrameShadow(QFrame.Shadow.Raised)
        self.setFixedWidth(self.PANEL_W)

        self._build_ui()
        self._apply_style()
        self.hide()

    def _build_ui(self):
        self._root = QVBoxLayout(self)
        self._root.setContentsMargins(8, 6, 8, 8)
        self._root.setSpacing(4)

        # ── Заголовок ────────────────────────────────────────────
        hdr = QHBoxLayout()
        hdr.setContentsMargins(0, 0, 0, 0)
        hdr.setSpacing(4)

        self._title_lbl = QLabel("🏷  Теги")
        f = QFont(); f.setBold(True); f.setPointSize(10)
        self._title_lbl.setFont(f)
        hdr.addWidget(self._title_lbl)
        hdr.addStretch()

        self._toggle_btn = QPushButton("▲")
        self._toggle_btn.setFixedSize(20, 20)
        self._toggle_btn.setFlat(True)
        self._toggle_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._toggle_btn.clicked.connect(self._toggle_collapse)
        hdr.addWidget(self._toggle_btn)

        self._root.addLayout(hdr)

        # ── Кнопка сброса ────────────────────────────────────────
        self._clear_btn = QPushButton("✕  Сбросить фильтр")
        self._clear_btn.setFixedHeight(22)
        self._clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._clear_btn.clicked.connect(self._clear_filter)
        self._clear_btn.setVisible(False)
        self._root.addWidget(self._clear_btn)

        # ── Контейнер кнопок тегов ────────────────────────────────
        # Простой виджет — высота регулируется _resize_to_content()
        self._tags_widget = QWidget()
        self._tags_widget.setObjectName("tags_body")
        self._tags_layout = QVBoxLayout(self._tags_widget)
        self._tags_layout.setContentsMargins(0, 0, 0, 0)
        self._tags_layout.setSpacing(self.BTN_GAP)
        self._root.addWidget(self._tags_widget)

    # ── Collapse ──────────────────────────────────────────────────

    def _toggle_collapse(self):
        self._collapsed = not self._collapsed
        self._tags_widget.setVisible(not self._collapsed)
        self._clear_btn.setVisible(not self._collapsed and bool(self._active_tags))
        self._toggle_btn.setText("▼" if self._collapsed else "▲")
        self._resize_to_content()

    # ── Filter ────────────────────────────────────────────────────

    def _clear_filter(self):
        self._active_tags.clear()
        for tag, btn in self._tag_buttons.items():
            btn.setStyleSheet(self._tag_btn_style(False))
        self._clear_btn.setVisible(False)
        self._resize_to_content()
        self.filter_changed.emit([])

    def _tag_btn_style(self, active: bool) -> str:
        # Используем тему если она была применена
        accent   = getattr(self, '_theme_accent',    '#4a90d9')
        btn_bg   = getattr(self, '_theme_btn_bg',    '#3a3a50')
        btn_text = getattr(self, '_theme_btn_text',  '#c0c0d8')
        hov_bg   = getattr(self, '_theme_btn_hover', accent)
        hov_text = getattr(self, '_theme_hov_text',  '#ffffff')
        if active:
            return (f"QPushButton {{ background:{accent}; color:{hov_text}; border:none;"
                    f" border-radius:4px; padding:2px 8px; font-size:11px; text-align:left; }}"
                    f"QPushButton:hover {{ background:{QColor(accent).lighter(120).name()}; }}")
        return (f"QPushButton {{ background:{btn_bg}; color:{btn_text}; border:none;"
                f" border-radius:4px; padding:2px 8px; font-size:11px; text-align:left; }}"
                f"QPushButton:hover {{ background:{hov_bg}; color:{hov_text}; }}")

    def _on_tag_clicked(self, tag: str):
        if tag in self._active_tags:
            self._active_tags.discard(tag)
        else:
            self._active_tags.add(tag)
        self._tag_buttons[tag].setStyleSheet(
            self._tag_btn_style(tag in self._active_tags))
        self._clear_btn.setVisible(bool(self._active_tags) and not self._collapsed)
        self._resize_to_content()
        self.filter_changed.emit(list(self._active_tags))

    # ── Update ────────────────────────────────────────────────────

    def update_tags(self, tags: list[str]):
        """Обновить список тегов. Полный ребилд при любом изменении состава."""
        new_tags = sorted(set(tags))
        if new_tags == self._all_tags:
            return
        self._all_tags = new_tags

        # Удалить старые кнопки полностью
        while self._tags_layout.count():
            item = self._tags_layout.takeAt(0)
            w = item.widget()
            if w:
                w.hide()
                w.deleteLater()
        self._tag_buttons.clear()

        # Убрать устаревшие активные теги
        self._active_tags &= set(new_tags)

        # Создать кнопку для каждого тега
        for tag in new_tags:
            btn = QPushButton(f"@{tag}")
            btn.setFixedHeight(self.BTN_H)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setStyleSheet(self._tag_btn_style(tag in self._active_tags))
            btn.clicked.connect(lambda _checked, t=tag: self._on_tag_clicked(t))
            self._tags_layout.addWidget(btn)
            self._tag_buttons[tag] = btn

        self._clear_btn.setVisible(bool(self._active_tags) and not self._collapsed)
        self._resize_to_content()
        # Только скрываем если тегов нет; показывать — только через кнопку в тулбаре
        if not bool(new_tags):
            self.hide()

    # ── Dynamic sizing ────────────────────────────────────────────

    def _resize_to_content(self):
        """Вычисляем точную высоту панели по содержимому и фиксируем её."""
        # Снимаем ограничение высоты перед пересчётом,
        # чтобы layout не сжимал виджеты в старый размер
        self.setMaximumHeight(16777215)
        self.setMinimumHeight(0)

        m = self._root.contentsMargins()
        sp = self._root.spacing()

        # Заголовок всегда виден
        h = 26

        # Кнопка сброса
        if self._clear_btn.isVisible():
            h += sp + 22

        # Кнопки тегов
        if not self._collapsed and self._all_tags:
            n = len(self._all_tags)
            tags_h = n * self.BTN_H + max(0, n - 1) * self.BTN_GAP
            h += sp + tags_h

        # Внешние отступы layout
        h += m.top() + m.bottom()

        # Ограничиваем высоту родительским виджетом (view)
        parent = self.parent()
        if parent is not None:
            max_h = parent.height() - 30  # 30px отступ от верха
            h = min(h, max(50, max_h))

        self.setFixedSize(self.PANEL_W, h)

    # ── Style ─────────────────────────────────────────────────────

    def _apply_style(self):
        self.setStyleSheet("""
            QFrame#tag_panel {
                background: rgba(22, 22, 34, 230);
                border: 1.5px solid #4e4e6a;
                border-radius: 9px;
            }
            QWidget#tags_body { background: transparent; }
            QLabel { background: transparent; border: none; color: #d0d0e8; }
            QPushButton[flat="true"] {
                background: transparent; color: #9090b0; border: none;
                font-size: 12px;
            }
            QPushButton[flat="true"]:hover { color: #ffffff; }
            QPushButton#clear_btn {
                background: #3a2a2a; color: #e08080; border: 1px solid #6a3a3a;
                border-radius: 4px; font-size: 10px;
            }
            QPushButton#clear_btn:hover { background: #4a3030; }
        """)

    def apply_theme(self, bg_color, text_color, btn_bg=None, btn_text=None,
                    btn_hover=None, accent=None):
        bg = QColor(bg_color) if isinstance(bg_color, str) else bg_color
        lum = 0.299 * bg.red() + 0.587 * bg.green() + 0.114 * bg.blue()
        is_dark = lum < 128
        panel_bg = bg.lighter(135).name() if is_dark else bg.darker(118).name()
        border   = bg.lighter(170).name() if is_dark else bg.darker(140).name()
        tc = text_color if isinstance(text_color, str) else text_color.name()

        # Цвета кнопок тегов
        _btn_bg    = btn_bg    or (bg.lighter(155).name() if is_dark else bg.darker(112).name())
        _btn_text  = btn_text  or tc
        _btn_hover = btn_hover or (accent or ("#4a90d9" if is_dark else "#0078d4"))
        _accent    = accent    or ("#4a90d9" if is_dark else "#0078d4")

        # Пересчитываем, читается ли текст на hover-фоне
        hov_c = QColor(_btn_hover)
        hov_lum = 0.299 * hov_c.red() + 0.587 * hov_c.green() + 0.114 * hov_c.blue()
        hov_text = "#1a1a1a" if hov_lum > 128 else "#ffffff"

        # Сохраняем для кнопок тегов
        self._theme_btn_bg    = _btn_bg
        self._theme_btn_text  = _btn_text
        self._theme_btn_hover = _btn_hover
        self._theme_hov_text  = hov_text
        self._theme_accent    = _accent

        # Перестроить стили кнопок
        for tag, btn in self._tag_buttons.items():
            btn.setStyleSheet(self._tag_btn_style(tag in self._active_tags))

        self.setStyleSheet(f"""
            QFrame#tag_panel {{
                background: {panel_bg};
                border: 1.5px solid {border};
                border-radius: 9px;
            }}
            QWidget#tags_body {{ background: transparent; }}
            QLabel {{ background: transparent; border: none; color: {tc}; }}
            QPushButton[flat="true"] {{
                background: transparent; color: {tc}; border: none; font-size: 12px;
            }}
            QPushButton[flat="true"]:hover {{ color: {_accent}; }}
        """)


# ──────────────────────────────────────────────────────────────────
# Одна вкладка холста (CanvasTab)
# ──────────────────────────────────────────────────────────────────

class CanvasTab(QWidget):
    """Один .json холст = одна вкладка."""

    modified = pyqtSignal()

    def __init__(self, file_path: str = None):
        super().__init__()
        self.file_path = file_path
        self._dirty = False

        self.scene = CanvasScene()
        self.view  = CanvasView(self.scene)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.view)

        self.scene.changed_signal.connect(self._on_changed)

        # ── Панель тегов (overlay) ────────────────────────────────
        self._tag_panel = TagFilterPanel(self.view)
        self._tag_panel.filter_changed.connect(self._on_tag_filter)
        self.scene.changed_signal.connect(self._schedule_tags_refresh)
        self._tags_refresh_timer = QTimer()
        self._tags_refresh_timer.setSingleShot(True)
        self._tags_refresh_timer.setInterval(300)
        self._tags_refresh_timer.timeout.connect(self._refresh_tags)

        if file_path and os.path.isfile(file_path):
            self.load()
        else:
            self.scene.load_dict(dict(CANVAS_JSON_TEMPLATE))

    def _on_changed(self):
        self._dirty = True
        self.modified.emit()
        self.autosave()

    def _schedule_tags_refresh(self):
        self._tags_refresh_timer.start()

    def _refresh_tags(self):
        all_tags = []
        for block in self.scene._blocks.values():
            all_tags.extend(block.get_tags())
        self._tag_panel.update_tags(all_tags)
        self._reposition_tag_panel()

    def _reposition_tag_panel(self):
        if not self._tag_panel.isVisible():
            return
        margin = 12
        vh = self.view.height()
        ph = self._tag_panel.height()
        self._tag_panel.move(margin, vh - ph - margin)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._reposition_tag_panel()

    def _on_tag_filter(self, active_tags: list[str]):
        sc = self.scene
        if not active_tags:
            for block in sc._blocks.values():
                block.set_filter_dim(False)
            for arrow in sc._arrows.values():
                arrow.set_filter_dim(False)
            return
        active_set = set(active_tags)
        for block in sc._blocks.values():
            tags = set(block.get_tags())
            block.set_filter_dim(not bool(tags & active_set))
        for arrow in sc._arrows.values():
            fn_tags = set(arrow.from_node.block.get_tags()) if arrow.from_node else set()
            tn_tags = set(arrow.to_node.block.get_tags()) if arrow.to_node else set()
            arrow.set_filter_dim(not bool((fn_tags | tn_tags) & active_set))

    def autosave(self):
        if self.file_path:
            self.save()

    def save(self, path: str = None) -> bool:
        target = path or self.file_path
        if not target:
            return False
        try:
            data = self.scene.to_dict()
            with open(target, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            self.file_path = target
            self._dirty = False
            self.modified.emit()   # убрать «*» в заголовке вкладки
            return True
        except Exception as ex:
            print(f"[Canvas] Save error: {ex}")
            return False

    def load(self, path: str = None) -> bool:
        target = path or self.file_path
        if not target or not os.path.isfile(target):
            return False
        try:
            with open(target, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.scene.load_dict(data)
            self.file_path = target
            self._dirty = False
            return True
        except Exception as ex:
            print(f"[Canvas] Load error: {ex}")
            return False

    def apply_theme(self, bg_color, text_color, grid_color):
        self.scene.apply_theme(bg_color, text_color, grid_color)
        bg = bg_color if isinstance(bg_color, str) else bg_color.name()
        self.view.setStyleSheet(f"QGraphicsView {{ background: {bg}; border: none; }}")

    @property
    def title(self):
        if self.file_path:
            name = os.path.basename(self.file_path)
            return name + (" *" if self._dirty else "")
        return ("Новый холст *" if self._dirty else "Новый холст")


# ──────────────────────────────────────────────────────────────────
# Главный виджет холста с вкладками (CanvasWidget)
# ──────────────────────────────────────────────────────────────────

class CanvasWidget(QWidget):
    """Управляет вкладками холстов (.json)."""

    SETTINGS_KEY    = "canvas_open_files"
    SETTINGS_ACTIVE = "canvas_active_index"

    def __init__(self, main_window=None):
        super().__init__()
        self.main_window = main_window
        self._tabs: list[CanvasTab] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # ═══════════════════════════════════════════════════════════
        # Toolbar — два ряда: (1) вкладки + файл + зум, (2) инструменты
        # ═══════════════════════════════════════════════════════════
        toolbar_widget = QWidget()
        toolbar_widget.setObjectName("canvas_toolbar_widget")
        toolbar_vlay = QVBoxLayout(toolbar_widget)
        toolbar_vlay.setContentsMargins(6, 4, 6, 4)
        toolbar_vlay.setSpacing(4)

        # ── Row 1: Вкладки · Файл · Правка · Зум ─────────────────
        row1 = QHBoxLayout()
        row1.setContentsMargins(0, 0, 0, 0)
        row1.setSpacing(2)

        self.tab_bar = QTabBar()
        self.tab_bar.setTabsClosable(True)
        self.tab_bar.setMovable(True)
        self.tab_bar.setExpanding(False)
        self.tab_bar.setUsesScrollButtons(True)
        self.tab_bar.currentChanged.connect(self._on_tab_changed)
        self.tab_bar.tabCloseRequested.connect(self.close_tab)
        row1.addWidget(self.tab_bar, 1)

        btn_new = self._mk_btn("＋", "Новый холст")
        btn_new.clicked.connect(self.new_canvas)
        row1.addWidget(btn_new)

        row1.addWidget(self._mk_sep())

        btn_open = self._mk_btn("📂", "Открыть холст (.json)")
        btn_open.clicked.connect(self.open_canvas)
        row1.addWidget(btn_open)

        btn_save = self._mk_btn("💾", "Сохранить  (Ctrl+S)")
        btn_save.clicked.connect(self.save_current)
        row1.addWidget(btn_save)

        row1.addWidget(self._mk_sep())

        btn_undo = self._mk_btn("↩", "Отменить  (Ctrl+Z)")
        btn_undo.clicked.connect(self._undo_current)
        row1.addWidget(btn_undo)

        btn_redo = self._mk_btn("↪", "Повторить  (Ctrl+Y)")
        btn_redo.clicked.connect(self._redo_current)
        row1.addWidget(btn_redo)

        row1.addStretch()

        btn_zoom_out = self._mk_btn("−", "Уменьшить  (Ctrl+−)")
        btn_zoom_out.clicked.connect(lambda: self._zoom_current(-1))
        row1.addWidget(btn_zoom_out)

        self._zoom_label = QLabel("100%")
        self._zoom_label.setFixedWidth(50)
        self._zoom_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._zoom_label.setToolTip("Нажмите для сброса  (Ctrl+0)")
        self._zoom_label.setCursor(Qt.CursorShape.PointingHandCursor)
        self._zoom_label.mousePressEvent = lambda _: self._reset_zoom_current()
        row1.addWidget(self._zoom_label)

        btn_zoom_in = self._mk_btn("+", "Увеличить  (Ctrl+=)")
        btn_zoom_in.clicked.connect(lambda: self._zoom_current(+1))
        row1.addWidget(btn_zoom_in)

        btn_fit = self._mk_btn("⊡", "Вписать всё  (Ctrl+Shift+F)")
        btn_fit.clicked.connect(self._fit_current)
        row1.addWidget(btn_fit)

        toolbar_vlay.addLayout(row1)

        # ── Row 2: Быстрые инструменты · Вид · Статус ────────────
        row2 = QHBoxLayout()
        row2.setContentsMargins(0, 0, 0, 0)
        row2.setSpacing(2)

        btn_add_block = self._mk_btn("➕ Блок", "Добавить блок-заметку в центр холста", wide=True)
        btn_add_block.clicked.connect(self._add_block_center)
        row2.addWidget(btn_add_block)

        btn_add_text = self._mk_btn("📝 Текст", "Добавить свободный текст в центр холста", wide=True)
        btn_add_text.clicked.connect(self._add_text_center)
        row2.addWidget(btn_add_text)

        btn_add_img = self._mk_btn("🖼 Картинка", "Вставить изображение на холст", wide=True)
        btn_add_img.clicked.connect(self._add_image_center)
        row2.addWidget(btn_add_img)

        row2.addWidget(self._mk_sep())

        btn_grid = self._mk_btn("⚙ Сетка", "Настройки сетки…", wide=True)
        btn_grid.clicked.connect(self._open_grid_settings)
        row2.addWidget(btn_grid)

        self._btn_tags = self._mk_btn("🏷 Теги", "Показать / скрыть панель фильтра тегов", wide=True)
        self._btn_tags.setCheckable(True)
        self._btn_tags.clicked.connect(self._toggle_tag_panel)
        row2.addWidget(self._btn_tags)

        row2.addWidget(self._mk_sep())

        btn_select_all = self._mk_btn("⬚ Все", "Выделить всё  (Ctrl+A)", wide=True)
        btn_select_all.clicked.connect(self._select_all_current)
        row2.addWidget(btn_select_all)

        btn_deselect = self._mk_btn("✕ Снять", "Снять выделение  (Esc)", wide=True)
        btn_deselect.clicked.connect(self._deselect_current)
        row2.addWidget(btn_deselect)

        row2.addStretch()

        self._status_lbl = QLabel("  Холст пуст  ")
        self._status_lbl.setObjectName("canvas_status_lbl")
        self._status_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self._status_lbl.setToolTip("Количество объектов на текущем холсте")
        row2.addWidget(self._status_lbl)

        row2.addWidget(self._mk_sep())

        btn_export = self._mk_btn("📸 PNG", "Экспортировать холст в PNG-изображение", wide=True)
        btn_export.clicked.connect(lambda: self.export_to_image('PNG'))
        row2.addWidget(btn_export)

        toolbar_vlay.addLayout(row2)

        layout.addWidget(toolbar_widget)

        self.stack = QStackedWidget()
        layout.addWidget(self.stack)

        for key, fn in [
            ("Ctrl+S",       self.save_current),
            ("Ctrl+Shift+F", self._fit_current),
            ("Ctrl+0",       self._reset_zoom_current),
            ("Ctrl+Z",       self._undo_current),
            ("Ctrl+Y",       self._redo_current),
        ]:
            sc = QShortcut(QKeySequence(key), self)
            sc.activated.connect(fn)

        self._current_theme = {}
        self._current_theme_name = 'dark'
        self._last_themes_dict: dict = {}

        # ── ChaosUltra: таймер периодической перегенерации темы ──
        self._chaos_timer = QTimer()
        self._chaos_timer.setInterval(60000)
        self._chaos_timer.timeout.connect(self._refresh_chaos_theme)

    # ── UI helpers ───────────────────────────────────────────────

    @staticmethod
    def _mk_btn(text: str, tooltip: str = "", wide: bool = False) -> QPushButton:
        btn = QPushButton(text)
        btn.setFixedHeight(24)
        if wide:
            btn.setMinimumWidth(56)
            btn.setMaximumWidth(140)
        else:
            btn.setFixedWidth(26)
        if tooltip:
            btn.setToolTip(tooltip)
        return btn

    @staticmethod
    def _mk_sep() -> QFrame:
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.VLine)
        sep.setFrameShadow(QFrame.Shadow.Sunken)
        sep.setFixedWidth(8)
        sep.setFixedHeight(20)
        return sep

    # ── Quick-add tools ──────────────────────────────────────────

    def _view_center_scene(self) -> QPointF:
        tab = self.current_tab()
        if not tab:
            return QPointF(0.0, 0.0)
        return tab.view.mapToScene(tab.view.viewport().rect().center())

    def _add_block_center(self):
        tab = self.current_tab()
        if tab:
            tab.scene.add_block_at(self._view_center_scene())

    def _add_text_center(self):
        tab = self.current_tab()
        if tab:
            tab.scene.add_text_at(self._view_center_scene())

    def _add_image_center(self):
        tab = self.current_tab()
        if tab:
            tab.scene.add_image_at(self._view_center_scene())

    def _open_grid_settings(self):
        tab = self.current_tab()
        if not tab:
            return
        sc = tab.scene
        dlg = GridSettingsDialog(sc.grid_type, sc.grid_scale,
                                 sc.snap_to_grid, sc.snap_to_blocks, self)
        if dlg.exec():
            sc.grid_type      = dlg.grid_type
            sc.grid_scale     = dlg.grid_scale
            sc.snap_to_grid   = dlg.snap
            sc.snap_to_blocks = dlg.snap_blocks
            sc.update()
            sc.changed_signal.emit()

    def _toggle_tag_panel(self, checked: bool):
        tab = self.current_tab()
        if not tab:
            return
        panel = tab._tag_panel
        if checked:
            panel.show()
            tab._reposition_tag_panel()
        else:
            panel.hide()

    def _select_all_current(self):
        tab = self.current_tab()
        if tab:
            for item in tab.scene.items():
                item.setSelected(True)

    def _deselect_current(self):
        tab = self.current_tab()
        if tab:
            tab.scene.clearSelection()

    # ── Status label ─────────────────────────────────────────────

    def _update_status(self):
        tab = self.current_tab()
        if not tab:
            self._status_lbl.setText("  Холст пуст  ")
            return
        sc = tab.scene
        parts = []
        if sc._blocks: parts.append(f"🔲 {len(sc._blocks)}")
        if sc._arrows: parts.append(f"↗ {len(sc._arrows)}")
        if sc._texts:  parts.append(f"📝 {len(sc._texts)}")
        if sc._images: parts.append(f"🖼 {len(sc._images)}")
        self._status_lbl.setText(
            ("  " + "  ·  ".join(parts) + "  ") if parts else "  Холст пуст  "
        )

    # ── Tab management ───────────────────────────────────────────

    def _add_tab(self, tab: CanvasTab):
        self._tabs.append(tab)
        self.stack.addWidget(tab)
        idx = self.tab_bar.addTab(tab.title)
        tab.modified.connect(lambda: self._refresh_tab_title(tab))
        tab.view.zoom_changed.connect(self._on_zoom_changed)
        tab.scene.changed_signal.connect(self._update_status)
        self.tab_bar.setCurrentIndex(idx)
        self.stack.setCurrentWidget(tab)
        if self._current_theme:
            tab.apply_theme(**self._current_theme)
        return idx

    def _refresh_tab_title(self, tab):
        try:
            idx = self._tabs.index(tab)
            self.tab_bar.setTabText(idx, tab.title)
        except ValueError:
            pass

    def _on_tab_changed(self, idx):
        if 0 <= idx < len(self._tabs):
            self.stack.setCurrentWidget(self._tabs[idx])
            zoom = self._tabs[idx].view._zoom
            self._zoom_label.setText(f"{int(zoom * 100)}%")
            self._btn_tags.setChecked(self._tabs[idx]._tag_panel.isVisible())
            self._update_status()

    def new_canvas(self, file_path=None):
        if file_path:
            for i, t in enumerate(self._tabs):
                if t.file_path and os.path.normpath(t.file_path) == os.path.normpath(file_path):
                    self.tab_bar.setCurrentIndex(i)
                    return

        tab = CanvasTab(file_path)
        self._add_tab(tab)

        if not file_path:
            self._save_as(tab)

    def open_canvas(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Открыть холст", "", "Canvas JSON (*.json);;All Files (*)")
        if path:
            self.new_canvas(path)

    def open_file(self, path: str):
        if not path.endswith('.json'):
            QMessageBox.warning(self, "Холст", "Холст работает только с .json файлами.")
            return
        self.new_canvas(path)

    def close_tab(self, idx: int):
        if not (0 <= idx < len(self._tabs)):
            return
        tab = self._tabs[idx]
        if tab._dirty:
            r = QMessageBox.question(
                self, "Несохранённые изменения",
                f"Сохранить '{tab.title}' перед закрытием?",
                QMessageBox.StandardButton.Yes |
                QMessageBox.StandardButton.No |
                QMessageBox.StandardButton.Cancel
            )
            if r == QMessageBox.StandardButton.Cancel:
                return
            if r == QMessageBox.StandardButton.Yes:
                if not tab.file_path:
                    self._save_as(tab)
                else:
                    tab.save()

        self._tabs.pop(idx)
        self.stack.removeWidget(tab)
        self.tab_bar.removeTab(idx)
        tab.deleteLater()

        if not self._tabs:
            self._create_default_tab()

    def _create_default_tab(self):
        tab = CanvasTab()
        self._add_tab(tab)

    def save_current(self):
        idx = self.tab_bar.currentIndex()
        if 0 <= idx < len(self._tabs):
            tab = self._tabs[idx]
            if tab.file_path:
                tab.save()
            else:
                self._save_as(tab)

    def _save_as(self, tab: CanvasTab):
        path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить холст", "canvas.json", "Canvas JSON (*.json)")
        if path:
            if not path.endswith('.json'):
                path += '.json'
            tab.save(path)
            self._refresh_tab_title(tab)

    def _on_zoom_changed(self, zoom: float):
        self._zoom_label.setText(f"{int(zoom * 100)}%")

    def _zoom_current(self, direction: int):
        tab = self.current_tab()
        if tab:
            factor = tab.view.ZOOM_STEP_WHEEL if direction > 0 else 1.0 / tab.view.ZOOM_STEP_WHEEL
            tab.view._apply_zoom(factor)

    def _reset_zoom_current(self):
        tab = self.current_tab()
        if tab:
            tab.view.reset_zoom()

    def _fit_current(self):
        tab = self.current_tab()
        if tab:
            tab.view.fit_to_content()

    def current_tab(self) -> CanvasTab | None:
        idx = self.tab_bar.currentIndex()
        return self._tabs[idx] if 0 <= idx < len(self._tabs) else None

    def _undo_current(self):
        tab = self.current_tab()
        if tab:
            tab.scene.undo()

    def _redo_current(self):
        tab = self.current_tab()
        if tab:
            tab.scene.redo()

    # ── Theme ─────────────────────────────────────────────────────

    def _refresh_chaos_theme(self):
        """Вызывается таймером: перегенерирует ChaosUltra каждые 600 мс."""
        if self._current_theme_name == 'chaos_ultra' and self._last_themes_dict:
            self.apply_theme('chaos_ultra', self._last_themes_dict)

    def apply_theme(self, theme_name: str, themes_dict: dict):
        self._current_theme_name = theme_name
        self._last_themes_dict = themes_dict

        # ── ChaosUltra: полностью рандомная тема при каждом вызове ──
        if theme_name == 'chaos_ultra':
            # Пытаемся импортировать генератор (themes.py или modules/themes.py)
            _gen_chaos = None
            for mod_path in ('themes', 'modules.themes'):
                try:
                    import importlib
                    _mod = importlib.import_module(mod_path)
                    _gen_chaos = getattr(_mod, 'generate_chaos_ultra_qss', None)
                    if _gen_chaos:
                        break
                except ImportError:
                    pass

            qss = _gen_chaos() if _gen_chaos else themes_dict.get(theme_name, themes_dict.get('dark', ''))

            # Рандомные цвета для словаря холста
            import random as _rand
            def _rnd_c() -> str:
                return "#{:06x}".format(_rand.randint(0, 0xFFFFFF))

            CANVAS_THEME_COLORS['chaos_ultra'] = {
                'btn_fg':       _rnd_c(),
                'btn_hover_fg': _rnd_c(),
                'tab_fg':       _rnd_c(),
                'status_fg':    _rnd_c(),
                'accent':       _rnd_c(),
            }

            # Запускаем таймер хаоса
            if not self._chaos_timer.isActive():
                self._chaos_timer.start()
        else:
            qss = themes_dict.get(theme_name, themes_dict.get('dark', ''))
            # Останавливаем таймер хаоса при смене темы
            if self._chaos_timer.isActive():
                self._chaos_timer.stop()

        # ── Базовые цвета из темы ────────────────────────────────
        bg_color   = _extract_qss_color(qss, 'QMainWindow', 'background-color') or "#1e1e1e"
        text_color = _extract_qss_color(qss, 'QMainWindow', 'color') or "#d4d4d4"

        bg     = QColor(bg_color)
        bg_lum = 0.299 * bg.red() + 0.587 * bg.green() + 0.114 * bg.blue()
        is_dark = bg_lum < 128
        grid_color = bg.lighter(130).name() if is_dark else bg.darker(115).name()

        self._current_theme = dict(bg_color=bg_color, text_color=text_color, grid_color=grid_color)

        # ── Явные цвета текста из словаря ────────────────────────
        tc = _canvas_text_colors(theme_name, bg_color, text_color)
        btn_fg      = tc['btn_fg']
        btn_hover_fg = tc['btn_hover_fg']
        tab_fg      = tc['tab_fg']
        status_fg   = tc['status_fg']
        accent      = tc['accent']

        # ── Фоны кнопок из темы ──────────────────────────────────
        btn_bg = (
            _extract_qss_color(qss, 'QPushButton', 'background-color') or
            _extract_qss_color(qss, 'QPushButton', 'background') or
            (bg.lighter(145).name() if is_dark else bg.darker(115).name())
        )
        btn_hov_bg = (
            _extract_qss_color(qss, 'QPushButton:hover', 'background-color') or
            _extract_qss_color(qss, 'QPushButton:hover', 'background') or
            (bg.lighter(165).name() if is_dark else bg.darker(108).name())
        )
        btn_prs_bg = QColor(btn_hov_bg).darker(112).name()

        # border из темы (полная строка, напр. "1px solid #555555")
        btn_border = (
            _extract_qss_prop(qss, 'QPushButton', 'border') or
            f"1px solid {bg.lighter(170).name() if is_dark else bg.darker(140).name()}"
        )
        btn_radius = _extract_qss_prop(qss, 'QPushButton', 'border-radius') or "3px"

        # hover border-color (только цвет, не строка)
        btn_hov_brd_color = (
            _extract_qss_color(qss, 'QPushButton:hover', 'border-color') or
            _extract_qss_color(qss, 'QPushButton:hover', 'border') or
            accent
        )

        # ── Checked (кнопка 🏷 Теги) — фон = accent, текст = btn_hover_fg
        checked_bg  = accent
        checked_fg  = btn_hover_fg

        # ── Фон тулбара ──────────────────────────────────────────
        bar_bg = (
            _extract_qss_color(qss, 'QToolBar', 'background') or
            _extract_qss_color(qss, 'QStatusBar', 'background') or
            (bg.lighter(112).name() if is_dark else bg.darker(106).name())
        )

        # ── Таб-бар ──────────────────────────────────────────────
        tab_bg = (
            _extract_qss_color(qss, 'QTabBar::tab', 'background-color') or
            _extract_qss_color(qss, 'QTabBar::tab', 'background') or
            (bg.lighter(120).name() if is_dark else bg.darker(108).name())
        )
        tab_hov_bg = btn_hov_bg
        tab_brd    = bg.lighter(150).name() if is_dark else bg.darker(130).name()

        self.setStyleSheet(f"""
            /* ── Тулбар ───────────────────────────────────── */
            QWidget#canvas_toolbar_widget {{
                background: {bar_bg};
                border-bottom: 1px solid {tab_brd};
            }}
            QWidget {{ background: {bg_color}; color: {text_color}; }}

            /* ── Таб-бар ─────────────────────────────────── */
            QTabBar {{ background: transparent; }}
            QTabBar::tab {{
                background: {tab_bg};
                color: {tab_fg};
                padding: 3px 10px;
                border: 1px solid {tab_brd};
                border-bottom: none;
                border-radius: 3px 3px 0 0;
                min-width: 60px;
                max-width: 180px;
            }}
            QTabBar::tab:selected {{
                background: {bg_color};
                color: {tab_fg};
                border-bottom: 2px solid {accent};
                font-weight: 600;
            }}
            QTabBar::tab:hover:!selected {{
                background: {tab_hov_bg};
                color: {btn_hover_fg};
            }}

            /* ── Кнопки — фоны из темы, текст из словаря ── */
            QPushButton {{
                background-color: {btn_bg};
                color: {btn_fg};
                border: {btn_border};
                border-radius: {btn_radius};
                padding: 1px 5px;
                font-size: 11px;
                outline: none;
            }}
            QPushButton:hover {{
                background-color: {btn_hov_bg};
                color: {btn_hover_fg};
                border-color: {btn_hov_brd_color};
            }}
            QPushButton:pressed {{
                background-color: {btn_prs_bg};
                color: {btn_hover_fg};
            }}
            QPushButton:checked {{
                background-color: {checked_bg};
                color: {checked_fg};
                border-color: {QColor(checked_bg).darker(130).name()};
            }}
            QPushButton:checked:hover {{
                background-color: {QColor(checked_bg).lighter(115).name()};
                color: {checked_fg};
            }}
            QPushButton:focus {{ outline: none; }}

            /* ── Разделители ─────────────────────────────── */
            QFrame[frameShape="5"] {{
                color: {tab_brd};
                background: {tab_brd};
                border: none;
                max-width: 1px;
            }}

            /* ── Zoom label ──────────────────────────────── */
            QLabel {{
                background: {btn_bg};
                color: {btn_fg};
                border: {btn_border};
                border-radius: {btn_radius};
                padding: 1px 4px;
                font-size: 11px;
            }}

            /* ── Статус-лейбл ────────────────────────────── */
            QLabel#canvas_status_lbl {{
                background: transparent;
                border: none;
                color: {status_fg};
                font-size: 11px;
                min-width: 60px;
            }}
        """)

        # Zoom label явно, чтобы не перебивался
        self._zoom_label.setStyleSheet(
            f"background:{btn_bg}; color:{btn_fg}; border:{btn_border};"
            f" border-radius:{btn_radius}; padding:1px 2px; font-size:11px;"
        )
        self._update_status()

        for tab in self._tabs:
            tab.apply_theme(bg_color, text_color, grid_color)
            if hasattr(tab, '_tag_panel'):
                tab._tag_panel.apply_theme(
                    bg_color, text_color,
                    btn_bg=btn_bg, btn_text=btn_fg,
                    btn_hover=btn_hov_bg, accent=accent
                )

    # ── Session persistence ───────────────────────────────────────

    def save_session(self):
        s = QSettings("MDEditor", "Canvas")
        paths = [t.file_path for t in self._tabs if t.file_path]
        s.setValue(self.SETTINGS_KEY, paths)
        s.setValue(self.SETTINGS_ACTIVE, self.tab_bar.currentIndex())
        s.sync()

    def restore_session(self):
        s = QSettings("MDEditor", "Canvas")
        paths = s.value(self.SETTINGS_KEY, [])
        active = int(s.value(self.SETTINGS_ACTIVE, 0))

        if paths:
            for p in paths:
                if os.path.isfile(p):
                    tab = CanvasTab(p)
                    self._add_tab(tab)
        if not self._tabs:
            self._create_default_tab()
        if 0 <= active < len(self._tabs):
            self.tab_bar.setCurrentIndex(active)

    def export_to_image(self, format_str='PNG'):
        """Экспортировать текущий холст в изображение (PNG, JPEG, BMP)."""
        tab = self.current_tab()
        if not tab:
            QMessageBox.warning(self, "Экспорт", "Нет открытого холста")
            return
        
        formats = {'PNG': 'PNG Image (*.png)', 'JPEG': 'JPEG Image (*.jpg)', 'BMP': 'BMP Image (*.bmp)'}
        ext = format_str.lower()
        
        path, _ = QFileDialog.getSaveFileName(
            self, f"Экспортировать как {format_str}", f"canvas.{ext}",
            formats.get(format_str, 'PNG Image (*.png)'))
        
        if not path:
            return
        
        # Определяем размер: все элементы + отступ
        sc = tab.scene
        if not sc.items():
            QMessageBox.warning(self, "Экспорт", "Холст пуст")
            return
        
        rect = QRectF()
        for item in sc.items():
            if not isinstance(item, TempArrow):  # Исключаем временные элементы
                rect = rect.united(item.mapToScene(item.boundingRect()).boundingRect())
        
        if rect.isEmpty():
            QMessageBox.warning(self, "Экспорт", "Нет видимых объектов")
            return
        
        margin = 50
        rect.adjust(-margin, -margin, margin, margin)
        
        # Создаём изображение
        img = QPixmap(int(rect.width()), int(rect.height()))
        img.fill(sc._bg_color)
        
        painter = QPainter(img)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.translate(-rect.x(), -rect.y())
        
        sc.render(painter, QRectF(rect), rect)
        painter.end()
        
        if img.save(path):
            QMessageBox.information(self, "Успех", f"Холст экспортирован в {os.path.basename(path)}")
        else:
            QMessageBox.warning(self, "Ошибка", "Не удалось сохранить изображение")


# ──────────────────────────────────────────────────────────────────
# Хелпер: парсинг цвета из QSS-строки
# ──────────────────────────────────────────────────────────────────

def _extract_qss_color(qss: str, selector: str, prop: str) -> str | None:
    import re
    pattern = re.escape(selector) + r'\s*(?:,\s*\S+\s*)*\{([^}]+)\}'
    m = re.search(pattern, qss)
    if not m:
        return None
    block = m.group(1)
    prop_pattern = re.escape(prop) + r'\s*:\s*([^;]+);'
    pm = re.search(prop_pattern, block)
    if not pm:
        return None
    raw = pm.group(1).strip()
    # Если значение составное (например "2px solid #007acc") — вытащить цветовой токен
    color_pat = re.search(r'(#[0-9a-fA-F]{3,8}|rgba?\([^)]+\))', raw)
    if color_pat:
        return color_pat.group(1)
    return raw


def _extract_qss_prop(qss: str, selector: str, prop: str) -> str | None:
    """Вернуть полное сырое значение CSS-свойства (без выделения цвета)."""
    import re
    pattern = re.escape(selector) + r'\s*(?:,\s*\S+\s*)*\{([^}]+)\}'
    m = re.search(pattern, qss)
    if not m:
        return None
    block = m.group(1)
    prop_pattern = re.escape(prop) + r'\s*:\s*([^;]+);'
    pm = re.search(prop_pattern, block)
    if not pm:
        return None
    return pm.group(1).strip()


# ──────────────────────────────────────────────────────────────────
# Явные цвета текста для каждой темы (чтобы текст никогда не сливался с фоном)
# Структура: theme_name → dict с ключами:
#   btn_fg        — текст на кнопке (нормальное состояние)
#   btn_hover_fg  — текст на кнопке при наведении
#   tab_fg        — текст на вкладках таб-бара
#   status_fg     — текст счётчика / статуса
#   accent        — акцентная линия выбранной вкладки
# ──────────────────────────────────────────────────────────────────
CANVAS_THEME_COLORS: dict[str, dict[str, str]] = {
    'dark': {
        'btn_fg':       '#d4d4d4',
        'btn_hover_fg': '#ffffff',
        'tab_fg':       '#c8c8c8',
        'status_fg':    '#9a9a9a',
        'accent':       '#007acc',
    },
    'light': {
        'btn_fg':       '#333333',
        'btn_hover_fg': '#000000',
        'tab_fg':       '#333333',
        'status_fg':    '#666666',
        'accent':       '#0078d4',
    },
    'blue': {
        'btn_fg':       '#0056b3',
        'btn_hover_fg': '#003d80',
        'tab_fg':       '#004494',
        'status_fg':    '#0056b3',
        'accent':       '#007acc',
    },
    'green': {
        'btn_fg':       '#1a6b1a',
        'btn_hover_fg': '#145214',
        'tab_fg':       '#1a6b1a',
        'status_fg':    '#228b22',
        'accent':       '#228b22',
    },
    'high_contrast': {
        'btn_fg':       '#ffffff',
        'btn_hover_fg': '#f2cc60',
        'tab_fg':       '#ffffff',
        'status_fg':    '#f2cc60',
        'accent':       '#f2cc60',
    },
    'absolute_white': {
        'btn_fg':       '#000000',
        'btn_hover_fg': '#000000',
        'tab_fg':       '#000000',
        'status_fg':    '#444444',
        'accent':       '#000000',
    },
    'absolute_black': {
        'btn_fg':       '#ffffff',
        'btn_hover_fg': '#ffffff',
        'tab_fg':       '#aaaaaa',
        'status_fg':    '#888888',
        'accent':       '#ffffff',
    },
    'github_light': {
        'btn_fg':       '#24292f',
        'btn_hover_fg': '#0969da',
        'tab_fg':       '#1f2328',
        'status_fg':    '#57606a',
        'accent':       '#fd8c73',
    },
    'github_dark': {
        'btn_fg':       '#c9d1d9',
        'btn_hover_fg': '#f0f6fc',
        'tab_fg':       '#8b949e',
        'status_fg':    '#8b949e',
        'accent':       '#f78166',
    },
    'sepia': {
        'btn_fg':       '#433422',
        'btn_hover_fg': '#2c2115',
        'tab_fg':       '#5c4b37',
        'status_fg':    '#5c4b37',
        'accent':       '#b58900',
    },
    'nordic': {
        'btn_fg':       '#eceff4',
        'btn_hover_fg': '#ffffff',
        'tab_fg':       '#d8dee9',
        'status_fg':    '#9299ad',
        'accent':       '#88c0d0',
    },
    'pink': {
        'btn_fg':       '#880e4f',
        'btn_hover_fg': '#560b33',
        'tab_fg':       '#880e4f',
        'status_fg':    '#c2185b',
        'accent':       '#ec407a',
    },
    'toxic': {
        'btn_fg':       '#22ff00',
        'btn_hover_fg': '#aaffaa',
        'tab_fg':       '#9d00ff',
        'status_fg':    '#22ff00',
        'accent':       '#22ff00',
    },
    'chaos': {
        'btn_fg':       '#00ff99',
        'btn_hover_fg': '#ffffff',
        'tab_fg':       '#00ff99',
        'status_fg':    '#ff9900',
        'accent':       '#ffffff',
    },
    'cosmic': {
        'btn_fg':       '#00d4ff',
        'btn_hover_fg': '#b0e0ff',
        'tab_fg':       '#6ec7ff',
        'status_fg':    '#6ec7ff',
        'accent':       '#ff6ec7',
    },
    'chaos_ultra': {
        'btn_fg':       '#ffffff',
        'btn_hover_fg': '#ffffff',
        'tab_fg':       '#ffffff',
        'status_fg':    '#ffffff',
        'accent':       '#ffffff',
    },
}


def _canvas_text_colors(theme_name: str, bg_color: str, text_color: str) -> dict[str, str]:
    """
    Вернуть явные цвета текста для тулбара холста.
    Если тема есть в словаре — берём оттуда; иначе считаем по яркости фона.
    """
    if theme_name in CANVAS_THEME_COLORS:
        return CANVAS_THEME_COLORS[theme_name]

    # Фолбэк: яркость фона определяет, тёмная тема или светлая
    bg = QColor(bg_color)
    lum = 0.299 * bg.red() + 0.587 * bg.green() + 0.114 * bg.blue()
    is_dark = lum < 128
    fg      = '#f0f0f0' if is_dark else '#1a1a1a'
    accent  = '#007acc' if is_dark else '#0078d4'
    return {
        'btn_fg':       fg,
        'btn_hover_fg': '#ffffff' if is_dark else '#000000',
        'tab_fg':       fg,
        'status_fg':    '#9a9a9a' if is_dark else '#666666',
        'accent':       accent,
    }


# ──────────────────────────────────────────────────────────────────
# Утилита: создать пустой .json файл холста
# ──────────────────────────────────────────────────────────────────

def create_empty_canvas_json(path: str) -> bool:
    try:
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(dict(CANVAS_JSON_TEMPLATE), f, ensure_ascii=False, indent=2)
        return True
    except Exception as ex:
        print(f"[Canvas] Create error: {ex}")
        return False