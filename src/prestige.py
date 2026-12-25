"""Prestige math and helpers (points, upgrades, bonuses)."""
from __future__ import annotations

from typing import Any, Dict

from . import milestones, quests, shop, storage, xp

PRESTIGE_MIN_LEVEL = 50
# What a prestige pays at the unlock level, and how many levels above it buy each extra point. Every
# payout quote derives from these.
PRESTIGE_POINTS_AT_UNLOCK = 2
LEVELS_PER_EXTRA_POINT = 10
START_GOLD_PER_LEVEL = 100
# Each level of the XP bonus / gold bonus upgrade adds this much percent.
UPGRADE_STEP_PERCENT = 30
# Percent of Gem luck per upgrade level (the `quest_reward` key predates the gem merge). Matches the
# step above, but kept separate as it prices a different stat.
QUEST_REWARD_STEP_PERCENT = 30
# Percent of 7-day streak rewards per Streak reward level.
STREAK_STEP_PERCENT = 30
# Percent of dungeon discovery / exploration per level of either dungeon upgrade.
DUNGEON_STEP_PERCENT = 20
# Percent of shard luck per upgrade level, the same as Gem luck.
SHARD_LUCK_STEP_PERCENT = 30
# Refinement opens one level band per level; the first costs 3 points, each next one 1 more.
REFINEMENT_FIRST_COST = 3
# Percent every item stat is raised by per Item mastery level.
ITEM_MASTERY_STEP_PERCENT = 5
ITEM_MASTERY_FIRST_COST = 3
# Stat upgrade levels, summed over all of them, that show Item mastery's row, that open its first
# level, and that each further level takes on top: one per stat, so its price keeps pace with theirs.
ITEM_MASTERY_SHOWN_AT = 7
ITEM_MASTERY_FIRST_NEEDS = 14
ITEM_MASTERY_NEXT_NEEDS = 7
# Gems of every color the first trade for an extra prestige point takes; each later one in the run
# takes one more.
GEM_TRADE_EACH = 3


def prestige_points_gain(level: int) -> int:
    """Points gained when prestiging at this level (0 below the threshold):
    PRESTIGE_POINTS_AT_UNLOCK, plus one per LEVELS_PER_EXTRA_POINT above it (50 → 2, 60 → 3)."""
    if level < PRESTIGE_MIN_LEVEL:
        return 0
    return PRESTIGE_POINTS_AT_UNLOCK + (level - PRESTIGE_MIN_LEVEL) // LEVELS_PER_EXTRA_POINT


def levels_to_next_point(level: int) -> int:
    """Levels still to climb before the payout rises by one, or 0 when there's nothing to announce
    (including exactly on a step). Below the threshold it counts to the unlock level; above, steps
    count from the unlock level."""
    if level < PRESTIGE_MIN_LEVEL:
        return PRESTIGE_MIN_LEVEL - level
    past_step = (level - PRESTIGE_MIN_LEVEL) % LEVELS_PER_EXTRA_POINT
    return (LEVELS_PER_EXTRA_POINT - past_step) % LEVELS_PER_EXTRA_POINT


def prestige_item_points(
    level: int, owned_ids: list[str], quality: dict[str, int] | None = None
) -> int:
    """Extra points the collection grants for a prestige at this level; zero below the threshold.
    Kept out of prestige_points_gain so a tome can never make a player eligible. owned_ids is
    required, so forgetting it fails loudly; `quality` is shop.quality_map."""
    if prestige_points_gain(level) <= 0:
        return 0
    return shop.prestige_bonus_points(owned_ids, quality)


def total_prestige_points_gain(
    level: int, owned_ids: list[str], quality: dict[str, int] | None = None
) -> int:
    """Points actually paid out for a prestige at this level: level payout plus item bonuses."""
    return prestige_points_gain(level) + prestige_item_points(level, owned_ids, quality)


def can_prestige(level: int) -> bool:
    """True if player can prestige in normal flow (non-admin)."""
    return prestige_points_gain(level) > 0


