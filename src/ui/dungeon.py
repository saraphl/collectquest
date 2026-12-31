"""The dungeon window: where you are in a dungeon, what you have taken, and the auto-pick setting."""
from __future__ import annotations

import math
from typing import Any, Callable

from aqt.qt import (
    QAbstractItemView,
    QCheckBox,
    QColor,
    QDialog,
    QHBoxLayout,
    QImage,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPainter,
    QPen,
    QPixmap,
    QPointF,
    QPushButton,
    QRadioButton,
    QTimer,
    QVBoxLayout,
    QWidget,
    Qt,
)

from .. import dungeon as dungeon_mod, milestones, review_rewards, shop as shop_mod, storage
from .assets import (
    _icon_pixmap, add_detail_window_close_row, add_detail_window_header, add_item_row, bordered_frame,
    equalize_button_widths, exec_dialog, gem_counts_row_widget, item_boost_label, load_save, night_mode,
)
from .constants import (
    _DETAIL_MUTED,
    _DIALOG_BUTTON_MIN_WIDTH,
    _BOX_BORDER_PX,
    _MUTED_STAT_STYLE,
)
from .hover_tip import set_hover_tip

# The window's own icon, at the size the milestones window heads itself with. dungeon.png is
# 82x78 and would be upscaled here; this one has the headroom.
_HEADER_ICON = "ui/dungeon_window.png"
_HEADER_ICON_PX = 96
# Between dungeons the header icon is drawn gray at this opacity, so it can't pass for an open one.
_DORMANT_ICON_OPACITY = 0.55
_TREASURE_ICON = "dungeon/treasure_chest.png"
# As big as the closed shop's sign.
_TREASURE_ICON_PX = 82
_SCRAMBLER_ICON = "dungeon/gem_scrambler.png"
_PATH_ICON_PX = 40
# Between the pathway cells. Tight enough that three fixed-width cells do not read as three
# separate rows of one.
_PATH_CELL_GAP = 6
# Inside each cell's frame, between the border and what it encloses.
_PATH_CELL_PAD = 6
# The widest labels offer_summary can produce, used to fix the button width. "000g + 00 gems" is
# past anything the rolls and bonus stack can reach.
_WIDEST_PATH_LABELS = ("Unknown item", "000g + 00 gems")
# A floor, not a width: the content wants about 250px, which crowds the edges; height is left to the
# layout.
_MIN_WIDTH = 360
# Between the rows. The 6px Qt default read as a gap between separate things rather than as one
# block of related lines, which is what the loot summary is.
_ROW_SPACING = 4
# Between the lines of a bonus block.
_LIST_ROW_SPACING = 1
# Above a headed block, so it reads as its own group rather than as more lines of what precedes it.
_BLOCK_LEAD = 6
# The pathways taken zigzag, so eight steps stay narrow: every other one sits _TRAIL_DROP lower, its
# icon between its neighbors' captions.
_TRAIL_ICON_PX = 32
_TRAIL_ITEM_PX = 22
_TRAIL_PITCH = 52
_TRAIL_DROP = 32
_TRAIL_CAPTION_GAP = 2
# Between an arrow's end and the nearest part of the icon's art, not of its square canvas.
_TRAIL_ARROW_GAP = 6
_TRAIL_ARROW_HEAD = 5
_TRAIL_ARROW_COLOR = "#888"
# Heads each bonus block. Worded as the items in shop.py word the same effect, so the window and
# the item that feeds it name one stat rather than two.
_BONUS_HEADERS = {
    "discovery": "Chance to find a dungeon:",
    "exploration": "Faster dungeon exploration:",
}
# Tall enough for every row without a scrollbar (five, or six with Shards), short enough not to
# dominate a small dialog.
_ORDER_LIST_ROW_PX = 24
_ORDER_LIST_FRAME_PX = 10
# The catch-up prompt's buttons are dead this long too, for the same reason as the path buttons
# below: it arrives unannounced after a sync, and one of its two answers cannot be taken back.
_PROMPT_ARM_MS = 1000
# How long path buttons stay dead after catch-up puts a fresh branching under the cursor, so a
# double-click can't take an unseen, irreversible pathway.
_CHAIN_ARM_MS = 450


def _fit(dialog) -> None:
    """Resize the window to its content in both directions. Deferred by a zero-timer at every call
    site, so wrapped lines have settled at the chosen width."""
    try:
        hint = dialog.sizeHint()
        dialog.resize(max(dialog.minimumWidth(), hint.width()), hint.height())
    except RuntimeError:
        pass  # closed before the timer fired


def _size_path_row(buttons: list[QPushButton], row: QWidget | None, most: int = 3) -> None:
    """Give every path button one width, from the widest label the feature can produce, so the row
    keeps its shape across screens. Measured on a real button once the window is up, since a fresh
    one has the app font, not the dialog's; each button's own hint also counts."""
    if not buttons:
        return
    probe = buttons[0]
    keep = probe.text()
    samples = list(_WIDEST_PATH_LABELS) + [dungeon_mod.PATH_LABELS[dungeon_mod.PATH_UNMARKED]]
    width = max(b.sizeHint().width() for b in buttons)
    for text in samples:
        probe.setText(text)
        width = max(width, probe.sizeHint().width())
    probe.setText(keep)
    for btn in buttons:
        btn.setFixedWidth(width)
    # The frame's padding is part of the cell, and the row has to reserve it: sized to the button
    # alone, the cell squeezes the button past its own right edge and clips it.
    cell_width = width + 2 * (_PATH_CELL_PAD + _BOX_BORDER_PX)
    for btn in buttons:
        cell = btn.parentWidget()
        if cell is not None:
            cell.setFixedWidth(cell_width)
    if row is not None:
        # Held whether or not all the cells are there (`most` is the most a branching can show), so
        # a two-path screen does not draw a narrower window than a fuller one. Stretches center it.
        row.setFixedWidth(most * cell_width + (most - 1) * _PATH_CELL_GAP)


