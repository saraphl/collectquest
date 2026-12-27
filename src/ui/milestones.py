"""The milestones window, opened from the panel's [▸] button: the current milestone as a card among its
neighbors, with buttons that slide through the rest of the track."""
from __future__ import annotations

from aqt.qt import (
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
    Qt,
)

from .. import milestones as milestones_mod, storage, xp
from .assets import (
    _ink_pixmap,
    add_detail_window_close_row,
    add_detail_window_header,
    bordered_frame,
    equalize_button_widths,
    exec_dialog,
    pad_detail_window,
)
from .constants import (
    _DETAIL_MUTED,
    _DIALOG_BUTTON_MIN_WIDTH,
    _MARK_ACTIVE_IMAGE,
    _SEPARATOR_COLOR,
)

# Locked rows get no mark: the list reads as a progression, and the eye needs to find the frontier.
_MARK_DONE = "✓"
_MARK_LOCKED = "\u2007"  # figure space: narrower than the checkmark, which an empty label is not
# The card's hourglass, as a fraction of line height so it follows the font.
_MARK_ACTIVE_HEIGHT = 0.8

# The opening page: the current milestone, this many finished ones above it, and the rest below.
_FOCUS_ENTRIES = 7
_FOCUS_DONE = 3
# What every other page holds, in rows, and how far a click slides. The card is as tall as four rows,
# so these pages are as tall as the opening one.
_PAGE_ROWS = 10
_CARD_ROWS = 4

_CARD_GAP = 6  # above and below the card
_CARD_BAR_HEIGHT = 6
_CARD_BAR_STYLE = (
    f"QProgressBar {{ border: none; background: {_SEPARATOR_COLOR}; border-radius: 3px; }}"
    " QProgressBar::chunk { background: #4a90d9; border-radius: 3px; }"
)

# Above the row of buttons, setting it apart from the track.
_NAV_GAP = 12

_MUTED = _DETAIL_MUTED

# Grid columns. One grid for header and entries, so "Rewards" sits over its column by construction.
_COL_MARK, _COL_NUMBER, _COL_OBJECTIVE, _COL_REWARD = range(4)
# Font-relative space kept between the longest objective and the rewards.
_REWARD_GUTTER = "MMMM"


def _page_range(page: int, active: int, total: int) -> tuple[int, int]:
    """The first and last milestone on `page`: 0 is the opening one, negative earlier, positive later.
    A slide stops at the track's ends and fills up from there, short of the current milestone if its
    card doesn't fit."""
    if active > total:  # finished: no current milestone, so it opens on the newest rows
        first, last = max(1, total - _PAGE_ROWS + 1), total
    else:
        first = max(1, min(active - _FOCUS_DONE, total - _FOCUS_ENTRIES + 1))
        last = min(total, first + _FOCUS_ENTRIES - 1)
    if page < 0:
        first = max(1, first + page * _PAGE_ROWS)
        return first, _fill(first, 1, active, total)
    if page > 0:
        last = min(total, last + page * _PAGE_ROWS)
        return _fill(last, -1, active, total), last
    return first, last


def _fill(start: int, step: int, active: int, total: int) -> int:
    """The milestone a page ends on when filled from `start` in the direction of `step`."""
    room, end, i = _PAGE_ROWS, start, start
    while 1 <= i <= total:
        room -= _CARD_ROWS if i == active else 1
        if room < 0:
            break
        end = i
        i += step
    return end


def _pages(active: int, total: int) -> list[int]:
    """Every page number from the start of the track to its end."""
    low = high = 0
    while _page_range(low, active, total)[0] > 1:
        low -= 1
    while _page_range(high, active, total)[1] < total:
        high += 1
    return list(range(low, high + 1))


def _objective_text(entry: dict, blocked: bool) -> str:
    text = milestones_mod.objective_label(entry)
    return f"{text}  {milestones_mod.CRAFT_BLOCKED_NOTE}" if blocked else text