# Every upgrade, in the prestige window's order. A new upgrade is a row here plus the function that
# applies it; saves store only the levels bought, so a missing key reads as level 0.
UPGRADES: tuple[dict[str, Any], ...] = (
    {"key": "xp_percent", "title": "XP bonus", "effect": f"+{UPGRADE_STEP_PERCENT}% XP",
     "step": UPGRADE_STEP_PERCENT, "unit": "%"},
    {"key": "gold_percent", "title": "Gold bonus", "effect": f"+{UPGRADE_STEP_PERCENT}% gold",
     "step": UPGRADE_STEP_PERCENT, "unit": "%"},
    {"key": "quest_reward", "title": "Gem luck",
     "effect": f"+{QUEST_REWARD_STEP_PERCENT}% gem luck", "step": QUEST_REWARD_STEP_PERCENT, "unit": "%"},
    # Hidden until refinement is unlocked, when it would do nothing.
    {"key": "shard_luck", "title": "Shard luck",
     "effect": f"+{SHARD_LUCK_STEP_PERCENT}% refinement shard luck", "step": SHARD_LUCK_STEP_PERCENT,
     "unit": "%", "needs_refinement": True},
    {"key": "start_gold", "title": "Starting gold",
     "effect": f"+{START_GOLD_PER_LEVEL} gold from the start",
     "step": START_GOLD_PER_LEVEL, "unit": "g", "starting": True},  # under Boosts & unlocks
    {"key": "streak_bonus", "title": "Streak reward",
     "effect": f"+{STREAK_STEP_PERCENT}% 7-day streak rewards",
     "step": STREAK_STEP_PERCENT, "unit": "%"},
    {"key": "dungeon_discover", "title": "Dungeon discovery",
     "effect": f"+{DUNGEON_STEP_PERCENT}% chance to find a dungeon",
     "step": DUNGEON_STEP_PERCENT, "unit": "%"},
    {"key": "dungeon_explore", "title": "Dungeon exploration",
     "effect": f"+{DUNGEON_STEP_PERCENT}% faster dungeon exploration",
     "step": DUNGEON_STEP_PERCENT, "unit": "%"},
    # Under Boosts & unlocks, drawn on its own row after Starting gold (one band per level, capped).
    {"key": "refinement", "title": "Refinement", "starting": True, "own_row": True,
     "max_level": shop.REFINEMENT_BANDS_MAX, "first_cost": REFINEMENT_FIRST_COST},
    # Below Refinement, on its own row too: hidden, then locked, until enough stat levels are bought.
    {"key": "item_mastery", "title": "Item mastery", "starting": True, "own_row": True,
     "effect": f"+{ITEM_MASTERY_STEP_PERCENT}% to every item stat",
     "step": ITEM_MASTERY_STEP_PERCENT, "unit": "%", "first_cost": ITEM_MASTERY_FIRST_COST},
)


# One-time unlocks, bought once at a flat cost and kept for good. "item" is a collectible granted at
# the start of every run; "requires" is an unlock that must be bought first.
UNLOCKS: tuple[dict[str, Any], ...] = (
    {"key": "bronze_key", "title": "Bronze key", "effect": "Manual shop restock from the start",
     "cost": 5, "item": shop.KEY_BRONZE_ID},
    {"key": "silver_key", "title": "Silver key", "effect": "4 → 2h restock from the start",
     "cost": 10, "item": shop.KEY_SILVER_ID, "requires": "bronze_key"},
)


def owned_unlocks(state: Dict[str, Any]) -> set[str]:
    """Keys of the one-time unlocks bought."""
    unlocks = state.get("prestige_unlocks") or []
    return set(unlocks) if isinstance(unlocks, list) else set()


def unlock_available(state: Dict[str, Any], unlock: dict[str, Any]) -> bool:
    """True once the unlock it requires, if any, is bought."""
    required = unlock.get("requires")
    return required is None or required in owned_unlocks(state)


