"""Content widget for the CollectQuest progress panel (quests, streak, house)."""
from __future__ import annotations

import html
from typing import Any, Callable
from aqt.qt import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
    Qt,
)
from .. import due_baseline, dungeon as dungeon_mod, milestones, prestige as prestige_mod, quests, review_rewards, shop as shop_mod, stats as stats_mod, storage, streak as streak_mod, xp
from .options import show_options_dialog
from .assets import _house_pixmap, equalize_button_widths, section_header, house_image_count, house_index_for_level, next_house_goal_level
from .constants import _COLLECTQUEST_PANEL_WIDTH, _DIALOG_BUTTON_MIN_WIDTH, _DIALOG_CONTENT_MARGINS, _MARK_ACTIVE_IMAGE, _MUTED_STAT_STYLE, _POPUP_PROGRESS_DIALOG_WIDTH, _QUEST_BONUS_SEPARATOR_TOP_PAD, _QUEST_BONUS_SEPARATOR_WIDTH, _SEPARATOR_COLOR
from .items import add_stats_rows
from .prestige import show_prestige_dialog
from .statusbar import _streak_display_filled, _streak_squares_widget
from .hover_tip import set_hover_tip

def _show_dungeon(owner: QWidget | None, on_refresh: Callable[[], None]) -> None:
    """Open the dungeon window. Deferred import, as the other child windows are."""
    from .dungeon import show_dungeon_dialog

    show_dungeon_dialog(owner, on_refresh)


def _show_milestones(owner: QWidget | None, col: Any) -> None:
    """Open the milestones window. Deferred import: ui/__init__ pulls this module in while building
    the package namespace."""
    from .milestones import show_milestones_dialog

    show_milestones_dialog(owner, col)


def _show_items(owner: QWidget | None, on_refresh: Callable[[], None] | None = None) -> None:
    """Open the items window. Deferred for the same reason as the milestones one above."""
    from .items import show_items_dialog

    show_items_dialog(owner, on_refresh)


def child_window_button(
    label: str,
    owner: QWidget | None,
    opener: Callable[..., None],
    *args: Any,
    for_panel: bool = False,
    **kwargs: Any,
) -> QPushButton:
    """Build a button opening one of this window's child windows, parented to `owner`, or Anki can
    raise this window over a modal child that then refuses clicks."""
    btn = QPushButton(label)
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


def _section_open_button(parent: QWidget | None, opener, *args: Any) -> QPushButton:
    """The [▸] that opens a section's own window: a QPushButton like every control here, beside the
    count so it reads as part of the heading."""
    # No for_panel: setFixedWidth below pins the width anyway.
    btn = child_window_button("▸", parent, opener, *args)
    btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    # Native frame, only narrowed: a bare QPushButton reserves a default minimum width sized for a
    # word, which for a single glyph leaves a button mostly made of padding.
    btn.setStyleSheet("QPushButton { padding: 1px 6px; min-width: 0; }")
    btn.setFixedWidth(btn.fontMetrics().horizontalAdvance("▸") + 18)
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
    """The Dungeon section: heading and [>], with no status line - the window carries the state."""
    # Drawn from level 15, or whenever a dungeon is open, since undo can drop the level back to 14.
    if not (level >= dungeon_mod.UNLOCK_LEVEL or dungeon_mod.is_active(data)
            or isinstance(data.get("last_dungeon"), dict)):
        return
    # The small dungeon icon, which is the right size for a 24px section heading even though it was
    # too small for the window's own 96px header.
    header = section_header("ui/dungeon.png", "Dungeon", for_panel)
    header.addWidget(_section_open_button(parent, _show_dungeon, on_refresh))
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
    layout, data: dict, parent, col, for_panel: bool, spacer: int
) -> None:
    """The panel's Milestones section: header, count, the [▸] button, and the active row."""
    ms_header = section_header("ui/milestones.png", "Milestones", for_panel)
    ms_count_lbl = QLabel(f" {milestones.completed_count(data)}/{milestones.TRACK_LENGTH}")
    ms_count_lbl.setStyleSheet(_MUTED_STAT_STYLE)
    ms_header.addWidget(ms_count_lbl)
    if for_panel:
        ms_count_lbl.setMinimumWidth(1)
    ms_header.addWidget(_section_open_button(parent, _show_milestones, col))
    ms_header.addStretch()
    layout.addLayout(ms_header)

    ms_entry = milestones.active_entry(data)
    if ms_entry is None:
        ms_text = f"  {milestones.ALL_COMPLETE_LABEL}"
    else:
        ms_progress, ms_target = milestones.active_progress(data, col)
        # No "Next:" prefix — without it the row is structurally identical to a quest row,
        # "label: progress/target", which is the point of putting it in the same panel.
        ms_text = f"  {milestones.objective_label(ms_entry)}: {ms_progress}/{ms_target}"
        # Says the objective cannot currently be met rather than rescaling it or quietly finishing
        # it. Derived here, so a level-up that unlocks new items takes the note straight back off.
        if milestones.craft_objective_blocked(data, xp.level_from_total_xp(data.get("total_xp", 0))):
            ms_text += f"  {milestones.CRAFT_BLOCKED_NOTE}"
    ms_lbl = QLabel(ms_text)
    ms_lbl.setWordWrap(True)
    if for_panel:
        ms_lbl.setMinimumWidth(1)
    layout.addWidget(ms_lbl)

    layout.addSpacing(spacer)


