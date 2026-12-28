"""
Open every window with a save that has everything unlocked and as much in it as a run can hold, and
check none is taller than the smallest screen a known player uses leaves room for. A guardrail: a
new row or section that pushes a window past it fails here. Drawn with Anki's own theme, so the
heights are the ones players see. Exit 1 = a check failed.

    python3 tests/general/test_window_heights.py
    SHOTS=/some/dir python3 tests/general/test_window_heights.py   # also save each window as a PNG
"""
import copy
import importlib
import os
import pathlib
import random
import sys
import tempfile
import types

# The smallest known player screen (issue #3, a 14-inch laptop), less the title bar and taskbar.
SMALLEST_SCREEN_PX = 768
FRAME_ALLOWANCE_PX = 80
BUDGET_PX = SMALLEST_SCREEN_PX - FRAME_ALLOWANCE_PX

# A tall screen, so no window is clamped to it and each shows its natural height.
_SCREEN = pathlib.Path(tempfile.mkdtemp()) / "screen.json"
_SCREEN.write_text('{"screens": [{"name": "S", "x": 0, "y": 0, "width": 2560, "height": 2400, '
                   '"logicalDpi": 96, "logicalBaseDpi": 96, "dpr": 1}]}')
os.environ["QT_QPA_PLATFORM"] = f"offscreen:configfile={_SCREEN}"

ROOT = pathlib.Path(__file__).resolve().parents[2]

try:
    import aqt
    from aqt.qt import QApplication, QCoreApplication, QDialog, QDockWidget, QEvent, QLabel
    from aqt.theme import Theme, WidgetStyle, theme_manager
except Exception as e:  # Anki isn't installed here: nothing to measure against.
    print(f"skipped: Anki's aqt can't be imported ({e})")
    sys.exit(0)

app = QApplication.instance() or QApplication([])
aqt.mw = types.SimpleNamespace(
    app=app, col=None,
    pm=types.SimpleNamespace(get_widget_style=lambda: WidgetStyle.ANKI, theme=lambda: Theme.DARK),
)
theme_manager.night_mode = True
theme_manager._apply_palette(app)
theme_manager._apply_style(app)

pkg = types.ModuleType("cq")
pkg.__path__ = [str(ROOT)]
sys.modules["cq"] = pkg

storage = importlib.import_module("cq.src.storage")
assets = importlib.import_module("cq.src.ui.assets")
constants = importlib.import_module("cq.src.ui.constants")
dungeon = importlib.import_module("cq.src.dungeon")
milestones = importlib.import_module("cq.src.milestones")
review_rewards = importlib.import_module("cq.src.review_rewards")
shop = importlib.import_module("cq.src.shop")
streak = importlib.import_module("cq.src.streak")
xp = importlib.import_module("cq.src.xp")
ui = {name: importlib.import_module(f"cq.src.ui.{name}") for name in (
    "docks", "dungeon", "items", "milestones", "notifications", "options", "prestige", "progress",
    "shop", "stats",
)}

assets.addon_dir = lambda: str(ROOT)
assets._addon_dir_cache = str(ROOT)

STATE = {}
storage.load = lambda: copy.deepcopy(STATE)
storage.save = lambda d: (STATE.clear(), STATE.update(copy.deepcopy(d)))
# Without a collection the clear-the-day row is hidden; it shows in a real profile.
review_rewards.cleared_bonus_display = lambda data, col=None: (180, 240)


def settle():
    """Run the zero-timers and deferred deletes a real event loop would."""
    for _ in range(6):
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
        app.processEvents()


HEIGHTS = []
# Windows that opened on their locked screen instead of the one meant to be measured.
LOCKED = []
SHOTS = pathlib.Path(os.environ["SHOTS"]) if os.environ.get("SHOTS") else None


def _measure_exec(dialog):
    """Stands in for exec(): show the window, let it fit itself, and note its height."""
    dialog.show()
    settle()
    HEIGHTS.append((dialog.windowTitle(), dialog.height()))
    if any(lbl.text().startswith("Shop available after") for lbl in dialog.findChildren(QLabel)):
        LOCKED.append(dialog.windowTitle())
    if SHOTS:
        SHOTS.mkdir(parents=True, exist_ok=True)
        dialog.grab().save(str(SHOTS / f"{len(HEIGHTS):02d}.png"))
    dialog.close()
    return 0


QDialog.exec = _measure_exec


def opened(label, state, opener):
    """Open a window on `state` and record its height under `label`."""
    STATE.clear()
    STATE.update(copy.deepcopy(state))
    random.seed(7)
    before = len(HEIGHTS)
    opener()
    settle()
    for title, height in HEIGHTS[before:]:
        RESULTS.append((f"{label} ({title})" if title else label, height))


RESULTS = []


# --- A save with everything in it ---------------------------------------------------------------