def keys_ever_owned(state: Dict[str, Any]) -> set[str]:
    """Item ids of the unlocks' keys held in this run or any before it."""
    recorded = state.get("keys_ever_owned")
    held = {*(recorded if isinstance(recorded, list) else ()), *(state.get("owned_collectibles") or ())}
    return held & {u["item"] for u in UNLOCKS}


def unlock_visible(state: Dict[str, Any], unlock: dict[str, Any]) -> bool:
    """Whether the window lists an unlock: once bought, or once its key has been owned in some run
    and the unlock it requires is bought."""
    if unlock["key"] in owned_unlocks(state):
        return True
    return unlock["item"] in keys_ever_owned(state) and unlock_available(state, unlock)


def more_to_unlock(state: Dict[str, Any]) -> bool:
    """True while Item mastery or a key's unlock is still hidden."""
    mastery = next(u for u in UPGRADES if u["key"] == "item_mastery")
    return not upgrade_visible(state, mastery) or not all(unlock_visible(state, u) for u in UNLOCKS)


def grant_unlock_items(state: Dict[str, Any]) -> None:
    """Add every bought unlock's item the run doesn't hold yet. An unlock whose requirement wasn't
    granted is skipped, so a key never arrives without the one below it."""
    owned_items = state.get("owned_collectibles") or []
    state["owned_collectibles"] = owned_items
    bought = owned_unlocks(state)
    granted: set[str] = set()
    for unlock in UNLOCKS:  # requirements come first
        required = unlock.get("requires")
        if unlock["key"] not in bought or (required is not None and required not in granted):
            continue
        granted.add(unlock["key"])
        item = unlock.get("item")
        if item and item not in owned_items:
            owned_items.append(item)


def buy_unlock(state: Dict[str, Any], key: str) -> bool:
    """Buy a one-time unlock; its item is granted at once. False if unknown, owned, hidden or
    unaffordable."""
    unlock = next((u for u in UNLOCKS if u["key"] == key), None)
    if unlock is None or key in owned_unlocks(state) or not unlock_visible(state, unlock):
        return False
    if not spend_prestige_points(state, unlock["cost"]):
        return False
    state["prestige_unlocks"] = sorted(owned_unlocks(state) | {key})
    grant_unlock_items(state)
    return True


def upgrade_levels(state: Dict[str, Any]) -> Dict[str, int]:
    """Level bought of every upgrade, by key; 0 for any the save doesn't hold."""
    ups = state.get("prestige_upgrades") or {}
    if not isinstance(ups, dict):
        ups = {}
    # Ensure keys exist
    return {u["key"]: int(ups.get(u["key"], 0) or 0) for u in UPGRADES}


def prestige_xp_bonus_percent(state: Dict[str, Any]) -> int:
    """Total XP bonus % from prestige upgrades."""
    ups = upgrade_levels(state)
    return UPGRADE_STEP_PERCENT * ups["xp_percent"]


def prestige_gold_bonus_percent(state: Dict[str, Any]) -> int:
    """Total gold bonus % from prestige upgrades."""
    ups = upgrade_levels(state)
    return UPGRADE_STEP_PERCENT * ups["gold_percent"]


def prestige_start_gold_bonus(state: Dict[str, Any]) -> int:
    """Extra starting gold from prestige upgrades."""
    ups = upgrade_levels(state)
    return START_GOLD_PER_LEVEL * ups["start_gold"]


def prestige_streak_bonus_percent(state: Dict[str, Any]) -> int:
    """7-day streak reward % from prestige upgrades."""
    return STREAK_STEP_PERCENT * max(0, upgrade_levels(state).get("streak_bonus", 0))


def prestige_quest_reward_bonus_percent(state: Dict[str, Any]) -> int:
    """Total quest reward bonus % from prestige upgrades."""
    ups = upgrade_levels(state)
    return QUEST_REWARD_STEP_PERCENT * ups["quest_reward"]


def prestige_dungeon_discover_percent(state: Dict[str, Any]) -> int:
    """Chance to find a dungeon % from prestige upgrades."""
    return DUNGEON_STEP_PERCENT * upgrade_levels(state)["dungeon_discover"]


