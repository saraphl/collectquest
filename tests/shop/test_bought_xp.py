"""
XP bought by trading gold or gems earns no level-up gold: a level pays for the share of its XP that wasn't bought,
whenever the trades land, and undoing the review that finished it can't bring the full pay back.
Exit 1 = a check failed.

    python3 tests/shop/test_bought_xp.py
"""
import importlib
import pathlib
import random
import sys
import types

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT.parent))
for name in ("aqt", "aqt.qt", "aqt.utils", "aqt.theme", "anki", "anki.collection"):
    mod = types.ModuleType(name)
    mod.__getattr__ = lambda n: types.SimpleNamespace()
    sys.modules.setdefault(name, mod)
sys.modules["aqt"].mw = None
pkg = types.ModuleType("cq")
pkg.__path__ = [str(ROOT)]
sys.modules["cq"] = pkg

storage = importlib.import_module("cq.src.storage")
shop = importlib.import_module("cq.src.shop")
xp = importlib.import_module("cq.src.xp")
rr = importlib.import_module("cq.src.review_rewards")

FAILS = []


def check(label, got, want):
    ok = got == want
    print(f"  {'ok  ' if ok else 'FAIL'} {label}: {got}" + ("" if ok else f" (want {want})"))
    if not ok:
        FAILS.append(label)


def at(level, progress=0, money=0, bought=0, owned=()):
    d = storage._default_state()
    d.update(total_xp=xp.xp_required_for_level(level) + progress, level=level, money=money,
             bought_xp=bought, owned_collectibles=list(owned))
    return d


def earn(d, amount):
    """XP from anything but the trades. Returns the level-up gold."""
    old = d["level"]
    d["total_xp"] += amount
    return rr.grant_level_up(d, old, d["owned_collectibles"])[0]


# Level 46 takes 1000 XP and pays 20 gold with no items, each one after it 20 XP more.
print("one level")
check("level 46 takes 1000 XP", xp.xp_for_this_level(46), 1000)
d = at(46, 200, money=250)  # 750 XP
shop.trade_gold_for_xp(d)
check("a trade that stays in the level pays nothing yet", (d["money"], d["level"], d["bought_xp"]), (0, 46, 750))
check("75% bought pays 25%", earn(d, 50), 5)
check("the next level starts clean", d["bought_xp"], 0)
check("and pays in full", earn(d, 1020), 20)

d = at(46, 200, money=300)  # 900 XP: 800 finish the level, 100 go into the next
shop.trade_gold_for_xp(d)
check("a trade finishing the level pays the 20% earned", (d["level"], d["money"]), (47, 4))
check("what's left over counts toward the next level", d["bought_xp"], 100)

print("many levels")
d = at(46, 500, money=5000)  # 15000 XP
shop.trade_gold_for_xp(d)
check("only the first level pays, for its earned half", (d["level"] > 55, d["money"]), (True, 10))
check("the level reached holds only bought XP", d["bought_xp"], xp.xp_progress_in_level(d["total_xp"])[1])
d = at(46)
check("levels crossed without trading all pay", earn(d, 1000 + 1020 + 1040), 60)

print("timing doesn't matter")
paid = set()
for when in (0, 100, 650, 900, 999, 1000, 1500):  # 300 of the two levels' 2020 XP is bought
    d = at(46)
    earn(d, when)
    earned = d["money"]
    d["money"] = 100
    shop.trade_gold_for_xp(d)
    earned += d["money"]
    d["money"] = 0
    earn(d, 2020 - 300 - when)
    paid.add(earned + d["money"])
check("300 bought XP cost 6 of two levels' 40 gold, whenever they're bought", paid, {34})
d = at(46, 0)
for _ in range(3):
    d["money"] = 100
    shop.trade_gold_for_xp(d)
    earn(d, 20)
check("trades in one level add up", (d["bought_xp"], earn(d, 40)), (900, 2))

print("the loop")
ALL = [c["id"] for c in shop.COLLECTIBLES]
d = at(130, 0, money=3000, owned=ALL)
d["item_quality"] = {cid: shop.QUALITY_SUPERIOR for cid in ALL}
d["prestige_upgrades"] = {"gold_percent": 9, "item_mastery": 20}
clicks = 0
while shop.trade_gold_for_xp(d) and clicks < 50:
    clicks += 1
