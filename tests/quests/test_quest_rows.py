"""
Open the CollectQuest window with Anki's own theme and check its quest and milestone rows: names
without targets, a long deck name shortened with the full one on hover, finished quests marked, bars
of one length, and nothing clipped at any font size. Exit 1 = a check failed.

    python3 tests/quests/test_quest_rows.py
    SHOTS=/some/dir python3 tests/quests/test_quest_rows.py   # also save each window as a PNG
"""
import copy
import html
import importlib
import os
import pathlib
import sys
import types

os.environ["QT_QPA_PLATFORM"] = "offscreen"
ROOT = pathlib.Path(__file__).resolve().parents[2]

try:
    import aqt
    from aqt.qt import QApplication, QCoreApplication, QEvent, QLabel, QProgressBar, QPushButton, QWidget
    from aqt.theme import Theme, WidgetStyle, theme_manager
except Exception as e:  # Anki isn't installed here: nothing to draw with.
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
docks = importlib.import_module("cq.src.ui.docks")
label_mod = importlib.import_module("cq.src.ui.deck_name_label")
milestones = importlib.import_module("cq.src.milestones")
progress = importlib.import_module("cq.src.ui.progress")
quests = importlib.import_module("cq.src.quests")
review_rewards = importlib.import_module("cq.src.review_rewards")

assets.addon_dir = lambda: str(ROOT)
assets._addon_dir_cache = str(ROOT)
STATE, OPENED, FAILS = {}, [], []
REROLL, BONUS = [True], [(62, 211)]
storage.load = lambda: copy.deepcopy(STATE)
storage.save = lambda d: None
milestones.quest_reroll_available = lambda data, col=None: REROLL[0]
quests.reroll_block_reason = lambda *a: None
quests.excluded_today = lambda *a: frozenset()
progress.due_baseline.remaining_today = lambda *a: None
review_rewards.cleared_bonus_display = lambda data, col=None: BONUS[0]
SHOTS = pathlib.Path(os.environ["SHOTS"]) if os.environ.get("SHOTS") else None


def _show(dialog):
    dialog.show()
    for _ in range(6):
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
        app.processEvents()
    OPENED.append(dialog)
    if SHOTS:
        SHOTS.mkdir(parents=True, exist_ok=True)
        dialog.grab().save(str(SHOTS / f"{len(OPENED):02d}.png"))


docks.exec_dialog = _show


def check(label, got, want=True):
    ok = got == want
    print(f"  {'ok  ' if ok else 'FAIL'} {label}" + ("" if ok else f": got {got!r}, want {want!r}"))
    if not ok:
        FAILS.append(label)


def quest(kind, prog, tgt, **extra):
    return {"id": kind, "label": f"stored {tgt}", "progress": prog, "target": tgt, "reward_xp": 60,
            "reward_gold": 18, "reward_gem": True, "reward_gem_color": "blue",
            "reward_gem_colors": ["blue"], "gem_pct": 20, **extra}


def deck_quest(name, prog=31, tgt=84):
    return quest(quests.QUEST_KIND_DECK_REVIEWS, prog, tgt, deck_name=name)


def any_deck(prog=0, tgt=96):
    return quest(quests.QUEST_KIND_TOTAL_REVIEWS, prog, tgt)


def window(*daily):
    STATE.clear()
    STATE.update(storage._default_state())
    STATE.update(daily_quests=list(daily), prestige_count=1, total_xp=5000)
    milestones.get_state(STATE).update(started="y", active=6, active_progress=2)
    docks.show_progress_dialog(None, lambda: None)
    return OPENED[-1]


def panel_text(*daily):
    window(*daily).close()
    root = progress.build_progress_content_widget(QWidget(), lambda: None, for_panel=True)
    return [lbl.text() for lbl in root.findChildren(QLabel)], root


def texts(d):
    return [lbl.text() for lbl in d.findChildren(QLabel)]


def deck_label(d):
    return d.findChildren(label_mod.DeckNameLabel)[0]


def slim_bars(d):
    return [b for b in d.findChildren(QProgressBar) if b.height() == constants._SLIM_BAR_HEIGHT]


def tip(widget):
    return widget.property("cq_hover_tip") or ""


print("names leave the target to the count")
d = window(any_deck(), deck_quest("Core + VN mining"))
check("any deck", "Review cards from any deck" in texts(d))
check("one deck", deck_label(d).text(), 'Review "Core + VN mining"')
check("counts beside the bars", [t for t in texts(d) if t in ("0/96", "31/84", "62/211")],
      ["0/96", "31/84", "62/211"])
check("a name that fits has no tip", tip(deck_label(d)), "")
check("opens at its set width", d.width(), constants._POPUP_PROGRESS_DIALOG_OPEN_WIDTH)
d = window(quest(quests.QUEST_KIND_CORRECT_REVIEWS, 1, 50), quest(quests.QUEST_KIND_NEW_CARDS, 1, 5))
check("correct answers and new cards",
      [t for t in texts(d) if t in ("Get answers correct", "Study new cards")],
      ["Get answers correct", "Study new cards"])
check("messages keep the target", quests.quest_display_label(deck_quest("Core")),
      'Review 84 cards from "Core"')

