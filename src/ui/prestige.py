"""Prestige dialogs: the upgrade window, the scene, and the prompts around them."""
from __future__ import annotations

from typing import Callable
from aqt.qt import (
    QApplication,
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTimer,
    QVBoxLayout,
    QWidget,
    Qt,
)
from aqt.utils import tooltip
from .. import dungeon as dungeon_mod, prestige as prestige_mod, shop as shop_mod, storage, xp
from .assets import (
    bordered_frame,
    exec_dialog,
    clear_layout,
    content_height,
    _review_dialog_icon,
    equalize_button_widths,
    gem_counts_row_widget,
    RefitOnActivate,
    image_path,
    refit_dialog,
    section_header,
)
from .assets import last_house_level
from .constants import (
    _DIALOG_BUTTON_MIN_WIDTH,
    _DIALOG_CONTENT_MARGINS,
    _MUTED_STAT_STYLE,
    _PRESTIGE_GEM_ICON_PX,
    _PRESTIGE_DIALOG_MIN_WIDTH,
    _PRESTIGE_DIALOG_WIDTH,
)
from .hover_tip import set_hover_tip

# The scene's full size, as the unlock and game-finished prompts show it.
_SCENE_SIZE = (260, 180)
# Extra space between the last unlock's row and the hint that more are hidden.
_UNLOCK_HINT_GAP = 12
# How tall the fade over cut-off contents is.
_FADE_PX = 28
# Inside a section's border: left, top, right, bottom.
_BOX_MARGINS = (8, 6, 8, 8)


class _Fade(QWidget):
    """Fades whatever is under it into the window's background, top to bottom."""

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def paintEvent(self, event) -> None:
        from aqt.qt import QColor, QLinearGradient, QPainter, QPalette

        end = self.palette().color(QPalette.ColorRole.Window)
        start = QColor(end)
        start.setAlpha(0)
        gradient = QLinearGradient(0, 0, 0, self.height())
        gradient.setColorAt(0, start)
        gradient.setColorAt(1, end)
        painter = QPainter(self)
        painter.fillRect(self.rect(), gradient)
        painter.end()


class _BottomClip(QWidget):
    """Holds `inner` at its own height and cuts off what doesn't fit, so the window can be made
    shorter than its contents while whatever sits below this stays in view."""

    def __init__(self, inner: QWidget, parent: QWidget | None = None):
        super().__init__(parent)
        self._inner = inner
        inner.setParent(self)
        self._fade = _Fade(self)
        self._fade.hide()
        policy = self.sizePolicy()
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)

    def _needed(self, width: int) -> int:
        h = self._inner.heightForWidth(width) if self._inner.hasHeightForWidth() else -1
        return h if h >= 0 else self._inner.sizeHint().height()

    def sizeHint(self):
        return self._inner.sizeHint()

    def minimumSizeHint(self):
        from aqt.qt import QSize

        return QSize(self._inner.minimumSizeHint().width(), 0)

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        return self._needed(width)

    def shows_all(self) -> bool:
        return self.height() >= self._needed(self.width())

    def refresh(self) -> None:
        """Pass a change in `inner`'s size on to the window. Qt only does so while it shows."""
        self.updateGeometry()
        self._place()

    def _place(self) -> None:
        needed = self._needed(self.width())
        self._inner.setGeometry(0, 0, self.width(), max(self.height(), needed))
        # Only while something is cut off, so a window tall enough shows its last line plainly.
        cut = needed > self.height()
        self._fade.setVisible(cut)
        if cut:
            self._fade.setGeometry(0, self.height() - _FADE_PX, self.width(), _FADE_PX)
            self._fade.raise_()

    def resizeEvent(self, event) -> None:
        self._place()

    def event(self, event) -> bool:
        if event.type() == event.Type.LayoutRequest:
            self.refresh()
        return super().event(event)


def _screen_room(widget: QWidget) -> tuple[int, int]:
    """Nine tenths of the free width and height of the screen `widget` is on."""
    screen = widget.screen() or QApplication.primaryScreen()
    if screen is None:
        return 1600, 900
    free = screen.availableGeometry()
    return int(free.width() * 0.9), int(free.height() * 0.9)