def _arm(buttons: list[QPushButton]) -> None:
    """Make buttons clickable again once they have settled: the chained path buttons, the catch-up
    prompt's pair, and the Confirm behind it. All start dead so a click meant for the previous
    screen cannot land on an irreversible choice."""
    for btn in buttons:
        try:
            btn.setEnabled(True)
        except RuntimeError:
            pass  # the window closed, or another rebuild replaced them


def _title(text: str) -> QLabel:
    lbl = QLabel(text)
    lbl.setStyleSheet("font-weight: bold; font-size: 13px;")
    lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    return lbl


def _muted(text: str, center: bool = False, wrap: bool = True) -> QLabel:
    lbl = QLabel(text)
    lbl.setStyleSheet(_DETAIL_MUTED)
    lbl.setWordWrap(wrap)
    if center:
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    return lbl


def _dormant(pm: QPixmap) -> QPixmap:
    """`pm` drained of color and dimmed, its transparency kept."""
    src = pm.toImage().convertToFormat(QImage.Format.Format_ARGB32)
    gray = src.convertToFormat(QImage.Format.Format_Grayscale8).convertToFormat(
        QImage.Format.Format_ARGB32
    )
    gray.setAlphaChannel(src.convertToFormat(QImage.Format.Format_Alpha8))
    out = QPixmap(pm.size())
    out.setDevicePixelRatio(pm.devicePixelRatio())
    out.fill(Qt.GlobalColor.transparent)
    painter = QPainter(out)
    try:
        painter.setOpacity(_DORMANT_ICON_OPACITY)
        painter.drawImage(0, 0, gray)
    finally:
        painter.end()
    return out


def _centered_icon(image: str, size: int = _HEADER_ICON_PX, dormant: bool = False) -> QLabel | None:
    pm = _icon_pixmap(image, size, content=size)
    if not pm:
        return None
    if dormant:
        try:
            pm = _dormant(pm)
        except Exception:
            pass  # the colored icon beats no window, as _icon_pixmap degrades too
    lbl = QLabel()
    lbl.setPixmap(pm)
    lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    return lbl


def _cards(n: int) -> str:
    return f"{n} card" + ("s" if n != 1 else "")


def _item_name(cid: str | None, quality: int = 0) -> str:
    c = shop_mod.get_collectible(cid) if cid else None
    return shop_mod.display_name(c, quality) if c else (cid or "")


def _revealed(took: dict[str, Any], qualities: dict[str, int]) -> str:
    """One pick with its secret revealed ("Unknown item (Bronze helm)"), only once the treasure is
    reached. Currency paths return unchanged."""
    face = dungeon_mod.offer_summary(took)
    if took.get("kind") not in (dungeon_mod.PATH_UNIQUE, dungeon_mod.PATH_UNMARKED):
        return face
    if took.get("item"):
        return f"{face} ({_item_name(took['item'], qualities.get(took['item'], 0))})"
    double = "double: " if took.get("doubled") else ""
    return f"{face} ({double}{dungeon_mod.amounts_summary(took)})"


def _add_loot(
    layout: QVBoxLayout, data: dict[str, Any], gold: int, gems: int, shards: int,
    items: list[tuple[str, int, str]],
) -> None:
    """"Total loot: 26g, 5 gems, 2 shards, unique item", plus each (item, quality, note) of `items`
    on its own row beneath (named there, not twice), under what Item mastery raises them by."""
    boost = shop_mod.item_stat_boost(data)
    items = [entry for entry in items if entry[0]]
    parts = []
    if gold:
        parts.append(f"{gold}g")
    if gems:
        parts.append(f"{gems} gem" + ("s" if gems != 1 else ""))
    if shards:
        parts.append(shop_mod.shard_word(shards))
    if items:
        parts.append("unique item" if len(items) == 1 else f"{len(items)} unique items")
    layout.addWidget(_muted("Total loot: " + (", ".join(parts) if parts else "nothing")))
    rows = [(c, q, note) for cid, q, note in items if (c := shop_mod.get_collectible(cid))]
    boost_lbl = item_boost_label(data) if rows else None
    if boost_lbl is not None:
        layout.addWidget(boost_lbl)
    for c, quality, note in rows:
        add_item_row(layout, c, quality, note, boost)


def _add_block(layout: QVBoxLayout, header: str, rows: list[str]) -> None:
    """A header with its own indented rows under it. The rows never wrap, since each is one
    measurement."""
    layout.addSpacing(_BLOCK_LEAD)
    layout.addWidget(_muted(header, wrap=False))
    box = QVBoxLayout()
    box.setContentsMargins(0, 0, 0, 0)
    box.setSpacing(_LIST_ROW_SPACING)
    for text in rows:
        lbl = QLabel(text)
        lbl.setStyleSheet(_DETAIL_MUTED)
        box.addWidget(lbl)
    layout.addLayout(box)


def _col():
    """The open collection, or None without one (tests, a closing profile)."""
    from aqt import mw

    return getattr(mw, "col", None)


def _add_bonus_lines(
    layout: QVBoxLayout, pity: int, standing: float, speed: float, kind: str
) -> None:
    """The pity bonus, plus the total when items, prestige or the dungeon buff's `speed` change it,
    headed by the stat's name. Drawn only with a pity bonus."""
    if not pity:
        return
    rows = [f"  +{pity}% bonus since {dungeon_mod.PITY_FLOOR_REVIEWS}th answer"]
    if standing > 0 or speed != 1.0:
        # Up to 2 decimals, as the Items window shows the same stats.
        total = shop_mod.format_amount(
            (dungeon_mod.roll_multiplier(standing + pity, speed) - 1) * 100
        )
        buffed = f" (multiplied by {speed:g} from the temporary buff)" if speed != 1.0 else ""
        rows.append(f"  +{total}% total{buffed}")
    _add_block(layout, _BONUS_HEADERS[kind], rows)