def _add_accumulator_section(layout, data: dict, for_panel: bool, spacer: int) -> None:
    """The panel's Streak accumulator section: the charge, and the Magnet count while one is due. In
    the panel since it's standing state, like the buffs."""
    cap = milestones.accumulator_cap_percent(data)
    if cap <= 0:
        return  # Nothing has been granted yet, so there is no standing state to report.

    header = section_header("ui/accumulator.png", "Streak accumulator", for_panel)
    header.addStretch()
    layout.addLayout(header)

    # The figures below read as + like every other stat, so this says they multiply the Stats.
    mult_lbl = QLabel(
        f'&nbsp;&nbsp;<span style="{_MUTED_STAT_STYLE}">'
        "This bonus is multiplicative with your stats.</span>"
    )
    mult_lbl.setTextFormat(Qt.TextFormat.RichText)
    mult_lbl.setWordWrap(True)
    if for_panel:
        mult_lbl.setMinimumWidth(1)
    layout.addWidget(mult_lbl)

    # "+7 of +10% XP" reads as progress toward the cap; at the cap only the one figure shows. The
    # gold Magnet stage widens it to gold.
    charge = milestones.accumulator_percent(data)
    stats = "XP & gold" if milestones.accumulator_boosts_gold(data) else "XP"
    full = round(charge, 6) >= cap  # rounded, so float noise just under the cap still reads full
    value = f"+{cap}% {stats}" if full else f"+{charge:g} of +{cap}% {stats}"
    # Which of the two states it is in, so a player wondering why their XP dipped can see it is
    # rebuilding rather than being left to guess. Muted and parenthesized like a quest's reward.
    note = (
        "fully charged" if full
        else f"charging +{milestones.accumulator_rate_percent_per_day(data):g}%/day"
    )
    charge_lbl = QLabel(
        f"&nbsp;&nbsp;{html.escape(value)}&nbsp;&nbsp;"
        f'<span style="{_MUTED_STAT_STYLE}">({html.escape(note)})</span>'
    )
    charge_lbl.setTextFormat(Qt.TextFormat.RichText)
    charge_lbl.setWordWrap(True)
    if for_panel:
        charge_lbl.setMinimumWidth(1)
    layout.addWidget(charge_lbl)

    # The Magnet line, present only while a stage is in progress, i.e. exactly when a Magnet can be
    # found.
    stage = milestones.magnet_upgrade_in_progress(data)
    if stage is not None:
        # "label: progress/target", the same shape as the quest and milestone rows above, with the
        # stage's payoff named in front so the objective says what the magnets are being found for.
        mag_lbl = QLabel(
            f"&nbsp;&nbsp;<b>{milestones.stage_payoff_label(stage)}:</b> "
            f"Find magnets: {milestones.magnets_held(data)}/{stage['magnets']}"
        )
        mag_lbl.setTextFormat(Qt.TextFormat.RichText)
        mag_lbl.setWordWrap(True)
        if for_panel:
            mag_lbl.setMinimumWidth(1)
        layout.addWidget(mag_lbl)

    layout.addSpacing(spacer)


