"""
Item mastery (drafts/item-mastery.md): when its row shows, unlocks and what it costs, that every item
stat follows it wherever it is paid, and how the Prestige, Items, shop and dungeon windows show it.
Exit 1 = a check failed.

    python3 tests/prestige/test_item_mastery.py
"""
import copy
import importlib
import os
import pathlib
import sys
import types

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT.parent))

import PyQt6.QtCore as QtCore
import PyQt6.QtGui as QtGui
import PyQt6.QtWidgets as QtWidgets

# Same flat aqt.qt stand-in as test_dungeon_ui.py.
qt = types.ModuleType("aqt.qt")
for src in (QtCore, QtGui, QtWidgets):
    for name in dir(src):
        if name.startswith("Q") or name == "Qt":
            setattr(qt, name, getattr(src, name))
sys.modules["aqt.qt"] = qt

aqt = types.ModuleType("aqt")
aqt.mw = None
aqt.qt = qt
aqt.gui_hooks = types.SimpleNamespace()
sys.modules["aqt"] = aqt
sys.modules["aqt.gui_hooks"] = types.ModuleType("aqt.gui_hooks")
for name, attrs in (
    ("aqt.utils", {"tooltip": lambda *a, **k: None, "showInfo": lambda *a, **k: None,
                   "openLink": lambda *a, **k: None, "askUser": lambda *a, **k: True}),
    ("aqt.theme", {"theme_manager": types.SimpleNamespace(night_mode=False)}),
    ("anki", {}), ("anki.collection", {}),
):
    mod = types.ModuleType(name)
    for k, v in attrs.items():
        setattr(mod, k, v)
    mod.__getattr__ = lambda n: types.SimpleNamespace()
    sys.modules.setdefault(name, mod)

pkg = types.ModuleType("cq")
pkg.__path__ = [str(ROOT)]
sys.modules["cq"] = pkg

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

storage = importlib.import_module("cq.src.storage")
shop = importlib.import_module("cq.src.shop")
prestige = importlib.import_module("cq.src.prestige")
review_rewards = importlib.import_module("cq.src.review_rewards")
dungeon = importlib.import_module("cq.src.dungeon")
streak = importlib.import_module("cq.src.streak")
stats = importlib.import_module("cq.src.stats")
assets = importlib.import_module("cq.src.ui.assets")
ui_prestige = importlib.import_module("cq.src.ui.prestige")
ui_items = importlib.import_module("cq.src.ui.items")
ui_shop = importlib.import_module("cq.src.ui.shop")
ui_dungeon = importlib.import_module("cq.src.ui.dungeon")
docks = importlib.import_module("cq.src.ui.docks")

assets.addon_dir = lambda: str(ROOT)
assets._addon_dir_cache = str(ROOT)

FAILS = []
STATE = {}
storage.load = lambda: copy.deepcopy(STATE)
storage.save = lambda d: (STATE.clear(), STATE.update(copy.deepcopy(d)))
ui_shop.shop_mod.open_for_today = lambda data, today: True

DIALOGS = []


def settle():
    for _ in range(5):
        QtCore.QCoreApplication.sendPostedEvents(None, QtCore.QEvent.Type.DeferredDelete.value)
        app.processEvents()


def _capture(d):
    """Stands in for exec_dialog: show without blocking so the test can read the window."""
    DIALOGS.append(d)
    d.show()
    settle()


for ui in (ui_prestige, ui_items, ui_shop):
    ui.exec_dialog = _capture


