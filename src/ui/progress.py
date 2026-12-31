"""Content widget for the CollectQuest progress panel (quests, streak, house)."""
from __future__ import annotations

import html
from typing import Any, Callable
from aqt.qt import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPainter,
    QPointF,
    QPolygonF,
    QProgressBar,
    QPushButton,
    QRectF,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
    Qt,
)
from .. import due_baseline, dungeon as dungeon_mod, milestones, prestige as prestige_mod, quests, review_rewards, shop as shop_mod, stats as stats_mod, storage, streak as streak_mod, xp
from .options import show_options_dialog
from .assets import _house_pixmap, done_color, equalize_button_widths, section_header, slim_progress_bar, house_image_count, house_index_for_level, next_house_goal_level
from .constants import _COLLECTQUEST_PANEL_WIDTH, _DETAIL_MUTED, _DIALOG_BUTTON_MIN_WIDTH, _DIALOG_CONTENT_MARGINS, _MUTED_STAT_STYLE, _POPUP_HOUSE_WIDTH, _PROGRESS_ROW_GAP, _PROGRESS_BAR_MIN_WIDTH, _QUEST_BONUS_SEPARATOR_TOP_PAD, _QUEST_BONUS_SEPARATOR_WIDTH, _SEPARATOR_COLOR
from .deck_name_label import DeckNameLabel, shorten_deck_name
from .prestige import show_prestige_dialog
from .statusbar import _streak_display_filled, _streak_squares_widget
from .hover_tip import set_hover_tip

def _show_dungeon(owner: QWidget | None, on_refresh: Callable[[], None]) -> None:
    """Open the dungeon window. Deferred import, as the other child windows are."""
    from .dungeon import show_dungeon_dialog

    show_dungeon_dialog(owner, on_refresh)


def _show_last_dungeon(owner: QWidget | None) -> None:
    from .dungeon import show_last_dungeon_dialog

    show_last_dungeon_dialog(owner)


def _show_milestones(owner: QWidget | None, col: Any) -> None:
    """Open the milestones window. Deferred import: ui/__init__ pulls this module in while building
    the package namespace."""
    from .milestones import show_milestones_dialog

    show_milestones_dialog(owner, col)


def _show_items(owner: QWidget | None, on_refresh: Callable[[], None] | None = None) -> None:
    """Open the items window. Deferred for the same reason as the milestones one above."""
    from .items import show_items_dialog

    show_items_dialog(owner, on_refresh)


def _show_stats(owner: QWidget | None) -> None:
    """Open the stats window. Deferred for the same reason as the milestones one above."""
    from .stats import show_stats_dialog

    show_stats_dialog(owner)


def child_window_button(
    label: str,
    owner: QWidget | None,
    opener: Callable[..., None],
    *args: Any,
    for_panel: bool = False,
    button: QPushButton | None = None,
    **kwargs: Any,
) -> QPushButton:
    """Build a button (or wire up `button`) opening one of this window's child windows, parented to
    `owner`, or Anki can raise this window over a modal child that then refuses clicks."""
    btn = button or QPushButton(label)
    if for_panel:
        # The dock shrinks to a sliver; without this the button sets a floor it cannot go below.
        btn.setMinimumWidth(1)
    btn.clicked.connect(lambda: opener(owner, *args, **kwargs))
    return btn


def _quest_reward_preview(
    data: dict,
    owned: list,
    base_xp: float,
    base_gold: float,
    gem_count: int,
) -> tuple[int, str]:
    """One quest row's rewards as (XP, "+Ng" or "+Ng, +N gems"), scaled by the collection. Uses the
    pure *_exact helpers, since the award functions would spend the carry just by drawing. The gem's
    color is not shown, to keep images out of these rows."""
    display_xp = review_rewards.preview_whole(review_rewards.quest_xp_exact(data, base_xp, owned))
    display_gold = review_rewards.preview_whole(
        review_rewards.quest_gold_exact(data, base_gold, owned)
    )
    return (display_xp, _reward_text(display_gold, gem_count))


def _reward_text(gold: int, gem_count: int) -> str:
    """The gold part of a reward: "+Ng", or "+Ng, +N gems" when it has gems."""
    reward = f"+{gold}g"
    if gem_count:
        reward += f", +{gem_count} gem{'s' if gem_count > 1 else ''}"
    return reward


def _paid_reward(paid) -> tuple[int, str] | None:
    """A finished quest's recorded payout in _quest_reward_preview's form, or None if unrecorded."""
    if not isinstance(paid, dict) or not paid:
        return None
    return (
        int(paid.get("xp", 0) or 0),
        _reward_text(int(paid.get("gold", 0) or 0), int(paid.get("gems", 0) or 0)),
    )


