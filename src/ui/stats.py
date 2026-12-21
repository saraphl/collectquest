"""The Stats window: every standing bonus summed, the streak accumulator and the temporary buffs."""
from __future__ import annotations

import html
from aqt.qt import QApplication, QDialog, QLabel, QVBoxLayout, QWidget, Qt

from .. import milestones, stats as stats_mod, storage
from .assets import (
    add_detail_window_close_row,
    add_detail_window_header,
    content_height,
    exec_dialog,
    pad_detail_window,
    section_header,
)
from .constants import (
    _BUFFS_IMAGE,
    _DETAIL_MUTED,
    _MUTED_STAT_STYLE,
)
from .items import _WINDOW_WIDTH, add_stats_rows
from .progress import _SECTION_LINE_SPACING


def _add_accumulator_section(layout, data: dict, spacer: int) -> None:
    """The Streak accumulator section: the charge, and the Magnet count while one is due."""
    cap = milestones.accumulator_cap_percent(data)
    if cap <= 0:
        return  # Nothing has been granted yet, so there is no standing state to report.

    header = section_header("ui/accumulator.png", "Streak accumulator")
    header.addStretch()
    layout.addLayout(header)

    # The figures below read as + like every other stat, so this says they multiply the Stats.
    mult_lbl = QLabel(
        f'&nbsp;&nbsp;<span style="{_MUTED_STAT_STYLE}">'
        "This bonus is multiplicative with your stats.</span>"
    )
    mult_lbl.setTextFormat(Qt.TextFormat.RichText)
    mult_lbl.setWordWrap(True)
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
    layout.addWidget(charge_lbl)

    # The Magnet line, present only while a stage is in progress, i.e. exactly when a Magnet can be
    # found.
    stage = milestones.magnet_upgrade_in_progress(data)
    if stage is not None:
        # "label: progress/target", the shape of the CollectQuest window's quest and milestone rows,
        # with the stage's payoff in front so it says what the magnets are being found for.
        mag_lbl = QLabel(
            f"&nbsp;&nbsp;<b>{milestones.stage_payoff_label(stage)}:</b> "
            f"Find magnets: {milestones.magnets_held(data)}/{stage['magnets']}"
        )
        mag_lbl.setTextFormat(Qt.TextFormat.RichText)
        mag_lbl.setWordWrap(True)
        layout.addWidget(mag_lbl)

    layout.addSpacing(spacer)


def _add_buffs_section(layout, data: dict, col, spacer: int) -> None:
    """The Temporary buffs section: header, then one row per running buff. Hidden while nothing
    runs."""
    running = [
        (entry, buff)
        for entry in milestones.active_buffs(data, col)
        if (buff := milestones.buff_by_id(entry.get("id")))
    ]
    if not running:
        return

    # An image rather than the ⏳ emoji, which comes from the color emoji font and carries its
    # metrics into the row.
    header = section_header(_BUFFS_IMAGE, "Temporary buffs")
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
        layout.addWidget(buff_lbl)

    layout.addSpacing(spacer)


def show_stats_dialog(parent: QWidget | None = None) -> None:
    """Open the totals, the streak accumulator and the temporary buffs in their own window."""
    data = storage.load()
    col = None
    try:
        from aqt import mw

        col = getattr(mw, "col", None)
    except Exception:
        pass
    d = QDialog(parent)
    d.setWindowTitle("CollectQuest — Stats")
    layout = QVBoxLayout(d)
    # Spaced like the CollectQuest window, where these sections used to be.
    layout.setSpacing(_SECTION_LINE_SPACING)
    pad_detail_window(layout)
    add_detail_window_header(layout, "ui/stats.png", "Stats", None)
    layout.addSpacing(6)
    stats = stats_mod.total_stats(data)
    if any(stats.values()):
        add_stats_rows(layout, stats)
    else:
        none_lbl = QLabel("No bonuses yet.")
        none_lbl.setStyleSheet(_DETAIL_MUTED)
        layout.addWidget(none_lbl)
    layout.addSpacing(8)
    _add_accumulator_section(layout, data, 8)
    _add_buffs_section(layout, data, col, 8)
    # Spare height gathers above Close, not between the lines.
    layout.addStretch()
    add_detail_window_close_row(layout, d)
    m = layout.contentsMargins()
    # The Items window's width, as the two list the same kind of lines.
    d.setFixedWidth(_WINDOW_WIDTH + m.left() + m.right())
    # From the wrapped lines at that width, up to the screen; adjustSize measures a narrower one.
    screen = (parent.screen() if parent is not None else None) or QApplication.primaryScreen()
    max_h = int(screen.availableGeometry().height() * 0.9) if screen else 900
    d.resize(d.width(), min(content_height(d, d.width()), max_h))
    exec_dialog(d)