print("\na name with no room is shortened, the full one on hover")
nested = "Japanese::Vocabulary::Core + VN mining"
d = window(any_deck(), deck_quest(nested))
check("parent decks go first", deck_label(d).text(), 'Review "…Core + VN mining"')
check("full name on hover", tip(deck_label(d)), nested)
d = window(any_deck(), deck_quest("Everything I ever wanted to learn about anything at all"))
check("then the end", deck_label(d).text().endswith('…"'))
check("one line, inside its width",
      deck_label(d).fontMetrics().horizontalAdvance(deck_label(d).text()) <= deck_label(d).width())
check("an absurd name keeps the width", window(deck_quest("x" * 5000)).width(),
      constants._POPUP_PROGRESS_DIALOG_OPEN_WIDTH)
check("markup in a name is shown as typed", deck_label(window(deck_quest("<b>A</b>"))).text(),
      'Review "<b>A</b>"')
check("nothing fits", label_mod.shorten_deck_name("A::Bcdefgh", lambda s: False), "…Bcde…")
check("a short leaf stays whole", label_mod.shorten_deck_name("Long parent::Ab", lambda s: False), "…Ab")

print("\nfinished quests")
d = window(any_deck(96), deck_quest("Core"))
rerolls = [b for b in d.findChildren(QPushButton) if b.text() == "⟳"]
check("a checkmark for the finished one", texts(d).count("✓"), 1)
check("the reroll only on the other", len(rerolls), 1)
green = [assets.done_color() in b.styleSheet() for b in slim_bars(d)]
check("only its bar is green", green, [True, False, False, False])
grayed = [lbl.text() for lbl in d.findChildren(QLabel) if lbl.styleSheet() == constants._DETAIL_MUTED]
check("only its name and count are gray", grayed, ["Review cards from any deck", "96/96"])
quest_bars = slim_bars(d)[:3]
check("quest bars are one length", len({(b.x(), b.width()) for b in quest_bars}), 1)
with_reroll = quest_bars[0].width()
REROLL[0] = False
check("and keep it once the reroll is spent",
      slim_bars(window(any_deck(96), deck_quest("Core")))[0].width(), with_reroll)
BONUS[0] = (211, 211)
check("everything done, bonus included",
      texts(window(any_deck(96), deck_quest("Core", 84))).count("✓"), 3)
BONUS[0] = None
check("no bonus row when nothing was due", any("Bonus" in t for t in texts(window(any_deck()))), False)
REROLL[0], BONUS[0] = True, (62, 211)

print("\nthe milestone row")
d = window(any_deck())
bars = slim_bars(d)
check("bar in the quests' column", len({(b.x(), b.width()) for b in bars}), 1)
counts = [lbl for lbl in d.findChildren(QLabel) if lbl.text() in ("0/96", "62/211", "2/5")]
check("count in the quests' column", (len(counts), len({c.geometry().right() for c in counts})), (3, 1))
for entry in {e["objective"]: e for e in milestones.LADDER}.values():
    name = milestones.objective_row_label(entry)
    check(f"no number in {name!r}", name != "" and not any(ch.isdigit() for ch in name))
active_progress = milestones.active_progress
for at in ((0, 0), (5, 5)):
    milestones.active_progress = lambda data, col=None: at
    check(f"never a checkmark, even at {at[0]}/{at[1]}", "✓" in texts(window(any_deck())), False)
milestones.active_progress = active_progress
milestones.craft_objective_blocked = lambda *a: True
check("blocked note", milestones.CRAFT_BLOCKED_NOTE in texts(window(any_deck())))

milestones.craft_objective_blocked = lambda *a: False
active_entry = milestones.active_entry
milestones.active_entry = lambda data: None
d = window(any_deck())
lines = {lbl.text().strip(): lbl for lbl in d.findChildren(QLabel)}
check("all complete, in the sections' small gray text",
      lines[milestones.ALL_COMPLETE_LABEL].styleSheet(), constants._MUTED_STAT_STYLE)
check("with no milestone bar left", len(slim_bars(d)), 2)
milestones.active_entry = active_entry
print("\nthe side panel keeps text rows that wrap")
rows, root = panel_text(any_deck(96), deck_quest(nested))
check("no quest bars", slim_bars(root), [])
check("a very long name loses its parents first",
      any('Review "…Core + VN mining": 31/84' in html.unescape(t) for t in rows))
check("and has the full one on hover", nested in [tip(lbl) for lbl in root.findChildren(QLabel)])
check("the milestone's new name there too", any("Complete the bonus quest: 2/5" in t for t in rows))
done_row = next(lbl for lbl in root.findChildren(QLabel) if "any deck: 96/96" in lbl.text())
check("finished in gray, after a green checkmark",
      (done_row.styleSheet(), f"color: {assets.done_color()};\">✓</span> Review" in done_row.text()),
      (constants._DETAIL_MUTED, True))



def clipped(d):
    return [lbl.text() for lbl in d.findChildren(QLabel)
            if lbl.isVisible() and lbl.text() and lbl.width() < lbl.minimumSizeHint().width()]


print("\nnothing is clipped at any font size, or when dragged as narrow as it goes")
for size in (8, 10, 12, 16):
    font = app.font()
    font.setPointSizeF(size)
    app.setFont(font)
    d = window(any_deck(96), deck_quest(nested))
    check(f"{size}pt ({d.width()}px wide)", clipped(d), [])
    d.resize(100, d.height())
    app.processEvents()
    check(f"{size}pt, narrowed to {d.width()}px", clipped(d), [])

sys.exit(1 if FAILS else 0)