def _reward_span(display_xp: int, reward: str) -> str:
    """The gray reward after a counter. Non-breaking throughout, so it wraps with the counter whole."""
    text = f"(+{display_xp} XP, {reward})".replace(" ", "&nbsp;")
    return f'<span style="{_MUTED_STAT_STYLE}">{text}</span>'


# Between a heading and the muted line beneath it, shared by every section.
_SECTION_LINE_SPACING = 2


class _ArrowButton(QPushButton):
    """A section's [▸], or with `rewind` its [⏮]. Drawn, as the fonts' own two differ in size and
    height, and some systems draw ⏮ as a color emoji."""

    def __init__(self, rewind: bool = False) -> None:
        super().__init__()
        self._rewind = rewind
        # The size of a common font's ▸, kept in step with the text around it.
        self._arrow_h = self.fontMetrics().height() * 0.41
        self._arrow_w = self._arrow_h * 0.86
        self._bar_w = self._arrow_w / 4 if rewind else 0.0
        self._glyph_w = 2 * self._arrow_w + 1.7 * self._bar_w if rewind else self._arrow_w

    def glyph_width(self) -> float:
        return self._glyph_w

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(self.palette().buttonText())
        x, middle = (self.width() - self._glyph_w) / 2, self.height() / 2
        top, bottom = middle - self._arrow_h / 2, middle + self._arrow_h / 2
        if not self._rewind:
            tip = QPointF(x + self._arrow_w, middle)
            p.drawPolygon(QPolygonF([QPointF(x, top), QPointF(x, bottom), tip]))
            return
        p.drawRect(QRectF(x, top, self._bar_w, self._arrow_h))
        for i in range(2):
            left = x + 1.7 * self._bar_w + i * self._arrow_w
            back = left + self._arrow_w
            p.drawPolygon(QPolygonF([QPointF(back, top), QPointF(back, bottom), QPointF(left, middle)]))


def _section_open_button(
    parent: QWidget | None, opener, *args: Any, tip: str | None = None, rewind: bool = False
) -> QPushButton:
    """The [▸] that opens a section's own window: a QPushButton like every control here, beside the
    count so it reads as part of the heading. `rewind` makes it a [⏮]; `tip` is its hover tip."""
    # No for_panel: setFixedWidth below pins the width anyway.
    btn = _ArrowButton(rewind)
    child_window_button("", parent, opener, *args, button=btn)
    btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    # Native frame, only narrowed: a bare QPushButton reserves a default minimum width sized for a
    # word, which for a single glyph leaves a button mostly made of padding.
    btn.setStyleSheet("QPushButton { padding: 1px 6px; min-width: 0; }")
    btn.setFixedWidth(round(btn.glyph_width()) + 18)
    btn.setAccessibleName(tip or "Open")
    if tip:
        set_hover_tip(btn, tip)
    return btn


def _add_prestige_section(
    layout, data: dict, parent, on_refresh, level: int, for_panel: bool, spacer: int
) -> None:
    """The Prestige section: star, heading with its points, the [>], and the run total below."""
    prestige_points_total = int(data.get("prestige_points_total", 0) or 0)
    # The same gate the Prestige button carried: reachable now, or reached before. Nothing is
    # gained by naming a screen to a player who cannot open anything on it yet.
    if not (prestige_mod.can_prestige(level) or prestige_points_total > 0):
        return
    # section_header falls back to a bare title if the star file is missing.
    header = section_header("ui/prestige.png", "Prestige", for_panel)
    # Beside the heading, where Milestones and Items carry their own counts: the points waiting to
    # be spent are this section's version of the same figure, and they read as one line with it.
    avail = prestige_mod.available_prestige_points(data)
    pts_lbl = QLabel(f" {avail} pts")
    pts_lbl.setStyleSheet(_MUTED_STAT_STYLE)
    header.addWidget(pts_lbl)
    if for_panel:
        pts_lbl.setMinimumWidth(1)
    header.addWidget(_section_open_button(parent, show_prestige_dialog, on_refresh))
    header.addStretch()
    layout.addLayout(header)

    # Indented two spaces like every other line that sits under a section heading here.
    prestige_count = int(data.get("prestige_count", 0) or 0)
    if prestige_count == 0 and prestige_points_total > 0:
        # Points with no recorded prestige means a save from before the count was kept.
        prestige_count = 1
    if prestige_count > 0:
        count_lbl = QLabel(
            f"  Prestiged {prestige_count} time{'s' if prestige_count != 1 else ''}."
        )
        count_lbl.setStyleSheet(_MUTED_STAT_STYLE)
        if for_panel:
            count_lbl.setMinimumWidth(1)
        layout.addWidget(count_lbl)
    layout.addSpacing(spacer)


