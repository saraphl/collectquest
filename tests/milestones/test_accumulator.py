"""
Pin the streak accumulator's day arithmetic: the ramp, the cap-raise carry, and old saves.
Run after touching _charge_for_cap, _carry_cap_raise or the Magnet rates. Exit 1 = a case changed.

    python3 tests/milestones/test_accumulator.py
"""
import importlib
import pathlib
import sys
import types

ROOT = pathlib.Path(__file__).resolve().parents[2]
DAY = 86400

sys.path.insert(0, str(ROOT.parent))
for name in ("aqt", "aqt.qt", "anki", "anki.collection"):
    mod = types.ModuleType(name)
    mod.__getattr__ = lambda n: types.SimpleNamespace()
    sys.modules.setdefault(name, mod)
sys.modules["aqt"].mw = None
pkg = types.ModuleType("cq")
pkg.__path__ = [str(ROOT)]
sys.modules["cq"] = pkg
m = importlib.import_module("cq.src.milestones")

today = [1000 * DAY]
streak = [1]
m._today_epoch = lambda col=None: today[0] if col is not None else 0
m.streak.get_display_streak_days = lambda data, t: streak[0]
m.streak.today_str = lambda col=None: "2026-01-01"

# Milestone #1 grants the +5% cap, #5 raises it to +10%. `active` is 1-based, so the track is one
# past the milestone that has been earned.
CAP_5, CAP_10 = 2, 6

failures = []


def check(case, got, want):
    ok = got == want
    print(f"  {'ok  ' if ok else 'FAIL'} {case:<46} {got!r}" + ("" if ok else f"  want {want!r}"))
    if not ok:
        failures.append(case)


def new_game(streak_days, active=CAP_5):
    """A fresh save on its first refresh, mid-streak."""
    today[0] += 500 * DAY
    streak[0] = streak_days
    data = {}
    ms = m.get_state(data)
    ms["started"] = "y"
    ms["active"] = active
    m.refresh_accumulator(data, object())
    return data


def next_day(data, streak_days=None):
    today[0] += DAY
    streak[0] = streak[0] + 1 if streak_days is None else streak_days
    m.refresh_accumulator(data, object())
    return m.accumulator_percent(data)


def raise_cap(data, active=CAP_10):
    m.get_state(data)["active"] = active
    m.refresh_accumulator(data, object())
    return m.accumulator_percent(data)


print("the ramp")
d = new_game(60)
check("days 1-7 at cap 5, unlocked mid-streak",
      [m.accumulator_percent(d)] + [next_day(d) for _ in range(6)], [1, 2, 3, 4, 5, 5, 5])
d = new_game(3)
check("streak shorter than the ramp bounds it", [m.accumulator_percent(d), next_day(d)], [1, 2])
d = new_game(60)
for _ in range(6):
    next_day(d)
check("a break drops it to one day's worth", next_day(d, streak_days=1), 1)

print("\nthe carry")
d = new_game(60)
for _ in range(4):
    next_day(d)                       # the 5th charge lands today
check("raised the day the charge filled up", [m.accumulator_percent(d), raise_cap(d), next_day(d)],
      [5, 5, 6])
d = new_game(60)
for _ in range(5):
    next_day(d)                       # filled yesterday, so today was spent earning nothing
check("raised a day after it filled up", [m.accumulator_percent(d), raise_cap(d), next_day(d)],
      [5, 6, 7])
d = new_game(60)
for _ in range(2):
    next_day(d)
check("raised while still climbing", [m.accumulator_percent(d), raise_cap(d), next_day(d)],
      [3, 3, 4])
d = new_game(3)
check("raised while the streak is short", [m.accumulator_percent(d), raise_cap(d), next_day(d)],
      [1, 1, 2])
d = new_game(60)
for _ in range(4):
    next_day(d)
raise_cap(d)
check("a break after a raise still empties it", next_day(d, streak_days=1), 1)
d = new_game(60)
for _ in range(5):
    next_day(d)
raise_cap(d)
check("repeated refreshes on the raise day",
      [m.refresh_accumulator(d, object()) for _ in range(3)], [6, 6, 6])

d = new_game(60, active=CAP_10)
for _ in range(12):
    next_day(d)
check("a lowered cap, raised back, ramps again",
      [raise_cap(d, active=CAP_5), next_day(d), raise_cap(d), next_day(d)], [5, 5, 6, 7])

print("\na save from before the carry existed")
today[0] += 500 * DAY
streak[0] = 40
d = {}
ms = m.get_state(d)
ms["started"] = "y"
ms["active"] = CAP_5
ms["accumulator_since_epoch"] = today[0] - 3 * DAY     # mid-ramp under the old formula
for key in ("accumulator_base_percent", "accumulator_cap_seen"):
    ms.pop(key, None)