def prestige_dungeon_explore_percent(state: Dict[str, Any]) -> int:
    """Faster dungeon exploration % from prestige upgrades."""
    return DUNGEON_STEP_PERCENT * upgrade_levels(state)["dungeon_explore"]


def available_prestige_points(state: Dict[str, Any]) -> int:
    """Points available to spend in the prestige shop."""
    total = int(state.get("prestige_points_total", 0) or 0)
    spent = int(state.get("prestige_points_spent", 0) or 0)
    avail = total - spent
    return max(0, avail)


def upgrade_cost(current_level: int, key: str = "") -> int:
    """Cost in prestige points for the next level of an upgrade: its first_cost (1 unless set),
    then one more per level."""
    upgrade = next((u for u in UPGRADES if u["key"] == key), {})
    return int(upgrade.get("first_cost", 1)) + max(0, int(current_level))


def refinement_bands(state: Dict[str, Any]) -> int:
    """Level bands refinement is unlocked for: 1 opens 1–30, 2 opens 31–60 too, and so on."""
    return max(0, min(shop.REFINEMENT_BANDS_MAX, upgrade_levels(state)["refinement"]))


def refinement_max_level(state: Dict[str, Any]) -> int:
    """The highest item level refinement reaches now, 0 before it's unlocked."""
    return refinement_bands(state) * shop.CRAFT_LEVELS_PER_GEM


def stat_upgrade_levels(state: Dict[str, Any]) -> int:
    """Levels bought across the stat upgrades, those under Boosts & unlocks left out."""
    levels = upgrade_levels(state)
    return sum(levels[u["key"]] for u in UPGRADES if not u.get("starting"))


def item_mastery_percent(state: Dict[str, Any]) -> int:
    """Percent every item stat is raised by."""
    return ITEM_MASTERY_STEP_PERCENT * max(0, upgrade_levels(state)["item_mastery"])


def item_mastery_levels_needed(state: Dict[str, Any]) -> int:
    """Stat upgrade levels still to buy before the next Item mastery level opens, 0 once it has."""
    level = max(0, upgrade_levels(state)["item_mastery"])
    needs = ITEM_MASTERY_FIRST_NEEDS + ITEM_MASTERY_NEXT_NEEDS * level
    return max(0, needs - stat_upgrade_levels(state))


def upgrade_visible(state: Dict[str, Any], upgrade: dict[str, Any]) -> bool:
    if upgrade["key"] == "item_mastery":
        return (
            item_mastery_percent(state) > 0
            or stat_upgrade_levels(state) >= ITEM_MASTERY_SHOWN_AT
        )
    return not upgrade.get("needs_refinement") or refinement_bands(state) >= 1


def prestige_shard_luck_percent(state: Dict[str, Any]) -> int:
    """Total shard luck % from prestige upgrades."""
    return SHARD_LUCK_STEP_PERCENT * upgrade_levels(state)["shard_luck"]


def spend_prestige_points(state: Dict[str, Any], cost: int) -> bool:
    """Spend prestige points if available. Returns True on success."""
    if cost <= 0:
        return True
    total = int(state.get("prestige_points_total", 0) or 0)
    spent = int(state.get("prestige_points_spent", 0) or 0)
    if spent + cost > total:
        return False
    state["prestige_points_spent"] = spent + cost
    return True


def buy_upgrade(state: Dict[str, Any], key: str) -> bool:
    """Buy the next level of one upgrade; starting gold also pays out at once. False if unaffordable,
    maxed, locked or hidden."""
    upgrade = next((u for u in UPGRADES if u["key"] == key), None)
    if upgrade is None or not upgrade_visible(state, upgrade):
        return False
    ups = state.get("prestige_upgrades") or {}
    level = int(ups.get(key, 0) or 0)
    if "max_level" in upgrade and level >= upgrade["max_level"]:
        return False
    if key == "item_mastery" and item_mastery_levels_needed(state) > 0:
        return False
    if not spend_prestige_points(state, upgrade_cost(level, key)):
        return False
    ups[key] = level + 1
    state["prestige_upgrades"] = ups
    if key == "start_gold":
        state["money"] = state.get("money", 0) + START_GOLD_PER_LEVEL
    return True