DAY = 86400
TODAY = 20_440 * DAY
LOOT = [c["id"] for c in shop.loot_collectibles()]


def maxed() -> dict:
    """Every feature unlocked and filled: the longest version of each window a run can reach."""
    d = storage._default_state()
    total = 0
    while xp.level_from_total_xp(total) < 135:
        total += 5000
    owned = [c["id"] for c in shop.COLLECTIBLES]
    d.update(
        total_xp=total, money=99_999, shards=999,
        gems={c: 99 for c, _ in shop.GEM_COLORS},
        # Everything but a few, so the shop still has something to sell and craft.
        owned_collectibles=owned[:-6],
        prestige_count=12, prestige_points_total=400, prestige_points_spent=0,
        prestige_upgrades={u["key"]: 3 for u in ui["prestige"].prestige_mod.UPGRADES},
        prestige_unlocks=["bronze_key"],
        pending_prestige_points_from_gems=2,
        dungeons_claimed=999, dungeons_claimed_run=99,
        current_streak_start_date=TODAY - 999 * DAY, current_streak_end_date=TODAY,
        # Today's, so the shop opens past its daily review gate whenever this runs.
        last_date=streak.today_str(), reviews_today=999, shop_gate_date=streak.today_str(),
        daily_quests=[
            {"id": "quest_kind_total_reviews", "label": "Review 1250 cards", "progress": 0,
             "target": 1250, "reward_xp": 9999, "reward_gold": 999, "reward_gem": True,
             "reward_gem_color": "purple", "reward_gem_colors": ["purple", "blue"], "gem_pct": 99},
            {"id": "quest_kind_new_cards", "label": "Study 250 new cards", "progress": 0,
             "target": 250, "reward_xp": 9999, "reward_gold": 999, "reward_gem": True,
             "reward_gem_color": "blue", "reward_gem_colors": ["blue", "green"], "gem_pct": 99},
        ],
    )
    ms = milestones.get_state(d)
    # On the last milestone: every earlier grant in, its objective row shown, a magnet stage open.
    ms.update(
        started="y", active=milestones.TRACK_LENGTH, accumulator_percent=3.5,
        magnet_stage=1, magnets=2,
        active_buffs=[{"id": b["id"], "started_epoch": 1} for b in milestones.BUFFS],
    )
    return d


def picks(n: int, items: bool = True) -> list:
    """`n` taken pathways; with `items`, each one holding an item, which is the longest treasure:
    the one Unique pathway a dungeon offers, then Unmarked paths that turned out to hold one."""
    if items:
        return [{"took": ({"kind": "unique", "item": LOOT[0]} if i == 0 else
                          {"kind": "unmarked", "outcome": "unique", "item": LOOT[i]}),
                 "auto": False} for i in range(n)]
    return [{"took": {"kind": "gold_gems", "gold": 999, "gems": 99}, "auto": False}] * n


MOST_PICKS = dungeon.BRANCHINGS_MAX + 1  # milestone #15 adds one at both ends
SCRAMBLED = {"scrambled": True, "gems": 999, "fee": 99, "after": 3}


def dungeon_state(**fields) -> dict:
    d = maxed()
    run = {"active": True, "reviews_since_entrance": 99_999, "reviews_since_branching": 9_999,
           "branchings_total": MOST_PICKS, "branchings_done": MOST_PICKS - 1,
           "picked": picks(MOST_PICKS - 1, items=False), "scrambler": dict(SCRAMBLED)}
    run.update(fields)
    d["dungeon"] = run
    return d


# --- The windows --------------------------------------------------------------------------------

full = maxed()
opened("CollectQuest window", full, lambda: ui["docks"].show_progress_dialog(None, lambda: None))

STATE.clear()
STATE.update(copy.deepcopy(full))
floating = QDockWidget()
floating.setFloating(True)
panel = ui["progress"].build_progress_content_widget(floating, lambda: None, for_panel=True)
panel.ensurePolished()
RESULTS.append(("CollectQuest side panel",
                panel.layout().totalHeightForWidth(constants._COLLECTQUEST_PANEL_WIDTH)))

opened("Prestige", full, lambda: ui["prestige"].show_prestige_dialog(None, lambda: None))
opened("Stats", full, lambda: ui["stats"].show_stats_dialog(None))
opened("Items", full, lambda: ui["items"].show_items_dialog(None, lambda: None))
opened("Milestones", full, lambda: ui["milestones"].show_milestones_dialog(None, None))
# Items for sale and a craft waiting; and everything owned, which brings the gold-for-XP trade.
selling = maxed()
gold_items = [c["id"] for c in shop.collectibles_for_gold(selling)]
gem_items = [c["id"] for c in shop.gem_only_collectibles(selling)]
selling["owned_collectibles"] = [cid for cid in selling["owned_collectibles"]
                                 if cid not in gold_items[-8:] + gem_items[-2:]]