check("the strongest collection can't trade its way up", (d["level"], clicks), (133, 1))

print("gems")
random.seed(1)
d = at(46, 500)
d["gems"] = {**shop.default_gems(), "blue": 10}  # 900 XP
shop.trade_gems_for_xp(d)
check("a level finished by trading gems pays for its earned half", (d["level"], d["money"], d["bought_xp"]),
      (47, 10, 400))
d = at(49, 0, money=1000)  # 3000 XP, into level 51
shop.trade_gold_for_xp(d)
check("a bought 50th level still gives its certain gem", (d["level"], sum(d["gems"].values()) >= 1), (51, True))
# Level-up gems are paid in full, so trading them must fall far short of buying the next level.
d = at(130, 0, owned=ALL)
d["item_quality"] = {cid: shop.QUALITY_SUPERIOR for cid in ALL}
d["prestige_upgrades"] = {"quest_reward": 10, "item_mastery": 20}
d["gems"] = {**shop.default_gems(), "blue": 300}  # 27000 XP, about 9 levels
rr.milestones.gem_reward_multiplier = lambda *a, **k: 2
clicks = 0
while shop.trade_gems_for_xp(d) and clicks < 50:
    clicks += 1
check("the strongest gem luck can't trade its way up", (d["level"] <= 142, clicks < 10), (True, True))
check("and all of it paid no gold", d["money"], 0)

print("undo")


def undo(d, delta, gold, leveled_from=None):
    before = d["level"]
    d["total_xp"] -= delta
    d["money"] -= gold
    d["level"] = xp.level_from_total_xp(d["total_xp"])
    rr.undo_bought_xp(d, before, leveled_from)


d = at(46, 990, bought=800)
gold = earn(d, 15)
check("80% bought pays 20%", gold, 4)
undo(d, 15, gold, [46, 800])
check("undone, the level is 80% bought again", (d["level"], d["bought_xp"]), (46, 800))
check("and pays the same when answered again", earn(d, 15), 4)
d = at(46, 500, bought=300)
undo(d, 10, 0)
check("undoing inside a level keeps its bought XP", d["bought_xp"], 300)
d = at(46, 990)
earn(d, 5)
d["money"] = 10
shop.trade_gold_for_xp(d)  # 30 XP finish the level, which stays paid
undo(d, 40, 0)
check("a level a trade finished isn't paid twice", (d["level"], earn(d, 40) <= 1), (46, True))

d = at(46, 990)
gold = earn(d, 15)
d["money"] = 1
shop.trade_gold_for_xp(d)  # 3 XP into level 47
undo(d, 15, gold, [46, 0])
check("a trade after the level-up doesn't cost the undone level its gold", (d["level"], d["bought_xp"]), (46, 3))
check("which pays again", gold + earn(d, 15) >= 39, True)
d = at(46, 990, bought=500)
earn(d, 15)
d["money"] = 1000
shop.trade_gold_for_xp(d)  # 3000 XP, through all of levels 47 and 48
undo(d, 1200, 0, [46, 500])
check("a level bought whole is still bought after undo lands in it",
      (d["level"], d["bought_xp"]), (48, xp.xp_progress_in_level(d["total_xp"])[1]))

# The real answer and its undo deltas, as the hooks apply them.
real = rr.milestones.refresh
rr.milestones.refresh = lambda *a, **k: None
rr.dungeon.on_review = lambda *a, **k: {k: None for k in (
    "xp", "entrance", "branching", "treasure", "auto_took", "scrambler", "auto_scrambled")}
d = at(46, 999, bought=999)
deltas = rr.apply_one_review(d, 3)["undo_deltas"]
check("an answer reports the level it finished and its bought XP", (d["level"], deltas["leveled_from"]),
      (47, [46, 999]))
check("and nothing without a level-up", rr.apply_one_review(at(46), 3)["undo_deltas"]["leveled_from"], None)
rr.milestones.refresh = real

print("the save")
old = storage._default_state()
del old["bought_xp"]
check("an older save starts with none", storage._migrate(old)["bought_xp"], 0)
check("a prestige or a wipe drops it", "bought_xp" in storage.PRESERVED_ON_PRESTIGE_KEYS, False)

print(f"\n{len(FAILS)} failed" if FAILS else "\nall passed")
sys.exit(1 if FAILS else 0)