def gem_trade_each(state: Dict[str, Any]) -> int:
    """Gems of every color the next trade takes. Pending points reset on prestige, and so does this."""
    return GEM_TRADE_EACH + int(state.get("pending_prestige_points_from_gems", 0) or 0)


def can_trade_gems(state: Dict[str, Any]) -> bool:
    gems = state.get("gems", shop.default_gems())
    each = gem_trade_each(state)
    return all((gems.get(c, 0) or 0) >= each for c, _ in shop.GEM_COLORS)


def trade_gems_for_point(state: Dict[str, Any]) -> bool:
    """Spend gem_trade_each of every color for a point paid out at the next prestige."""
    if not can_trade_gems(state):
        return False
    each = gem_trade_each(state)
    gems = state.get("gems", shop.default_gems())
    for c, _ in shop.GEM_COLORS:
        gems[c] = max(0, (gems.get(c, 0) or 0) - each)
    state["gems"] = gems
    state["pending_prestige_points_from_gems"] = (
        int(state.get("pending_prestige_points_from_gems", 0) or 0) + 1
    )
    return True


def perform_prestige(col: Any = None, force: bool = False) -> bool:
    """Bank this run's points and save a fresh run that keeps prestige meta and the milestone track.
    Returns False, saving nothing, when there is nothing to gain and not forced."""
    data = storage.load()
    # From total_xp, so preview and actual gain use the same level.
    level = xp.level_from_total_xp(int(data.get("total_xp", 0) or 0))
    gain = total_prestige_points_gain(
        level, data.get("owned_collectibles") or [], shop.quality_map(data)
    )
    if not force and gain <= 0:
        return False
    pending_from_gems = int(data.get("pending_prestige_points_from_gems", 0) or 0)
    new_state = storage._default_state()
    new_state["total_xp"] = 0
    new_state["level"] = 1
    new_state["prestige_count"] = (data.get("prestige_count", 0) or 0) + 1
    new_state["prestige_points_total"] = (
        int(data.get("prestige_points_total", 0) or 0) + max(0, gain) + pending_from_gems
    )
    new_state["prestige_points_spent"] = int(data.get("prestige_points_spent", 0) or 0)
    new_state["prestige_upgrades"] = data.get("prestige_upgrades") or {}
    new_state["prestige_unlocks"] = sorted(owned_unlocks(data))
    # Written only here: until a prestige takes them, the collection itself holds this run's keys.
    new_state["keys_ever_owned"] = sorted(keys_ever_owned(data))
    grant_unlock_items(new_state)
    # The track persists (two objectives ask for prestiges), so the prestige is counted on the kept
    # state. No collection: streak fields are still defaults, and a recharge would write a 0-day charge.
    if isinstance(data.get("milestones"), dict):
        new_state["milestones"] = data["milestones"]
    milestones.note_event(new_state, milestones.OBJ_PRESTIGE)
    milestones.advance_if_complete(new_state)
    # Settings a wipe keeps plus what a prestige keeps on top; see storage.
    storage.carry_prestige_keys(data, new_state)
    new_state["money"] = new_state.get("money", 0) + prestige_start_gold_bonus(new_state)
    try:
        # Today's quests are kept (see storage); XP and gold follow the new stats on their own.
        quests.reroll_unfinished_gems(new_state)
        quests.ensure_daily_quests(new_state, col=col)
    except Exception:
        pass
    storage.save(new_state)
    _clear_undo_buffer()
    return True


def _clear_undo_buffer() -> None:
    """Drop the old run's undo deltas, or Ctrl+Z would reopen a paid quest against the new run."""
    try:
        from aqt import mw

        if mw is not None:
            mw._collectquest_undo_state = []
    except Exception:
        pass