def _add_dungeon_section(
    layout, data: dict, parent, on_refresh, level: int, for_panel: bool, spacer: int
) -> None:
    """The Dungeon section: heading, [⏮] for the last dungeon once there is one, and [▸], with no
    status line - the window carries the state."""
    # Drawn from level 15, or whenever a dungeon is open, since undo can drop the level back to 14.
    if not (level >= dungeon_mod.UNLOCK_LEVEL or dungeon_mod.is_active(data)
            or isinstance(data.get("last_dungeon"), dict)):
        return
    # The small dungeon icon, which is the right size for a 24px section heading even though it was
    # too small for the window's own 96px header.
    header = section_header("ui/dungeon.png", "Dungeon", for_panel)
    if isinstance(data.get("last_dungeon"), dict):
        header.addWidget(
            _section_open_button(parent, _show_last_dungeon, tip="Last dungeon", rewind=True)
        )
    tip = "Current dungeon" if dungeon_mod.is_active(data) else "Next dungeon search"
    header.addWidget(_section_open_button(parent, _show_dungeon, on_refresh, tip=tip))
    header.addStretch()
    layout.addLayout(header)

    # Only once there is something to count; indented two spaces like every line under a heading.
    total = dungeon_mod.dungeons_claimed(data)
    if total > 0:
        this_run = dungeon_mod.dungeons_claimed_run(data)
        count_lbl = QLabel(
            f"  Completed {this_run} dungeon{'s' if this_run != 1 else ''} this run,"
            f" {total} total."
        )
        count_lbl.setStyleSheet(_MUTED_STAT_STYLE)
        if for_panel:
            count_lbl.setMinimumWidth(1)
        layout.addWidget(count_lbl)
    layout.addSpacing(spacer)


def _add_milestones_section(
    layout, data: dict, parent, col, for_panel: bool, spacer: int, grid: QGridLayout | None = None
) -> None:
    """The panel's Milestones section: header, count, the [▸] button, and the active row. In the
    window it goes in the quests' `grid`, so its bar and count line up with theirs."""
    ms_header = section_header("ui/milestones.png", "Milestones", for_panel)
    ms_count_lbl = QLabel(f" {milestones.completed_count(data)}/{milestones.TRACK_LENGTH}")
    ms_count_lbl.setStyleSheet(_MUTED_STAT_STYLE)
    ms_header.addWidget(ms_count_lbl)
    if for_panel:
        ms_count_lbl.setMinimumWidth(1)
    ms_header.addWidget(_section_open_button(parent, _show_milestones, col))
    ms_header.addStretch()

    ms_entry = milestones.active_entry(data)
    # Says the objective can't currently be met rather than rescaling it or quietly finishing it.
    # Derived here, so a level-up that unlocks new items takes the note straight back off.
    note = ""
    if ms_entry is not None and milestones.craft_objective_blocked(
        data, xp.level_from_total_xp(data.get("total_xp", 0))
    ):
        note = milestones.CRAFT_BLOCKED_NOTE

    # With every milestone done there's no bar to line up, so it's laid out like any other section.
    if grid is not None and ms_entry is not None:
        grid.setRowMinimumHeight(grid.rowCount(), spacer)
        grid.addLayout(ms_header, grid.rowCount(), 0, 1, -1)
        _add_grid_row(
            grid, QLabel(milestones.objective_row_label(ms_entry)),
            *milestones.active_progress(data, col), note,
        )
        return

    layout.addLayout(ms_header)
    if ms_entry is None:
        ms_text = f"  {milestones.ALL_COMPLETE_LABEL}"
    else:
        ms_progress, ms_target = milestones.active_progress(data, col)
        ms_text = f"  {milestones.objective_row_label(ms_entry)}: {ms_progress}/{ms_target}"
        if note:
            ms_text += f"  {note}"
    ms_lbl = QLabel(ms_text)
    if ms_entry is None:
        ms_lbl.setStyleSheet(_MUTED_STAT_STYLE)
    if for_panel:
        ms_lbl.setWordWrap(True)
        ms_lbl.setMinimumWidth(1)
    layout.addWidget(ms_lbl)
    layout.addSpacing(spacer)


