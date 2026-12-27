"""
Build the milestones window with PyQt6 standing in for aqt.qt on an offscreen display and check how
its pages slide, which buttons each one shows, that the window keeps its size between them, that only
granted rewards are in full color and that the buttons match and pass the highlight on.
Exit 1 = a check failed.

    python3 tests/milestones/test_milestones_ui.py
"""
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
assets = importlib.import_module("cq.src.ui.assets")
constants = importlib.import_module("cq.src.ui.constants")
milestones = importlib.import_module("cq.src.milestones")
ui_milestones = importlib.import_module("cq.src.ui.milestones")

assets.addon_dir = lambda: str(ROOT)
assets._addon_dir_cache = str(ROOT)

FAILS = []
STATE = {}
storage.load = lambda: STATE
storage.save = lambda d: STATE.update(d)

DIALOGS = []


def _capture(d):
    """Stands in for exec_dialog: show without blocking so the test can read the window."""
    DIALOGS.append(d)
    d.show()
    for _ in range(5):
        app.processEvents()


ui_milestones.exec_dialog = _capture


def check(label, ok, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'} {label}{': ' + detail if detail else ''}")
    if not ok:
        FAILS.append(label)


def ranges(active, total):
    return [ui_milestones._page_range(p, active, total) for p in ui_milestones._pages(active, total)]


print("pages")
check("#15 of 18", ranges(15, 18) == [(1, 10), (2, 11), (12, 18)], str(ranges(15, 18)))
check("#13 of 18", ranges(13, 18) == [(1, 10), (10, 16), (12, 18)], str(ranges(13, 18)))
check("#11 of 18: no room for the card at the end", ranges(11, 18)[-1] == (12, 18), str(ranges(11, 18)))
check("a finished track opens on its newest rows",
      ui_milestones._page_range(0, 19, 18) == (9, 18), str(ranges(19, 18)))
bad = []
for total in range(ui_milestones._PAGE_ROWS + 1, 64):
    for active in range(1, total + 2):
        pages = ui_milestones._pages(active, total)
        got = ranges(active, total)
        seen = {i for a, b in got for i in range(a, b + 1)}
        opening = got[pages.index(0)]
        rows = [b - a + 1 + (ui_milestones._CARD_ROWS - 1) * (a <= active <= b) for a, b in got]
        # Short only where the card was left out, and then by less than the card.
        short = [n for n, (a, b) in zip(rows, got)
                 if n != ui_milestones._PAGE_ROWS and not (n > ui_milestones._PAGE_ROWS - ui_milestones._CARD_ROWS and active in (a - 1, b + 1))]
        if (seen != set(range(1, total + 1)) or short or max(rows) > ui_milestones._PAGE_ROWS
                or len(set(got)) != len(got)
                or (active <= total and not opening[0] <= active <= opening[1])):
            bad.append((active, total, got))
check("every milestone is reachable and pages are full, or short only of the card", not bad, str(bad[:2]))


def button(d, text):
    return next(b for b in d.findChildren(QtWidgets.QPushButton) if text in b.text())


def shown(d):
    return [t for t in ("Show previous", "Show next", "Back to current") if button(d, t).isVisible()]


def lit(d):
    return [b.text() for b in d.findChildren(QtWidgets.QPushButton) if b.isDefault()]


def click(d, text):
    button(d, text).click()
    for _ in range(5):
        app.processEvents()


def column_positions(d):
    """Where the columns start on the page being shown."""
    grid = d.findChild(QtWidgets.QStackedWidget).currentWidget().layout()
    return [grid.cellRect(0, c).x() for c in range(grid.columnCount())]


def reward_styles(d):
    """{milestone: whether its reward is muted} over every page's plain rows."""
    out = {}
    for grid in d.findChildren(QtWidgets.QGridLayout):
        for row in range(1, grid.rowCount()):
            num, reward = (grid.itemAtPosition(row, c) for c in
                           (ui_milestones._COL_NUMBER, ui_milestones._COL_REWARD))
            # The card spans the row, so both cells hold the same widget.
            if num and reward and num.widget() is not reward.widget():
                out[int(num.widget().text())] = "#888" in reward.widget().styleSheet()
    return out


ACTIVE = 3  # two granted, one in progress, the rest locked
base_font = app.font()
for pt in (10, 14):
    print(f"\nmilestones window at {pt}pt")
    f = QtGui.QFont(base_font)
    f.setPointSize(pt)
    app.setFont(f)
    STATE.clear()
    STATE.update(storage._default_state())
    STATE.update(total_xp=100_000, milestones={"started": True, "active": ACTIVE})
    ui_milestones.show_milestones_dialog(None)
    d = DIALOGS[-1]

    muted = reward_styles(d)
    check("every milestone but the card's has a row",
          sorted(muted) == [i for i in range(1, milestones.TRACK_LENGTH + 1) if i != ACTIVE])
    card = [l for l in d.findChildren(QtWidgets.QLabel) if l.text().startswith("Reward: ")]
    check("granted rewards are in full color", not any(muted[i] for i in range(1, ACTIVE)))
    check("the reward in progress is muted", [("#888" in l.styleSheet()) for l in card] == [True])
    check("locked rewards are muted",
          all(muted[i] for i in range(ACTIVE + 1, milestones.TRACK_LENGTH + 1)))

    buttons = [button(d, t) for t in ("Show previous", "Show next", "Back to current", "Close")]
    widths = {b.width() for b in buttons}
    check("the buttons share a width", len(widths) == 1 and widths.pop() >= constants._DIALOG_BUTTON_MIN_WIDTH,
          str([b.width() for b in buttons]))
    check("and a height", len({b.sizeHint().height() for b in buttons}) == 1)
    check("Close is lit at first", lit(d) == ["Close"], str(lit(d)))

    size, columns = d.size(), [column_positions(d)]
    check("opens on the card, with nothing earlier to show",
          shown(d) == ["Show next"] and len(d.findChildren(QtWidgets.QProgressBar)) == 1, str(shown(d)))
    click(d, "Show next")
    check("the next page adds both ways back",
          shown(d) == ["Show previous", "Show next", "Back to current"], str(shown(d)))
    check("the pressed button is lit instead", lit(d) == [button(d, "Show next").text()], str(lit(d)))
    columns.append(column_positions(d))
    click(d, "Show next")
    columns.append(column_positions(d))
    check("the columns hold still, with and without checkmarks", all(c == columns[0] for c in columns), str(columns))
    check("nothing after the last page", shown(d) == ["Show previous", "Back to current"], str(shown(d)))
    check("the hidden button doesn't hand its focus on", not button(d, "Show previous").hasFocus())
    check("the window kept its size", d.size() == size, f"{size} vs {d.size()}")
    click(d, "Back to current")
    check("back on the opening page", shown(d) == ["Show next"], str(shown(d)))
    d.close()

print("\nthe card on another page")
STATE["milestones"] = {"started": True, "active": 13, "active_progress": 8}
ui_milestones.show_milestones_dialog(None)
d = DIALOGS[-1]
columns = [column_positions(d)]
click(d, "Show previous")
columns.append(column_positions(d))
check("the columns hold still where every row is checked", columns[0] == columns[1], str(columns))
click(d, "Show next")
click(d, "Show next")
bars = [(b.value(), b.maximum()) for b in d.findChildren(QtWidgets.QProgressBar) if b.isVisible()]
check("#13 keeps its progress bar on the last page", bars == [(8, 10)], str(bars))
check("so there's nothing to go back to", shown(d) == ["Show previous"], str(shown(d)))
d.close()

print("\na finished track")
STATE["milestones"] = {"started": True, "active": milestones.TRACK_LENGTH + 1}
ui_milestones.show_milestones_dialog(None)
d = DIALOGS[-1]
check("opens at its end, without a card",
      shown(d) == ["Show previous"] and not d.findChildren(QtWidgets.QProgressBar), str(shown(d)))
check("says it's complete",
      any(l.text() == milestones.ALL_COMPLETE_LABEL for l in d.findChildren(QtWidgets.QLabel)))
click(d, "Show previous")
check("has no current milestone to go back to", shown(d) == ["Show next"], str(shown(d)))
d.close()

print()
if FAILS:
    print(f"{len(FAILS)} FAILED: " + ", ".join(dict.fromkeys(FAILS)))
    sys.exit(1)
print("all milestones UI checks passed")
