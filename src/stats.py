"""Standing bonuses by stat, as the windows list them: the collection's own, or every source
summed."""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from . import dungeon, milestones, review_rewards, shop, streak

# The stats on each of the three gray lines, by their shop.EFFECT_PHRASES key: XP and gold, both
# lucks with the streak bonus, then the dungeon pair, which is long enough to need its own line.
STAT_LINES = (
    ("xp_bonus_percent", "xp_flat", "gold_bonus_percent", "gold_flat"),
    ("luck_gem_chance_percent", "luck_shard_chance_percent", "streak_reward_bonus_percent"),
    ("dungeon_discover_percent", "dungeon_explore_percent"),
)


def item_stats(
    owned: list, quality: dict | None = None, boost: float = 1.0
) -> dict[str, float]:
    """What the owned items alone add up to, keyed as shop.EFFECT_PHRASES is. `quality` is
    shop.quality_map, `boost` shop.item_stat_boost."""
    return {key: shop._sum_effect(owned, key, quality, boost) for line in STAT_LINES for key in line}


def _compounded(total: float, accumulator: float) -> float:
    """A total the accumulator multiplies, to one decimal, half up (else e.g. +145.25%); left exact
    while it adds nothing, so Stats matches the Items window."""
    if not accumulator:
        return total
    return float(Decimal(repr(round(total, 6))).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def total_stats(data: dict[str, Any]) -> dict[str, float]:
    """Items, prestige and a live dungeon pity bonus summed, the accumulator multiplied into XP and
    gold. Buffs stay out: they have their own section and most scale something narrower."""
    owned = data.get("owned_collectibles") or []
    quality, boost = shop.quality_map(data), shop.item_stat_boost(data)
    return {
        "xp_bonus_percent": _compounded(
            review_rewards.total_xp_bonus_percent(data, owned),
            milestones.accumulator_percent(data),
        ),
        "xp_flat": shop.xp_flat(owned, quality, boost),  # items are its only source, as for gold_flat
        "gold_bonus_percent": _compounded(
            review_rewards.total_gold_bonus_percent(data, owned),
            milestones.accumulator_gold_percent(data),
        ),
        "gold_flat": shop.gold_flat(owned, quality, boost),
        "luck_gem_chance_percent": review_rewards.gem_luck_percent(data, owned),
        "luck_shard_chance_percent": review_rewards.shard_luck_percent(data, owned),
        "streak_reward_bonus_percent": streak.reward_bonus_percent(data),
        "dungeon_discover_percent": (
            dungeon.discover_bonus_percent(data) + dungeon.discover_pity_percent(data)
        ),
        "dungeon_explore_percent": (
            dungeon.explore_bonus_percent(data) + dungeon.live_explore_pity_percent(data)
        ),
    }