def _reroll_quest_clicked(index: int, on_refresh) -> None:
    """Spend the week's reroll on one quest. Nothing is charged if the swap cannot be made."""
    from aqt import mw as _mw
    from aqt.utils import tooltip

    col = getattr(_mw, "col", None)
    data = storage.load()
    if not milestones.quest_reroll_available(data, col):
        return
    # The swap is attempted before the allowance is spent, so a day with nothing to swap to leaves
    # the reroll unused rather than consuming a week's worth of it for no change.
    new_quest = quests.reroll_quest(data, index, col)
    if new_quest is None:
        # The day moved on since the button was drawn; say why, as its tip would now.
        remaining = due_baseline.remaining_today(col, quests.excluded_today(data, col))
        tooltip(quests.reroll_block_reason(data, index, col, remaining) or quests.REROLL_BLOCKED_NO_OTHER)
        return
    milestones.spend_quest_reroll(data, col)
    storage.save(data)
    tooltip(f"New quest: {quests.quest_display_label(new_quest, col)}")
    if on_refresh:
        on_refresh()


def _add_redock_button(layout, parent) -> None:
    """A small, discreet re-dock button top-right, shown only while the panel floats."""
    dock_row = QHBoxLayout()
    dock_row.addStretch()
    dock_btn = QPushButton("⊞ Dock")
    dock_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    dock_btn.setStyleSheet(
        "QPushButton { font-size: 10px; color: #888; padding: 1px 6px; border: 1px solid palette(window); border-radius: 2px; "
        "background: transparent; min-width: 0; outline: none; } "
        "QPushButton:hover, QPushButton:focus, QPushButton:pressed { background: transparent; border: 1px solid palette(window); outline: none; }"
    )
    set_hover_tip(dock_btn, "Attach panel to main window (left or right). Uses other side if current is occupied.")
    dock_btn.setVisible(parent.isFloating())
    # Deferred: docks imports this module to build its panel content.
    from .docks import _dock_progress_panel

    dock_btn.clicked.connect(lambda: _dock_progress_panel(parent))
    if getattr(parent, "topLevelChanged", None) is not None:
        def _on_progress_float_changed(floating: bool) -> None:
            try:
                dock_btn.setVisible(floating)
            except RuntimeError:
                pass  # content may have been replaced (e.g. on re-dock)
        parent.topLevelChanged.connect(_on_progress_float_changed)
    dock_row.addWidget(dock_btn)
    layout.addLayout(dock_row)


def _add_level_section(layout, data: dict, for_panel: bool, spacer: int) -> None:
    total_xp = data.get("total_xp", 0)
    lev, xp_in, xp_needed = xp.xp_progress_in_level(total_xp)
    level_row = QHBoxLayout()
    lv_lbl = QLabel(f"Level {lev}")
    xp_lbl = QLabel(f"{total_xp} total XP")
    if for_panel:
        lv_lbl.setMinimumWidth(1)
        xp_lbl.setMinimumWidth(1)
    level_row.addWidget(lv_lbl)
    level_row.addStretch()
    level_row.addWidget(xp_lbl)
    layout.addLayout(level_row)

    xp_bar = QProgressBar()
    xp_bar.setMinimum(0)
    xp_bar.setMaximum(max(1, xp_needed))
    xp_bar.setValue(xp_in)
    xp_bar.setFormat(f"{xp_in} / {xp_needed} XP to next level")
    if for_panel:
        xp_bar.setMinimumWidth(1)
    layout.addWidget(xp_bar)
    layout.addSpacing(spacer)