def check(label, ok, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'} {label}{': ' + str(detail) if detail else ''}")
    if not ok:
        FAILS.append(label)


def save(ups=None, points=0, owned=(), quality=None):
    d = storage._default_state()
    d.update(total_xp=100_000, money=5000, owned_collectibles=list(owned),
             prestige_points_total=points, prestige_upgrades=dict(ups or {}))
    d[shop.QUALITY_KEY] = dict(quality or {})
    return d


def stat_levels(n):
    """Upgrades adding up to n stat levels, uneven on purpose: only the total counts."""
    return {"gold_percent": n - n // 2, "dungeon_explore": n // 2}


row = next(u for u in prestige.UPGRADES if u["key"] == "item_mastery")

print("the row, the lock and the price")
check("only stat upgrades count",
      prestige.stat_upgrade_levels(save({"xp_percent": 2, "shard_luck": 1, "start_gold": 9,
                                         "refinement": 5, "item_mastery": 4})) == 3)
check("hidden at 6 stat levels", not prestige.upgrade_visible(save(stat_levels(6)), row))
check("shown at 7", prestige.upgrade_visible(save(stat_levels(7)), row))
check("7 more needed at 7", prestige.item_mastery_levels_needed(save(stat_levels(7))) == 7)
for owned, opens in ((0, 14), (1, 21), (2, 28)):
    d = save({**stat_levels(opens - 1), "item_mastery": owned}, points=99)
    check(f"level {owned + 1} locked at {opens - 1} stat levels",
          prestige.item_mastery_levels_needed(d) == 1 and not prestige.buy_upgrade(d, "item_mastery")
          and d["prestige_points_spent"] == 0)
    d = save({**stat_levels(opens), "item_mastery": owned}, points=99)
    check(f"level {owned + 1} bought at {opens} for {owned + 3}",
          prestige.buy_upgrade(d, "item_mastery") and d["prestige_points_spent"] == owned + 3
          and prestige.item_mastery_percent(d) == 5 * (owned + 1))
for level in range(6):
    even = {u["key"]: level + 2 for u in prestige.UPGRADES if not u.get("starting")}
    check(f"level {level + 1} opens at {level + 2} in every stat and costs what their next levels do",
          prestige.item_mastery_levels_needed(save({**even, "item_mastery": level})) == 0
          and prestige.upgrade_cost(level, "item_mastery") == prestige.upgrade_cost(level + 2, "xp_percent"))
d = save(stat_levels(14), points=2)
check("not sold for 2 points", not prestige.buy_upgrade(d, "item_mastery"))

print("item stats")
c = shop.get_collectible("tome_ascent")
check("quality and mastery multiply", abs(shop.effect_value(c, "xp_bonus_percent", 2, 1.1) - 5 * 1.6 * 1.1) < 1e-9)
check("prestige points don't follow it", shop.effect_value(c, "prestige_bonus_points", 0, 1.5) == 1)
check("an item's text shows its raised stats", shop.effect_text(c, 0, 1.1) == "+1 prestige point per prestige, +5.5% XP",
      shop.effect_text(c, 0, 1.1))
stuck = [c["id"] for c in shop.COLLECTIBLES for key, value in (c.get("effect") or {}).items()
         if key not in shop.POINT_EFFECTS
         and shop.phrase(key, value * 1.05) not in shop.effect_text(c, 0, 1.05)]
check("every stat of every item is rewritten", not stuck, stuck)

# Everything at once, so each stat has something to raise. Prestige's own share is taken out by the
# same save with nothing owned.
ALL = [c["id"] for c in shop.COLLECTIBLES]
FINE = {cid: shop.QUALITY_FINE for cid in ALL[::2]}
READS = {
    "XP %": lambda d: review_rewards.total_xp_bonus_percent(d, d["owned_collectibles"]),
    "gold %": lambda d: review_rewards.total_gold_bonus_percent(d, d["owned_collectibles"]),
    "gem luck": lambda d: review_rewards.gem_luck_percent(d, d["owned_collectibles"]),
    "shard luck": lambda d: review_rewards.shard_luck_percent(d, d["owned_collectibles"]),
    "streak reward": streak.reward_bonus_percent,
    "discovery": dungeon.discover_bonus_percent,
    "exploration": dungeon.explore_bonus_percent,
    # Shares of an answer and a level-up free of the XP % and gold %, which are read above.
    "XP per review": lambda d: (
        review_rewards.review_xp_exact(d, 3, 7, d["owned_collectibles"])
        / (1 + review_rewards.total_xp_bonus_percent(d, d["owned_collectibles"]) / 100)
    ),
}
ups = {**stat_levels(19), "refinement": 1}
for name, read in READS.items():
    bare = read(save({**ups, "item_mastery": 2}))
    plain = read(save(ups, owned=ALL, quality=FINE)) - bare
    raised = read(save({**ups, "item_mastery": 2}, owned=ALL, quality=FINE)) - bare
    check(f"{name} pays 10% more from items", plain > 0 and abs(raised / plain - 1.1) < 1e-6,
          f"{plain:g} -> {raised:g}")

# The gold a level-up pays before gold %, as grant_level_up hands it over.
bases = []
real_gold = review_rewards._apply_gold_bonus
review_rewards._apply_gold_bonus = lambda data, base, owned: bases.append(base) or 0
for level in (0, 2):
    d = save({**ups, "item_mastery": level}, owned=ALL, quality=FINE)
    d["total_xp"] = 100  # exactly level 2
    review_rewards.grant_level_up(d, 1, d["owned_collectibles"])
review_rewards._apply_gold_bonus = real_gold
plain, raised = (base - review_rewards.GOLD_PER_LEVEL_UP for base in bases)
check("gold per level pays 10% more", plain > 0 and abs(raised / plain - 1.1) < 1e-6, f"{plain:g} -> {raised:g}")

a, b = (stats.total_stats(save({**ups, "item_mastery": n}, owned=ALL, quality=FINE)) for n in (0, 2))
check("the Stats window's flat stats follow it",
      all(abs(b[k] / a[k] - 1.1) < 1e-6 for k in ("xp_flat", "gold_flat")))


def texts(w):
    return [l.text() for l in w.findChildren(QtWidgets.QLabel)]


def label(w, start):
    return next((l for l in w.findChildren(QtWidgets.QLabel) if l.text().startswith(start)), None)


def y(w, d):
    return w.mapTo(d, QtCore.QPoint(0, 0)).y()


def show(open_window, state):
    STATE.clear()
    STATE.update(copy.deepcopy(state))
    open_window()
    return DIALOGS[-1]


NOTE = "Item mastery: Item stats raised by 10%."

print("Prestige window")
open_prestige = lambda: ui_prestige.show_prestige_dialog(None, lambda: None)
d = show(open_prestige, save(stat_levels(6)))
check("no row at 6 stat levels", label(d, "Item mastery") is None)
d.close()
for n, tip in ((9, "Unlocks after 5 stat upgrade levels."), (13, "Unlocks after 1 stat upgrade level.")):
    d = show(open_prestige, save({**stat_levels(n)}, points=99))
    title, locked = label(d, "Item mastery"), None
    if title is not None:
        locked = next((l for l in d.findChildren(QtWidgets.QLabel)
                       if l.text() == "Locked" and abs(y(l, d) - y(title, d)) < 20), None)
    check(f"locked at {n}, saying how many levels to go",
          locked is not None and locked.property("cq_hover_tip") == tip,
          locked and locked.property("cq_hover_tip"))
    check("greyed, at Lvl 0", title is not None and "#888" in title.styleSheet()
          and "(Lvl&nbsp;0)" in title.text())
    d.close()
d = show(open_prestige, save(stat_levels(14), points=3, owned=["key_bronze"]))
order = [y(label(d, t), d) for t in ("Refinement", "Item mastery", "Bronze key")]
check("between Refinement and the keys", order == sorted(order) and len(set(order)) == 3, order)
check("its effect is per level", "Per lvl: +5% to every item stat" in texts(d))
buy = next(b for b in d.findChildren(QtWidgets.QPushButton)
           if b.text() == "Buy (3 pt)" and abs(y(b, d) - y(label(d, "Item mastery"), d)) < 20)
check("on offer for 3 points", buy.isEnabled())
buy.click()
settle()
title = label(d, "Item mastery")
check("bought", STATE["prestige_upgrades"].get("item_mastery") == 1 and STATE["prestige_points_spent"] == 3)
check("reads its level and total, and stays ungreyed while the next is locked",
      "(Lvl&nbsp;1&nbsp;·&nbsp;5%)" in title.text() and not title.styleSheet(), title.text())
d.close()

print("Items window")
open_items = lambda: ui_items.show_items_dialog(None, lambda: None)
two = {**stat_levels(19), "item_mastery": 2}
d = show(open_items, save({**two, "refinement": 1}, owned=["stone"]))
note, above = label(d, NOTE), label(d, "Items up to level 30")
check("the note is right below the refinement one, in its style",
      note is not None and y(note, d) > y(above, d) and note.x() == above.x()
      and note.styleSheet() == above.styleSheet())
combos = d.findChildren(QtWidgets.QComboBox)
check("all three lines fit beside the two drop-downs", len(combos) == 2
      and y(label(d, "Refinement shards"), d) >= min(y(c, d) for c in combos) - 3
      and y(note, d) + note.height() <= max(y(c, d) + c.height() for c in combos) + 3
      and note.width() >= note.sizeHint().width())
check("the item and the total are raised", [t.replace("\u00a0", " ") for t in texts(d)].count("+1.1% XP") == 2)
d.close()
d = show(open_items, save(two, owned=["stone"]))
note, sort = label(d, NOTE), label(d, "Sort:")
check("without refinement it sits beside Sort",
      note is not None and abs(note.geometry().center().y() - sort.geometry().center().y()) <= 2)
check("with room left before it", note.width() >= note.sizeHint().width()
      and note.geometry().right() < sort.geometry().left())
d.close()
d = show(open_items, save(two))
check("shown with nothing owned", label(d, NOTE) is not None)
d.close()
d = show(open_items, save({"refinement": 1}, owned=["stone"]))
middle = lambda w: y(w, d) + w.height() / 2
check("without Item mastery the refinement lines stay level with the drop-downs",
      abs(middle(label(d, "Refinement shards")) - middle(label(d, "Sort:"))) <= 2
      and abs(middle(label(d, "Items up to level 30")) - middle(label(d, "Show:"))) <= 2)
d.close()
d = show(open_items, save(stat_levels(19), owned=["stone"]))
check("no note without the upgrade", not any("stats raised" in t for t in texts(d)))
d.close()

print("shop")
slots = [{"type": "collectible", "id": "stone", "cost": 18}]
shop.get_daily_slots = lambda data, level: slots
widths = {}
for name, ups in (("plain", stat_levels(19)), ("raised", two)):
    d = show(ui_shop.show_shop_dialog, {**save(ups), "shop_last_crafted_id": "bracelet"})
    widths[name] = d.width()
    if name == "raised":
        note = label(d, NOTE)
        check("the note is right above Purchasable items",
              note is not None and 0 < y(label(d, "Purchasable items"), d) - y(note, d) < 40)
        check("the offer and the last craft are raised",
              "+1.1% XP" in texts(d) and "+1.1g/level, +1.1% XP" in texts(d), texts(d))
    else:
        check("no note without the upgrade", not any("stats raised" in t for t in texts(d)))
    d.close()
check("the note doesn't widen the window", widths["plain"] == widths["raised"], widths)

print("docked shop")
STATE.clear()
STATE.update({**save(stat_levels(14), points=3), "shop_gate_date": streak.today_str()})
aqt.mw = QtWidgets.QMainWindow()
aqt.mw.setCentralWidget(QtWidgets.QWidget())
aqt.mw.show()
docks.toggle_shop_panel(aqt.mw, lambda: None)
settle()
panel = aqt.mw._collectquest_shop_dock
check("starts with plain stats", "+1% XP" in texts(panel.widget()), texts(panel.widget()))
open_prestige()
d = DIALOGS[-1]
next(b for b in d.findChildren(QtWidgets.QPushButton)
     if b.text() == "Buy (3 pt)" and abs(y(b, d) - y(label(d, "Item mastery"), d)) < 20).click()
settle()
check("buying Item mastery raises them", "+1.05% XP" in texts(panel.widget())
      and "Item mastery: Item stats raised by 5%." in texts(panel.widget()), texts(panel.widget()))
check("and the purchase survives the rebuild", STATE["prestige_upgrades"].get("item_mastery") == 1
      and STATE["prestige_points_spent"] == 3)
ui_prestige.QMessageBox.question = staticmethod(lambda *a, **k: QtWidgets.QMessageBox.StandardButton.Yes)
next(b for b in d.findChildren(QtWidgets.QPushButton) if b.text().startswith("Prestige now")).click()
settle()
check("prestiging empties the panel's purse", any(t == "Gold: 0" for t in texts(panel.widget())),
      texts(panel.widget()))
panel.hide()
old = panel.widget()
docks.refresh_shop_panel(aqt.mw)
check("a hidden panel is left alone", panel.widget() is old)
d.close()
aqt.mw = None

print("dungeon treasure")
dungeon.treasure_totals = lambda data: {
    "gold": 0, "gems": 0, "shards": 0, "items": [("stone", shop.QUALITY_FINE)], "bonus_item": None,
    "bonus_quality": 0,
}
box = QtWidgets.QWidget()
ui_dungeon._add_treasure(QtWidgets.QVBoxLayout(box), save(two))
check("items found are raised", "+1.38% XP" in texts(box) and NOTE in texts(box), texts(box))
box = QtWidgets.QWidget()
found = {"items": [("stone", shop.QUALITY_FINE)]}
ui_dungeon._add_last_dungeon(QtWidgets.QVBoxLayout(box), {**save(two), "last_dungeon": found})
check("so are the last dungeon's", "+1.38% XP" in texts(box), texts(box))
for name, state, want in (("both name the upgrade", {**save(two), "last_dungeon": found}, True),
                          ("not without it", {**save(), "last_dungeon": found}, False),
                          ("nor with no item found", {**save(two), "last_dungeon": {"gold": 5}}, False)):
    box = QtWidgets.QWidget()
    ui_dungeon._add_last_dungeon(QtWidgets.QVBoxLayout(box), state)
    check(name, (NOTE in texts(box)) == want, texts(box))

print(f"\n{len(FAILS)} failed" if FAILS else "\nall passed")
sys.exit(1 if FAILS else 0)
