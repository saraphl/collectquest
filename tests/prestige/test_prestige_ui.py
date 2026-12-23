"""
Build the prestige window with PyQt6 standing in for aqt.qt on an offscreen display and check its
lines hold still: after a prestige the window shrinks even if KWin hands back the old height, spare
height collects above the buttons, the Buy buttons share one width, its sections sit in two even
columns, and it can be dragged narrower than its content. Exit 1 = a check failed.

    python3 tests/prestige/test_prestige_ui.py
"""
import copy
import importlib
import os
import pathlib
import sys
import tempfile
import types

# A screen taller than the window at 14pt, which otherwise opens clamped to it.
_SCREEN = pathlib.Path(tempfile.mkdtemp()) / "screen.json"
_SCREEN.write_text('{"screens": [{"name": "S", "x": 0, "y": 0, "width": 1920, "height": 1600, '
                   '"logicalDpi": 96, "logicalBaseDpi": 96, "dpr": 1}]}')
os.environ.setdefault("QT_QPA_PLATFORM", f"offscreen:configfile={_SCREEN}")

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
storage = importlib.import_module("cq.src.storage")
assets = importlib.import_module("cq.src.ui.assets")
constants = importlib.import_module("cq.src.ui.constants")
xp = importlib.import_module("cq.src.xp")
ui_prestige = importlib.import_module("cq.src.ui.prestige")

assets.addon_dir = lambda: str(ROOT)
assets._addon_dir_cache = str(ROOT)

FAILS = []
STATE = {}
# A copy, as the real load returns: rebuild() clears the dict it was handed before refilling it.
storage.load = lambda: copy.deepcopy(STATE)
storage.save = lambda d: (STATE.clear(), STATE.update(copy.deepcopy(d)))

DIALOGS = []
CONFIRM_PARENTS = []


def _capture(d):
    """Stands in for exec_dialog: show without blocking so the test can drive the window."""
    DIALOGS.append(d)
    d.show()
    settle()


def _confirm(parent, *a, **k):
    CONFIRM_PARENTS.append(parent)
    return QtWidgets.QMessageBox.StandardButton.Yes


ui_prestige.exec_dialog = _capture
ui_prestige.QMessageBox.question = staticmethod(_confirm)


def settle():
    """Run the zero-timers and deferred deletes a real event loop would."""
    for _ in range(5):
        QtCore.QCoreApplication.sendPostedEvents(None, QtCore.QEvent.Type.DeferredDelete.value)
        app.processEvents()