m.refresh_accumulator(d, object())
check("mid-ramp save keeps the old build's figure", m.accumulator_percent(d), 4)
ms["accumulator_since_epoch"] = today[0] - 60 * DAY    # long full
ms["accumulator_cap_seen"] = 0
m.refresh_accumulator(d, object())
check("full save arrives full, not re-ramping", m.accumulator_percent(d), 5)
check("and the first later raise carries it", [raise_cap(d), next_day(d)], [6, 7])

print("\nmagnet stages")
d = {}
m.get_state(d).update(started="y", active=m.TRACK_LENGTH + 1)
stages = []
for done in range(len(m.MAGNET_STAGES) + 1):
    m.get_state(d)["magnet_stage"] = done
    stages.append((m.accumulator_rate_percent_per_day(d), m.accumulator_boosts_gold(d)))
check("rate and gold by stages finished", stages,
      [(1.0, False), (1.5, False), (1.5, True), (2.0, True), (2.5, True)])
check("magnets per stage keep their order", [s["magnets"] for s in m.MAGNET_STAGES], [3, 5, 10, 15])
d = {}
m.get_state(d).update(started="y", active=9, magnet_stage=1)
check("#8 done: the gold stage isn't open yet", m.magnet_upgrade_in_progress(d), None)
m.get_state(d)["active"] = 10
check("#9 opens it", m.magnet_upgrade_in_progress(d), m.MAGNET_STAGES[1])
check("caps the track grants", [m.accumulator_cap_percent({"milestones": {"active": a}})
                                for a in (2, 6, 10, 13, 15)], [5, 10, 10, 15, 20])

print("\ndays to full")
d = {}
m.get_state(d).update(started="y", active=6, magnet_stage=1)   # ×1.1 cap, 1.5%/day
days = []
for charge in (10, 9, 8.5, 7, 0.5):
    m.get_state(d)["accumulator_percent"] = charge
    days.append(m.accumulator_days_to_full(d))
check("rounded up to whole days", days, [0, 1, 1, 2, 7])
m.get_state(d)["accumulator_percent"] = 10 - 1e-7
check("a hair under the cap counts as full", m.accumulator_days_to_full(d), 0)
check("multiplier labels", [m.multiplier_label(p) for p in (5, 20, 7.5, 0)],
      ["\u00d71.05", "\u00d71.2", "\u00d71.075", "\u00d71"])

print("\nthe charging note")
def charging(charge, streak_days, end_offset, since_days_ago=100):
    """×1.1 cap at 1.5%/day, streak ending `end_offset` days before today."""
    d = {"current_streak_end_date": today[0] - end_offset * DAY}
    m.get_state(d).update(started="y", active=6, magnet_stage=1, accumulator_base_percent=0,
                          accumulator_since_epoch=today[0] - since_days_ago * DAY,
                          accumulator_percent=charge)
    streak[0] = streak_days
    return m.accumulator_note(d, object())
check("reviewed today", [charging(9, 6, 0), charging(7.5, 5, 0), charging(4.5, 3, 0)],
      ["full tomorrow", "full in 2 days", "full in 4 days"])
check("not yet today: today's reviews count",
      [charging(9, 6, 1), charging(7.5, 5, 1), charging(4.5, 3, 1)],
      ["full after today's reviews", "full tomorrow", "full in 3 days"])
check("ramp-bound charge doesn't wait on today", charging(1.5, 30, 1, since_days_ago=0), "full in 6 days")
check("a broken streak doesn't count today", charging(9, 6, 2), "full tomorrow")
check("full", charging(10, 7, 1), "fully charged")
check("without a collection", m.accumulator_note({"current_streak_end_date": 1, "milestones": {
    "active": 6, "magnet_stage": 1, "accumulator_percent": 9}}), "full tomorrow")
check("stage messages", [m.stage_completed_message(s) for s in m.MAGNET_STAGES[:2]],
      ["Accumulator now charges faster!", "Accumulator now boosts gold as well as XP!"])

print("\nhand-edited and clock-skewed saves")
d = new_game(60)
m.get_state(d)["accumulator_base_percent"] = "not a number"
check("a bad stored value does not raise", m.refresh_accumulator(d, object()), 1)
d = new_game(60)
for _ in range(4):
    next_day(d)
m.get_state(d)["accumulator_since_epoch"] = today[0] + 30 * DAY   # clock ran ahead, then corrected
check("a stamp left in the future recovers", m.refresh_accumulator(d, object()), 1)

print(f"\n{len(failures)} failing case(s)")
sys.exit(1 if failures else 0)