def _brightened(pm: QPixmap) -> QPixmap:
    """`pm` at twice the brightness."""
    out = QPixmap(pm)
    painter = QPainter(out)
    try:
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
        painter.drawPixmap(0, 0, pm)
    finally:
        painter.end()
    return out


class _TrailStep(QWidget):
    """One step of the trail: its icon, and under it what it gave (text, or an item's icon)."""

    def __init__(self, image: str, caption: str = "", item: str = "", tip: str = "") -> None:
        super().__init__()
        self.caption = caption
        col = QVBoxLayout(self)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(_TRAIL_CAPTION_GAP)
        pm = _icon_pixmap(image, _TRAIL_ICON_PX, content=_TRAIL_ICON_PX)
        if pm and image == dungeon_mod.PATH_ICONS[dungeon_mod.PATH_UNMARKED] and night_mode():
            pm = _brightened(pm)  # near-black, so lost on a dark window at this size
        icon = QLabel()
        icon.setFixedHeight(_TRAIL_ICON_PX)
        if pm:
            icon.setPixmap(pm)
        self._art = pm.toImage() if pm else None
        below = QLabel(caption)
        below.setStyleSheet(_MUTED_STAT_STYLE)
        item_pm = _icon_pixmap(item, _TRAIL_ITEM_PX, content=_TRAIL_ITEM_PX) if item else None
        if item_pm:
            below.setPixmap(item_pm)
        for lbl in (icon, below) if caption or item_pm else (icon,):
            lbl.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            col.addWidget(lbl)
        if tip:
            set_hover_tip(self, tip)

    def clearance(self, angle: float) -> float:
        """How far from the icon's center, toward `angle`, an arrow's end is _TRAIL_ARROW_GAP clear of
        the art."""
        far = 0.0
        if self._art is None:
            return far
        half, cos, sin = _TRAIL_ICON_PX / 2, math.cos(angle), math.sin(angle)
        for py in range(self._art.height()):
            for px in range(self._art.width()):
                x, y = px + 0.5 - half, py + 0.5 - half
                aside = y * cos - x * sin
                if abs(aside) < _TRAIL_ARROW_GAP and self._art.pixelColor(px, py).alpha() > 60:
                    far = max(far, x * cos + y * sin + math.sqrt(_TRAIL_ARROW_GAP ** 2 - aside ** 2))
        return far