def _add_buffs_section(layout, data: dict, col, for_panel: bool, spacer: int) -> None:
    """The panel's Buffs section: header, then one row per running buff. Hidden while nothing
    runs."""
    running = [
        (entry, buff)
        for entry in milestones.active_buffs(data, col)
        if (buff := milestones.buff_by_id(entry.get("id")))
    ]
    if not running:
        return

    # The image rather than the ⏳ emoji, which comes from the color emoji font and carries its
    # metrics into the row - the same marker the milestones window uses.
    header = section_header(_MARK_ACTIVE_IMAGE, "Temporary buffs", for_panel)
    header.addStretch()
    layout.addLayout(header)

    for entry, buff in running:
        left = milestones.buff_days_left(entry, col)
        days = f"{left} day{'s' if left != 1 else ''}"
        # The drop day is free, so it reads as on top of the full length rather than part of it.
        dropped_today = milestones.buff_dropped_today(entry, col)
        remaining = f"today + {days}" if dropped_today else f"{days} left"
        # Styled like a quest row; the indent is two non-breaking spaces, since HTML collapses
        # leading ones.
        buff_text = (
            f"&nbsp;&nbsp;{html.escape(buff['label'])}&nbsp;&nbsp;"
            f'<span style="{_MUTED_STAT_STYLE}">({remaining})</span>'
        )
        buff_lbl = QLabel(buff_text)
        buff_lbl.setTextFormat(Qt.TextFormat.RichText)
        buff_lbl.setWordWrap(True)
        if for_panel:
            buff_lbl.setMinimumWidth(1)
        layout.addWidget(buff_lbl)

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
    house_width = int(_COLLECTQUEST_PANEL_WIDTH) if for_panel else _POPUP_PROGRESS_DIALOG_WIDTH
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


def _quest_row(
    data: dict, owned: list, quest_index: int, q: dict, col, remaining, on_refresh, for_panel: bool
) -> QWidget:
    """One daily quest: label, progress and reward, plus the weekly reroll on an unfinished one."""
    prog = q.get("progress", 0)
    tgt = q.get("target", 0)
    # Rebuilt from the deck's current name, so a rename is reflected here immediately.
    label = quests.quest_display_label(q, col)
    done = prog >= tgt
    display_xp, reward_str = (done and _paid_reward(q.get("paid"))) or _quest_reward_preview(
        data,
        owned,
        q.get("reward_xp", 0),
        q.get("reward_gold", review_rewards.GOLD_PER_QUEST_FALLBACK),
        len(quests.quest_gem_colors(q)) * milestones.gem_reward_multiplier(data, from_quest=True),
    )
    # Rich text for the smaller gray reward; non-breaking indent, and the deck name is escaped.
    qtext = (
        f"&nbsp;&nbsp;{'✓ ' if done else ''}{html.escape(label)}: {prog}/{tgt}"
        f"&nbsp;&nbsp;{_reward_span(display_xp, reward_str)}"
    )
    ql = QLabel(qtext)
    ql.setTextFormat(Qt.TextFormat.RichText)
    # Wrapped rather than clipped: a long deck plus a big target and reward can outrun the panel.
    ql.setWordWrap(True)
    if for_panel:
        ql.setMinimumWidth(1)
    if done or not milestones.quest_reroll_available(data, col):
        return ql
    row_w = QWidget()
    row_l = QHBoxLayout(row_w)
    row_l.setContentsMargins(0, 0, 0, 0)
    row_l.setSpacing(4)
    row_l.addWidget(ql, 1)
    reroll_btn = QPushButton("⟳")
    reroll_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    reroll_btn.setStyleSheet("QPushButton { padding: 0px 6px; min-width: 0; }")
    reroll_btn.setFixedWidth(reroll_btn.fontMetrics().horizontalAdvance("⟳") + 18)
    # One text line tall, so the row keeps its height once the reroll is spent and the button goes.
    reroll_btn.setFixedHeight(QLabel("x", font=ql.font()).sizeHint().height())
    blocked = quests.reroll_block_reason(data, quest_index, col, remaining)
    reroll_btn.setEnabled(blocked is None)
    set_hover_tip(reroll_btn, blocked or "Swap this quest for a different one. Once a week.")
    reroll_btn.clicked.connect(
        lambda checked=False, idx=quest_index: _reroll_quest_clicked(idx, on_refresh)
    )
    row_l.addWidget(reroll_btn, 0, Qt.AlignmentFlag.AlignTop)
    if for_panel:
        row_w.setMinimumWidth(1)
    return row_w