def _streak_state(data: dict, col) -> tuple[int, int]:
    """(filled squares, current streak days). Refreshes and saves the streak when a collection is
    open; the reward itself is granted elsewhere."""
    try:
        if col:
            streak_mod.refresh_streak(data, col)
            storage.save(data)
            current_days = streak_mod.get_display_streak_days(data, streak_mod.today_epoch(col))
            filled = ((current_days - 1) % streak_mod.STREAK_LENGTH) + 1 if current_days > 0 else 0
            return filled, current_days
    except Exception:
        pass
    current_days = 0
    start = int(data.get("current_streak_start_date") or 0)
    end = int(data.get("current_streak_end_date") or 0)
    if start > 0 and end >= start:
        current_days = ((end - start) // 86400) + 1
    return _streak_display_filled(data), current_days


def _add_streak_section(layout, data: dict, col, for_panel: bool, spacer: int) -> None:
    streak_filled, current_streak_days = _streak_state(data, col)
    streak_reward_type = data.get("streak_reward_type")  # None until next week → no icon
    streak_row = QHBoxLayout()
    streak_lbl = QLabel("7 day:")
    streak_lbl.setStyleSheet("font-size: 11px;")
    if for_panel:
        streak_lbl.setMinimumWidth(1)
    streak_row.addWidget(streak_lbl)
    streak_sq = _streak_squares_widget(streak_filled, size=12, reward_type=streak_reward_type)
    if for_panel and streak_sq:
        streak_sq.setMinimumWidth(1)
    streak_row.addWidget(streak_sq)
    streak_row.addSpacing(12)
    streak_row.addStretch()
    if current_streak_days > 0:
        current_lbl = QLabel(f"Streak {current_streak_days} day{'s' if current_streak_days != 1 else ''}")
        current_lbl.setStyleSheet("font-size: 11px;")
        if for_panel:
            current_lbl.setMinimumWidth(1)
        streak_row.addWidget(current_lbl)
    layout.addLayout(streak_row)
    layout.addSpacing(spacer)


def _add_house_section(layout, level: int, for_panel: bool, spacer: int) -> None:
    """The house for this level, centered at its scaled size, and the next expansion's level."""
    house_idx = house_index_for_level(level)
    house_width = int(_COLLECTQUEST_PANEL_WIDTH) if for_panel else _POPUP_HOUSE_WIDTH
    house_pm = _house_pixmap(house_idx, width=house_width) if house_idx >= 1 else None
    if house_pm and not house_pm.isNull():
        house_lbl = QLabel()
        house_lbl.setPixmap(house_pm)
        house_lbl.setMinimumSize(house_pm.width(), house_pm.height())
        house_lbl.setMaximumSize(house_pm.width(), house_pm.height())
        house_row = QHBoxLayout()
        house_row.addStretch()
        house_row.addWidget(house_lbl)
        house_row.addStretch()
        layout.addLayout(house_row)
        next_goal = next_house_goal_level(level)
        has_next_image = next_goal is not None and house_idx < house_image_count()
        if has_next_image and next_goal > level:
            goal_text = f"Next house expansion at level {next_goal}"
        else:
            goal_text = "Your house is fully expanded!"
        goal_lbl = QLabel(goal_text)
        goal_lbl.setStyleSheet("color: #666; font-size: 11px;")
        goal_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if for_panel:
            goal_lbl.setMinimumWidth(1)
        layout.addWidget(goal_lbl)
    layout.addSpacing(spacer if for_panel else 12)


def _quest_reward(data: dict, owned: list, q: dict) -> tuple[int, str]:
    """A quest's reward in _quest_reward_preview's form: what it paid once done, else what it will."""
    done = q.get("progress", 0) >= q.get("target", 0)
    return (done and _paid_reward(q.get("paid"))) or _quest_reward_preview(
        data,
        owned,
        q.get("reward_xp", 0),
        q.get("reward_gold", review_rewards.GOLD_PER_QUEST_FALLBACK),
        len(quests.quest_gem_colors(q)) * milestones.gem_reward_multiplier(data, from_quest=True),
    )


def _bonus_reward(data: dict, owned: list, col) -> tuple[int, str]:
    """The clear-the-day bonus's reward, through the quests' own helper so it promises what it pays."""
    today = streak_mod.today_str(col)
    paid = data.get("cleared_bonus_paid") or {}
    paid_today = data.get("cleared_bonus_date") == today == paid.get("date")
    return (paid_today and _paid_reward(paid)) or _quest_reward_preview(
        data,
        owned,
        review_rewards.cleared_bonus_xp_base(data),
        review_rewards.cleared_bonus_gold_base(data),
        len(review_rewards.cleared_bonus_gem_colors(data, today))
        * milestones.gem_reward_multiplier(data, from_quest=True),
    )


def _reroll_button_width(widget: QWidget) -> int:
    return widget.fontMetrics().horizontalAdvance("⟳") + 18


def _reroll_button(data: dict, quest_index: int, col, remaining, on_refresh) -> QPushButton:
    """The weekly reroll of one unfinished quest."""
    btn = QPushButton("⟳")
    btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    btn.setStyleSheet("QPushButton { padding: 0px 6px; min-width: 0; }")
    btn.setFixedWidth(_reroll_button_width(btn))
    # One text line tall, so the row keeps its height once the reroll is spent and the button goes.
    btn.setFixedHeight(QLabel("x").sizeHint().height())
    blocked = quests.reroll_block_reason(data, quest_index, col, remaining)
    btn.setEnabled(blocked is None)
    set_hover_tip(btn, blocked or "Swap this quest for a different one. Once a week.")
    btn.clicked.connect(
        lambda checked=False, idx=quest_index: _reroll_quest_clicked(idx, on_refresh)
    )
    return btn


def _panel_row_label(name_html: str, prog: int, tgt: int, reward: tuple[int, str]) -> QLabel:
    """A quest in the narrow side panel: name, count and reward as one text that wraps. Gray after a
    green checkmark once finished."""
    done = prog >= tgt
    mark = f'<span style="color: {done_color()};">✓</span> ' if done else ""
    # Rich text for the smaller gray reward; non-breaking indent.
    lbl = QLabel(
        f"&nbsp;&nbsp;{mark}{name_html}: {prog}/{tgt}&nbsp;&nbsp;{_reward_span(*reward)}"
    )
    if done:
        lbl.setStyleSheet(_DETAIL_MUTED)
    lbl.setTextFormat(Qt.TextFormat.RichText)
    lbl.setWordWrap(True)
    lbl.setMinimumWidth(1)
    return lbl


def _panel_quest_row(
    data: dict, owned: list, quest_index: int, q: dict, col, remaining, on_refresh
) -> QWidget:
    """One daily quest in the side panel, plus the weekly reroll on an unfinished one."""
    prog, tgt = q.get("progress", 0), q.get("target", 0)
    name, deck = quests.quest_row_label(q, col), quests.quest_deck_name(q, col)
    if deck:
        # By length, not width: these rows wrap.
        shown = shorten_deck_name(deck, lambda form: len(form) <= due_baseline.DECK_NAME_MAX)
        name = f'Review "{shown}"'
    ql = _panel_row_label(html.escape(name), prog, tgt, _quest_reward(data, owned, q))
    if deck and shown != deck:
        set_hover_tip(ql, deck)
    if prog >= tgt or not milestones.quest_reroll_available(data, col):
        return ql
    row_w = QWidget()
    row_l = QHBoxLayout(row_w)
    row_l.setContentsMargins(0, 0, 0, 0)
    row_l.setSpacing(4)
    row_l.addWidget(ql, 1)
    row_l.addWidget(
        _reroll_button(data, quest_index, col, remaining, on_refresh), 0, Qt.AlignmentFlag.AlignTop
    )
    row_w.setMinimumWidth(1)
    return row_w


def _panel_bonus_row(container_layout, container: QWidget, done_n: int, total_n: int, reward) -> None:
    """The side panel's clear-the-day bonus, below a rule."""
    # A few pixels on top even out the gaps, as the label above carries descender space.
    container_layout.addSpacing(_QUEST_BONUS_SEPARATOR_TOP_PAD)
    bonus_sep = QFrame()
    bonus_sep.setFrameShape(QFrame.Shape.HLine)
    bonus_sep.setFixedHeight(1)
    # Color pinned, since the default shading is a hard dark line in dark mode; indented like the rows.
    bonus_sep.setStyleSheet(
        "QFrame { border: none; background-color: %s; margin-left: %dpx; }"
        % (_SEPARATOR_COLOR, container.fontMetrics().horizontalAdvance("  "))
    )
    # Maximum, not fixed, so the dock can still narrow.
    bonus_sep.setMaximumWidth(_QUEST_BONUS_SEPARATOR_WIDTH)
    bonus_sep.setMinimumWidth(1)
    container_layout.addWidget(bonus_sep)
    container_layout.addWidget(_panel_row_label(_BONUS_NAME_HTML, done_n, total_n, reward))


_BONUS_NAME_HTML = f"<b>Bonus:</b> {review_rewards.CLEARED_BONUS_LABEL}"


def _progress_grid(parent: QWidget) -> QGridLayout:
    """The window's quest and milestone rows: name, bar, count, reward, then the reroll button or a
    checkmark."""
    grid = QGridLayout(parent)
    grid.setContentsMargins(0, 0, 0, 0)
    grid.setHorizontalSpacing(_PROGRESS_ROW_GAP)
    grid.setVerticalSpacing(4)
    grid.setColumnStretch(1, 1)
    # Held even when empty, so the bars keep their length once the reroll is spent.
    grid.setColumnMinimumWidth(4, _reroll_button_width(parent))
    return grid


def _add_grid_row(
    grid: QGridLayout, name: QLabel, prog: int, tgt: int, note: str, done: bool = False,
    reroll: QPushButton | None = None,
) -> None:
    """One row, with `note` (a quest's reward) in small gray text after the count. `done` is for
    quests alone: a completed milestone gives way to the next one."""
    row = grid.rowCount()
    # Indented like every line under a heading; the headings share this grid, so it's not a margin.
    name_cell = QHBoxLayout()
    name_cell.setContentsMargins(name.fontMetrics().horizontalAdvance("  "), 0, 0, 0)
    name_cell.addWidget(name)
    grid.addLayout(name_cell, row, 0)
    bar = slim_progress_bar(prog, tgt, done)
    # No width of its own to ask for, so names get the room first and bars what is left.
    bar.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
    bar.setMinimumWidth(_PROGRESS_BAR_MIN_WIDTH)
    grid.addWidget(bar, row, 1)
    count = QLabel(f"{prog}/{tgt}")
    count.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    grid.addWidget(count, row, 2)
    if note:
        note_lbl = QLabel(note)
        note_lbl.setStyleSheet(_MUTED_STAT_STYLE)
        grid.addWidget(note_lbl, row, 3)
    if done:
        # Leaves the eye on what's still to do.
        name.setStyleSheet(_DETAIL_MUTED)
        count.setStyleSheet(_DETAIL_MUTED)
        mark = QLabel("✓")
        mark.setStyleSheet(f"color: {done_color()}; font-weight: bold;")
        mark.setAccessibleName("Completed")
        grid.addWidget(mark, row, 4, Qt.AlignmentFlag.AlignCenter)
    elif reroll is not None:
        grid.addWidget(reroll, row, 4)


def _reward_note(reward: tuple[int, str]) -> str:
    display_xp, rest = reward
    return f"+{display_xp} XP, {rest}"


def _quest_name_label(q: dict, col) -> QLabel:
    deck = quests.quest_deck_name(q, col)
    if deck:
        return DeckNameLabel('Review "', deck, '"')
    return QLabel(quests.quest_row_label(q, col))


def _add_quests_section(
    layout, data: dict, col, on_refresh, for_panel: bool, spacer: int
) -> QGridLayout | None:
    """The day's quests. Returns the window's grid for the milestone to join, None in the panel."""
    daily_header = section_header("ui/daily_quests.png", "Daily quests", for_panel)
    daily_header.addStretch()
    layout.addLayout(daily_header)
    owned = data.get("owned_collectibles", [])
    container = QWidget()
    if for_panel:
        rows = QVBoxLayout(container)
        rows.setContentsMargins(0, 0, 0, 0)
        rows.setSpacing(2)
        container.setMinimumWidth(1)
    else:
        rows = _progress_grid(container)
    # Measured once for every row's reroll button, and only when one will be shown.
    daily = data.get("daily_quests", [])
    unfinished = any(q.get("progress", 0) < q.get("target", 0) for q in daily)
    can_reroll = unfinished and milestones.quest_reroll_available(data, col)
    remaining = (
        due_baseline.remaining_today(col, quests.excluded_today(data, col)) if can_reroll else None
    )
    # Enumerated before sorting, so the reroll button still gets the quest's real index.
    for quest_index, q in sorted(
        enumerate(daily), key=lambda pair: quests.quest_display_order(pair[1])
    ):
        # A deleted deck's quest can never complete; it stays in state, as undo indexes into it.
        if quests.deck_quest_is_orphaned(q, col):
            continue
        if for_panel:
            rows.addWidget(_panel_quest_row(data, owned, quest_index, q, col, remaining, on_refresh))
            continue
        prog, tgt = q.get("progress", 0), q.get("target", 0)
        reroll = (
            _reroll_button(data, quest_index, col, remaining, on_refresh)
            if can_reroll and prog < tgt else None
        )
        _add_grid_row(
            rows, _quest_name_label(q, col), prog, tgt,
            _reward_note(_quest_reward(data, owned, q)), prog >= tgt, reroll,
        )
    # Cards finished today out of the baseline. Hidden, not 0/0, when unmeasured or nothing was due.
    cleared = review_rewards.cleared_bonus_display(data, col)
    if cleared:
        reward = _bonus_reward(data, owned, col)
        if for_panel:
            _panel_bonus_row(rows, container, *cleared, reward)
        else:
            done_n, total_n = cleared
            _add_grid_row(
                rows, QLabel(_BONUS_NAME_HTML), done_n, total_n, _reward_note(reward),
                done_n >= total_n,
            )
    layout.addWidget(container)
    layout.addSpacing(spacer)
    return None if for_panel else rows


def _add_stats_section(layout, data: dict, parent, col, for_panel: bool, spacer: int) -> None:
    """Heading and [▸]: the totals, the streak accumulator and the temporary buffs are in the Stats
    window. A line under it while buffs run, since they end on their own."""
    running = len(milestones.active_buffs(data, col))
    if not (any(stats_mod.total_stats(data).values()) or running
            or milestones.accumulator_cap_percent(data) > 0):
        return
    header = section_header("ui/stats.png", "Stats", for_panel)
    header.addWidget(_section_open_button(parent, _show_stats))
    header.addStretch()
    layout.addLayout(header)
    if running:
        # Indented two spaces like every other line that sits under a section heading here.
        buffs_lbl = QLabel(f"  {running} temporary buff{'s' if running != 1 else ''} active.")
        buffs_lbl.setStyleSheet(_MUTED_STAT_STYLE)
        if for_panel:
            buffs_lbl.setMinimumWidth(1)
        layout.addWidget(buffs_lbl)
    layout.addSpacing(spacer)


def _add_items_section(layout, data: dict, parent, on_refresh, for_panel: bool, spacer: int) -> None:
    """Heading and count; the collection itself is behind [▸], its bonuses in Stats above."""
    bag_row = section_header("ui/items.png", "Items", for_panel)
    owned = data.get("owned_collectibles", [])
    items_count_lbl = QLabel(f" {len(owned)}/{len(dungeon_mod.shown_collection(data))}")
    items_count_lbl.setStyleSheet(_MUTED_STAT_STYLE)
    bag_row.addWidget(items_count_lbl)
    if for_panel:
        items_count_lbl.setMinimumWidth(1)
    bag_row.addWidget(_section_open_button(parent, _show_items, on_refresh))
    bag_row.addStretch()
    layout.addLayout(bag_row)
    layout.addSpacing(spacer)


def _add_options_row(layout, parent, on_refresh, for_panel: bool, close_button: QPushButton | None) -> None:
    """Options, plus the dialog's Close beside it; the dock panel passes no Close."""
    options_row = QHBoxLayout()
    options_btn = child_window_button(
        "Options",
        parent,
        show_options_dialog,
        on_refresh,
        for_panel=for_panel,
    )
    if for_panel:
        # Full width rather than a fixed one the shrinking dock could not go below.
        options_row.addWidget(options_btn, 1)
    else:
        # Right-aligned row of equal width, Close last - the same shape as the prestige window.
        options_row.addStretch()
        options_row.addWidget(options_btn)
        if close_button is not None:
            options_row.addWidget(close_button)
        equalize_button_widths(options_btn, close_button, minimum=_DIALOG_BUTTON_MIN_WIDTH)
    layout.addLayout(options_row)


def build_progress_content_widget(
    parent: QWidget | None,
    on_refresh: Callable[[], None],
    *,
    for_panel: bool = False,
    close_button: QPushButton | None = None,
) -> QWidget:
    """Build the progress view (level, XP, streak, house, quests, collectibles, Options). for_panel:
    tighter spacing for the side panel. close_button: placed right of Options (dialog only). Dialogs
    opened from here are parented to `parent`, or Anki can raise this window over them."""
    data = storage.load()
    # One lookup for the whole build, so the sections can't drift apart.
    col = None
    try:
        from aqt import mw as _mw
        col = getattr(_mw, "col", None)
    except Exception:
        col = None
    # Before the quest previews read the doubling buff, not just before the buffs list.
    milestones.active_buffs(data, col)
    lev = xp.level_from_total_xp(data.get("total_xp", 0))
    spacer = 4 if for_panel else 8

    root = QWidget(parent)
    if for_panel:
        root.setMinimumWidth(1)  # allow dock to shrink to its minimum
    layout = QVBoxLayout(root)
    # One heading-to-subtitle distance; gaps between sections come from addSpacing(spacer).
    layout.setSpacing(_SECTION_LINE_SPACING)
    if for_panel:
        layout.setContentsMargins(6, 5, 6, 5)
    else:
        layout.setContentsMargins(*_DIALOG_CONTENT_MARGINS)

    if for_panel and parent is not None and getattr(parent, "isFloating", None) is not None:
        _add_redock_button(layout, parent)
    _add_level_section(layout, data, for_panel, spacer)
    _add_streak_section(layout, data, col, for_panel, spacer)
    _add_house_section(layout, lev, for_panel, spacer)
    grid = _add_quests_section(layout, data, col, on_refresh, for_panel, spacer)
    if milestones.is_unlocked(data):
        _add_milestones_section(layout, data, parent, col, for_panel, spacer, grid)
    # After the streak section, which recharges the accumulator these totals read.
    _add_stats_section(layout, data, parent, col, for_panel, spacer)
    _add_items_section(layout, data, parent, on_refresh, for_panel, spacer)
    # Sections rather than bottom-row buttons, which crowded Options and Close.
    _add_prestige_section(layout, data, parent, on_refresh, lev, for_panel, spacer)
    _add_dungeon_section(layout, data, parent, on_refresh, lev, for_panel, spacer)
    _add_options_row(layout, parent, on_refresh, for_panel, close_button)
    return root
