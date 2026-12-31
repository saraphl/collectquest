"""A one-line label naming a deck, shortened to the width it gets, with the full name on hover."""
from __future__ import annotations

from typing import Callable

from aqt.qt import QColor, QLabel, QPainter, QPen, QSize, QSizePolicy, Qt

from .hover_tip import set_hover_tip

# A name is never cut to fewer characters than this.
_MIN_CHARS = 4
# More of a name than any window has room for, so an absurdly long one isn't measured in full.
_MAX_CHARS = 100


def shorten_deck_name(name: str, fits: Callable[[str], bool]) -> str:
    """`name` if it fits, else without its parent decks, else also cut from the end."""
    if fits(name):
        return name
    leaf = name.split("::")[-1].strip() or name
    lead = "" if leaf == name else "…"
    if lead and fits(lead + leaf):
        return lead + leaf
    form = lead + leaf
    for n in range(min(len(leaf) - 1, _MAX_CHARS), _MIN_CHARS - 1, -1):
        form = f"{lead}{leaf[:n].rstrip()}…"
        if fits(form):
            break
    return form


class DeckNameLabel(QLabel):
    """`before` + deck name + `after`. A shortened name gets a dotted underline and a hover tip."""

    def __init__(self, before: str, name: str, after: str) -> None:
        super().__init__(before + name + after)
        self._before, self._name, self._after = before, name, after
        self._shown = name
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        self.setAccessibleName(self.text())

    def _width_with(self, name: str) -> int:
        return self.fontMetrics().horizontalAdvance(self._before + name + self._after) + 2

    # Both from the full name, so shortening the text never changes what the layout is asked for.
    def sizeHint(self) -> QSize:
        return QSize(self._width_with(self._name), super().sizeHint().height())

    def minimumSizeHint(self) -> QSize:
        shortest = shorten_deck_name(self._name, lambda _form: False)
        width = min(self._width_with(shortest), self._width_with(self._name))
        return QSize(width, super().minimumSizeHint().height())

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        shown = shorten_deck_name(self._name, lambda form: self._width_with(form) <= self.width())
        if shown != self._shown:
            self._shown = shown
            self.setText(self._before + shown + self._after)
            set_hover_tip(self, self._name if shown != self._name else "")

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        if self._shown == self._name:
            return
        fm = self.fontMetrics()
        start = fm.horizontalAdvance(self._before)
        baseline = (self.height() - fm.height()) // 2 + fm.ascent()
        y = min(baseline + 3, self.height() - 1)
        color = QColor(self.palette().windowText().color())
        color.setAlphaF(0.6)
        pen = QPen(color, 1, Qt.PenStyle.CustomDashLine)
        pen.setDashPattern([1, 2])
        painter = QPainter(self)
        painter.setPen(pen)
        painter.drawLine(start, y, start + fm.horizontalAdvance(self._shown), y)
        painter.end()
