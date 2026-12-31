"""Shared sizing, color and asset constants for the CollectQuest UI."""
from __future__ import annotations


# The "something needs you" color (the Dungeon button with a branching or treasure waiting). Amber,
# since the theme accent reads as focus; two shades, each near 4.5:1 on its theme.
_ATTENTION_COLOR_DARK = "#f59e0b"
_ATTENTION_COLOR_LIGHT = "#b45309"

# Item quality title colors, (light, dark) per tier; each above 4.5:1 on its theme's backgrounds.
_QUALITY_COLORS = {1: ("#1b7a30", "#5cd65c"), 2: ("#7b3fbf", "#b98cff")}
# A finished quest's bar and checkmark, (light, dark).
_DONE_COLORS = _QUALITY_COLORS[1]

# The slim frame around a Dungeon pathway and the prestige window's sections; two overlays, one
# per theme.
_BOX_BORDER_DARK = "rgba(255, 255, 255, 0.16)"
_BOX_BORDER_LIGHT = "rgba(0, 0, 0, 0.16)"
_BOX_RADIUS = 4
# The frame's own line, counted in the width too: the border sits outside the contents rect.
_BOX_BORDER_PX = 1

# Hover tips as (background, text, border): Anki's raised-panel colors, since its own tooltip color
# matches the window and relies on a compositor shadow that an in-window tip doesn't get.
_HOVER_TIP_COLORS_DARK = ("#363636", "#fcfcfc", "#202020")
_HOVER_TIP_COLORS_LIGHT = ("white", "#020202", "#c4c4c4")

_STREAK_FILLED_COLOR = "#2563eb"

_STREAK_EMPTY_COLOR = "#5c5c5c"

_STREAK_GAP = 8  # space between the streak squares and the centered group

# Thin divider lines, readable on both themes.
_SEPARATOR_COLOR = "rgba(128,128,128,0.35)"
_SLIM_BAR_HEIGHT = 6
_SLIM_BAR_COLOR = "#4a90d9"
# In the CollectQuest window, where the bars take what the names leave over.
_PROGRESS_BAR_MIN_WIDTH = 70
_PROGRESS_ROW_GAP = 8

_QUEST_BONUS_SEPARATOR_WIDTH = 180

_QUEST_BONUS_SEPARATOR_TOP_PAD = 2

_COLLECTQUEST_PANEL_WIDTH = 280

_COLLECTQUEST_PANEL_MIN_WIDTH = 200  # minimum dock width; content uses setMinimumWidth(1) so dock can shrink to this

_POPUP_PROGRESS_DIALOG_WIDTH = 260
# Width the CollectQuest window opens at: room for a quest's name, bar, count and reward on one line.
_POPUP_PROGRESS_DIALOG_OPEN_WIDTH = 540
# The house in that window. Its height counts toward what fits the smallest screen, see
# tests/general/test_window_heights.py.
_POPUP_HOUSE_WIDTH = 320

_POPUP_SHOP_DIALOG_WIDTH = 280
# The closed shop: between its lines, and how much taller than them its sign is.
_CLOSED_SHOP_LINE_GAP = 6
_CLOSED_SHOP_SIGN_EXTRA = 10
# Width the shop dialog opens at, set explicitly so a long item effect line can't widen it.
_POPUP_SHOP_DIALOG_OPEN_WIDTH = 320

_POPUP_MAX_WIDTH = 420

# Floor for a dialog's bottom buttons. "Options" and "Close" hint at ~80px, which looks thin; shared
# so every window's Close matches the CollectQuest window's.
_DIALOG_BUTTON_MIN_WIDTH = 110

# Opening width for the prestige window. Wider than its content strictly needs, so the gray
# effect text on each upgrade row keeps clear of the title beside it.
_PRESTIGE_DIALOG_WIDTH = 540
# How narrow it can be dragged; below its content's width the content overflows past the right edge.
_PRESTIGE_DIALOG_MIN_WIDTH = 260
# Gem icons in the prestige window's trade box; the shop and the Dungeon window draw them at 24.
_PRESTIGE_GEM_ICON_PX = 22
# Height of the hero scene in the prestige window's header. Its padding leaves the hero and platform
# about the Items window's icon size.
_PRESTIGE_HEADER_SCENE_PX = 90

# Padding the CollectQuest window adds inside the dialog's own margins; the prestige and milestones
# windows match it.
_DIALOG_CONTENT_MARGINS = (8, 6, 8, 6)

# The size every section's heading icon is drawn at, in the CollectQuest and prestige windows.
_SECTION_ICON_PX = 24
# Chrome for the windows a panel section's [▸] opens - the milestones track, the items collection
# and the stats. Shared so they cannot drift into different grays or header sizes.
# The icon left of the title in the Stats and Milestones windows.
_DETAIL_SIDE_ICON_PX = 53
_DETAIL_TITLE_STYLE = "font-weight: bold; font-size: 16px;"
_DETAIL_MUTED = "color: #888;"
_DETAIL_BUTTON_ROW_GAP = 8
# Between a header icon drawn beside its text (Shop sign, Items bag) and that text.
_HEADER_ICON_GAP = 13
# Extra space above each of the Shop's section headings, so the two match.
_SHOP_SECTION_GAP = 5

_SHOP_PANEL_WIDTH = 220

_COLLECTQUEST_PANEL_EXPAND_WIDTH = (_COLLECTQUEST_PANEL_WIDTH * 2) // 3  # 2/3 expansion, 1/3 from center

_FLOAT_HEIGHT_SAVE_OFFSET = 30

_STATUSBAR_STREAK_AREA_WIDTH = 120

_STATUSBAR_BLOCK_PREFERRED = 380

_STATUSBAR_BLOCK_MIN = 260  # fallback when sizeHint not available

# For Anki's own tooltip(), whose default is 3s: our messages carry a reward rather than an
# acknowledgement. stacked_tooltip already defaults to this long, so its callers pass nothing.
_TOOLTIP_PERIOD_MS = 5000
# Longer for the weekly streak reward: it's rare and its amounts are worth reading.
_STREAK_REWARD_PERIOD_MS = 7000

# Secondary figures inside a rich-text label - the items count, the quest rewards. Smaller and
# gray, so a row's objective stays the part that is read first.
_MUTED_STAT_STYLE = "color: #888; font-size: 10px;"

# The hourglass that marks the active milestone.
_MARK_ACTIVE_IMAGE = "collectibles/hourglass.png"
# Heads the Temporary buffs section: the same hourglass widened, so it fills its square like the
# other section icons.
_BUFFS_IMAGE = "ui/buffs.png"

_STREAK_GIFT_IMAGES = {
    "xp": "rewards/xp_gift.png",
    "gem": "rewards/gem_gift.png",
    "gold": "rewards/gold_gift.png",
}
_STREAK_REWARD_NAMES = {"xp": "XP", "gem": "gems", "gold": "gold"}

_CHANGELOG_URL = "https://github.com/saraphl/collectquest/blob/main/CHANGELOG.md"

_UPDATE_POPUP_TEXT_SPACING = 2  # title -> body block; also the layout's base spacing

_UPDATE_POPUP_ICON_GAP = 5  # icon -> title

_UPDATE_POPUP_BUTTON_GAP = 12  # body -> OK button