def _current_card(index: int, entry: dict, progress: int, target: int, blocked: bool) -> QWidget:
    """The current milestone, wherever it's listed: objective, progress bar and reward, framed."""
    holder = QWidget()
    outer = QVBoxLayout(holder)
    outer.setContentsMargins(0, _CARD_GAP, 0, _CARD_GAP)
    card = bordered_frame()
    outer.addWidget(card)
    box = QVBoxLayout(card)
    box.setContentsMargins(10, 8, 10, 8)
    box.setSpacing(6)
    head = QHBoxLayout()
    head.setSpacing(6)
    title = QLabel(f"{index}. {_objective_text(entry, blocked)}")
    title.setStyleSheet("font-weight: bold;")
    mark = _ink_pixmap(
        _MARK_ACTIVE_IMAGE, max(1, round(card.fontMetrics().height() * _MARK_ACTIVE_HEIGHT))
    )
    if mark:
        mark_lbl = QLabel()
        mark_lbl.setPixmap(mark)
        head.addWidget(mark_lbl)
    head.addWidget(title)
    head.addStretch()
    figure = QLabel(f"{progress}/{target}")
    figure.setStyleSheet("font-weight: bold;")
    head.addWidget(figure)
    box.addLayout(head)
    bar = QProgressBar()
    bar.setRange(0, max(1, target))
    bar.setValue(progress)
    bar.setTextVisible(False)
    bar.setFixedHeight(_CARD_BAR_HEIGHT)
    bar.setStyleSheet(_CARD_BAR_STYLE)
    box.addWidget(bar)
    reward = QLabel(f"Reward: {entry.get('reward', '')}")
    reward.setStyleSheet(_MUTED)
    box.addWidget(reward)
    return holder


def _widest_label(texts) -> int:
    """The width of the widest of `texts` as a label, which can be more than its text's advance."""
    return max(QLabel(text).sizeHint().width() for text in texts)


def _add_entry_row(grid: QGridLayout, row: int, index: int, done: bool, entry: dict) -> None:
    """One finished or locked line of the track: marker, number, objective and reward. Only finished
    ones are in full color."""
    # Numbered, so rows a slide repeats are recognized.
    num_lbl = QLabel(str(index))
    num_lbl.setStyleSheet(_MUTED)
    num_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    # Never wrapped, so the markers stay scannable; the dialog is sized from the widest row instead.
    obj_lbl = QLabel(milestones_mod.objective_label(entry))
    # Every entry names its reward, finished ones included: nothing else says where a bonus is from.
    reward_lbl = QLabel(entry.get("reward", ""))
    # Added for locked rows too: Qt drops the spacing beside a column with nothing in it.
    grid.addWidget(QLabel(_MARK_DONE if done else _MARK_LOCKED), row, _COL_MARK)
    if not done:
        obj_lbl.setStyleSheet(_MUTED)
        reward_lbl.setStyleSheet(_MUTED)
    grid.addWidget(num_lbl, row, _COL_NUMBER)
    grid.addWidget(obj_lbl, row, _COL_OBJECTIVE)
    grid.addWidget(reward_lbl, row, _COL_REWARD)


def _build_page(
    entries: range, active: int, progress: int, target: int, blocked: bool
) -> QWidget:
    """One page of the track: the column headings over `entries`, the current one as a card."""
    page = QWidget()
    grid = QGridLayout(page)
    grid.setContentsMargins(0, 0, 0, 0)
    grid.setHorizontalSpacing(8)
    grid.setVerticalSpacing(4)
    # Sized from the whole track, so the columns hold still between pages.
    ladder = milestones_mod.LADDER
    grid.setColumnMinimumWidth(_COL_MARK, _widest_label([_MARK_DONE]))
    grid.setColumnMinimumWidth(_COL_NUMBER, _widest_label(str(i + 1) for i in range(len(ladder))))
    grid.setColumnMinimumWidth(
        _COL_OBJECTIVE,
        _widest_label(milestones_mod.objective_label(e) for e in ladder)
        + page.fontMetrics().horizontalAdvance(_REWARD_GUTTER),
    )
    grid.setColumnMinimumWidth(_COL_REWARD, _widest_label(e.get("reward", "") for e in ladder))
    grid.setColumnStretch(_COL_REWARD, 1)

    for text, column in (("Objectives", _COL_OBJECTIVE), ("Rewards", _COL_REWARD)):
        head_lbl = QLabel(text)
        head_lbl.setStyleSheet(_MUTED + " font-weight: bold;")
        grid.addWidget(head_lbl, 0, column)

    for row, i in enumerate(entries, start=1):
        entry = milestones_mod.LADDER[i - 1]
        if i == active:
            grid.addWidget(_current_card(i, entry, progress, target, blocked), row, 0, 1, -1)
        else:
            _add_entry_row(grid, row, i, i < active, entry)
    grid.setRowStretch(len(entries) + 1, 1)
    return page