class _Trail(QWidget):
    """The steps in a left-to-right zigzag, an arrow from each to the next."""

    def __init__(self, steps: list[_TrailStep]) -> None:
        super().__init__()
        self.steps = steps
        centers: list[tuple[int, int]] = []
        right = bottom = 0
        for i, step in enumerate(steps):
            step.setParent(self)
            step.ensurePolished()
            size = step.sizeHint()
            if i == 0:
                left = max(_TRAIL_PITCH, size.width()) // 2
            x, top = left + i * _TRAIL_PITCH, _TRAIL_DROP * (i % 2)
            step.setGeometry(x - size.width() // 2, top, size.width(), size.height())
            centers.append((x, top + _TRAIL_ICON_PX // 2))
            right = max(right, x + size.width() // 2 + 1)
            bottom = max(bottom, top + size.height())
        self.setFixedSize(right, bottom)
        # Each arrow as (start, end, angle), measured once rather than on every repaint.
        self._arrows: list[tuple[QPointF, QPointF, float]] = []
        for i, ((x1, y1), (x2, y2)) in enumerate(zip(centers, centers[1:])):
            angle = math.atan2(y2 - y1, x2 - x1)
            out = steps[i].clearance(angle)
            into = steps[i + 1].clearance(angle + math.pi)
            self._arrows.append((
                QPointF(x1 + math.cos(angle) * out, y1 + math.sin(angle) * out),
                QPointF(x2 - math.cos(angle) * into, y2 - math.sin(angle) * into), angle,
            ))

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(QPen(QColor(_TRAIL_ARROW_COLOR), 1.4))
            for start, tip, angle in self._arrows:
                painter.drawLine(start, tip)
                for turn in (-0.65, 0.65):
                    back = angle + math.pi + turn
                    painter.drawLine(tip, tip + QPointF(
                        math.cos(back) * _TRAIL_ARROW_HEAD, math.sin(back) * _TRAIL_ARROW_HEAD
                    ))
        finally:
            painter.end()


def _pathway_step(took: dict[str, Any], reveal: bool, qualities: dict[str, int]) -> _TrailStep:
    """One pathway taken. An Unmarked or Unique one has no caption until `reveal`, only its name as
    the tip."""
    kind = took.get("kind")
    image, caption, item, tip = dungeon_mod.PATH_ICONS.get(kind, ""), "", "", ""
    if kind in (dungeon_mod.PATH_UNIQUE, dungeon_mod.PATH_UNMARKED):
        tip = _revealed(took, qualities) if reveal else dungeon_mod.offer_summary(took)
    if reveal and took.get("item"):
        item = (shop_mod.get_collectible(took["item"]) or {}).get("image", "")
    elif reveal or not tip:
        # Gold above gems, which keeps the step narrow.
        caption = dungeon_mod.amounts_summary(took).replace(" + ", "\n")
    return _TrailStep(image, caption, item, tip)


def _add_pathway_trail(
    layout: QVBoxLayout, taken: list, reveal: bool = False, qualities: dict[str, int] | None = None,
    scrambler: dict[str, Any] | None = None,
) -> None:
    """The pathways taken, in order. `reveal` (treasure and last dungeon only) opens the two that
    kept a secret. The gem scrambler is a step between the pathways it came between."""
    if not taken:
        return
    steps = [_pathway_step(took or {}, reveal, qualities or {}) for took in taken]
    if isinstance(scrambler, dict):
        # A record kept before it noted its place goes last.
        at = scrambler.get("after")
        at = len(steps) if not isinstance(at, int) else max(0, min(at, len(steps)))
        fee = scrambler.get("fee", 0)
        caption = f"-{fee} gem" + ("s" if fee != 1 else "") if scrambler.get("scrambled") else "ignored"
        steps.insert(at, _TrailStep(
            _SCRAMBLER_ICON, caption,
            tip=f"Gem scrambler: {dungeon_mod.scrambler_summary(scrambler)}",
        ))
    layout.addSpacing(_BLOCK_LEAD)
    layout.addWidget(_muted("Pathways taken:", wrap=False))
    layout.addWidget(_Trail(steps), 0, Qt.AlignmentFlag.AlignLeft)


# --- Auto-pick ---------------------------------------------------------------------------------

def _locked_auto_pick_dialog(parent: QWidget | None, claimed: int) -> None:
    """The gate, drawn like the locked shop's (icon, rule, count, Close), with _icon_pixmap so the
    icon matches the window's size."""
    d = QDialog(parent)
    d.setWindowTitle("CollectQuest — Auto-pick")
    layout = QVBoxLayout(d)
    layout.addSpacing(12)
    icon = _centered_icon(_HEADER_ICON)
    if icon:
        layout.addWidget(icon)
    layout.addWidget(
        _title(f"Auto-pick available after {dungeon_mod.AUTO_PICK_UNLOCK_DUNGEONS} dungeons!")
    )
    count = QLabel(f"Dungeons completed: {claimed} / {dungeon_mod.AUTO_PICK_UNLOCK_DUNGEONS}")
    count.setAlignment(Qt.AlignmentFlag.AlignCenter)
    layout.addWidget(count)
    layout.addSpacing(12)
    close = QPushButton("Close")
    close.clicked.connect(d.accept)
    layout.addWidget(close)
    exec_dialog(d)


def _auto_pick_order_list(data: dict[str, Any]) -> QListWidget:
    """The ranking control, shared by the setting and the catch-up prompt's confirm step."""
    order_list = QListWidget()
    order_list.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
    # Shards stays out of the list until it can be offered; saving puts it back at its default rank.
    kinds = [
        k for k in dungeon_mod.auto_pick_order(data)
        if k != dungeon_mod.PATH_SHARDS or shop_mod.refinement_unlocked(data)
    ]
    order_list.setFixedHeight(len(kinds) * _ORDER_LIST_ROW_PX + _ORDER_LIST_FRAME_PX)
    for kind in kinds:
        item = QListWidgetItem(dungeon_mod.PATH_LABELS.get(kind, kind))
        # The kind rides on the row rather than being read back off its label: mapping the labels
        # back would lose a path the day two of them read alike.
        item.setData(Qt.ItemDataRole.UserRole, kind)
        order_list.addItem(item)
    return order_list


def _save_auto_pick_order(order_list: QListWidget) -> None:
    """Written on every move, as every control in Options already is: no Apply button."""
    saved = storage.load()
    kinds = [
        order_list.item(i).data(Qt.ItemDataRole.UserRole) for i in range(order_list.count())
    ]
    kinds = [k for k in kinds if k in dungeon_mod.PATH_LABELS]
    # A kind left out of the list (Shards while locked) keeps the rank it had.
    before = dungeon_mod.auto_pick_order(saved)
    for k in before:
        if k not in kinds:
            kinds.insert(min(before.index(k), len(kinds)), k)
    saved[dungeon_mod.KEY_AUTO_ORDER] = kinds
    storage.save(saved)


# The scrambler's three answers, in the order the window lists them.
_SCRAMBLE_LABELS = (
    (dungeon_mod.SCRAMBLE_MANUAL, "Decide manually"),
    (dungeon_mod.SCRAMBLE_ALWAYS, "Always scramble"),
    (dungeon_mod.SCRAMBLE_IGNORE, "Always ignore"),
)


def _auto_scramble_choice(
    data: dict[str, Any], on_pick: Callable[[str], None] | None = None
) -> QWidget:
    """What to do at a gem scrambler, apart from the pathway switch. Saved on every change, or handed
    to `on_pick` for the catch-up prompt's one-time choice."""
    box = QWidget()
    col = QVBoxLayout(box)
    col.setContentsMargins(0, 0, 0, 0)
    col.setSpacing(2)
    # The theme's own color, like the radios under it.
    col.addWidget(QLabel("At a gem scrambler:"))
    current = dungeon_mod.scramble_mode(data)

    def _save(mode: str) -> None:
        saved = storage.load()
        saved[dungeon_mod.KEY_AUTO_SCRAMBLE] = mode
        storage.save(saved)

    pick = on_pick or _save
    # Siblings in one box, so Qt already makes them exclusive.
    for mode, label in _SCRAMBLE_LABELS:
        rb = QRadioButton(label)
        rb.setChecked(mode == current)
        rb.toggled.connect(lambda checked, m=mode: checked and pick(m))
        col.addWidget(rb)
    return box


def _auto_pick_dialog(parent: QWidget | None, on_change: Callable[[], None]) -> None:
    """The setting itself: the switch, what it costs, and the ranking it follows."""
    data = storage.load()
    d = QDialog(parent)
    d.setWindowTitle("CollectQuest — Auto-pick")
    layout = QVBoxLayout(d)
    layout.setSpacing(6)

    cb = QCheckBox("Pick pathways automatically")
    cb.setChecked(bool(data.get(dungeon_mod.KEY_AUTO_ENABLED, False)))
    layout.addWidget(cb)

    # No color set: this line is the disclosure that makes the setting honest, and a hardcoded gray
    # is near-invisible in dark mode. Smaller, and the theme supplies the color.
    note = QLabel("Auto-pick follows your order, not the amounts offered. Picking by hand can earn more.")
    note.setStyleSheet("font-size: 10px;")
    note.setWordWrap(True)
    layout.addWidget(note)
    layout.addSpacing(4)

    layout.addWidget(_muted("Drag to reorder. The highest-ranked pathway on offer is taken."))
    order_list = _auto_pick_order_list(data)
    layout.addWidget(order_list)
    # Its own section: it applies whether or not pathways are picked automatically.
    layout.addSpacing(10)
    layout.addWidget(_auto_scramble_choice(data))

    def _save_switch() -> None:
        saved = storage.load()
        saved[dungeon_mod.KEY_AUTO_ENABLED] = cb.isChecked()
        storage.save(saved)
        on_change()

    def _sync_enabled() -> None:
        # Grayed rather than hidden, so the order stays legible before the switch is on.
        order_list.setEnabled(cb.isChecked())

    cb.stateChanged.connect(lambda _s: (_sync_enabled(), _save_switch()))
    order_list.model().rowsMoved.connect(
        lambda *_a: (_save_auto_pick_order(order_list), on_change())
    )
    _sync_enabled()

    add_detail_window_close_row(layout, d)
    exec_dialog(d)


def _confirm_auto_pick_dialog(parent: QWidget | None) -> bool:
    """The catch-up prompt's Auto-pick: the same ranking as a step to confirm, stored as the
    ordinary setting, plus a scrambler choice for this backlog only. True if confirmed."""
    d = QDialog(parent)
    d.setWindowTitle("CollectQuest — Auto-pick")
    layout = QVBoxLayout(d)
    layout.setSpacing(6)
    layout.addWidget(_muted("Drag to reorder. The highest-ranked pathway on offer is taken."))
    data = storage.load()
    order_list = _auto_pick_order_list(data)
    layout.addWidget(order_list)
    order_list.model().rowsMoved.connect(lambda *_a: _save_auto_pick_order(order_list))
    layout.addSpacing(10)
    picked = {"mode": dungeon_mod.scramble_mode(data)}
    layout.addWidget(_auto_scramble_choice(data, lambda m: picked.update(mode=m)))

    layout.addSpacing(8)
    chosen = {"ok": False}
    confirm = QPushButton("Confirm")
    close = QPushButton("Close")

    def _confirm() -> None:
        # Written only on Confirm, and dropped with the backlog's grant: the setting stays untouched.
        saved = storage.load()
        saved[dungeon_mod.KEY_CATCH_UP_SCRAMBLE] = picked["mode"]
        storage.save(saved)
        chosen.update(ok=True)
        d.accept()

    confirm.clicked.connect(_confirm)
    close.clicked.connect(d.reject)
    # Sized separately, so Close matches the other windows' rather than Confirm's label.
    equalize_button_widths(confirm, minimum=_DIALOG_BUTTON_MIN_WIDTH)
    equalize_button_widths(close, minimum=_DIALOG_BUTTON_MIN_WIDTH)
    # Confirm arrives dead, as the path buttons do: this dialog opens under the cursor that just
    # clicked Auto-pick, and the second half of a double-click must not commit the backlog.
    confirm.setEnabled(False)
    QTimer.singleShot(_CHAIN_ARM_MS, lambda: _arm([confirm]))
    # Close is the default, as Pick manually is on the prompt behind it: Return should not commit
    # the backlog from a dialog opened to look at the order.
    confirm.setAutoDefault(False)
    close.setAutoDefault(True)
    close.setDefault(True)
    row = QHBoxLayout()
    row.addStretch()
    row.addWidget(confirm)
    row.addWidget(close)
    layout.addLayout(row)
    exec_dialog(d)
    return chosen["ok"]


def _auto_pick_button(
    parent: QWidget | None, on_change: Callable[[], None], data: dict[str, Any] | None = None
) -> QPushButton:
    """The Auto-pick button, grayed by stylesheet while locked but never disabled, so it can still
    open the dialog explaining the gate."""
    data = storage.load() if data is None else data
    unlocked = dungeon_mod.has_auto_pick(data)
    claimed = dungeon_mod.dungeons_claimed(data)
    btn = QPushButton("Auto-pick")
    if unlocked:
        btn.clicked.connect(lambda: _auto_pick_dialog(parent, on_change))
    else:
        btn.setStyleSheet("QPushButton { color: #666; }")
        btn.clicked.connect(lambda: _locked_auto_pick_dialog(parent, claimed))
    return btn


# --- The four states ---------------------------------------------------------------------------

def _add_pick_log(layout: QVBoxLayout, data: dict[str, Any]) -> None:
    """What has been taken so far, with its secrets kept until the treasure."""
    _add_pathway_trail(layout, [e.get("took") for e in dungeon_mod.picks(data)],
                       scrambler=dungeon_mod.scrambler_result(data))


def _add_idle(layout: QVBoxLayout, data: dict[str, Any]) -> None:
    """No dungeon open: the search for the next entrance."""
    icon = _centered_icon(_HEADER_ICON, dormant=True)
    if icon:
        layout.addWidget(icon)
    # Answers spent searching, and what they have bought. Only counted above level 15, so the
    # figure is answers that could have found something rather than every card ever answered.
    searched = dungeon_mod.search_reviews(data)
    if isinstance(data.get("last_dungeon"), dict):
        layout.addWidget(_title("Review more cards to find the next dungeon."))
        text = f"{_cards(searched)} answered since completing the last dungeon."
    else:
        layout.addWidget(_title("No dungeon discovered yet."))
        text = f"{_cards(searched)} answered so far without finding an entrance."
    layout.addWidget(_muted(text, wrap=False))
    _add_bonus_lines(
        layout, dungeon_mod.discover_pity_percent(data),
        dungeon_mod.discover_bonus_percent(data), milestones.dungeon_speed_multiplier(data),
        "discovery",
    )


def _add_venturing(layout: QVBoxLayout, data: dict[str, Any]) -> None:
    state = dungeon_mod.get_state(data) or {}
    icon = _centered_icon(_HEADER_ICON)
    if icon:
        layout.addWidget(icon)
    layout.addWidget(_title("Review more cards to venture further into the dungeon."))
    # One line for both counters; before the first branching they are equal, so only one is shown.
    entrance = int(state.get("reviews_since_entrance", 0))
    if int(state.get("branchings_done", 0)) > 0:
        on_path = int(state.get("reviews_since_branching", 0))
        text = f"{_cards(on_path)} answered on this pathway, {entrance} since the entrance."
    else:
        text = f"{_cards(entrance)} answered since the entrance."
    # These lines must not wrap (each is one measurement); unwrapped, they set the window's minimum
    # width.
    layout.addWidget(_muted(text, wrap=False))
    _add_bonus_lines(
        layout, dungeon_mod.explore_pity_percent(data),
        dungeon_mod.explore_bonus_percent(data), milestones.dungeon_speed_multiplier(data),
        "exploration",
    )
    _add_pick_log(layout, data)


def _add_pending(
    layout: QVBoxLayout, data: dict[str, Any], on_choose: Callable[[int], None]
) -> tuple[list[QPushButton], QWidget]:
    """The choice: one button per offered path, in fixed order, icon above. Returns the buttons and
    their row, for disarming (_CHAIN_ARM_MS) and sizing (_size_path_row)."""
    # The window keeps its own icon here as in the venturing and idle states. Only the treasure
    # swaps it, for the chest that is the point of that screen.
    icon = _centered_icon(_HEADER_ICON)
    if icon:
        layout.addWidget(icon)
    layout.addWidget(_title("Branching pathways!"))
    layout.addWidget(_muted(
        "Several pathways appeared in front of you. Markings on the walls promise different"
        " rewards.",
        center=True,
    ))
    layout.addSpacing(6)

    row_holder = QWidget()
    row = QHBoxLayout(row_holder)
    row.setContentsMargins(0, 0, 0, 0)
    row.setSpacing(_PATH_CELL_GAP)
    row.addStretch()
    buttons = []
    for index, offer in enumerate((dungeon_mod.pending(data) or {}).get("paths", [])):
        cell = QVBoxLayout()
        # The frame's inset, set here rather than left to Qt: its default nine is wider than the
        # frame wants, and _size_path_row reserves exactly this much when it fixes the cell width.
        cell.setContentsMargins(
            _PATH_CELL_PAD, _PATH_CELL_PAD, _PATH_CELL_PAD, _PATH_CELL_PAD
        )
        cell.setSpacing(2)
        pm = _icon_pixmap(dungeon_mod.PATH_ICONS.get(offer.get("kind"), ""), _PATH_ICON_PX,
                          content=_PATH_ICON_PX)
        if pm:
            icon_lbl = QLabel()
            icon_lbl.setPixmap(pm)
            icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            cell.addWidget(icon_lbl)
        btn = QPushButton(dungeon_mod.offer_summary(offer))
        # Return must not pick a pathway. Taking one is irreversible and the choice is the point.
        btn.setAutoDefault(False)
        btn.clicked.connect(lambda _checked=False, i=index: on_choose(i))
        buttons.append(btn)
        cell.addWidget(btn)
        holder = bordered_frame()
        holder.setLayout(cell)
        row.addWidget(holder)
    row.addStretch()
    # Centred explicitly: the holder is given a fixed width below, and a fixed-width widget in a
    # box layout sits at the left of the space it is given rather than in the middle of it.
    layout.addWidget(row_holder, 0, Qt.AlignmentFlag.AlignHCenter)
    _add_pick_log(layout, data)
    return buttons, row_holder


def _add_scrambler(
    layout: QVBoxLayout, data: dict[str, Any], on_scramble: Callable[[bool], None]
) -> list[QPushButton]:
    """The scrambler's choice: the gems held, what scrambling them costs, Scramble or Ignore.
    Returns the buttons, for disarming like the path buttons."""
    # Its own icon, as the treasure has: the machine is the point of this screen.
    icon = _centered_icon(_SCRAMBLER_ICON)
    if icon:
        layout.addWidget(icon)
    layout.addWidget(_title("Gem scrambler!"))
    layout.addWidget(_muted(
        "A rattling machine sits in an alcove. Feed it every gem you carry and it scrambles them.",
        center=True, wrap=False,
    ))
    layout.addSpacing(6)
    layout.addWidget(
        gem_counts_row_widget(data.get("gems") or shop_mod.default_gems()),
        0, Qt.AlignmentFlag.AlignHCenter,
    )
    count = dungeon_mod.held_gems(data)
    enough = count >= dungeon_mod.SCRAMBLER_MIN_GEMS
    if enough:
        text = (
            f"Scramble your {count} gems? {dungeon_mod.scrambler_fee(data, count)} will be destroyed in"
            " the process."
        )
    else:
        text = f"The machine needs at least {dungeon_mod.SCRAMBLER_MIN_GEMS} gems."
    layout.addWidget(_muted(text, center=True))
    layout.addSpacing(6)

    scramble = QPushButton("Scramble")
    ignore = QPushButton("Ignore")
    scramble.setEnabled(enough)
    for btn, answer in ((scramble, True), (ignore, False)):
        # Return must not answer: scrambling can't be taken back.
        btn.setAutoDefault(False)
        btn.clicked.connect(lambda _checked=False, a=answer: on_scramble(a))
    equalize_button_widths(scramble, ignore, minimum=90)
    row = QHBoxLayout()
    row.addStretch()
    row.addWidget(scramble)
    row.addWidget(ignore)
    row.addStretch()
    layout.addLayout(row)
    _add_pick_log(layout, data)
    return [scramble, ignore] if enough else [ignore]


def _add_treasure_view(
    layout: QVBoxLayout, data: dict[str, Any], title: str, loot: dict[str, Any], picked: list,
    scrambler: dict[str, Any] | None,
) -> None:
    """The chest, `title`, everything the dungeon paid and the pathways taken, their secrets open.
    One view for the treasure room and the last dungeon, so the two can't drift apart."""
    add_detail_window_header(layout, _TREASURE_ICON, title, None, icon_px=_TREASURE_ICON_PX)
    layout.addSpacing(6)
    items = [(cid, int(q or 0)) for cid, q in loot["items"]]
    _add_loot(
        layout, data, int(loot.get("gold") or 0), int(loot.get("gems") or 0),
        int(loot.get("shards") or 0),
        [(cid, q, "") for cid, q in items]
        + [(loot.get("bonus_item"), int(loot.get("bonus_quality") or 0), "bonus")],
    )
    _add_pathway_trail(layout, picked, reveal=True, qualities=dict(items), scrambler=scrambler)


def _add_treasure(layout: QVBoxLayout, data: dict[str, Any]) -> None:
    # The items are shown here and nowhere earlier: they are what the dungeon withheld, which is
    # what makes reaching the treasure a reveal rather than a restated total.
    _add_treasure_view(
        layout, data, "Treasure room", dungeon_mod.treasure_totals(data),
        [e.get("took") for e in dungeon_mod.picks(data)], dungeon_mod.scrambler_result(data),
    )


def _add_last_dungeon(layout: QVBoxLayout, data: dict[str, Any]) -> None:
    last = data["last_dungeon"]
    items = last.get("items")
    if not isinstance(items, list):
        # Recorded before a dungeon could pay more than one item.
        items = [(last.get("item"), last.get("item_quality"))] if last.get("item") else []
    _add_treasure_view(
        layout, data, "Last dungeon", {**last, "items": items}, last.get("picked") or [],
        last.get("scrambler"),
    )


def show_catch_up_prompt(parent: QWidget | None, locked: bool) -> bool:
    """Offer to auto-pick a backlog too big to click through (after a sync only). `locked` says why
    auto-pick isn't on: off, or not yet earned. True if accepted."""
    d = QDialog(parent)
    d.setWindowTitle("CollectQuest — Dungeon")
    layout = QVBoxLayout(d)
    icon = _centered_icon(_HEADER_ICON)
    if icon:
        layout.addWidget(icon)
    text = QLabel(
        f"Over {dungeon_mod.CATCH_UP_PROMPT_MIN_BANK} reviews were synced, but dungeon path"
        f" auto-pick is {'locked' if locked else 'disabled'}. This would result in a lot of manual"
        " choices. Do you want to have the paths be auto-picked instead? This may yield suboptimal"
        " rewards."
    )
    text.setWordWrap(True)
    layout.addWidget(text)
    # Its own line, and quieter than the question: it answers the worry the question raises rather
    # than adding to it.
    note = QLabel("One-time action only — auto-pick will not be turned on.")
    note.setStyleSheet(_MUTED_STAT_STYLE)
    # Unwrapped, so its full width joins the dialog's minimum and it stays one line. Broken across
    # two it reads as a second paragraph rather than as a footnote to the question above it.
    note.setWordWrap(False)
    layout.addWidget(note)
    layout.addSpacing(12)

    chosen = {"auto": False}
    auto_btn = QPushButton("Auto-pick")
    manual_btn = QPushButton("Pick manually")
    for btn in (auto_btn, manual_btn):
        btn.setAutoDefault(False)
        btn.setEnabled(False)
    equalize_button_widths(auto_btn, manual_btn, minimum=90)

    def _confirm_auto() -> None:
        """Auto-pick opens the order first: the answer is only taken once it is confirmed there,
        so Close comes back here and the choice between the two answers is still open."""
        if _confirm_auto_pick_dialog(d):
            chosen.update(auto=True)
            d.accept()

    auto_btn.clicked.connect(_confirm_auto)
    manual_btn.clicked.connect(d.accept)
    # Manual is the default: it is the answer that changes nothing, and Return should not be able
    # to trade away rewards on a dialog the player did not ask for.
    manual_btn.setAutoDefault(True)
    manual_btn.setDefault(True)

    row = QHBoxLayout()
    row.addStretch()
    row.addWidget(auto_btn)
    row.addWidget(manual_btn)
    layout.addLayout(row)

    def _arm_prompt() -> None:
        _arm([auto_btn, manual_btn])
        try:
            manual_btn.setFocus()
        except RuntimeError:
            pass  # closed before the timer fired
    QTimer.singleShot(_PROMPT_ARM_MS, _arm_prompt)
    exec_dialog(d)
    return chosen["auto"]


# --- The window --------------------------------------------------------------------------------

def build_dungeon_content(
    layout: QVBoxLayout,
    on_choose: Callable[[int], None],
    data: dict[str, Any] | None = None,
    on_scramble: Callable[[bool], None] | None = None,
) -> tuple[list[QPushButton], QWidget | None]:
    """Fill `layout` with whichever state the save is in. Returns the choice's buttons and the
    pathway row (None for the scrambler), empty when there is no choice."""
    data = storage.load() if data is None else data
    if not dungeon_mod.is_active(data):
        _add_idle(layout, data)
    elif dungeon_mod.treasure_ready(data):
        _add_treasure(layout, data)
    elif dungeon_mod.pending(data):
        return _add_pending(layout, data, on_choose)
    elif dungeon_mod.scrambler_waiting(data):
        return _add_scrambler(layout, data, on_scramble or (lambda _a: None)), None
    else:
        _add_venturing(layout, data)
    return [], None


def show_dungeon_dialog(parent: QWidget | None = None, on_refresh: Callable[[], None] | None = None) -> None:
    """Open the dungeon in its own window, rebuilt in place when a setting changes. Taking a pathway
    closes it, since that's what it was opened for."""
    on_refresh = on_refresh or (lambda: None)
    d = QDialog(parent)
    d.setWindowTitle("CollectQuest — Dungeon")
    d.setMinimumWidth(_MIN_WIDTH)
    outer = QVBoxLayout(d)
    content: QWidget | None = None

    def rebuild(chained: bool = False) -> None:
        nonlocal content
        # Read once and passed down: every helper below wants the same save, and storage.load()
        # decodes and rehashes the whole file each time it is called.
        data = load_save()
        holder = QWidget()
        inner = QVBoxLayout(holder)
        inner.setSpacing(_ROW_SPACING)
        path_buttons, path_row = build_dungeon_content(inner, _choose, data, _scramble)
        if chained and path_buttons:
            # Arrived under a cursor that was mid-click on the previous branching.
            for btn in path_buttons:
                btn.setEnabled(False)
            QTimer.singleShot(_CHAIN_ARM_MS, lambda bs=path_buttons: _arm(bs))

        inner.addSpacing(8)
        row = QHBoxLayout()
        row.addStretch()
        auto_btn = _auto_pick_button(d, lambda: (rebuild(), on_refresh()), data)
        auto_btn.setAutoDefault(False)
        # One button: at the treasure, closing the window (any way) is what claims it.
        close_btn = QPushButton("Claim" if dungeon_mod.treasure_ready(data) else "Close")
        close_btn.clicked.connect(d.accept)
        # Sized separately, so Close matches the other windows' rather than Auto-pick's label.
        equalize_button_widths(auto_btn, minimum=_DIALOG_BUTTON_MIN_WIDTH)
        equalize_button_widths(close_btn, minimum=_DIALOG_BUTTON_MIN_WIDTH)
        row.addWidget(auto_btn)
        row.addWidget(close_btn)
        inner.addLayout(row)

        old, content = content, holder
        if old is not None:
            # Hidden as well as removed: deleteLater only fires once the event loop is reached, and
            # until then the old copy would sit on top of the new one.
            outer.removeWidget(old)
            old.hide()
            old.deleteLater()
        outer.addWidget(holder)
        # After the show below the buttons carry the dialog's font; before it they carry the
        # application's, and sizing to that clipped their labels.

        # Shown by hand, or sizing measures an empty window (a widget added to a visible layout
        # stays hidden).
        holder.show()
        if path_row is not None:
            _size_path_row(path_buttons, path_row, dungeon_mod.most_paths(data))
        # Close takes focus and Return on every build, like the other windows, since the row is
        # rebuilt each time.
        close_btn.setDefault(True)
        close_btn.setFocus()
        # Both dimensions from the layout, so each state gets its own size; the deferred pass
        # measures again once wrapped lines settle.
        d.adjustSize()
        QTimer.singleShot(0, lambda: _fit(d))

    def _choose(index: int) -> None:
        data = storage.load()
        # Nothing is paid here: taking a pathway only records the choice, and the treasure it leads
        # to is found by a later review's roll rather than by this click.
        dungeon_mod.choose_path(data, index, auto=False)
        _after_choice(data)

    def _scramble(answer: bool) -> None:
        data = storage.load()
        dungeon_mod.resolve_scrambler(data, answer)
        _after_choice(data)

    def _after_choice(data: dict[str, Any]) -> None:
        # The reviews answered while this choice sat unanswered are rolled now, so deciding late
        # costs nothing. They can hand back another choice, or the treasure itself.
        review_rewards.apply_dungeon_catch_up(data, _col())
        storage.save(data)
        if dungeon_mod.is_blocked(data):
            # Straight into the next screen: the window is already open on the thing that needs
            # answering, and closing only to be reopened would be a step for nothing.
            rebuild(chained=True)
        else:
            # Closed rather than rebuilt into the venturing state: the choice is the whole reason
            # the window was opened, and the screen behind it only says to keep reviewing.
            d.accept()
        on_refresh()

    def _claim_on_close(_result: int = 0) -> None:
        """Claim the treasure when the window closes, however it closed. Guarded on treasure_ready,
        so a no-op elsewhere and never pays twice."""
        data = storage.load()
        if not dungeon_mod.treasure_ready(data):
            return
        review_rewards.claim_dungeon_treasure(data)
        # Banked reviews now search for the next entrance; quiet on purpose, the bottom-bar button
        # reports a find.
        review_rewards.apply_dungeon_catch_up(data, _col())
        storage.save(data)
        on_refresh()

    d.finished.connect(_claim_on_close)
    rebuild()
    exec_dialog(d)


def show_last_dungeon_dialog(parent: QWidget | None = None) -> None:
    """Open what the last dungeon paid, looking as its treasure room did. Nothing without one."""
    data = load_save()
    if not isinstance(data.get("last_dungeon"), dict):
        return
    d = QDialog(parent)
    d.setWindowTitle("CollectQuest — Last dungeon")
    d.setMinimumWidth(_MIN_WIDTH)
    outer = QVBoxLayout(d)
    # Nested and spaced like the dungeon window, so the two share their padding.
    holder = QWidget()
    inner = QVBoxLayout(holder)
    inner.setSpacing(_ROW_SPACING)
    outer.addWidget(holder)
    _add_last_dungeon(inner, data)
    inner.addSpacing(8)
    row = QHBoxLayout()
    row.addStretch()
    close_btn = QPushButton("Close")
    close_btn.clicked.connect(d.accept)
    equalize_button_widths(close_btn, minimum=_DIALOG_BUTTON_MIN_WIDTH)
    row.addWidget(close_btn)
    inner.addLayout(row)
    close_btn.setDefault(True)
    close_btn.setFocus()
    d.adjustSize()
    QTimer.singleShot(0, lambda: _fit(d))
    exec_dialog(d)