def _add_cleared_bonus_row(container_layout, container: QWidget, data: dict, owned: list, col, for_panel: bool) -> None:
    """Clear-the-day bonus below a rule: cards finished today out of the baseline. Hidden, not 0/0,
    when unmeasured or nothing was due."""
    cleared = review_rewards.cleared_bonus_display(data, col)
    if not cleared:
        return
    done_n, total_n = cleared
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
    if for_panel:
        bonus_sep.setMinimumWidth(1)
    container_layout.addWidget(bonus_sep)

    # Same helper as the quest rows, so it promises what the quest will actually pay.
    today = streak_mod.today_str(col)
    paid = data.get("cleared_bonus_paid") or {}
    paid_today = data.get("cleared_bonus_date") == today == paid.get("date")
    display_bonus_xp, bonus_reward_str = (
        paid_today and _paid_reward(paid)
    ) or _quest_reward_preview(
        data,
        owned,
        review_rewards.cleared_bonus_xp_base(data),
        review_rewards.cleared_bonus_gold_base(data),
        len(review_rewards.cleared_bonus_gem_colors(data, today))
        * milestones.gem_reward_multiplier(data, from_quest=True),
    )
    bonus_text = (
        f"&nbsp;&nbsp;{'✓ ' if done_n >= total_n else ''}<b>Bonus:</b> "
        f"{review_rewards.CLEARED_BONUS_LABEL}: {done_n}/{total_n}&nbsp;&nbsp;"
        f"{_reward_span(display_bonus_xp, bonus_reward_str)}"
    )
    bl = QLabel(bonus_text)
    bl.setTextFormat(Qt.TextFormat.RichText)
    bl.setWordWrap(True)
    if for_panel:
        bl.setMinimumWidth(1)
    container_layout.addWidget(bl)


def _add_quests_section(layout, data: dict, col, on_refresh, for_panel: bool, spacer: int) -> None:
    daily_header = section_header("ui/daily_quests.png", "Daily quests", for_panel)
    daily_header.addStretch()
    layout.addLayout(daily_header)
    owned = data.get("owned_collectibles", [])
    quests_container = QWidget()
    quests_container_layout = QVBoxLayout(quests_container)
    quests_container_layout.setContentsMargins(0, 0, 0, 0)
    quests_container_layout.setSpacing(2 if for_panel else 4)
    # Measured once for every row's reroll button, and only when one will be shown.
    daily = data.get("daily_quests", [])
    unfinished = any(q.get("progress", 0) < q.get("target", 0) for q in daily)
    remaining = (
        due_baseline.remaining_today(col, quests.excluded_today(data, col))
        if unfinished and milestones.quest_reroll_available(data, col)
        else None
    )
    # Enumerated before sorting, so the reroll button still gets the quest's real index.
    for quest_index, q in sorted(
        enumerate(data.get("daily_quests", [])), key=lambda pair: quests.quest_display_order(pair[1])
    ):
        # A deleted deck's quest can never complete; it stays in state, as undo indexes into it.
        if quests.deck_quest_is_orphaned(q, col):
            continue
        quests_container_layout.addWidget(
            _quest_row(data, owned, quest_index, q, col, remaining, on_refresh, for_panel)
        )
    _add_cleared_bonus_row(quests_container_layout, quests_container, data, owned, col, for_panel)
    if for_panel:
        quests_container.setMinimumWidth(1)
    layout.addWidget(quests_container)
    layout.addSpacing(spacer)


def _add_stats_section(layout, data: dict, for_panel: bool, spacer: int) -> None:
    """The standing bonuses from every source, summed (the Items window lists the items' share).
    Hidden while there are none."""
    stats = stats_mod.total_stats(data)
    if not any(stats.values()):
        return
    header = section_header("ui/stats.png", "Stats", for_panel)
    header.addStretch()
    layout.addLayout(header)
    add_stats_rows(layout, stats, for_panel, indent=True)
    layout.addSpacing(spacer)


def _add_items_section(layout, data: dict, parent, on_refresh, for_panel: bool, spacer: int) -> None:
    """Heading and count; the collection itself is behind [▸], its bonuses in Stats above."""
    bag_row = section_header("ui/items.png", "Items", for_panel)
    owned = data.get("owned_collectibles", [])
    items_count_lbl = QLabel(f" {len(owned)}/{len(shop_mod.catalog(data))}")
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
    _add_quests_section(layout, data, col, on_refresh, for_panel, spacer)
    if milestones.is_unlocked(data):
        _add_milestones_section(layout, data, parent, col, for_panel, spacer)
    # After the streak section, which recharges the accumulator these totals read.
    _add_stats_section(layout, data, for_panel, spacer)
    _add_items_section(layout, data, parent, on_refresh, for_panel, spacer)
    # Sections rather than bottom-row buttons, which crowded Options and Close.
    _add_prestige_section(layout, data, parent, on_refresh, lev, for_panel, spacer)
    _add_dungeon_section(layout, data, parent, on_refresh, lev, for_panel, spacer)
    _add_accumulator_section(layout, data, for_panel, spacer)
    # Below the items, as the temporary half of "what is working for you". Self-hiding.
    _add_buffs_section(layout, data, col, for_panel, spacer)
    _add_options_row(layout, parent, on_refresh, for_panel, close_button)
    return root
