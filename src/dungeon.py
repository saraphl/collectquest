"""Dungeons: a track paced by review count alone. An entrance, then 3 to 6 branching pathways (4 to 7
after milestone #15), then the treasure. This module owns the state and every roll but pays
nothing; review_rewards pays what it returns. Design: drafts/dungeons.md."""
from __future__ import annotations

import random
from typing import Any

from . import shop, xp

# Only gates entrance discovery: an open dungeon runs to its treasure even if undo drops the level
# back below this.
UNLOCK_LEVEL = 15

# Rolls are "one in N" per answered card; Again gets a fifth of the chance, as it does of review XP.
ENTRANCE_ONE_IN = 300
BRANCHING_ONE_IN = 150
AGAIN_ROLL_RATIO = 0.2

# Pity: from this many answers with nothing found, PITY_PERCENT_PER_STEP accrues per
# PITY_STEP_REVIEWS (2% on the 100th, 4% on the 110th), on whichever roll is live. A find resets it.
PITY_FLOOR_REVIEWS = 100
PITY_STEP_REVIEWS = 10
PITY_PERCENT_PER_STEP = 2

# Reviews after a branching before the next can land, scaled by faster exploration and difficulty
# like the roll is, so "+50%" means 50% faster. The minimum keeps branchings from landing back to back.
BRANCHING_FLOOR_REVIEWS = 30
BRANCHING_FLOOR_MIN = 10
# The roll runs inside the floor too; a hit there is held in the dungeon state under this key and
# lands on the first review that meets the floor.
KEY_FOUND_AHEAD = "found_ahead"

# How many pathways a branching offers, by weight: two pathways three times as often as three. The
# window reserves room for the most it can show, so a two-path screen is the same width as a three.
PATH_COUNT_WEIGHTS = {2: 3, 3: 1}
# Once refinement is unlocked, a Shards pathway joins at this chance, on top of the others.
SHARDS_PATH_PERCENT = 50

# Branchings to the treasure, rolled when the dungeon starts and never shown. Milestone #15 adds one
# to both ends.
BRANCHINGS_MIN = 3
BRANCHINGS_MAX = 6

# Flat XP, before the bonus stack review_rewards applies. A whole dungeon pays 550 to 880 base
# (660 to 990 after #15), depending on how many branchings it runs to.
XP_BRANCHING = 110
XP_TREASURE = 220

# A treasure holding a tier 2 item brings one bonus tier 1 item along this often, rolled with the
# items' qualities when the treasure is found.
BONUS_ITEM_PERCENT = 33

# --- Paths -------------------------------------------------------------------------------------
PATH_GOLD = "gold"
PATH_GEMS = "gems"
PATH_GOLD_GEMS = "gold_gems"
PATH_SHARDS = "shards"
PATH_UNMARKED = "unmarked"
PATH_UNIQUE = "unique"

# Display order, left to right, whichever subset a branching draws. Relative rather than slotted:
# two paths are two adjacent buttons, not two buttons with a hole between them. By kind: paths that
# show what they pay on the left, hidden ones on the right.
PATH_ORDER = (PATH_GOLD, PATH_GEMS, PATH_GOLD_GEMS, PATH_SHARDS, PATH_UNMARKED, PATH_UNIQUE)

PATH_LABELS = {
    PATH_GOLD: "Gold",
    PATH_GEMS: "Gems",
    PATH_GOLD_GEMS: "Gold & gems",
    PATH_SHARDS: "Shards",
    PATH_UNMARKED: "Unmarked path",
    PATH_UNIQUE: "Unique item",
}

PATH_ICONS = {
    PATH_GOLD: "dungeon/gold_path.png",
    PATH_GEMS: "dungeon/gems_path.png",
    PATH_GOLD_GEMS: "dungeon/gold_and_gems_path.png",
    PATH_SHARDS: "currency/shard.png",
    PATH_UNMARKED: "dungeon/unmarked_path.png",
    PATH_UNIQUE: "dungeon/unique_item_path.png",
}

# Drawn by weight without replacement. While Unique can show: Gold on about 83% of branchings,
# Gems 39%, Gold & gems 35%, Unmarked 47% and Unique 21%.
PATH_WEIGHTS = {
    PATH_GOLD: 29,
    PATH_GEMS: 8,
    PATH_GOLD_GEMS: 7,
    PATH_UNMARKED: 10,
    PATH_UNIQUE: 4,
}

# What an Unmarked path holds: more than a named path while unowned items remain. Shards are left
# out until refinement is unlocked; the item's share becomes the double once the pool is empty.
UNMARKED_NOTHING = "nothing"
UNMARKED_WEIGHTS = {
    UNMARKED_NOTHING: 8,
    PATH_GOLD: 5,
    PATH_GEMS: 5,
    PATH_GOLD_GEMS: 4,
    PATH_SHARDS: 5,
    PATH_UNIQUE: 5,
}
# Added to the item's weight once Shards join, so they take their share from the other outcomes
# rather than from the item.
UNMARKED_UNIQUE_WITH_SHARDS = 1
# Takes the item's weight while the pool is empty: another outcome, never nothing, paid twice over.
UNMARKED_DOUBLE = "double"
UNMARKED_DOUBLE_TIMES = 2