def _nav_button(text: str) -> QPushButton:
    btn = QPushButton(text)
    # Hidden with nothing more to show; its space is kept so the other button and the label stay put.
    policy = btn.sizePolicy()
    policy.setRetainSizeWhenHidden(True)
    btn.setSizePolicy(policy)
    return btn


def build_milestones_content(
    layout: QVBoxLayout, col=None
) -> tuple[QPushButton, QPushButton, QPushButton]:
    """Fill `layout` with the badge, the count and the pages. Returns the previous, next and `Back to
    current` buttons; the last one is for the dialog's bottom row."""
    data = storage.load()
    active = milestones_mod.get_state(data)["active"]
    total = milestones_mod.TRACK_LENGTH
    progress, target = milestones_mod.active_progress(data, col)
    finished = milestones_mod.is_finished(data)
    blocked = milestones_mod.craft_objective_blocked(
        data, xp.level_from_total_xp(data.get("total_xp", 0))
    )

    add_detail_window_header(
        layout, "ui/milestones.png", "Milestones", f"{milestones_mod.completed_count(data)}/{total}"
    )
    layout.addSpacing(8)

    # Every page is built up front: the stack is as big as its biggest, so the window never resizes.
    pages = _pages(active, total)
    stack = QStackedWidget()
    for page in pages:
        first, last = _page_range(page, active, total)
        stack.addWidget(_build_page(range(first, last + 1), active, progress, target, blocked))
    layout.addWidget(stack, 1)

    if finished:
        done_lbl = QLabel(milestones_mod.ALL_COMPLETE_LABEL)
        done_lbl.setStyleSheet(_MUTED)
        layout.addWidget(done_lbl)

    prev_btn = _nav_button("‹ Show previous")
    next_btn = _nav_button("Show next ›")
    back_btn = QPushButton("Back to current")
    range_lbl = QLabel()
    range_lbl.setStyleSheet(_MUTED)
    nav = QHBoxLayout()
    nav.addWidget(prev_btn)
    nav.addStretch()
    nav.addWidget(range_lbl)
    nav.addStretch()
    nav.addWidget(next_btn)
    layout.addSpacing(_NAV_GAP)
    layout.addLayout(nav)

    def _show(index: int) -> None:
        stack.setCurrentIndex(index)
        first, last = _page_range(pages[index], active, total)
        range_lbl.setText(f"{first}–{last} of {total}")
        for btn, shown in (
            (prev_btn, index > 0),
            (next_btn, index < len(pages) - 1),
            # Only once the card is out of sight; a finished track has none to go back to.
            (back_btn, not finished and not first <= active <= last),
        ):
            # Or Qt hands focus to the opposite button, and another Space would undo the click.
            if btn.hasFocus() and not shown:
                stack.setFocus()
            btn.setVisible(shown)

    # Focused by hand: macOS doesn't focus a clicked button, and the highlight follows the focus.
    for btn in (prev_btn, next_btn, back_btn):
        btn.clicked.connect(btn.setFocus)
    prev_btn.clicked.connect(lambda: _show(stack.currentIndex() - 1))
    next_btn.clicked.connect(lambda: _show(stack.currentIndex() + 1))
    back_btn.clicked.connect(lambda: _show(pages.index(0)))
    _show(pages.index(0))
    return prev_btn, next_btn, back_btn


def show_milestones_dialog(parent: QWidget | None = None, col=None) -> None:
    """Open the track in its own window."""
    d = QDialog(parent)
    d.setWindowTitle("CollectQuest — Milestones")
    layout = QVBoxLayout(d)
    layout.setSpacing(6)
    pad_detail_window(layout)
    prev_btn, next_btn, back_btn = build_milestones_content(layout, col)

    close_btn = add_detail_window_close_row(layout, d, left=back_btn)
    equalize_button_widths(
        prev_btn, next_btn, back_btn, close_btn, minimum=_DIALOG_BUTTON_MIN_WIDTH
    )
    # Lit until another button is pressed, which then takes the highlight and Return.
    close_btn.setDefault(True)
    close_btn.setFocus()

    # Sized from the content with no floor; nothing wraps, so the hint is exact.
    d.adjustSize()
    exec_dialog(d)
