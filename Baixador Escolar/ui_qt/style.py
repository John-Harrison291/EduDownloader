"""Geometria lógica e pintura de controles; Fusion mantém semântica e teclado."""

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QPainter, QPainterPath, QPen, QPalette
from PySide6.QtWidgets import (
    QAbstractItemView,
    QProxyStyle,
    QStyleOptionButton,
    QStyleOptionHeader,
)


class DesignStyle(QProxyStyle):
    def __init__(self, tokens):
        super().__init__("Fusion")
        self.tokens = tokens

    def sizeFromContents(self, kind, option, size, widget=None):
        result = super().sizeFromContents(kind, option, size, widget)
        if kind in (self.ContentsType.CT_CheckBox, self.ContentsType.CT_RadioButton):
            return QSize(
                size.width() + self._indicator_side(option) + 3 * self.tokens.spacing,
                max(
                    self.tokens.control_height,
                    option.fontMetrics.height() + 2 * self.tokens.spacing,
                ),
            )
        if kind in (
            self.ContentsType.CT_PushButton,
            self.ContentsType.CT_ComboBox,
            self.ContentsType.CT_LineEdit,
            self.ContentsType.CT_ToolButton,
        ):
            return QSize(
                result.width() + 12,
                max(self.tokens.control_height, result.height() + 4),
            )
        return result

    @staticmethod
    def _indicator_side(option):
        return max(16, round(option.fontMetrics.height() * 0.9))

    def subElementRect(self, element, option, widget=None):
        se = self.SubElement
        if element in (se.SE_CheckBoxClickRect, se.SE_RadioButtonClickRect):
            return option.rect
        bounds = option.rect
        pad = self.tokens.spacing
        if element in (se.SE_CheckBoxIndicator, se.SE_RadioButtonIndicator):
            side = self._indicator_side(option)
            rect = bounds.adjusted(pad, (bounds.height() - side) // 2, 0, 0)
            rect.setSize(QSize(side, side))
            return self.visualRect(option.direction, bounds, rect)
        if element in (se.SE_CheckBoxContents, se.SE_RadioButtonContents):
            rect = bounds.adjusted(2 * pad + self._indicator_side(option), 0, -pad, 0)
            return self.visualRect(option.direction, bounds, rect)
        return super().subElementRect(element, option, widget)

    def _box(self, painter, rect, fill, stroke, width=1, radius=None, dashed=False):
        radius = self.tokens.control_radius if radius is None else radius
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(stroke, width)
        if dashed:
            pen.setStyle(Qt.PenStyle.DashLine)
        painter.setPen(pen)
        painter.setBrush(fill)
        inset = width / 2
        painter.drawRoundedRect(
            QRectF(rect).adjusted(inset, inset, -inset, -inset), radius, radius
        )
        painter.restore()

    def _focus(self, option, painter):
        self._box(
            painter,
            option.rect,
            Qt.BrushStyle.NoBrush,
            option.palette.highlight().color(),
            2,
        )

    def drawControl(self, element, option, painter, widget=None):
        ce, state, p = self.ControlElement, option.state, option.palette
        flag = self.StateFlag
        if element in (ce.CE_CheckBox, ce.CE_RadioButton):
            radio = element == ce.CE_RadioButton
            se, pe = self.SubElement, self.PrimitiveElement
            part = QStyleOptionButton(option)
            part.rect = self.subElementRect(
                se.SE_RadioButtonIndicator if radio else se.SE_CheckBoxIndicator,
                option,
                widget,
            )
            self.drawPrimitive(
                pe.PE_IndicatorRadioButton if radio else pe.PE_IndicatorCheckBox,
                part,
                painter,
                widget,
            )
            part.rect = self.subElementRect(
                se.SE_RadioButtonContents if radio else se.SE_CheckBoxContents,
                option,
                widget,
            )
            super().drawControl(
                ce.CE_RadioButtonLabel if radio else ce.CE_CheckBoxLabel,
                part,
                painter,
                widget,
            )
            if state & flag.State_HasFocus:
                self._focus(option, painter)
            return
        if (
            element == ce.CE_HeaderSection
            and widget
            and widget.property("materialHeader")
        ):
            painter.fillRect(option.rect, p.base())
            tint = p.alternateBase().color()
            tint.setAlpha(122)
            painter.fillRect(option.rect, tint)
            painter.save()
            painter.setPen(p.midlight().color())
            painter.drawLine(option.rect.bottomLeft(), option.rect.bottomRight())
            painter.restore()
            return
        if (
            element == ce.CE_HeaderLabel
            and widget
            and widget.property("materialHeader")
        ):
            label = QStyleOptionHeader(option)
            label.rect.adjust(self.tokens.margin, 0, -self.tokens.margin, 0)
            label.palette.setColor(QPalette.ColorRole.ButtonText, p.mid().color())
            super().drawControl(element, label, painter, widget)
            return
        if element == ce.CE_TabBarTabShape:
            selected = state & flag.State_Selected
            rect = option.rect.adjusted(0, 0, 0, -1)
            painter.fillRect(rect, p.alternateBase() if selected else p.window())
            bar = rect.adjusted(0, rect.height() - 3, 0, 0)
            painter.fillRect(bar, p.highlight() if selected else p.midlight())
            if selected and widget and widget.hasFocus():
                self._focus(option, painter)
            return
        if element == ce.CE_PushButton:
            kind = widget.property("buttonRole") if widget else None
            solid = kind == "primary" or bool(state & flag.State_On)
            enabled = bool(state & flag.State_Enabled)
            fill = p.highlight().color() if solid else p.base().color()
            ink = p.highlightedText().color() if solid else p.buttonText().color()
            stroke = fill if solid else p.mid().color()
            if not enabled:
                fill, ink, stroke = (
                    p.alternateBase().color(),
                    p.mid().color(),
                    p.midlight().color(),
                )
            elif state & (flag.State_Sunken | flag.State_MouseOver):
                if solid:
                    # Misturar na direção que aumenta o contraste do texto.
                    amount = 125 if state & flag.State_Sunken else 112
                    fill = (
                        fill.lighter(amount)
                        if ink.lightness() < 128
                        else fill.darker(amount)
                    )
                else:
                    fill = p.alternateBase().color()
                    stroke = p.highlight().color()
                    if state & flag.State_Sunken:
                        stroke = ink
            if kind in ("tile", "quiet") and enabled and not solid:
                if state & (flag.State_MouseOver | flag.State_Sunken):
                    stroke = p.highlight().color()
                elif kind == "quiet":
                    fill = stroke = Qt.BrushStyle.NoBrush
                else:
                    stroke = p.midlight().color()
                if kind == "quiet":
                    ink = p.highlight().color()
            radius = (
                self.tokens.card_radius
                if kind in ("card", "tile")
                else self.tokens.control_radius
            )
            if fill != Qt.BrushStyle.NoBrush:
                self._box(
                    painter, option.rect, fill, stroke, 1, radius, dashed=kind == "file"
                )
            if enabled and state & flag.State_HasFocus:
                self._box(
                    painter,
                    option.rect.adjusted(2, 2, -2, -2),
                    Qt.BrushStyle.NoBrush,
                    ink if solid else p.highlight().color(),
                    2,
                    radius - 2,
                )
            if not option.text and not option.icon.isNull():
                area = self.alignedRect(
                    option.direction,
                    Qt.AlignmentFlag.AlignCenter,
                    option.iconSize,
                    option.rect,
                )
                option.icon.paint(painter, area)
                return
            label = QStyleOptionButton(option)
            label.palette.setColor(QPalette.ColorRole.ButtonText, ink)
            super().drawControl(ce.CE_PushButtonLabel, label, painter, widget)
            return
        super().drawControl(element, option, painter, widget)

    def drawPrimitive(self, element, option, painter, widget=None):
        pe = self.PrimitiveElement
        if element in (pe.PE_IndicatorCheckBox, pe.PE_IndicatorRadioButton):
            p = option.palette
            marked = option.state & (
                self.StateFlag.State_On | self.StateFlag.State_NoChange
            )
            radio = element == pe.PE_IndicatorRadioButton
            rect = QRectF(option.rect).adjusted(1, 1, -1, -1)
            painter.save()
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            enabled = bool(option.state & self.StateFlag.State_Enabled)
            accent = p.highlight() if enabled else p.mid()
            pressed = enabled and bool(option.state & self.StateFlag.State_Sunken)
            hover = enabled and bool(option.state & self.StateFlag.State_MouseOver)
            fill = accent.color() if marked else p.base().color()
            edge = accent.color() if marked or hover or pressed else p.mid().color()
            if marked and (pressed or hover):
                factor = 128 if pressed else 112
                fill = (
                    fill.lighter(factor)
                    if p.highlightedText().color().lightness() < 128
                    else fill.darker(factor)
                )
            elif pressed or hover:
                fill = p.midlight().color() if pressed else p.alternateBase().color()
            painter.setPen(QPen(edge, 2 if pressed else 1.5))
            painter.setBrush(fill)
            radius = rect.height() / 2 if radio else rect.height() * 0.22
            painter.drawRoundedRect(rect, radius, radius)
            if marked:
                ink = p.highlightedText() if enabled else p.base()
                pen = QPen(ink.color(), max(1.6, rect.height() * 0.10))
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
                painter.setPen(pen)
                center = rect.center()
                unit = rect.width()
                if radio:
                    painter.setBrush(ink)
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.drawEllipse(center, 0.22 * unit, 0.22 * unit)
                elif option.state & self.StateFlag.State_NoChange:
                    painter.drawLine(
                        center - QPointF(unit * 0.23, 0),
                        center + QPointF(unit * 0.23, 0),
                    )
                else:
                    mark = QPainterPath(center + QPointF(-unit * 0.25, 0))
                    mark.lineTo(center + QPointF(-unit * 0.07, unit * 0.18))
                    mark.lineTo(center + QPointF(unit * 0.26, -unit * 0.20))
                    painter.setBrush(Qt.BrushStyle.NoBrush)
                    painter.drawPath(mark)
            painter.restore()
            return
        if element == pe.PE_Frame and isinstance(widget, QAbstractItemView):
            focused = widget.hasFocus()
            edge = option.palette.highlight() if focused else option.palette.mid()
            self._box(
                painter,
                option.rect,
                Qt.BrushStyle.NoBrush,
                edge.color(),
                2 if focused else 1,
                0,
            )
            return
        if element == pe.PE_PanelLineEdit:
            p = option.palette
            focus = bool(option.state & self.StateFlag.State_HasFocus)
            invalid = widget is not None and widget.property("invalid")
            edge = p.brightText() if invalid else p.highlight() if focus else p.mid()
            self._box(
                painter,
                option.rect,
                p.base(),
                edge.color(),
                2 if focus or invalid else 1,
            )
            if focus and invalid:
                self._box(
                    painter,
                    option.rect.adjusted(3, 3, -3, -3),
                    Qt.BrushStyle.NoBrush,
                    p.highlight().color(),
                    2,
                )
            return
        super().drawPrimitive(element, option, painter, widget)

    def drawComplexControl(self, control, option, painter, widget=None):
        if control == self.ComplexControl.CC_ScrollBar:
            # Preserve as setas, trilho, áreas de arraste e repetição do estilo.
            super().drawComplexControl(control, option, painter, widget)
            handle = self.subControlRect(
                control, option, self.SubControl.SC_ScrollBarSlider, widget
            )
            if not handle.isEmpty():
                palette = option.palette
                active = bool(
                    option.activeSubControls & self.SubControl.SC_ScrollBarSlider
                )
                painter.fillRect(handle, palette.window())
                fill = palette.highlight() if active else palette.mid()
                rect = handle.adjusted(2, 2, -2, -2)
                radius = max(0, min(rect.width(), rect.height()) / 2)
                self._box(painter, rect, fill, fill.color(), 1, radius)
            return
        if control == self.ComplexControl.CC_ComboBox and not option.editable:
            p, flag = option.palette, self.StateFlag
            focus = bool(option.state & flag.State_HasFocus)
            hover = bool(option.state & flag.State_MouseOver)
            self._box(
                painter,
                option.rect,
                p.alternateBase() if hover else p.base(),
                p.highlight().color() if focus else p.mid().color(),
                2 if focus else 1,
            )
            if focus and widget is not None and widget.property("onBanner"):
                self._box(
                    painter,
                    option.rect,
                    Qt.BrushStyle.NoBrush,
                    p.windowText().color(),
                    1,
                )
                self._box(
                    painter,
                    option.rect.adjusted(2, 2, -2, -2),
                    Qt.BrushStyle.NoBrush,
                    p.highlight().color(),
                    2,
                )
            arrow = self.subControlRect(
                control, option, self.SubControl.SC_ComboBoxArrow, widget
            ).center()
            painter.save()
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(QPen(p.buttonText().color(), 1.7))
            x, y = arrow.x(), arrow.y()
            painter.drawLine(x - 4, y - 2, x, y + 2)
            painter.drawLine(x, y + 2, x + 4, y - 2)
            painter.restore()
            return
        super().drawComplexControl(control, option, painter, widget)