# Base payouts before bonus stats: 45, 40.5 and 45 gold-equivalent (1 gem = GEM_COST_RANDOM gold),
# so each currency path is a preference, never the wrong answer.
GOLD_MIN, GOLD_MAX = 35, 55
GEMS_PCT_MIN, GEMS_PCT_MAX = 110, 160
COMBO_GOLD_MIN, COMBO_GOLD_MAX = 15, 30
COMBO_GEMS_PCT_MIN, COMBO_GEMS_PCT_MAX = 50, 100
# Below the Gems path, since a Shard is worth more than a gem; never under 100%, so at least one.
SHARDS_PCT_MIN, SHARDS_PCT_MAX = 100, 150

# --- Gem scrambler -----------------------------------------------------------------------------
# Each branching found may put a scrambler on the path ahead, at most one per dungeon. It appears
# halfway through the floor, so the next find always lands well after it (see scrambler_review).
SCRAMBLER_PERCENT = 15
SCRAMBLER_MIN_GEMS = 6
# The fee: one gem per this many inserted, less milestone #18's discount, rounded up.
SCRAMBLER_FEE_PER = 10

# --- Auto-pick ---------------------------------------------------------------------------------
# Claimed dungeons before the setting unlocks; survives prestige.
AUTO_PICK_UNLOCK_DUNGEONS = 3

# Default ranking: a guaranteed item first, then Unmarked; the leveled currency paths just express
# which currency the player prefers.
DEFAULT_AUTO_PICK_ORDER = [
    PATH_UNIQUE, PATH_SHARDS, PATH_UNMARKED, PATH_GOLD_GEMS, PATH_GEMS, PATH_GOLD,
]

# Lifetime count gates auto-pick and survives prestige; the per-run count resets with the run.
KEY_CLAIMED = "dungeons_claimed"
KEY_CLAIMED_RUN = "dungeons_claimed_run"
KEY_AUTO_ENABLED = "dungeon_auto_pick_enabled"
KEY_AUTO_ORDER = "dungeon_auto_pick_order"
# What to do at a scrambler, independent of auto-picking pathways. Gated like auto-pick.
KEY_AUTO_SCRAMBLE = "dungeon_auto_scramble"
SCRAMBLE_MANUAL = "manual"
SCRAMBLE_ALWAYS = "scramble"
SCRAMBLE_IGNORE = "ignore"
SCRAMBLE_MODES = (SCRAMBLE_MANUAL, SCRAMBLE_ALWAYS, SCRAMBLE_IGNORE)

# --- Undo --------------------------------------------------------------------------------------
# Reviews the dungeon sits out per undone review, so undo isn't a free reroll of a missed roll.
KEY_UNDO_BLOCK = "dungeon_undo_block"

# Answers spent looking for an entrance: the pity counter outside a dungeon (inside,
# reviews_since_branching serves).
KEY_SEARCH_REVIEWS = "dungeon_search_reviews"

# Reviews answered while the dungeon was blocked, kept as counts; catch_up spreads the Agains
# evenly, which matches a shuffled order (drafts/dungeons.md §6).
KEY_BANKED_REVIEWS = "dungeon_banked_reviews"
KEY_BANKED_AGAINS = "dungeon_banked_agains"
# How many were answered under the dungeon buff; they replay with it whatever runs at replay time.
KEY_BANKED_BUFFED = "dungeon_banked_buffed"

# A sync this far behind owes about eighteen manual choices (drafts/dungeons.md §6), worth offering
# to auto-pick.
CATCH_UP_PROMPT_MIN_BANK = 5000
# Auto-pick granted for one backlog only; catch_up drops it once the bank runs dry.
KEY_CATCH_UP_AUTO = "dungeon_catch_up_auto"
# Asked once per backlog: without this every later sync would put the same question up again while
# the player is still working through the answer they already gave.
KEY_CATCH_UP_ASKED = "dungeon_catch_up_asked"
# The scrambler answer picked for that backlog alone; dropped with the grant.
KEY_CATCH_UP_SCRAMBLE = "dungeon_catch_up_scramble"


# --- State -------------------------------------------------------------------------------------

def get_state(data: dict[str, Any]) -> dict[str, Any] | None:
    """The open dungeon, or None. Absence means no dungeon, which is also a fresh save's state."""
    state = data.get("dungeon")
    return state if isinstance(state, dict) and state.get("active") else None


def is_active(data: dict[str, Any]) -> bool:
    return get_state(data) is not None


def loot_revealed(data: dict[str, Any]) -> bool:
    """Whether the item counts include dungeon loot: from level 15, and for good once the player has
    prestiged, met a dungeon or owns loot."""
    # Points without a count mean a save from before prestiges were counted.
    if any(int(data.get(k, 0) or 0) > 0 for k in ("prestige_count", "prestige_points_total")):
        return True
    if is_active(data) or isinstance(data.get("last_dungeon"), dict):
        return True
    if xp.level_from_total_xp(int(data.get("total_xp", 0) or 0)) >= UNLOCK_LEVEL:
        return True
    owned = set(data.get("owned_collectibles", []))
    return any(c["id"] in owned for c in shop.loot_collectibles())


def shown_collection(data: dict[str, Any]) -> list[dict[str, Any]]:
    """The items the collection's total counts: the catalog, without loot until it's revealed."""
    return shop.catalog(data) if loot_revealed(data) else shop.shop_supplied_collectibles(data)