def _add_prestige_header(layout, prestige_count: int, available: int) -> None:
    """The scene beside the title and the counts under it, as the Items window opens."""
    from .constants import _DETAIL_TITLE_STYLE, _HEADER_ICON_GAP, _PRESTIGE_HEADER_SCENE_PX

    row = QHBoxLayout()
    row.setSpacing(_HEADER_ICON_GAP)
    w, h = _SCENE_SIZE
    side = _PRESTIGE_HEADER_SCENE_PX
    # Trimmed near the platform's width, as the glow's sides would only push the text away.
    pm = _prestige_scene_pixmap(round(side * w / h), side, trim=0.75)
    if pm is not None:
        icon = QLabel()
        icon.setPixmap(pm)
        row.addWidget(icon)
    text = QVBoxLayout()
    text.setSpacing(1)
    text.addStretch()
    title = QLabel("Prestige")
    title.setStyleSheet(_DETAIL_TITLE_STYLE)
    text.addWidget(title)
    text.addWidget(QLabel(f"Prestiged times: {prestige_count}"))
    text.addWidget(QLabel(f"Available points: {available}"))
    text.addStretch()
    row.addLayout(text, 1)
    layout.addLayout(row)


def _prestige_scene_pixmap(width: int, height: int, trim: float = 1.0):
    """Back glow, platform and hero from images/prestige/, layered into one pixmap, or None if
    none of them is installed. `trim` keeps that share of the width, the glow squeezed in whole."""
    from aqt.qt import QPainter, QPixmap

    layers = {}
    for name, path in (
        ("back_glow", "prestige/back_glow.png"),
        ("platform", "prestige/platform.png"),
        ("hero", "prestige/hero.png"),
    ):
        pm = QPixmap(image_path(path))
        if not pm.isNull():
            layers[name] = pm
    if not layers:
        return None
    smooth = Qt.TransformationMode.SmoothTransformation
    scale = height / _SCENE_SIZE[1]
    canvas_w = round(width * trim)
    shift = (canvas_w - width) // 2
    canvas = QPixmap(canvas_w, height)
    canvas.fill(Qt.GlobalColor.transparent)
    painter = QPainter(canvas)
    if "back_glow" in layers:
        # Cut at its sides, the glow's faint edge shows as a line on a dark background.
        ratio = Qt.AspectRatioMode
        fit = ratio.KeepAspectRatioByExpanding if trim == 1 else ratio.IgnoreAspectRatio
        bg = layers["back_glow"].scaled(canvas_w, height, fit, smooth)
        painter.drawPixmap(0, (height - bg.height()) // 2, bg)
    if "platform" in layers:
        plat = layers["platform"].scaledToWidth(int(width * 0.7), smooth)
        painter.drawPixmap(
            (width - plat.width()) // 2 + shift, height - plat.height() - round(4 * scale), plat
        )
    if "hero" in layers:
        hero = layers["hero"].scaled(
            int(width * 0.55), int(height * 0.9), Qt.AspectRatioMode.KeepAspectRatio, smooth
        )
        # Centered, standing a little above the platform's bottom edge.
        top = max(0, height - hero.height() - round(24 * scale))
        painter.drawPixmap((width - hero.width()) // 2 + shift, top, hero)
    painter.end()
    return canvas


def _build_prestige_scene(parent: QWidget | None) -> QWidget:
    """The full-size scene, centered, for the prestige prompts."""
    pm = _prestige_scene_pixmap(*_SCENE_SIZE)
    container = QWidget(parent)
    outer = QHBoxLayout(container)
    outer.setContentsMargins(0, 0, 0, 0)
    outer.setSpacing(0)
    if pm is None:
        # Fallback: reuse the scroll/letter icon from the review prompt if available.
        icon = _review_dialog_icon()
        outer.addWidget(icon if icon else QLabel("Prestige"))
        return container
    scene = QLabel(container)
    scene.setPixmap(pm)
    outer.addStretch()
    outer.addWidget(scene)
    outer.addStretch()
    return container


def _effect_row(title: str, effect: str, muted: bool = False, note: str = "") -> QHBoxLayout:
    """A row up to its Buy column: the title, `note` after it small and gray, and the effect under
    it, as the Items window lists an item. muted greys the title too."""
    from html import escape

    row = QHBoxLayout()
    col = QVBoxLayout()
    col.setSpacing(2)
    # One line each, unlike the Items window's: wrapping let the boxes squeeze each other.
    text = escape(title)
    if note:
        text += f' <span style="{_MUTED_STAT_STYLE}">({escape(note).replace(" ", "&nbsp;")})</span>'
    title_lbl = QLabel(text)
    title_lbl.setTextFormat(Qt.TextFormat.RichText)
    if muted:
        title_lbl.setStyleSheet("color: #888;")
    col.addWidget(title_lbl)
    effect_lbl = QLabel(effect)
    effect_lbl.setStyleSheet(_MUTED_STAT_STYLE)
    col.addWidget(effect_lbl)
    row.addLayout(col, 1)
    return row


def _section_box(icon: str | None = None, title: str | None = None):
    """A bordered box like a Dungeon pathway's, with its section heading inside if given. Returns the
    frame and the layout to fill."""
    frame = bordered_frame()
    box = QVBoxLayout(frame)
    box.setContentsMargins(*_BOX_MARGINS)
    if title:
        box.addLayout(section_header(icon, title))
    return frame, box


def _add_upgrade_rows(
    layout, data: dict, on_change: Callable[[], None], starting: bool
) -> list[QWidget]:
    """One row per stat upgrade, or per starting one, with its level, effect and Buy button.
    Returns the buttons."""
    available = prestige_mod.available_prestige_points(data)
    levels = prestige_mod.upgrade_levels(data)

    def on_buy(key: str) -> None:
        if not prestige_mod.buy_upgrade(data, key):
            tooltip("Not enough prestige points.")
            return
        on_change()

    buy_buttons = []
    for upgrade in prestige_mod.UPGRADES:
        if bool(upgrade.get("starting")) != starting or upgrade.get("own_row"):
            continue
        if not prestige_mod.upgrade_visible(data, upgrade):
            continue
        key = upgrade["key"]
        level = levels[key]
        total = f"{level * upgrade['step']}{upgrade['unit']}"
        # Prefixed, so the next level's bonus isn't read as what is already owned.
        effect = f"Per lvl: {upgrade['effect']}"
        row = _effect_row(upgrade["title"], effect, note=f"Lvl {level} · {total}")
        cost = prestige_mod.upgrade_cost(level, key)
        btn = QPushButton(f"Buy ({cost} pt)")
        btn.setEnabled(available >= cost)
        btn.clicked.connect(lambda _checked=False, k=key: on_buy(k))
        row.addWidget(btn)
        buy_buttons.append(btn)
        layout.addLayout(row)
    return buy_buttons


def _add_unlock_rows(layout, data: dict, on_change: Callable[[], None]) -> list[QWidget]:
    """One-time unlocks at a flat cost, those not hidden yet; a bought one reads Owned. Returns the
    Buy buttons and status labels."""
    available = prestige_mod.available_prestige_points(data)
    bought = prestige_mod.owned_unlocks(data)

    def on_buy(key: str) -> None:
        if not prestige_mod.buy_unlock(data, key):
            tooltip("Not enough prestige points.")
            return
        on_change()

    # A button's height, so the lines below don't jump up when a button turns into a label.
    button_height = QPushButton("Owned").sizeHint().height()

    controls = []
    for unlock in prestige_mod.UNLOCKS:
        if not prestige_mod.unlock_visible(data, unlock):
            continue
        key = unlock["key"]
        row = _effect_row(unlock["title"], unlock["effect"])
        if key in bought:
            control = QLabel("Owned")
            control.setAlignment(Qt.AlignmentFlag.AlignCenter)
            control.setFixedHeight(button_height)
        else:
            control = QPushButton(f"Buy ({unlock['cost']} pt)")
            control.setEnabled(available >= unlock["cost"])
            control.clicked.connect(lambda _checked=False, k=key: on_buy(k))
        row.addWidget(control)
        controls.append(control)
        layout.addLayout(row)
    return controls


def _add_refinement_row(layout, data: dict, on_change: Callable[[], None]) -> list[QWidget]:
    """Refinement, after Starting gold: each level opens the next 30 item levels to refining, up to the
    last band. Returns its Buy button or Maxed label."""
    key = "refinement"
    level = prestige_mod.upgrade_levels(data)[key]
    top = prestige_mod.refinement_max_level(data)
    note = f"Lvl {level}" + (f" · up to level {top}" if level else "")
    maxed = level >= shop_mod.REFINEMENT_BANDS_MAX
    step = shop_mod.CRAFT_LEVELS_PER_GEM
    if maxed:
        effect = "All item levels"
    elif not shop_mod.refinement_unlocked(data):
        # Names the whole feature until bought: the band alone undersells it.
        effect = "Next lvl: Refine items and earn shards"
    else:
        effect = f"Next lvl: Refine items of levels {top + 1}–{top + step}"
    row = _effect_row("Refinement", effect, note=note)
    if maxed:
        control = QLabel("Maxed")
        control.setAlignment(Qt.AlignmentFlag.AlignCenter)
        control.setFixedHeight(QPushButton("Maxed").sizeHint().height())
    else:
        cost = prestige_mod.upgrade_cost(level, key)
        control = QPushButton(f"Buy ({cost} pt)")
        control.setEnabled(prestige_mod.available_prestige_points(data) >= cost)

        def on_buy() -> None:
            if not prestige_mod.buy_upgrade(data, key):
                tooltip("Not enough prestige points.")
                return
            on_change()

        control.clicked.connect(on_buy)
    row.addWidget(control)
    layout.addLayout(row)
    return [control]


def _add_item_mastery_row(layout, data: dict, on_change: Callable[[], None]) -> list[QWidget]:
    """Item mastery, below Refinement, once enough stat levels are bought to show it. Returns its
    Buy button or Locked label, or nothing while hidden."""
    key = "item_mastery"
    upgrade = next(u for u in prestige_mod.UPGRADES if u["key"] == key)
    if not prestige_mod.upgrade_visible(data, upgrade):
        return []
    level = prestige_mod.upgrade_levels(data)[key]
    note = f"Lvl {level}" + (f" · {prestige_mod.item_mastery_percent(data)}%" if level else "")
    needed = prestige_mod.item_mastery_levels_needed(data)
    # A locked row is greyed whole, as a disabled Buy button would be, but only before the first
    # level: after it the row still says what is already owned.
    row = _effect_row(
        upgrade["title"], f"Per lvl: {upgrade['effect']}", muted=needed > 0 and not level, note=note
    )
    if needed:
        control = QLabel("Locked")
        control.setAlignment(Qt.AlignmentFlag.AlignCenter)
        control.setFixedHeight(QPushButton("Locked").sizeHint().height())
        control.setStyleSheet("color: #888;")
        plural = "s" if needed != 1 else ""
        set_hover_tip(control, f"Unlocks after {needed} stat upgrade level{plural}.")
    else:
        cost = prestige_mod.upgrade_cost(level, key)
        control = QPushButton(f"Buy ({cost} pt)")
        control.setEnabled(prestige_mod.available_prestige_points(data) >= cost)

        def on_buy() -> None:
            if not prestige_mod.buy_upgrade(data, key):
                tooltip("Not enough prestige points.")
                return
            on_change()

        control.clicked.connect(on_buy)
    row.addWidget(control)
    layout.addLayout(row)
    return [control]


def _gem_trade_line(each: int, pending: int) -> QWidget:
    """The trade's price and the points pending. Two labels, so a narrowed window cuts the price's
    text short and not the count."""
    line = QWidget()
    row = QHBoxLayout(line)
    row.setContentsMargins(0, 0, 0, 0)
    row.addWidget(QLabel(f"{each} of each gem → +1 extra prestige point"))
    if pending > 0:
        row.addWidget(QLabel(f"  (+{pending} pending)"), 0, Qt.AlignmentFlag.AlignVCenter)
    row.addStretch()
    return line


def _add_gem_trade_rows(layout, data: dict, on_change: Callable[[], None]) -> None:
    """The gem trade for an extra point, above the shop's own gem counts row."""
    each = prestige_mod.gem_trade_each(data)
    pending_gem_pts = int(data.get("pending_prestige_points_from_gems", 0) or 0)
    layout.addWidget(_gem_trade_line(each, pending_gem_pts))
    # Room for two-digit counts from the start, so trading never widens the window.
    layout.addStrut(_gem_trade_line(88, 88).sizeHint().width())

    # Just "Trade": the line above says how many, and the longer label set the window's width.
    trade_btn = QPushButton("Trade")
    trade_btn.setEnabled(prestige_mod.can_trade_gems(data))

    def on_trade() -> None:
        if not prestige_mod.trade_gems_for_point(data):
            tooltip(f"Need {each} of each gem color.")
            return
        on_change()

    trade_btn.clicked.connect(on_trade)
    # Trade sits beside the gem counts rather than the line above, which is too long to share a row.
    gem_counts_row = QHBoxLayout()
    # A little smaller than the shop's, so this box doesn't outgrow the Stat upgrades beside it.
    gems = data.get("gems", shop_mod.default_gems())
    gem_counts_row.addWidget(gem_counts_row_widget(gems, icon_px=_PRESTIGE_GEM_ICON_PX))
    gem_counts_row.addStretch()
    gem_counts_row.addWidget(trade_btn)
    layout.addLayout(gem_counts_row)


def _points_preview(data: dict, level: int) -> tuple[int, list[str]]:
    """Current total and the sources it breaks down into."""
    level_pts = prestige_mod.prestige_points_gain(level)
    item_pts = prestige_mod.prestige_item_points(
        level, data.get("owned_collectibles") or [], shop_mod.quality_map(data)
    )
    gem_pts = int(data.get("pending_prestige_points_from_gems", 0) or 0)
    total = level_pts + item_pts + gem_pts
    parts = [f"{level_pts} from level"]
    if item_pts > 0:
        parts.append(f"{item_pts} from items")
    if gem_pts > 0:
        parts.append(f"{gem_pts} from gem trade" + ("" if gem_pts == 1 else "s"))
    return total, parts


def _add_points_info(layout, data: dict, level: int) -> None:
    """What prestiging now pays and how points are earned."""
    sentences = []
    parts: list[str] = []
    # Gated like the Prestige button, so "Prestiging now..." is never claimed while it isn't on offer.
    if prestige_mod.can_prestige(level):
        total, parts = _points_preview(data, level)
        sentences.append(
            f"Prestiging now (level {level}) will grant "
            f"<b>{total} prestige point{'' if total == 1 else 's'}</b>."
        )
    # Omitted when standing exactly on a step, where "in 0 levels" would say nothing.
    to_next_point = prestige_mod.levels_to_next_point(level)
    if to_next_point > 0:
        levels = f"{to_next_point} level{'' if to_next_point == 1 else 's'}"
        sentences.append(f"Next prestige point in <b>{levels}</b>.")
    if sentences:
        # Only the two numbers bold, so the line reads as text with its figures picked out.
        summary_lbl = QLabel(" ".join(sentences))
        summary_lbl.setTextFormat(Qt.TextFormat.RichText)
        summary_lbl.setStyleSheet("color: #888; font-size: 12px;")
        layout.addWidget(summary_lbl)
    # One line under the summary; nothing to break down with one part.
    if len(parts) >= 2:
        breakdown_lbl = QLabel("Sources: " + ", ".join(parts))
        breakdown_lbl.setStyleSheet("color: #888; font-size: 12px;")
        layout.addWidget(breakdown_lbl)

    base_pts = prestige_mod.PRESTIGE_POINTS_AT_UNLOCK
    explain = QLabel(
        f"You gain {base_pts} prestige point{'' if base_pts == 1 else 's'} at level "
        f"{prestige_mod.PRESTIGE_MIN_LEVEL}, +1 per {prestige_mod.LEVELS_PER_EXTRA_POINT} "
        "levels above it. Some collectibles grant extra points on top."
    )
    explain.setWordWrap(True)
    explain.setStyleSheet("color: #888; font-size: 12px;")
    layout.addWidget(explain)


def _dungeon_warning() -> str:
    """A second line, only while there is a dungeon to lose. Informs rather than blocks."""
    data = storage.load()
    if not dungeon_mod.is_active(data):
        return ""
    if dungeon_mod.treasure_ready(data):
        return "\n\nA dungeon treasure is waiting to be claimed. Prestiging loses it."
    state = dungeon_mod.get_state(data) or {}
    done = int(state.get("branchings_done", 0))
    n = len(dungeon_mod.found_items(data))
    found = f" and {'one unique item' if n == 1 else f'{n} unique items'} found" if n else ""
    return (
        f"\n\nA dungeon is in progress ({done} branching pathway"
        f"{'s' if done != 1 else ''} taken{found}). Prestiging abandons it."
    )


def _add_prestige_buttons(
    layout, d: QDialog, data: dict, level: int, on_prestiged: Callable[[], None]
) -> None:
    """Prestige now and Close, with Close holding focus and Enter since prestige wipes the run."""
    btn_row = QHBoxLayout()
    btn_row.addStretch()
    prestige_btn = QPushButton("Prestige now")
    prestige_btn.setEnabled(prestige_mod.can_prestige(level))

    def on_prestige_now() -> None:
        if not prestige_mod.can_prestige(level):
            tooltip(f"Reach level {prestige_mod.PRESTIGE_MIN_LEVEL} to prestige.")
            return
        # Parented to the dialog, so focus returns to it rather than to the window it blocks.
        reply = QMessageBox.question(
            d,
            "Prestige",
            f"Prestige will reset ALL progress (XP, level, gold, gems, "
            f"{'shards, ' if shop_mod.refinement_unlocked(data) else ''}collectibles, "
            f"dungeons) and grant {_points_preview(data, level)[0]} prestige points."
            f"{_dungeon_warning()}\n\nProceed?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        from aqt import mw

        if not prestige_mod.perform_prestige(getattr(mw, "col", None), force=False):
            # A guard only: the button is enabled only when can_prestige() holds.
            tooltip("Prestige is not available right now.")
            return
        tooltip("Prestiged! Progress reset and prestige points granted.")
        on_prestiged()

    prestige_btn.clicked.connect(on_prestige_now)
    btn_row.addWidget(prestige_btn)
    close_btn = QPushButton("Close")
    close_btn.clicked.connect(d.reject)
    # Sized separately, so Close matches the other windows' rather than Prestige now's label.
    equalize_button_widths(prestige_btn, minimum=_DIALOG_BUTTON_MIN_WIDTH)
    equalize_button_widths(close_btn, minimum=_DIALOG_BUTTON_MIN_WIDTH)
    btn_row.addWidget(close_btn)
    layout.addLayout(btn_row)

    # autoDefault off stops Qt moving the default back to Prestige.
    prestige_btn.setAutoDefault(False)
    close_btn.setDefault(True)

    def _focus_close() -> None:
        try:
            close_btn.setFocus()
        except RuntimeError:
            pass  # rebuilt or closed before the timer fired

    QTimer.singleShot(0, _focus_close)


def show_prestige_dialog(
    parent: QWidget | None,
    on_refresh: Callable[[], None],
) -> None:
    """Prestige popup: summary, upgrades, gem trade, and the Prestige now button."""
    d = QDialog(parent)
    d.setWindowTitle("CollectQuest — Prestige")
    outer = QVBoxLayout(d)
    body = QWidget(d)
    body_layout = QVBoxLayout(body)
    # Nested like the CollectQuest window, so the two share their padding.
    body_layout.setContentsMargins(*_DIALOG_CONTENT_MARGINS)
    outer.addWidget(body)
    content = QWidget()
    layout = QVBoxLayout(content)
    layout.setContentsMargins(0, 0, 0, 0)
    # A window too short for everything cuts the contents off, never the buttons below them.
    clip = _BottomClip(content, body)
    body_layout.addWidget(clip, 1)
    button_layout = QVBoxLayout()
    body_layout.addLayout(button_layout)

    # Repopulated in place by rebuild(), never rebound, so the closures keep reading the current save.
    data = storage.load()

    def catch_up() -> None:
        """The clip box passes size changes up a step behind a layout, and before the window shows
        not at all; pass them on now."""
        clip.refresh()
        body.updateGeometry()

    def fit(fitted: bool, showed_all: bool = False) -> None:
        """Refit without pinning the minimum width to the content's; a window dragged narrower
        than its content keeps its width, and one dragged shorter its height."""
        try:
            catch_up()
            if fitted:
                refit_dialog(d)
            else:
                d.resize(d.width(), min(d.height(), content_height(d, d.width())))
            if showed_all:
                # Grown too, so a new row or line isn't cut off in a window that showed everything.
                d.resize(d.width(), min(content_height(d, d.width()), _screen_room(d)[1]))
            d.setMinimumWidth(_PRESTIGE_DIALOG_MIN_WIDTH)
        except RuntimeError:
            pass  # closed before the timer fired

    def fits() -> bool:
        return d.width() >= d.minimumSizeHint().width()

    def rebuild() -> None:
        """Re-read the save and redraw the contents in place, as the shop does."""
        fitted, showed_all = fits(), clip.shows_all()
        data.clear()
        data.update(storage.load())
        clear_layout(layout)
        clear_layout(button_layout)
        _build_content()
        catch_up()
        # Not on the first build: the opening size below is already fitted, and to the screen.
        if d.isVisible():
            QTimer.singleShot(0, lambda: fit(fitted, showed_all))

    def refresh_outside() -> None:
        """The caller's refresh, then a docked shop, whose items and stock follow prestige."""
        # Deferred: docks imports the panels, which import this module.
        from aqt import mw
        from .docks import refresh_shop_panel

        on_refresh()
        refresh_shop_panel(mw)

    def save_and_rebuild() -> None:
        storage.save(data)
        refresh_outside()
        rebuild()

    def on_prestiged() -> None:
        refresh_outside()
        # Stays open: the points just granted are almost always spent right away.
        rebuild()
        d.installEventFilter(RefitOnActivate(d, lambda: fit(fits())))

    def _build_content() -> None:
        prestige_count = int(data.get("prestige_count", 0) or 0)
        if prestige_count == 0 and int(data.get("prestige_points_total", 0) or 0) > 0:
            prestige_count = 1
        _add_prestige_header(layout, prestige_count, prestige_mod.available_prestige_points(data))
        layout.addSpacing(8)
        # Stats grow what a run earns; Boosts & unlocks are what each run begins with or can do.
        stats_frame, stats = _section_box("ui/stats.png", "Stat upgrades")
        buy_controls = _add_upgrade_rows(stats, data, save_and_rebuild, starting=False)
        stats.addStretch()
        boosts_frame, boosts = _section_box("ui/boost.png", "Boosts & unlocks")
        buy_controls += _add_upgrade_rows(boosts, data, save_and_rebuild, starting=True)
        buy_controls += _add_refinement_row(boosts, data, save_and_rebuild)
        buy_controls += _add_item_mastery_row(boosts, data, save_and_rebuild)
        buy_controls += _add_unlock_rows(boosts, data, save_and_rebuild)
        if prestige_mod.more_to_unlock(data):
            hint = QLabel("Progress further into the game to show more unlocks.")
            hint.setStyleSheet(_MUTED_STAT_STYLE)
            hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
            # Set apart, or it reads as part of the last row's effect.
            boosts.addSpacing(_UNLOCK_HINT_GAP)
            boosts.addWidget(hint)
        boosts.addStretch()
        # One width, so a two-digit cost doesn't push its effect text out of line with the others.
        equalize_button_widths(*buy_controls)
        gem_frame, gem = _section_box()
        _add_gem_trade_rows(gem, data, save_and_rebuild)
        # Stat upgrades down the left; Boosts & unlocks over the gem trade on the right.
        columns = QGridLayout()
        columns.setSpacing(8)
        columns.addWidget(stats_frame, 0, 0, 2, 1)
        columns.addWidget(boosts_frame, 0, 1)
        columns.addWidget(gem_frame, 1, 1)
        columns.setRowStretch(0, 1)
        # One width for both columns, so the spare goes between Stat upgrades' labels and buttons.
        # On the columns, not the boxes, which still shrink with a window dragged narrower.
        frames = (stats_frame, boosts_frame, gem_frame)
        for frame in frames:
            frame.ensurePolished()  # so the small effect font counts
        even = max(f.minimumSizeHint().width() for f in frames)
        for col in (0, 1):
            columns.setColumnMinimumWidth(col, even)
            columns.setColumnStretch(col, 1)
        layout.addLayout(columns)
        layout.addSpacing(8)
        level, _, _ = xp.xp_progress_in_level(data.get("total_xp", 0))
        _add_points_info(layout, data, level)
        layout.addSpacing(6)
        # Any spare height collects above the buttons instead of spreading between the labels.
        layout.addStretch()
        _add_prestige_buttons(button_layout, d, data, level, on_prestiged)

    rebuild()
    # Widened, not pinned: at its natural width the effect column presses against the upgrade titles.
    # Big enough for everything, up to the screen; adjustSize would stop at two thirds of it. The
    # parent's screen, as the window has none of its own until it shows.
    max_w, max_h = _screen_room(parent if parent is not None else d)
    width = min(max(_PRESTIGE_DIALOG_WIDTH, d.sizeHint().width()), max_w)
    # Can be dragged smaller, like the CollectQuest window. Set first, or the resize stops at the
    # content's width.
    d.setMinimumWidth(_PRESTIGE_DIALOG_MIN_WIDTH)
    d.resize(width, min(content_height(d, width), max_h))
    exec_dialog(d)


def maybe_show_prestige_prompt(
    parent: QWidget | None,
    on_refresh: Callable[[], None] | None = None,
) -> None:
    """Show a one-time popup the first time the player reaches the prestige unlock level."""
    data = storage.load()
    if data.get("prestige_unlock_prompt_shown"):
        return
    level = xp.level_from_total_xp(data.get("total_xp", 0))
    # Only trigger when we newly reach the prestige threshold.
    if level < prestige_mod.PRESTIGE_MIN_LEVEL:
        return

    d = QDialog(parent)
    d.setWindowTitle("CollectQuest — Prestige unlocked")
    layout = QVBoxLayout(d)
    layout.setSpacing(10)

    layout.addWidget(_build_prestige_scene(d))

    title = QLabel("Prestige unlocked!")
    title.setAlignment(Qt.AlignmentFlag.AlignCenter)
    title.setStyleSheet("font-size: 16px; font-weight: bold;")
    layout.addWidget(title)

    msg = QLabel(
        f"Prestige unlocks at level {prestige_mod.PRESTIGE_MIN_LEVEL}, and you're there.\n"
        "A prestige resets your run and awards prestige points,\n"
        "which buy permanent upgrades: XP, gold, gem luck,\n"
        "starting gold and streak rewards.\n"
        "\n"
        "Open it from the Prestige button\n"
        "in the CollectQuest window."
    )
    msg.setWordWrap(True)
    msg.setAlignment(Qt.AlignmentFlag.AlignCenter)
    msg.setStyleSheet("font-size: 12px;")
    layout.addWidget(msg)

    # Right-aligned and sized to its text, like every other window's button row.
    btn_row = QHBoxLayout()
    btn_row.addStretch()
    close_btn = QPushButton("Got it")
    close_btn.clicked.connect(d.accept)
    equalize_button_widths(close_btn, minimum=_DIALOG_BUTTON_MIN_WIDTH)
    btn_row.addWidget(close_btn)
    layout.addLayout(btn_row)

    d.adjustSize()
    exec_dialog(d)
    data = storage.load()
    data["prestige_unlock_prompt_shown"] = True
    storage.save(data)
    if on_refresh:
        on_refresh()

def show_game_finished_dialog(
    parent: QWidget | None,
    on_refresh: Callable[[], None] | None = None,
    force: bool = False,
) -> None:
    """Panel shown when reaching the last house's level. force=True for admin debug (no flag set)."""
    d = QDialog(parent)
    d.setWindowTitle("CollectQuest — Game finished")
    layout = QVBoxLayout(d)
    layout.setSpacing(12)

    layout.addWidget(_build_prestige_scene(d))

    title = QLabel("Congratulations! Your house is now fully expanded!")
    title.setAlignment(Qt.AlignmentFlag.AlignCenter)
    title.setStyleSheet("font-size: 16px; font-weight: bold;")
    layout.addWidget(title)

    thanks = QLabel("Thank you for playing CollectQuest!")
    thanks.setAlignment(Qt.AlignmentFlag.AlignCenter)
    thanks.setStyleSheet("font-size: 13px;")
    layout.addWidget(thanks)

    msg = QLabel(
        "You can keep prestiging and grinding more levels if you like, "
        "but you've seen about all of the content by now."
    )
    msg.setWordWrap(True)
    msg.setAlignment(Qt.AlignmentFlag.AlignCenter)
    msg.setStyleSheet("font-size: 12px;")
    layout.addWidget(msg)

    # Right-aligned and sized to its text, like every other window's button row.
    btn_row = QHBoxLayout()
    btn_row.addStretch()
    ok_btn = QPushButton("OK")
    ok_btn.clicked.connect(d.accept)
    equalize_button_widths(ok_btn, minimum=_DIALOG_BUTTON_MIN_WIDTH)
    btn_row.addWidget(ok_btn)
    layout.addLayout(btn_row)

    d.adjustSize()
    exec_dialog(d)
    if not force:
        data = storage.load()
        data["game_finished_prompt_shown"] = True
        storage.save(data)
        if on_refresh:
            on_refresh()

def maybe_show_game_finished_prompt(
    parent: QWidget | None,
    on_refresh: Callable[[], None] | None = None,
) -> None:
    """Show the game-finished panel once when the player reaches the last house's level."""
    data = storage.load()
    if data.get("game_finished_prompt_shown"):
        return
    last_level = last_house_level()
    if last_level is None:
        return  # no house art installed, so no last house to congratulate anyone for
    level = xp.level_from_total_xp(data.get("total_xp", 0))
    if level < last_level:
        return
    show_game_finished_dialog(parent, on_refresh, force=False)