selling.update(next_craft_id=gem_items[-1], shop_daily_slots=[
    {"type": "collectible", "id": cid} for cid in gold_items[-shop.shop_slot_count(selling):]
])
opened("Shop, selling items", selling, lambda: ui["shop"].show_shop_dialog(None, lambda: None))
sold_out = maxed()
sold_out["owned_collectibles"] = [c["id"] for c in shop.COLLECTIBLES]
opened("Shop, everything owned", sold_out, lambda: ui["shop"].show_shop_dialog(None, lambda: None))
opened("Options", full, lambda: ui["options"].show_options_dialog(None, lambda: None))

last = {"gold": 9_999, "gems": 999, "shards": 99, "branchings": MOST_PICKS,
        "items": [[cid, 2] for cid in LOOT[:MOST_PICKS]], "bonus_item": LOOT[MOST_PICKS],
        "bonus_quality": 2, "picked": [p["took"] for p in picks(MOST_PICKS)],
        "scrambler": dict(SCRAMBLED)}
idle = maxed()
idle.update(last_dungeon=last, dungeon_search_reviews=99_999)
idle.pop("dungeon", None)
opened("Dungeon, between dungeons", idle,
       lambda: ui["dungeon"].show_dungeon_dialog(None, lambda: None))
opened("Last dungeon", idle, lambda: ui["dungeon"].show_last_dungeon_dialog(None))
opened("Dungeon, exploring", dungeon_state(),
       lambda: ui["dungeon"].show_dungeon_dialog(None, lambda: None))
three_paths = {"paths": [{"kind": "gold_gems", "gold": 999, "gems": 99}, {"kind": "unmarked"},
                         {"kind": "unique", "item": LOOT[0]}]}
opened("Dungeon, branching", dungeon_state(pending=three_paths, scrambler=None),
       lambda: ui["dungeon"].show_dungeon_dialog(None, lambda: None))
opened("Dungeon, gem scrambler", dungeon_state(scrambler={"waiting": True}),
       lambda: ui["dungeon"].show_dungeon_dialog(None, lambda: None))
treasure = dungeon_state(branchings_done=MOST_PICKS, picked=picks(MOST_PICKS),
                         treasure={"item_qualities": {cid: 2 for cid in LOOT[:MOST_PICKS]},
                                   "bonus_item": LOOT[MOST_PICKS], "bonus_quality": 2})
opened("Dungeon, treasure", treasure, lambda: ui["dungeon"].show_dungeon_dialog(None, lambda: None))
opened("Dungeon, auto-pick locked", full, lambda: ui["dungeon"]._locked_auto_pick_dialog(None, 3))
opened("Dungeon, auto-pick order", full,
       lambda: ui["dungeon"]._auto_pick_dialog(None, lambda: None))
opened("Dungeon, auto-pick confirm", full, lambda: ui["dungeon"]._confirm_auto_pick_dialog(None))
for locked in (True, False):
    opened(f"Dungeon, catch-up ({'locked' if locked else 'off'})", full,
           lambda locked=locked: ui["dungeon"].show_catch_up_prompt(None, locked))

opened("Prestige unlocked", full, lambda: ui["prestige"].maybe_show_prestige_prompt(None))
opened("Game finished", full, lambda: ui["prestige"].show_game_finished_dialog(None, force=True))
opened("Update", full, lambda: ui["notifications"].show_update_popup(None, version="9.99.9"))
opened("Onboarding", full,
       lambda: ui["notifications"]._show_onboarding_dialog(None, 999.0, "normal", None))

# --- The check ----------------------------------------------------------------------------------

print(f"tallest a window may be: {BUDGET_PX}px ({SMALLEST_SCREEN_PX}px screen, "
      f"{FRAME_ALLOWANCE_PX}px for the title bar and taskbar)\n")
FAILS = []
for label, height in sorted(RESULTS, key=lambda r: -r[1]):
    ok = height <= BUDGET_PX
    print(f"  {'ok  ' if ok else 'FAIL'} {height:4d}px  {label}")
    if not ok:
        FAILS.append(label)

if LOCKED:
    print(f"\nFAIL opened locked instead of in full: {', '.join(LOCKED)}")
    FAILS.append("locked window")

heights = dict(RESULTS)
if heights["Last dungeon (CollectQuest — Last dungeon)"] != heights["Dungeon, treasure (CollectQuest — Dungeon)"]:
    print("\nFAIL the last dungeon's window isn't its treasure room's height")
    FAILS.append("last dungeon and treasure differ")

# Each window above must actually have been measured, or a renamed opener would pass silently.
EXPECTED = 24
if len(RESULTS) != EXPECTED:
    print(f"\nFAIL measured {len(RESULTS)} windows, expected {EXPECTED}")
    FAILS.append("window count")

print()
if FAILS:
    print(f"{len(FAILS)} FAILED: " + ", ".join(FAILS))
    sys.exit(1)
print("every window fits")