def pity_percent(reviews: int) -> int:
    """The pity bonus earned by `reviews` answers with nothing found. Zero below the floor."""
    if reviews < PITY_FLOOR_REVIEWS:
        return 0
    return PITY_PERCENT_PER_STEP * ((reviews - PITY_FLOOR_REVIEWS) // PITY_STEP_REVIEWS + 1)


def search_reviews(data: dict[str, Any]) -> int:
    """Answers spent looking for an entrance. Only counted while the roll is live: see on_review."""
    return max(0, int(data.get(KEY_SEARCH_REVIEWS, 0) or 0))


def discover_pity_percent(data: dict[str, Any]) -> int:
    """The pity bonus currently added to the entrance roll."""
    return pity_percent(search_reviews(data))


def roll_multiplier(bonus_percent: float, speed: float = 1.0) -> float:
    """How much faster a roll and the branching wait run: the additive bonus, then the dungeon
    buff's `speed`. The window quotes this too, so shown and rolled can't drift apart."""
    return (1.0 + max(0.0, bonus_percent) / 100.0) * speed


def branching_floor(explore_percent: float, speed: float = 1.0, scale: float = 1.0) -> int:
    """Reviews a pathway waits before its next find can land, after `explore_percent` faster
    exploration, the dungeon buff's `speed` and the difficulty's `scale`."""
    return max(
        BRANCHING_FLOOR_MIN,
        round(BRANCHING_FLOOR_REVIEWS / (roll_multiplier(explore_percent, speed) * scale)),
    )


def scrambler_review(floor: int) -> int:
    """The review on a pathway a planned scrambler appears on: halfway through `floor`."""
    return floor // 2


def discover_bonus_percent(data: dict[str, Any]) -> float:
    """Chance to find a dungeon from items and prestige; pity is separate."""
    from . import prestige

    return (
        shop.dungeon_discover_percent(
            data.get("owned_collectibles", []), shop.quality_map(data), shop.item_stat_boost(data)
        )
        + prestige.prestige_dungeon_discover_percent(data)
    )


def explore_bonus_percent(data: dict[str, Any]) -> float:
    """Faster dungeon exploration from items and prestige; pity is separate."""
    from . import prestige

    return (
        shop.dungeon_explore_percent(
            data.get("owned_collectibles", []), shop.quality_map(data), shop.item_stat_boost(data)
        )
        + prestige.prestige_dungeon_explore_percent(data)
    )


def _speed(data: dict[str, Any]) -> float:
    """The dungeon buff's multiplier, applied after every additive bonus."""
    from . import milestones

    return milestones.dungeon_speed_multiplier(data)


def explore_pity_percent(data: dict[str, Any]) -> int:
    """The pity bonus currently added to the branching roll. Zero outside a dungeon."""
    state = get_state(data)
    return pity_percent(int(state.get("reviews_since_branching", 0))) if state else 0


def live_explore_pity_percent(data: dict[str, Any]) -> int:
    """The exploration pity while the branching roll is live: zero while the dungeon is blocked."""
    return 0 if is_blocked(data) else explore_pity_percent(data)


def banked_reviews(data: dict[str, Any]) -> int:
    """Reviews answered while the dungeon was blocked and not yet replayed."""
    return max(0, int(data.get(KEY_BANKED_REVIEWS, 0) or 0))


def banked_agains(data: dict[str, Any]) -> int:
    """How many of those were Again, which rolls at AGAIN_ROLL_RATIO."""
    return max(0, min(banked_reviews(data), int(data.get(KEY_BANKED_AGAINS, 0) or 0)))


def banked_buffed(data: dict[str, Any]) -> int:
    """How many were answered under the dungeon buff."""
    return max(0, min(banked_reviews(data), int(data.get(KEY_BANKED_BUFFED, 0) or 0)))


def _bank_review(data: dict[str, Any], ease: int, speed: float) -> None:
    """Set one blocked review aside, with the dungeon buff's `speed` it was answered under. Mutates
    data; the caller saves."""
    data[KEY_BANKED_REVIEWS] = banked_reviews(data) + 1
    if ease == 1:
        data[KEY_BANKED_AGAINS] = banked_agains(data) + 1
    if speed > 1.0:
        data[KEY_BANKED_BUFFED] = banked_buffed(data) + 1


def _replay_eases(count: int, agains: int):
    """`count` grades with `agains` of them Again, spread evenly, which sits where a shuffled order
    does. step is never below 1, so the count of Agains is exact."""
    agains = max(0, min(agains, count))
    marks = set()
    if agains:
        step = count / agains
        marks = {min(count - 1, int(i * step)) for i in range(agains)}
    for i in range(count):
        yield 1 if i in marks else 3


def _shift_counters(data: dict[str, Any], delta: int) -> None:
    """Move the open dungeon's counters by `delta` reviews, floored at zero. The counters always
    include the bank; catch_up shifts it off before replaying (or each roll would see too much pity)
    and shifts back what it doesn't replay."""
    state = get_state(data)
    if not state:
        return  # a claimed treasure took the dungeon with it; nothing left to shift
    for key in ("reviews_since_entrance", "reviews_since_branching"):
        state[key] = max(0, int(state.get(key, 0)) + delta)


def catch_up(data: dict[str, Any], level: int) -> list[dict[str, Any]]:
    """Roll the banked reviews now the dungeon is unblocked. Returns what each found. Stops and
    re-banks as soon as it blocks again, so the bank pays out one decision at a time."""
    count = banked_reviews(data)
    # Still blocked: leave the bank and the counters alone.
    if count <= 0 or is_blocked(data):
        return []
    from . import milestones

    agains = banked_agains(data)
    buffed = banked_buffed(data)
    _shift_counters(data, -count)
    data[KEY_BANKED_REVIEWS] = 0
    data[KEY_BANKED_AGAINS] = 0
    data[KEY_BANKED_BUFFED] = 0

    out: list[dict[str, Any]] = []
    spent_agains = 0
    # Consumed lazily: a chained catch-up takes a few hundred of a bank that can hold a year, and
    # the remainder is three numbers rather than a slice.
    for i, ease in enumerate(_replay_eases(count, agains)):
        if is_blocked(data):
            rest = count - i
            # Added to, not set: the review that opened a scrambler may have banked itself.
            data[KEY_BANKED_REVIEWS] = banked_reviews(data) + rest
            data[KEY_BANKED_AGAINS] = banked_agains(data) + agains - spent_agains
            data[KEY_BANKED_BUFFED] = banked_buffed(data) + max(0, buffed - i)
            # Back onto the counters: they are still waiting to be replayed, and the next catch_up
            # shifts off exactly this many again.
            _shift_counters(data, rest)
            break
        if ease == 1:
            spent_agains += 1
        # Buffed reviews replay first, as one block: a buff covers a stretch of days, not scattered
        # answers.
        speed = milestones.BUFF_DUNGEON_SPEED if i < buffed else 1.0
        found = on_review(data, ease, level, speed)
        if found["xp"] or any(found[k] for k in ("entrance", "branching", "treasure", "scrambler")):
            out.append(found)
    if banked_reviews(data) <= 0:
        # The backlog is spent: the temporary grant and the one-shot question both expire with it.
        data.pop(KEY_CATCH_UP_AUTO, None)
        data.pop(KEY_CATCH_UP_ASKED, None)
        data.pop(KEY_CATCH_UP_SCRAMBLE, None)
    return out


def undo_block(data: dict[str, Any]) -> int:
    """Reviews still owed before the dungeon rolls again."""
    return max(0, int(data.get(KEY_UNDO_BLOCK, 0) or 0))


def note_undone_review(data: dict[str, Any]) -> None:
    """Charge one review of frozen progress. Mutates data; caller saves."""
    data[KEY_UNDO_BLOCK] = undo_block(data) + 1


def dungeons_claimed(data: dict[str, Any]) -> int:
    """Treasures claimed across every run on this profile. Survives a prestige."""
    return int(data.get(KEY_CLAIMED, 0) or 0)


def dungeons_claimed_run(data: dict[str, Any]) -> int:
    """Treasures claimed in the current run. Reset by a prestige, like the rest of the run."""
    return int(data.get(KEY_CLAIMED_RUN, 0) or 0)


def has_auto_pick(data: dict[str, Any]) -> bool:
    """Whether the setting is unlocked. Derived, never stored - one field, one truth."""
    return dungeons_claimed(data) >= AUTO_PICK_UNLOCK_DUNGEONS


def auto_pick_enabled(data: dict[str, Any]) -> bool:
    """The setting, or the one-backlog grant the catch-up prompt hands out (KEY_CATCH_UP_AUTO)."""
    if bool(data.get(KEY_CATCH_UP_AUTO, False)):
        return True
    return has_auto_pick(data) and bool(data.get(KEY_AUTO_ENABLED, False))


def auto_pick_order(data: dict[str, Any]) -> list[str]:
    """The player's ranking, repaired against the known paths so a stale save cannot drop one.
    Shards, newer than any saved ranking, goes in at its default rank rather than last."""
    stored = data.get(KEY_AUTO_ORDER)
    order = [p for p in stored if p in PATH_LABELS] if isinstance(stored, list) else []
    order += [p for p in DEFAULT_AUTO_PICK_ORDER if p not in order and p != PATH_SHARDS]
    if PATH_SHARDS not in order:
        order.insert(min(DEFAULT_AUTO_PICK_ORDER.index(PATH_SHARDS), len(order)), PATH_SHARDS)
    return order


def roll_path_count() -> int:
    """How many pathways the next branching offers, before any Shards path."""
    return random.choices(list(PATH_COUNT_WEIGHTS), weights=list(PATH_COUNT_WEIGHTS.values()))[0]


def most_paths(data: dict[str, Any]) -> int:
    """The most pathways a branching can show: one more once the Shards path can join."""
    return max(PATH_COUNT_WEIGHTS) + (1 if shop.refinement_unlocked(data) else 0)


def pending(data: dict[str, Any]) -> dict[str, Any] | None:
    """The unanswered branching, or None. While one is pending nothing else rolls."""
    state = get_state(data)
    if not state:
        return None
    p = state.get("pending")
    return p if isinstance(p, dict) and p.get("paths") else None


def scrambler_waiting(data: dict[str, Any]) -> bool:
    """True while a gem scrambler waits for the player's answer. Blocks like a branching does."""
    state = get_state(data)
    return bool(state and (state.get("scrambler") or {}).get("waiting"))


def scrambler_result(data: dict[str, Any]) -> dict[str, Any] | None:
    """How this dungeon's scrambler was answered, or None if it has none (or it still waits)."""
    state = get_state(data)
    record = state.get("scrambler") if state else None
    return record if isinstance(record, dict) and not record.get("waiting") else None


def choice_waiting(data: dict[str, Any]) -> bool:
    """A branching or a scrambler is waiting for the player."""
    return bool(pending(data)) or scrambler_waiting(data)


def scramble_mode(data: dict[str, Any]) -> str:
    """The stored choice. The earlier yes/no setting reads as Always scramble or Decide manually."""
    stored = data.get(KEY_AUTO_SCRAMBLE)
    if stored is True:
        return SCRAMBLE_ALWAYS
    return stored if stored in SCRAMBLE_MODES else SCRAMBLE_MANUAL


def auto_scramble_answer(data: dict[str, Any]) -> bool | None:
    """Whether to scramble without asking, or None to let the player decide. Locked until auto-pick
    is earned; the backlog prompt's grant uses the choice made for it, if any."""
    if data.get(KEY_CATCH_UP_AUTO):
        once = data.get(KEY_CATCH_UP_SCRAMBLE)
        mode = once if once in SCRAMBLE_MODES else scramble_mode(data)
    elif has_auto_pick(data):
        mode = scramble_mode(data)
    else:
        return None
    return None if mode == SCRAMBLE_MANUAL else mode == SCRAMBLE_ALWAYS


def held_gems(data: dict[str, Any]) -> int:
    return sum(max(0, int(n or 0)) for n in (data.get("gems") or {}).values())


def scrambler_fee(data: dict[str, Any], count: int) -> int:
    """Gems destroyed by scrambling `count` of them. In whole numbers, so rounding up is exact."""
    from . import milestones

    kept_percent = 100 - milestones.scrambler_discount_percent(data)
    return -(-max(0, count) * kept_percent // (100 * SCRAMBLER_FEE_PER))


def treasure_ready(data: dict[str, Any]) -> bool:
    """True when the treasure has been reached and not yet claimed."""
    state = get_state(data)
    return bool(state and isinstance(state.get("treasure"), dict))


def is_blocked(data: dict[str, Any]) -> bool:
    """A choice or the treasure waits on the player, so answers are banked rather than rolled."""
    return choice_waiting(data) or treasure_ready(data)


def picks(data: dict[str, Any]) -> list[dict[str, Any]]:
    state = get_state(data)
    return list(state.get("picked") or []) if state else []


def found_items(data: dict[str, Any]) -> list[str]:
    """The items this dungeon's picks hold, in pick order, derived from the picks so it can't
    disagree with them."""
    return [took["item"] for took in (e.get("took") or {} for e in picks(data)) if took.get("item")]


def _line(c: dict[str, Any]) -> str:
    """The tier 1 id an item shares with its tier 2, so both count as the same item."""
    return c.get("tier_one") or c["id"]


def _found_lines(found: list[str]) -> set[str]:
    return {_line(c) for c in map(shop.get_collectible, found) if c}


def unique_path_taken(data: dict[str, Any]) -> bool:
    """Whether a Unique pathway has been taken; only one per dungeon."""
    return any((entry.get("took") or {}).get("kind") == PATH_UNIQUE for entry in picks(data))


def _loot_pool(data: dict[str, Any], level: int = 0) -> list[dict[str, Any]]:
    """Unowned loot, one per item: tier 2 while it's unowned and `level` has reached it, else tier 1.
    Items this dungeon has already found are left out, in either tier."""
    owned = set(data.get("owned_collectibles", []))
    found = _found_lines(found_items(data))
    loot = shop.loot_collectibles()
    tier_two = {c["tier_one"]: c for c in loot if c.get("tier_one")}
    pool = []
    for c in loot:
        if c.get("tier_one") or c["id"] in found:
            continue
        upper = tier_two.get(c["id"])
        if upper and upper["id"] not in owned and level >= shop.item_level(upper):
            pool.append(upper)
        elif c["id"] not in owned:
            pool.append(c)
    return pool


def _bonus_pool(data: dict[str, Any], found: list[str]) -> list[dict[str, Any]]:
    """Unowned tier 1 loot the treasure's bonus can be: none of the `found` items, and no higher in
    level than the highest tier 2 among them. Empty without a tier 2."""
    tier_twos = [c for c in map(shop.get_collectible, found) if c and c.get("tier_one")]
    if not tier_twos:
        return []
    owned = set(data.get("owned_collectibles", []))
    lines = _found_lines(found)
    cap = max(shop.item_level(c) for c in tier_twos)
    return [
        c for c in shop.loot_collectibles()
        if not c.get("tier_one") and c["id"] not in lines and c["id"] not in owned
        and shop.item_level(c) <= cap
    ]


def _roll_bonus_item(data: dict[str, Any], found: list[str]) -> str | None:
    """The one tier 1 item a treasure with a tier 2 among its `found` items brings along, or None."""
    pool = _bonus_pool(data, found)
    if not pool or random.random() * 100 >= BONUS_ITEM_PERCENT:
        return None
    return _weighted_choice({b["id"]: int(b.get("weight", 1)) for b in pool})


def item_available(data: dict[str, Any], level: int = 0) -> bool:
    """Whether another item can still be found: the pool isn't empty."""
    return bool(_loot_pool(data, level))


def unique_offer_available(data: dict[str, Any], level: int = 0) -> bool:
    """Whether a Unique pathway may still be offered: not after one was taken, nor once the pool is
    empty."""
    return not unique_path_taken(data) and item_available(data, level)


# --- Rolls -------------------------------------------------------------------------------------

def _roll_one_in(
    one_in: int, ease: int, bonus_percent: float = 0.0, speed: float = 1.0, scale: float = 1.0
) -> bool:
    """One chance in `one_in`, scaled by roll_multiplier, then by `scale` (the difficulty), and cut
    to a fifth for Again."""
    if one_in <= 0:
        return False
    chance = (1.0 / one_in) * roll_multiplier(bonus_percent, speed) * scale
    if ease == 1:
        chance *= AGAIN_ROLL_RATIO
    return random.random() < chance


def _weighted_choice(weights: dict[str, int]) -> str:
    """One key, drawn by weight. Returns the last key if the weights are somehow all zero."""
    total = sum(max(0, w) for w in weights.values())
    if total <= 0:
        return list(weights)[-1]
    roll = random.random() * total
    running = 0.0
    for key, weight in weights.items():
        running += max(0, weight)
        if roll < running:
            return key
    return list(weights)[-1]


def _draw_paths(count: int, allow_unique: bool, allow_shards: bool = False) -> list[str]:
    """`count` distinct paths, weighted, without replacement, plus the Shards path at its own chance
    when allowed, returned in display order."""
    remaining = {
        k: v for k, v in PATH_WEIGHTS.items()
        if allow_unique or k != PATH_UNIQUE
    }
    chosen: list[str] = []
    for _ in range(min(count, len(remaining))):
        pick = _weighted_choice(remaining)
        chosen.append(pick)
        del remaining[pick]
    if allow_shards and random.random() * 100 < SHARDS_PATH_PERCENT:
        chosen.append(PATH_SHARDS)
    return [p for p in PATH_ORDER if p in chosen]


# --- Building an offer -------------------------------------------------------------------------

def _roll_gold(low: int, high: int, data: dict[str, Any], owned: list) -> int:
    """A gold amount, scaled by the same bonus stack quest gold uses. Whole gold, floored at 1."""
    from . import review_rewards

    base = random.uniform(low, high)
    return max(1, int(round(review_rewards.dungeon_gold_exact(data, base, owned))))


def _roll_gems(low_pct: int, high_pct: int, data: dict[str, Any], owned: list) -> int:
    """A gem count from a chance scaled by gem luck; roll_gem_count pays anything above 100% as
    whole gems."""
    from . import review_rewards

    base = random.uniform(low_pct, high_pct)
    return review_rewards.roll_gem_count(
        review_rewards.scaled_gem_chance(base, data, owned)
    )


def _roll_shards(data: dict[str, Any], owned: list) -> int:
    """A Shard count from a chance scaled by shard luck, paid like a gem chance, then doubled while
    the Shard buff runs (fixed here, since the count is on the button)."""
    from . import milestones, review_rewards

    base = random.uniform(SHARDS_PCT_MIN, SHARDS_PCT_MAX)
    count = review_rewards.roll_gem_count(review_rewards.scaled_shard_chance(base, data, owned))
    return count * milestones.shard_reward_multiplier(data)


def _most_needed_active(data: dict[str, Any]) -> bool:
    from . import milestones

    return milestones.buff_is_active(data, milestones.BUFF_GEMS_MOST_NEEDED)


def _gem_multiplier(data: dict[str, Any]) -> int:
    from . import milestones

    return milestones.gem_reward_multiplier(data)


def unmarked_weights(data: dict[str, Any], level: int = 0) -> dict[str, int]:
    """What an Unmarked path can turn out to hold right now, by weight."""
    shards = shop.refinement_unlocked(data)
    weights = {k: v for k, v in UNMARKED_WEIGHTS.items() if k != PATH_SHARDS or shards}
    if shards:
        weights[PATH_UNIQUE] += UNMARKED_UNIQUE_WITH_SHARDS
    if not item_available(data, level):
        weights[UNMARKED_DOUBLE] = weights.pop(PATH_UNIQUE)
    return weights


def _build_offer(kind: str, data: dict[str, Any], owned: list, level: int = 0) -> dict[str, Any]:
    """One path resolved into the numbers its button shows. Fixed at discovery, buffs included and
    the item's tier by `level`, since the preview must be what's paid. Gem colors are the exception:
    resolved when the treasure pays."""
    offer: dict[str, Any] = {"kind": kind}
    if kind == PATH_UNIQUE:
        pool = _loot_pool(data, level)
        if pool:
            offer["item"] = _weighted_choice({c["id"]: int(c.get("weight", 1)) for c in pool})
        return offer
    if kind == PATH_UNMARKED:
        weights = unmarked_weights(data, level)
        outcome = _weighted_choice(weights)
        doubled = outcome == UNMARKED_DOUBLE
        if doubled:
            outcome = _weighted_choice(
                {k: v for k, v in weights.items() if k not in (UNMARKED_NOTHING, UNMARKED_DOUBLE)}
            )
        offer["outcome"] = outcome
        if outcome != UNMARKED_NOTHING:
            offer.update(_build_offer(outcome, data, owned, level))
            offer["kind"] = PATH_UNMARKED
        if doubled:
            # The final amounts, buffs included, so a double is exactly twice a normal path.
            for key in ("gold", "gems", "shards"):
                if offer.get(key):
                    offer[key] *= UNMARKED_DOUBLE_TIMES
            offer["doubled"] = True
        return offer

    if kind == PATH_SHARDS:
        offer["shards"] = _roll_shards(data, owned)
        return offer
    if kind in (PATH_GOLD, PATH_GOLD_GEMS):
        low, high = (GOLD_MIN, GOLD_MAX) if kind == PATH_GOLD else (COMBO_GOLD_MIN, COMBO_GOLD_MAX)
        offer["gold"] = _roll_gold(low, high, data, owned)
    if kind in (PATH_GEMS, PATH_GOLD_GEMS):
        low, high = (
            (GEMS_PCT_MIN, GEMS_PCT_MAX) if kind == PATH_GEMS
            else (COMBO_GEMS_PCT_MIN, COMBO_GEMS_PCT_MAX)
        )
        # The doubling buff changes the count, and the count is on the button, so it lands here.
        offer["gems"] = _roll_gems(low, high, data, owned) * _gem_multiplier(data)
        offer["most_needed"] = _most_needed_active(data)
    return offer


def offer_summary(offer: dict[str, Any]) -> str:
    """What a path button says under its icon: currency paths name their settled amount; the item
    and Unmarked paths name only themselves."""
    kind = offer.get("kind")
    if kind == PATH_UNIQUE:
        return "Unknown item"
    if kind == PATH_UNMARKED:
        return PATH_LABELS[PATH_UNMARKED]
    return amounts_summary(offer)


def amounts_summary(offer: dict[str, Any]) -> str:
    """The gold, gems and Shards on one offer, as a phrase: "26g + 2 gems". "nothing" for none."""
    parts = []
    if offer.get("gold"):
        parts.append(f"{offer['gold']}g")
    gems = offer.get("gems") or 0
    if gems:
        parts.append(f"{gems} gem" + ("s" if gems != 1 else ""))
    count = int(offer.get("shards") or 0)
    if count:
        parts.append(shop.shard_word(count))
    return " + ".join(parts) if parts else "nothing"


# --- The loop ----------------------------------------------------------------------------------

def _new_dungeon(data: dict[str, Any] | None = None) -> dict[str, Any]:
    from . import milestones

    extra = milestones.dungeon_extra_branchings(data) if data else 0
    return {
        "active": True,
        "reviews_since_entrance": 0,
        "reviews_since_branching": 0,
        "branchings_total": random.randint(BRANCHINGS_MIN + extra, BRANCHINGS_MAX + extra),
        "branchings_done": 0,
        "picked": [],
    }


def on_review(
    data: dict[str, Any], ease: int, level: int, speed: float | None = None
) -> dict[str, Any]:
    """Advance the dungeon by one answered card and roll for what it finds. Returns {"entrance",
    "branching", "treasure", "xp", "auto_took", "scrambler", "auto_scrambled"}, with base XP for the
    caller to scale and pay. Again advances the counters too; the fifth applies only to the roll.
    `speed` overrides the dungeon buff's, for a replayed review answered under a different one."""
    found = {
        "entrance": False, "branching": False, "treasure": False, "xp": 0, "auto_took": None,
        "scrambler": False, "auto_scrambled": None,
    }

    # A review owed to an undo does nothing here at all - no roll, and no counter advanced either,
    # since the floor a branching waits on is progress towards discovering one like any other.
    if undo_block(data):
        data[KEY_UNDO_BLOCK] = undo_block(data) - 1
        return found

    owned = data.get("owned_collectibles", [])
    state = get_state(data)
    if speed is None:
        speed = _speed(data)

    if state is None:
        # Counted only above the gate, so the pity measures answers that could have found
        # something: climbing to 15 must not arrive with a bonus already banked.
        if level < UNLOCK_LEVEL:
            return found
        # Counted first, then read back through the same accessor the window quotes, so the bonus
        # shown and the bonus rolled cannot be two expressions that drift apart.
        data[KEY_SEARCH_REVIEWS] = search_reviews(data) + 1
        if _roll_one_in(
            ENTRANCE_ONE_IN, ease,
            discover_bonus_percent(data) + discover_pity_percent(data),
            speed, xp.dungeon_difficulty_multiplier(data),
        ):
            data["dungeon"] = _new_dungeon(data)
            data[KEY_SEARCH_REVIEWS] = 0
            found["entrance"] = True
        return found

    state["reviews_since_entrance"] = int(state.get("reviews_since_entrance", 0)) + 1
    state["reviews_since_branching"] = int(state.get("reviews_since_branching", 0)) + 1

    # A pending choice blocks everything, so a week away can't stack decisions. Banked rather than
    # dropped; catch_up replays the rolls once the player picks or claims.
    if is_blocked(data):
        _bank_review(data, ease, speed)
        return found
    explore = explore_bonus_percent(data)
    scale = xp.dungeon_difficulty_multiplier(data)
    floor = branching_floor(explore, speed, scale)
    if state.get("scrambler_ahead") and state["reviews_since_branching"] >= scrambler_review(floor):
        # Too few gems skips it without spending the dungeon's one scrambler.
        state.pop("scrambler_ahead", None)
        if held_gems(data) >= SCRAMBLER_MIN_GEMS:
            state["scrambler"] = {"waiting": True}
            found["scrambler"] = True
            answer = auto_scramble_answer(data)
            if answer is not None:
                found["auto_scrambled"] = resolve_scrambler(data, answer)
            elif state["reviews_since_branching"] >= floor:
                # Past the floor only when it shrank mid-gap: this review could have landed a find,
                # so it waits with the ones that follow. Inside the floor it rolls below.
                _bank_review(data, ease, speed)
                return found
    _roll_ahead(state, data, ease, explore, speed, scale)
    if state["reviews_since_branching"] < floor or not state.get(KEY_FOUND_AHEAD):
        return found

    state.pop(KEY_FOUND_AHEAD, None)
    state["reviews_since_branching"] = 0  # and with it the exploration pity

    # The treasure is found like a branching (a roll, held for the floor), not the moment the last
    # pathway is taken.
    if int(state.get("branchings_done", 0)) >= int(state.get("branchings_total", BRANCHINGS_MAX)):
        state["treasure"] = {"claimed": False}
        # The items' qualities and any bonus item are part of the reveal, so they roll the moment
        # the room is found.
        found_ids = found_items(data)
        qualities = {
            cid: shop.roll_loot_quality(c) for cid in found_ids if (c := shop.get_collectible(cid))
        }
        if qualities:
            state["treasure"]["item_qualities"] = qualities
        bonus = _roll_bonus_item(data, found_ids)
        if bonus:
            state["treasure"]["bonus_item"] = bonus
            state["treasure"]["bonus_quality"] = shop.roll_loot_quality(shop.get_collectible(bonus))
        found["treasure"] = True
        found["xp"] = XP_TREASURE
        return found

    state["branchings_done"] = int(state.get("branchings_done", 0)) + 1
    found["branching"] = True
    found["xp"] = XP_BRANCHING
    if "scrambler" not in state and random.random() * 100 < SCRAMBLER_PERCENT:
        state["scrambler_ahead"] = True

    count = roll_path_count()
    kinds = _draw_paths(
        count, allow_unique=unique_offer_available(data, level),
        allow_shards=shop.refinement_unlocked(data),
    )
    state["pending"] = {"paths": [_build_offer(k, data, owned, level) for k in kinds]}

    if auto_pick_enabled(data):
        found["auto_took"] = choose_path(data, auto_pick_index(data))
    return found


def _roll_ahead(
    state: dict[str, Any], data: dict[str, Any], ease: int, explore: float, speed: float,
    scale: float,
) -> None:
    """Roll for the next branching or treasure unless one is already held for the floor."""
    if not state.get(KEY_FOUND_AHEAD) and _roll_one_in(
        BRANCHING_ONE_IN, ease, explore + explore_pity_percent(data), speed, scale,
    ):
        state[KEY_FOUND_AHEAD] = True


def auto_pick_index(data: dict[str, Any]) -> int:
    """Which offered path a ranking takes: the highest-ranked kind present. By kind, never value, so
    auto-pick costs a little against choosing by hand."""
    p = pending(data) or {"paths": []}
    kinds = [o.get("kind") for o in p["paths"]]
    for want in auto_pick_order(data):
        if want in kinds:
            return kinds.index(want)
    return 0


def choose_path(data: dict[str, Any], index: int, auto: bool | None = None) -> dict[str, Any] | None:
    """Take one of the offered paths (already resolved at discovery). Returns the offer, or None if
    nothing was pending. The treasure is a later roll, not opened here."""
    p = pending(data)
    state = get_state(data)
    if not p or state is None:
        return None
    paths = p["paths"]
    if not 0 <= index < len(paths):
        index = 0
    took = paths[index]
    state.setdefault("picked", []).append({
        "took": took,
        "auto": auto_pick_enabled(data) if auto is None else auto,
    })
    state.pop("pending", None)
    return took


def resolve_scrambler(data: dict[str, Any], scramble: bool) -> dict[str, Any] | None:
    """Answer the waiting scrambler. Scrambling rerolls every held gem's color and keeps the fee.
    Returns the record kept for the window's history, or None if nothing was waiting."""
    state = get_state(data)
    if state is None or not scrambler_waiting(data):
        return None
    count = held_gems(data)
    record: dict[str, Any] = {"scrambled": False}
    if scramble and count >= SCRAMBLER_MIN_GEMS:
        from . import milestones

        fee = scrambler_fee(data, count)
        gems = shop.default_gems()
        for _ in range(count - fee):
            gems[shop.random_gem_color()] += 1
        data["gems"] = gems
        record.update(scrambled=True, gems=count, fee=fee)
        milestones.note_event(data, milestones.OBJ_SCRAMBLE)
        milestones.advance_if_complete(data)
    # The pathways taken before it, so the history lists it where it stood.
    record["after"] = len(picks(data))
    state["scrambler"] = record
    return record


def auto_resolve(data: dict[str, Any]) -> bool:
    """Answer whatever waits the way auto-pick would. False when it's left to the player."""
    if pending(data):
        choose_path(data, auto_pick_index(data))
        return True
    answer = auto_scramble_answer(data)
    if scrambler_waiting(data) and answer is not None:
        resolve_scrambler(data, answer)
        return True
    return False


def scrambler_summary(record: dict[str, Any]) -> str:
    """One history line: "40 gems scrambled, out of which 4 destroyed" or "ignored"."""
    if not record.get("scrambled"):
        return "ignored"
    return f"{record.get('gems', 0)} gems scrambled, out of which {record.get('fee', 0)} destroyed"


def treasure_totals(data: dict[str, Any]) -> dict[str, Any]:
    """What the picks add up to. Derived from `picked`, never stored - it is their sum. `items` is
    [(id, quality), ...] in pick order."""
    gold = 0
    shard_count = 0
    gem_entries: list[tuple[int, bool]] = []
    for entry in picks(data):
        took = entry.get("took") or {}
        gold += int(took.get("gold") or 0)
        shard_count += int(took.get("shards") or 0)
        gems = int(took.get("gems") or 0)
        if gems:
            gem_entries.append((gems, bool(took.get("most_needed"))))
    treasure = (get_state(data) or {}).get("treasure") or {}
    qualities = treasure.get("item_qualities") or {}
    found = found_items(data)
    items = []
    for i, cid in enumerate(found):
        # A treasure found before multiple items kept one quality, for its one item.
        quality = qualities.get(cid, treasure.get("item_quality", 0) if i == 0 else 0)
        items.append((cid, int(quality or 0)))
    return {
        "gold": gold,
        "gems": sum(n for n, _ in gem_entries),
        "gem_entries": gem_entries,
        "shards": shard_count,
        "items": items,
        "bonus_item": treasure.get("bonus_item") if found else None,
        "bonus_quality": int(treasure.get("bonus_quality", 0) or 0),
    }


def close(data: dict[str, Any]) -> None:
    """Drop the dungeon and count the claim. The next entrance roll is live again immediately."""
    data.pop("dungeon", None)
    data[KEY_CLAIMED] = dungeons_claimed(data) + 1
    data[KEY_CLAIMED_RUN] = dungeons_claimed_run(data) + 1