def check(label, ok, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'} {label}{': ' + detail if detail else ''}")
    if not ok:
        FAILS.append(label)


def label_ys(d):
    """Where each visible line sits, keyed by its text up to the first digit (counts change)."""
    out = {}
    for lbl in d.findChildren(QtWidgets.QLabel):
        if lbl.isVisible() and lbl.text():
            key = lbl.text().split("\n")[0].rstrip("0123456789").strip()[:24]
            out[key] = lbl.mapTo(d, QtCore.QPoint(0, 0)).y()
    return out


def button(d, prefix):
    return next(b for b in d.findChildren(QtWidgets.QPushButton) if b.text().startswith(prefix))


def ready_state(level: int) -> dict:
    s = storage._default_state()
    total = 0
    while xp.level_from_total_xp(total) < level:
        total += 500
    s.update(total_xp=total, prestige_count=2, prestige_points_total=6, prestige_points_spent=6)
    return s


base_font = app.font()
for pt in (10, 14):
    print(f"\nprestige window at {pt}pt")
    f = QtGui.QFont(base_font)
    f.setPointSize(pt)
    app.setFont(f)
    STATE.clear()
    STATE.update(ready_state(62))
    CONFIRM_PARENTS.clear()
    # Opened over a window, as from the CollectQuest window; a box parented to that one would steal
    # the focus back from this window.
    owner = QtWidgets.QDialog()
    ui_prestige.show_prestige_dialog(owner, lambda: None)
    d = DIALOGS[-1]
    close = button(d, "Close")
    want = max(close.sizeHint().width(), constants._DIALOG_BUTTON_MIN_WIDTH)
    check("Close has the CollectQuest window's width", close.width() == want, f"{close.width()} vs {want}")
    button(d, "Prestige now").click()
    settle()
    check("confirm box is parented to the prestige window", CONFIRM_PARENTS == [d])
    check("window shrinks after prestiging", d.height() == d.sizeHint().height(),
          f"height {d.height()}, needs {d.sizeHint().height()}")

    before = label_ys(d)
    # What KWin does when the confirm box hands focus back: restore the pre-refit height.
    old_height = d.height() + 66
    d.resize(d.width(), old_height)
    settle()
    taller = label_ys(d)
    moved = {k: (before[k], taller[k]) for k in before if k in taller and before[k] != taller[k]}
    check("spare height leaves the lines in place", not moved, str(moved))
    QtWidgets.QApplication.sendEvent(d, QtCore.QEvent(QtCore.QEvent.Type.WindowActivate))
    settle()
    check("reactivation refits the window", d.height() == d.sizeHint().height(),
          f"height {d.height()}, needs {d.sizeHint().height()}")

    after_prestige = label_ys(d)
    button(d, "Buy").click()
    settle()
    after_buy = label_ys(d)
    moved = {k: (after_prestige[k], after_buy[k]) for k in after_prestige
             if k in after_buy and after_prestige[k] != after_buy[k]}
    check("buying moves nothing", not moved, str(moved))

    # Only the first activation after a prestige refits; a dragged-taller window stays put later.
    d.resize(d.width(), d.height() + 50)
    settle()
    stretched = d.height()
    QtWidgets.QApplication.sendEvent(d, QtCore.QEvent(QtCore.QEvent.Type.WindowActivate))
    settle()
    check("later activations leave the size alone", d.height() == stretched)
    d.close()
    owner.close()

    print(f"\nBuy buttons at {pt}pt")
    STATE.clear()
    STATE.update(ready_state(1))
    STATE.update(prestige_points_total=20, prestige_points_spent=0, prestige_upgrades={"xp_percent": 9})
    ui_prestige.show_prestige_dialog(None, lambda: None)
    d = DIALOGS[-1]
    buys = [b for b in d.findChildren(QtWidgets.QPushButton) if b.text().startswith("Buy")]
    check("a two-digit cost is on offer", any("10 pt" in b.text() for b in buys))
    check("all Buy buttons share one width", len({b.width() for b in buys}) == 1,
          str(sorted({b.width() for b in buys})))
    texts = [l.text() for l in d.findChildren(QtWidgets.QLabel)]
    check("unbought Refinement names the feature, not the band",
          "Next lvl: Refine items and earn shards" in texts and not any("levels 1–30" in t for t in texts))
    d.close()
    STATE.update(prestige_upgrades={"xp_percent": 9, "refinement": 1})
    ui_prestige.show_prestige_dialog(None, lambda: None)
    d = DIALOGS[-1]
    texts = [l.text() for l in d.findChildren(QtWidgets.QLabel)]
    check("bought Refinement shows the next band", "Next lvl: Refine items of levels 31–60" in texts)
    d.close()
    STATE.update(prestige_upgrades={"refinement": 5})
    ui_prestige.show_prestige_dialog(None, lambda: None)
    d = DIALOGS[-1]
    texts = [l.text() for l in d.findChildren(QtWidgets.QLabel)]
    check("maxed Refinement reads All item levels", "All item levels" in texts and "Maxed" in texts)
    d.close()

    print(f"\nKey unlocks at {pt}pt")
    STATE.clear()
    STATE.update(ready_state(62))
    STATE.update(prestige_points_total=11, prestige_points_spent=0)
    ui_prestige.show_prestige_dialog(None, lambda: None)
    d = DIALOGS[-1]
    unlock_btn = button(d, "Buy (5 pt)")
    locked = [l for l in d.findChildren(QtWidgets.QLabel) if l.text() == "Locked"]
    check("Silver key reads Locked until Bronze is bought",
          len(locked) == 1 and "Bronze key" in (locked[0].property("cq_hover_tip") or ""))
    silver_title = next(l for l in d.findChildren(QtWidgets.QLabel) if l.text().strip() == "Silver key")
    check("locked row is greyed", "#888" in locked[0].styleSheet() and "#888" in silver_title.styleSheet())
    before = label_ys(d)
    unlock_btn.click()
    settle()
    unlocked = [l for l in d.findChildren(QtWidgets.QLabel) if l.text() == "Unlocked"]
    check("bought unlock reads Unlocked", len(unlocked) == 1)
    # Read after the click: the Silver key's two-digit Buy now on offer may widen the column.
    upgrade_width = button(d, "Buy (1 pt)").width()
    check("Unlocked keeps the Buy column's width",
          bool(unlocked) and unlocked[0].width() == upgrade_width,
          f"{unlocked[0].width() if unlocked else None} vs {upgrade_width}")
    after = label_ys(d)
    moved = {k: (before[k], after[k]) for k in before if k in after and before[k] != after[k]}
    check("buying the unlock moves nothing", not moved, str(moved))
    check("points spent and Bronze key granted at once",
          STATE["prestige_points_spent"] == 5 and "key_bronze" in STATE["owned_collectibles"])
    silver_btn = button(d, "Buy (10 pt)")
    silver_title = next(l for l in d.findChildren(QtWidgets.QLabel) if l.text().strip() == "Silver key")
    check("Silver key row loses its grey once Bronze is bought", not silver_title.styleSheet())
    check("Silver key offered once Bronze is bought, but unaffordable", not silver_btn.isEnabled())
    button(d, "Prestige now").click()
    settle()
    check("next run starts with the Bronze key",
          STATE["level"] == 1 and STATE["owned_collectibles"] == ["key_bronze"]
          and STATE["prestige_unlocks"] == ["bronze_key"])
    check("unlock is still Unlocked after prestiging",
          any(l.text() == "Unlocked" for l in d.findChildren(QtWidgets.QLabel)))
    STATE.update(prestige_points_total=STATE["prestige_points_spent"] + 10)
    d.close()
    ui_prestige.show_prestige_dialog(None, lambda: None)
    d = DIALOGS[-1]
    button(d, "Buy (10 pt)").click()
    settle()
    check("Silver key granted at once",
          STATE["owned_collectibles"] == ["key_bronze", "key_silver"]
          and STATE["prestige_unlocks"] == ["bronze_key", "silver_key"])
    check("both unlocks read Unlocked",
          sum(l.text() == "Unlocked" for l in d.findChildren(QtWidgets.QLabel)) == 2)
    d.close()

prestige_mod = importlib.import_module("cq.src.prestige")
s = storage._default_state()
s.update(prestige_points_total=20)
check("Silver key can't be bought before Bronze",
      not prestige_mod.buy_unlock(s, "silver_key") and s["prestige_points_spent"] == 0)
s = {"prestige_unlocks": ["silver_key"], "owned_collectibles": None}
prestige_mod.grant_unlock_items(s)
check("a save without the Bronze unlock gets no Silver key, and a None collection is survived",
      s["owned_collectibles"] == [])

print("\nSections")
STATE.clear()
STATE.update(ready_state(1))
ui_prestige.show_prestige_dialog(None, lambda: None)
d = DIALOGS[-1]


def box_of(text):
    """The bordered section a label sits in, found by the start of its text."""
    lbl = next(l for l in d.findChildren(QtWidgets.QLabel) if l.text().startswith(text))
    w = lbl.parentWidget()
    while w is not None and w.objectName() != "cqBox":
        w = w.parentWidget()
    return w


boxes = [f for f in d.findChildren(QtWidgets.QFrame) if f.objectName() == "cqBox"]
stats_box, boosts_box, gem_box = box_of("XP bonus"), box_of("Starting gold"), box_of("3 of each gem")
check("three bordered sections", len(boxes) == 3, str(len(boxes)))
check("Starting gold is listed once, under Boosts & unlocks",
      sum(l.text().startswith("Starting gold") for l in d.findChildren(QtWidgets.QLabel)) == 1
      and boosts_box is box_of("Boosts & unlocks"))
check("stat upgrades sit left of Boosts & unlocks, tops level",
      stats_box is box_of("Stat upgrades") is box_of("Dungeon exploration")
      and stats_box.x() < boosts_box.x() and stats_box.y() == boosts_box.y())
check("the gem trade sits under Boosts & unlocks", gem_box.x() == boosts_box.x()
      and gem_box.y() > boosts_box.y() + boosts_box.height())
check("both columns share one width", len({b.width() for b in boxes}) == 1,
      str([b.width() for b in boxes]))
check("the columns end level", stats_box.y() + stats_box.height() == gem_box.y() + gem_box.height())
gem_heights = {l.pixmap().height() for l in gem_box.findChildren(QtWidgets.QLabel)
               if not l.pixmap().isNull()}
check("gem icons drawn smaller than the shop's", gem_heights == {constants._PRESTIGE_GEM_ICON_PX},
      str(gem_heights))
texts = [l.text() for l in d.findChildren(QtWidgets.QLabel)]
check("an upgrade's level is a gray note after its name",
      any(t.startswith("XP bonus <span") and "(Lvl&nbsp;0&nbsp;·&nbsp;0%)" in t for t in texts))
check("an upgrade's effect is marked as what each level adds",
      "Per lvl: +30% XP" in texts and "Per lvl: +100 gold from the start" in texts)
# The CollectQuest window's padding: the dialog's own margins, then the shared inner padding.
def margins(lay):
    m = lay.contentsMargins()
    return (m.left(), m.top(), m.right(), m.bottom())
outer_m, inner_m = margins(d.layout()), margins(d.layout().itemAt(0).widget().layout())
check("padded like the CollectQuest window",
      outer_m[0] > 0 and inner_m == constants._DIALOG_CONTENT_MARGINS, f"{outer_m} + {inner_m}")
d.close()

print("\nPoints")
STATE.clear()
STATE.update(ready_state(62))
STATE.update(owned_collectibles=["tome_begin", "tome_ascent"], pending_prestige_points_from_gems=1)
ui_prestige.show_prestige_dialog(None, lambda: None)
d = DIALOGS[-1]
texts = [l.text() for l in d.findChildren(QtWidgets.QLabel)]
check("one summary line, only the numbers bold",
      "Prestiging now (level 62) will grant <b>6 prestige points</b>. "
      "Next prestige point in <b>8 levels</b>." in texts)
check("sources on one line", "Sources: 3 from level, 2 from items, 1 from gem trade" in texts)
d.close()
STATE.clear()
STATE.update(ready_state(45))
ui_prestige.show_prestige_dialog(None, lambda: None)
d = DIALOGS[-1]
texts = [l.text() for l in d.findChildren(QtWidgets.QLabel)]
check("below the prestige level, only the next point",
      "Next prestige point in <b>5 levels</b>." in texts
      and not any(t.startswith(("Prestiging now", "Sources")) for t in texts))
d.close()

print("\nNarrowing")
STATE.clear()
STATE.update(ready_state(62))
STATE.update(prestige_points_total=20, prestige_points_spent=0)
ui_prestige.show_prestige_dialog(None, lambda: None)
d = DIALOGS[-1]
natural = d.minimumSizeHint().width()
check("opens wide enough for its content", d.width() >= natural, f"{d.width()} vs {natural}")
d.resize(constants._PRESTIGE_DIALOG_MIN_WIDTH, d.height())
settle()
check("can be dragged narrower than its content",
      d.width() == constants._PRESTIGE_DIALOG_MIN_WIDTH < natural, f"{d.width()} vs {natural}")
left, right = sorted((f for f in d.findChildren(QtWidgets.QFrame) if f.objectName() == "cqBox"
                      and f.y() == min(b.y() for b in d.findChildren(QtWidgets.QFrame)
                                       if b.objectName() == "cqBox")), key=lambda f: f.x())
check("narrowed, the columns shrink rather than overlap", left.x() + left.width() <= right.x(),
      f"left ends at {left.x() + left.width()}, right starts at {right.x()}")
button(d, "Buy").click()
settle()
check("buying keeps the narrowed width", d.width() == constants._PRESTIGE_DIALOG_MIN_WIDTH,
      str(d.width()))
check("buying keeps it narrowable", d.minimumWidth() == constants._PRESTIGE_DIALOG_MIN_WIDTH,
      str(d.minimumWidth()))
d.close()

print("\nShortening")
ui_prestige.show_prestige_dialog(None, lambda: None)
d = DIALOGS[-1]
natural = d.height()
texts = [l.text() for l in d.findChildren(QtWidgets.QLabel)]
check("header reads the title over the count and the points",
      [t for t in texts if t][:3] == ["Prestige", "Prestiged times: 2", "Available points: 19"])


def in_view(b):
    """Whole and inside the window, not just existing behind the cut-off."""
    top = b.mapTo(d, QtCore.QPoint(0, 0))
    return (b.isVisible() and top.y() >= 0 and top.y() + b.height() <= d.height()
            and top.x() >= 0 and top.x() + b.width() <= d.width())


short = d.minimumSizeHint().height()
check("can be dragged far shorter than its content", short < natural // 3, f"{short} vs {natural}")
for h in (natural // 2, short):
    d.resize(d.width(), h)
    settle()
    check(f"Prestige now and Close stay in view at {d.height()}px",
          in_view(button(d, "Prestige now")) and in_view(button(d, "Close")))
button(d, "Buy").click()
settle()
check("buying keeps the shortened height", d.height() == short, str(d.height()))
check("the buttons are still in view after buying",
      in_view(button(d, "Prestige now")) and in_view(button(d, "Close")))
d.close()

print("\nGrowing")
shop_mod = importlib.import_module("cq.src.shop")
STATE.clear()
STATE.update(ready_state(62))
STATE.update(gems={c: 9 for c, _ in shop_mod.GEM_COLORS})
ui_prestige.show_prestige_dialog(None, lambda: None)
d = DIALOGS[-1]
clip = d.findChild(ui_prestige._BottomClip)
before = d.height()
button(d, "Trade").click()
settle()
check("a trade's new Sources line grows the window", d.height() > before and clip.shows_all(),
      f"{before} -> {d.height()}")
d.resize(d.width(), d.height() // 2)
settle()
short = d.height()
button(d, "Trade").click()
settle()
check("a shortened window stays short when a line is added", d.height() == short,
      f"{short} -> {d.height()}")
d.close()

print("\nSteady width")
for pt in (10, 14):
    f = QtGui.QFont(base_font)
    f.setPointSize(pt)
    app.setFont(f)
    widths = {}
    for pending in (0, 1, 9, 10):
        STATE.clear()
        STATE.update(ready_state(62))
        STATE.update(pending_prestige_points_from_gems=pending)
        ui_prestige.show_prestige_dialog(None, lambda: None)
        d = DIALOGS[-1]
        widths[pending] = d.width()
        d.close()
    check(f"pending gem points never widen the window at {pt}pt", len(set(widths.values())) == 1,
          str(widths))

STATE.clear()
STATE.update(ready_state(62))
STATE.update(pending_prestige_points_from_gems=2)
ui_prestige.show_prestige_dialog(None, lambda: None)
d = DIALOGS[-1]
d.resize(d.width() * 2 // 3, d.height())
settle()
pending_lbl = next(l for l in d.findChildren(QtWidgets.QLabel) if "pending)" in l.text())
check("a narrowed window still shows the pending gem points",
      pending_lbl.width() >= pending_lbl.sizeHint().width(),
      f"{pending_lbl.width()} of {pending_lbl.sizeHint().width()}")
d.close()

print("\nSmall screen")
real_room = ui_prestige._screen_room
asked = []
ui_prestige._screen_room = lambda w: (asked.append(w), (500, 400))[1]
owner = QtWidgets.QDialog()
STATE.clear()
STATE.update(ready_state(62))
ui_prestige.show_prestige_dialog(owner, lambda: None)
d = DIALOGS[-1]
ui_prestige._screen_room = real_room
check("sized by the parent's screen", asked[:1] == [owner])
check("opens no bigger than the screen", d.width() <= 500 and d.height() <= 400, str(d.size()))
check("Prestige now and Close in view on a small screen",
      in_view(button(d, "Prestige now")) and in_view(button(d, "Close")))
d.close()
owner.close()

print("\nDungeon warning")
dungeon_mod = importlib.import_module("cq.src.dungeon")
for picked, want in (([], "(2 branching pathways taken)"),
                     (["mushroom"], "taken and one unique item found)"),
                     (["mushroom", "slingshot_ii"], "taken and 2 unique items found)")):
    run = dungeon_mod._new_dungeon()
    run.update(branchings_done=2, picked=[{"took": {"kind": "unique", "item": i}} for i in picked])
    STATE.clear()
    STATE.update(dungeon=run)
    text = ui_prestige._dungeon_warning()
    check(f"{len(picked)} found reads {want!r}", want in text, text.strip())

print()
if FAILS:
    print(f"{len(FAILS)} FAILED: " + ", ".join(dict.fromkeys(FAILS)))
    sys.exit(1)
print("all prestige UI checks passed")
