# Player guide

## The basics

By far the biggest driver of your progress is you simply doing your Anki reviews. You'll start gaining XP and levels. Along the way you earn gold and gems, spend them in a shop on collectible items, and those in turn make you earn more in the future.

The first thing you'll notice is a bar that appeared at the bottom of your Anki window. What you see there is customizable from `CollectQuest` → `Options` → `Interface`.

The game's "day" starts at whatever Anki's `Preferences → Scheduler → Next day starts at` setting considers a new day. Reviews you do on your phone count too, as soon as you sync.

## XP per review

Every button earns something. How much depends on the difficulty that was either assigned to you at the start or what you picked in Options window. Steady is considered "normal" difficulty. Casual earns 30% more XP per review, Heavy User 30% less. These are global modifiers.

Answering a review with `Again` is worth 20% of `Good` and `Hard` 50%, on every difficulty.

| Difficulty | Again | Hard | Good | Easy |
|---|---|---|---|---|
| Casual | 1.82 | 4.55 | 9.1 | 10.92 |
| Steady | 1.4 | 3.5 | 7 | 8.4 |
| Heavy User | 0.98 | 2.45 | 4.9 | 5.88 |

Fractions are never thrown away. If an answer is worth 3.5 XP you'll get 3, 4, 3, 4
and so on; the leftovers are saved up and added once they make a whole point.

Using Anki's undo feature (`Ctrl+Z`) takes back what the answer gave you — XP, gold, gems, and any quest progress it made. This add-on intentionally ignores Anki's redo feature, so if you want the card to count again, answer it again rather than redoing it.

## Levels

Level 2 takes 100 XP, and each level after that 20 more than the last. Leveling up awards 20 gold and has a 15% chance of a gem. There is no level cap, but after level 50 you might consider the [prestige](#prestige) feature. In the `CollectQuest` window there's a picture of your house that changes as you level up. It stops changing at **level 153**.

## Daily quests

Two quests are rolled each day, sized from the reviews Anki has actually scheduled for you,
so a quest can never ask for more than Anki will hand you. You'll never get two of the same
kind on one day. A third, bonus quest, tasking you with completing all your due reviews, will be there every day.

| Quest | What it asks for | XP | Gold | Gem |
|---|---|---|---|---|
| Review cards (all decks) | 30–70% of due, at least 30 | 60–220 | 16–48 | 14–30% |
| Review cards (one deck) | 30–70% of deck's due, at least 30 | scaled by deck size | scaled likewise | scaled likewise |
| Get answers correct | 15–30% of due, at least 15 | 70–160 | 16–36 | 14–22% |
| Study new cards | 3–5 new cards, smaller targets more likely | 50–100 | 12–24 | 14% |
| Bonus quest | every card Anki had due | 120 | 20 | 10% |

Every answer counts towards "Review cards" quests, including `Again` — but only on reviewed cards, not new. 
"Get answers correct" quest is advanced with `Good` or `Easy` answers, on both reviews and new cards.
"Study new cards" is offered only when your collection has at least 3 new cards (suspended and buried
ones don't count), and never asks for more than it has.

### Deck-specific quest requirement

A deck qualifies only if all of these hold:

- Its share of the day's due is **between 15% and 90%** — any smaller and the quest would be
  trivial, any larger and it would just repeat the all-decks quest.
- It has **at least 30 cards due**, so the quest can never ask for more than the deck holds.
- It isn't a filtered deck.
- It isn't blacklisted in Options window.

Deck counts include subdecks, exactly as the deck list shows them, so a quest for a parent
deck also counts reviews done in its children. You can freely rename your deck (quest label will update), but deleting a deck will cancel the quest for that deck.

### Bonus quest

Any day you have reviews due, there will be a third, bonus quest. It tasks you with completing all your due reviews for the day. This is decided when Anki is opened for the first time of the day. Learning new cards won't contribute to this objective.

Taking cards off today's schedule afterwards — suspending, burying, deleting, setting a due date, or limiting reviews in Custom Study or in deck options — lowers the objective by that many cards, but at most 70% of the day can be taken off this way. Past that the bonus quest is out of reach for the day. Bringing enough cards back or reviewing ahead using Custom Study makes the bonus quest completable again.

## Gems

Gems are the game's second currency. Their main use is crafting. Later on they can also be
traded for XP once there's nothing left to craft, or for prestige points once you can
[prestige](#prestige). They come in five colors: blue, green, pink, purple and yellow.

Crafting gives you an item you don't own yet, drawn from everything unlocked at your level.
Recent unlocks are strongly favored: an item that unlocks at your current level is 16 times as
likely as one from 15 or more levels back.

Your next craft is picked in advance and stays the same until you craft it, so waiting for a
level-up won't change it. The item stays hidden, but
the Craft button specifies its level range and price, e.g. `Craft a level 61–90 item (3 of each)`.
It costs one gem of each color for every 30 levels of the item's unlock level, rounded up:

| Item unlocks at | Price |
|---|---|
| Level 1–30 | 1 of each color |
| Level 31–60 | 2 of each color |
| Level 61–90 | 3 of each color |
| Level 91–120 | 4 of each color |
| Level 121–150 | 5 of each color |

If the item leaves the pool before you craft it, for example because you bought it for gold, a
new one is picked. The same happens with "Craft gem-only items first" when a level-up unlocks a
gem-only item you don't own yet, since that item now takes priority.

| Where gems come from | What you get |
|---|---|
| Shop | 30 gold for a random color, 45 for the color on offer, 60 for the one you have fewest of |
| Leveling up | One guaranteed gem every 5th level, plus a 15% chance on any level-up |
| Daily quest reward | Some quests award a gem alongside their gold, decided when the quest is rolled |
| 7-day streak | 2 gems on a gem week, raised by the 7-day streak reward stat |

Every one of those except the shop is improved by **gem luck** from your items, so gems compound:
more gems means more crafted items, which means more luck. On every 5th level the guaranteed gem
stacks on top of the level-up roll, so a single level can award more than one.

## Streak

Your streak is read from Anki's own review history, but it can only be as long as the number of days
since you launched CollectQuest for the first time. Every 7 days in a row gives one reward.

| Type | Reward | Raised by |
|---|---|---|
| XP | 600 XP | XP % |
| Gems | 2 gems | Gem luck % |
| Gold | 60 gold | Gold % |

Breaking a streak resets the count, but a sync that fills in a missed day repairs it.

## Shop

The shop opens once you've passed **10 reviews** for the day, and offers **3 slots**. Each slot is
drawn by weight from everything on offer, and nothing appears twice. When few items are left, the
other offers fill the remaining slots.

| Offer | Weight |
|---|---|
| Each item you can buy | 10 |
| Gem of an unknown color | 5 |
| Gem of a visible color | 4 |
| Gem of the color you have fewest of | 4 |
| [Refinement shard](#refinement-shards) | 8 |
| [Magnet](#magnets) | 2 |

- **Gems** come in 3 offers: 30 gold for a random color that is unknown to the buyer, 45 for a random color that is visible   
  to the buyer, or 60 for the one you have fewest of.
- **Fine items.** An item on offer has a 5% chance to be [Fine](#item-quality), except items granting prestige points, at the normal price.
- **Refinement shards** for 50 gold each, once [refinement](#refinement) is unlocked.
- **Crafting** makes an item you don't own yet, for one gem of each color per 30 levels of its
  unlock level. Some items can *only* be obtained this way — they have no gold price. A craft has
  a 5% chance to come out [Fine](#item-quality), except items granting prestige points. See [Gems](#gems).
- **Trading gems** needs the Prism. It trades the color you have most of for the one you have
  fewest of: 2 for 1 at the start of each day, then one more gem for every trade after that.
- **Automatic restock** happens every 4 hours for everyone, with no key needed. A Silver key
  halves that to every 2 hours. An update of the add-on also restocks the shop.
- **Manual restock** needs at least a Bronze key. That gives you one free restock a day (two with the
  Golden key), after which each costs 15 gold, rising by 15 every time until the next day.
- **Trading for XP** opens for each currency once it has nothing left to buy, at any level. Once you
  own every item sold for gold, you can trade all your gold for XP at 3 XP per gold piece. Once you
  own every item crafting can make, you can trade all your gems for XP at 90 XP each. Gems stay on
  sale either way. XP from either trade will reduce the gold on the following level up by the same share, for example if 80% of a level's XP came from
  trading, the gold on level up will only be 20%. Level-up gems aren't affected.

## Stats

Every item's effect is built from the stats below. There is nothing to equip and there are no
slots — owning an item is the same as using it, and everything you own counts at once.

| Stat | What it does |
|---|---|
| **XP %** | Raises XP from reviews, daily quests and streak rewards. |
| **XP per review** | Added to a card's value before the button share is taken, so `Good` gains the full amount and `Again` a fifth of it. Answers only — it does not touch quest rewards. |
| **Gold %** | Raises gold from daily quests, level-ups and streak rewards. |
| **Gold per level** | Added to the 20 gold of every level-up, before gold % applies. |
| **Gem luck %** | Multiplies every gem chance in the game. |
| **Shard luck %** | Multiplies every [Refinement shard](#refinement-shards) chance. Shards bought in the shop are unaffected. |
| **7&#8209;day&nbsp;streak&nbsp;reward&nbsp;%** | Raises every 7-day streak reward. |
| **Prestige points** | Grants an extra point each time you [prestige](#prestige), on top of the points your level gives. |
| **Chance&nbsp;to&nbsp;find&nbsp;a&nbsp;dungeon** | Raises the chance an answered card uncovers a [dungeon](#dungeons) entrance. |
| **Faster&nbsp;dungeon&nbsp;exploration** | On average, each stage inside a dungeon takes less reviews to move on from. |

Stats can be fractions once [item quality](#item-quality) or [Item mastery](#item-mastery) multiplies them, e.g. +1.25% XP.

The **Stats** window, opened with the `▸` beside the Stats heading in the CollectQuest window, shows each stat's total from everything that raises it: your items, [prestige](#prestige) stat upgrades, and the [dungeon](#dungeons) bonus that builds up from the 100th answer with nothing found, while it's active. XP and gold also include the [streak accumulator](#streak-accumulator), multiplied on top. [Temporary buffs](#temporary-buffs) aren't counted — they're listed in their own section of the same window.

Once gem luck % is applied to the base gem chance, the final chance pushed past 100% awards one gem outright and rolls what's left over for another, so 120% is a guaranteed gem plus a 20% shot at a second — no luck is ever wasted.

## Items

111 items in total, from three places: the shop, gem crafting, and [dungeon](#dungeons) treasure.
6 items improving the shard luck stat only appear once [refinement](#refinement-shards) is unlocked.
An item can only be owned once, and the stats of all your items add up.

The CollectQuest window shows how many you have. The `▸` button beside the heading opens a separate window with full list of owned items and what their stats alone add up to.

### Bought with gold (69)

Available in the shop once you reach the listed level. Most can also turn up from gem crafting (**Craftable** column).

| Item | Level | Gold | Craftable | Effect |
|---|---|---|---|---|
| Cup | 1 | 25g | yes | +1g per level |
| Package | 1 | 28g | yes | +3% gem luck |
| Stone | 1 | 18g | yes | +1% XP |
| Bracelet | 2 | 40g | yes | +1g per level, +1% XP |
| Red potion | 2 | 40g | yes | +2% XP |
| Fish | 3 | 42g | yes | +5% gem luck |
| Hard tooth | 5 | 45g | yes | +1g per level, +5% 7-day streak reward |
| Poison tooth | 5 | 50g | yes | +5% gem luck |
| Red teeth | 5 | 48g | yes | +1g per level, +2% gold |
| Axe | 8 | 60g | yes | +2% XP, +1% gold |
| Crystal | 8 | 65g | yes | +3% XP |
| Wood shield | 8 | 70g | yes | +2% gem luck, +1g per level |
| Hammer | 10 | 80g | yes | +2g per level |
| Red potion II | 10 | 75g | yes | +3% XP |
| Bronze key | 12 | 120g | yes | Lets you restock the shop: 1 free/day, then 15g+ |
| Strong axe | 14 | 95g | yes | +2% XP, +2% gold |
| Blue potion | 15 | 140g | yes | +1 XP per review |
| Smoke pipe | 15 | 90g | yes | +12% chance to find a dungeon |
| Strong hammer | 16 | 120g | yes | +2g per level, +5% gold |
| Training shield | 16 | 130g | yes | +12% shard luck |
| Lucky clover | 18 | 333g | yes | +10% gem luck |
| Compass | 20 | 155g | no | +20% chance to find a dungeon |
| Crystal ball | 22 | 220g | no | +12% faster dungeon exploration |
| Great axe | 22 | 150g | yes | +4% XP, +3% gold |
| Red potion III | 22 | 145g | yes | +5% XP |
| Great hammer | 24 | 190g | yes | +8% gold |
| Red gem | 25 | 200g | yes | +15% 7-day streak reward, +5% gem luck |
| Dragon teeth | 26 | 200g | yes | +8% gem luck |
| Gold ring | 30 | 250g | yes | +10% gold |
| Treasure map | 30 | 250g | no | +30% chance to find a dungeon |
| Miner's torch | 32 | 280g | no | +15% faster dungeon exploration |
| Epic axe | 35 | 290g | yes | +6% XP, +4% gold |
| Red potion IV | 35 | 280g | yes | +8% XP |
| Blue potion II | 40 | 340g | yes | +2 XP per review |
| Delver's ring | 40 | 360g | no | +18% faster dungeon exploration |
| Epic hammer | 40 | 300g | yes | +5g per level, +6% gold |
| Snow banner | 40 | 350g | no | +20% 7-day streak reward, +8% gold |
| Cudgel | 42 | 380g | yes | +18% shard luck, +5% XP |
| Sword | 45 | 350g | yes | +16% gem luck |
| Flail | 48 | 420g | yes | +20% shard luck, +12% faster dungeon exploration |
| Scout's bracers | 50 | 450g | yes | +25% chance to find a dungeon, +6% XP |
| Red potion V | 55 | 420g | yes | +10% XP |
| Spelunker's rope | 55 | 480g | no | +20% faster dungeon exploration, +3% XP |
| Tankard | 55 | 470g | yes | +25% shard luck, +6% gold |
| Crown | 60 | 500g | yes | +4% XP, +8% gold |
| Meat feast | 65 | 380g | no | +3% XP, +7g per level |
| Blue potion III | 70 | 645g | yes | +3 XP per review |
| Shield | 70 | 550g | yes | +8% XP, +4% gold |
| Falcon bow | 72 | 520g | yes | +24% gem luck |
| Cartographer's kit | 75 | 650g | no | +20% faster dungeon exploration, +20% chance to find a dungeon |
| Reinforced shield | 78 | 650g | no | +12% gold, +6% XP |
| Legendary hammer | 80 | 580g | yes | +18% gold |
| Legendary axe | 85 | 800g | yes | +15% XP, +5% gold |
| Candle of Focus | 90 | 750g | no | +32% gem luck |
| War hammer | 90 | 900g | no | +20% gold, +2% XP |
| Battle axe | 95 | 900g | no | +17% XP, +5% gold |
| Grappling hook | 95 | 950g | no | +20% faster dungeon exploration, +12% gold |
| Piggy bank | 95 | 900g | no | +8g per level, +15% gold |
| Blue potion IV | 100 | 1100g | yes | +4 XP per review |
| Chronicle of Ascension | 100 | 1500g | no | +1 prestige point per prestige, +5% XP |
| Elixir of Insight | 100 | 1100g | no | +12% XP, +8% gem luck |
| Witch's hat | 100 | 1100g | no | +40% chance to find a dungeon, +16% gem luck |
| Royal banner | 105 | 1000g | no | +30% 7-day streak reward, +12% XP |
| Enchanted lamp | 110 | 900g | no | +14% gold, +20% gem luck |
| Obsidian axe | 110 | 1200g | no | +25% faster dungeon exploration, +10% XP |
| Dragonbone axe | 115 | 1200g | yes | +20% XP, +6% gold |
| Titan's hammer | 120 | 1200g | yes | +24% gold, +3% XP |
| Prospector's pick | 125 | 1300g | no | +25% faster dungeon exploration, +25% chance to find a dungeon |
| Blue potion V | 130 | 1750g | yes | +5 XP per review |

### Obtainable with gems only (26)

These never appear for sale. The only way to get one is [crafting](#gems), priced by the item's
level.

| Item | Level | Effect |
|---|---|---|
| Leaf | 8 | +6% gem luck |
| Island | 12 | +10% 7-day streak reward, +2% XP |
| Lucky necklace | 14 | +2% XP, +2% gold |
| Blue ring | 18 | +5% XP |
| Silver key | 22 | New stock every 2 hours instead of 4 |
| Lantern | 25 | +25% faster dungeon exploration |
| Coin chest | 30 | +10g per level, +5% gold |
| Sickle | 30 | +15% shard luck, +8% gem luck |
| Steel spaulders | 35 | +4% XP, +5g per level |
| Oath ring | 35 | +15% 7-day streak reward, +5% XP |
| Skull | 40 | +10% gold, +10% gem luck |
| Prism | 40 | Lets you trade gems in the shop |
| Golden key | 45 | 2 free restocks per day instead of 1 |
| Trophy cup | 50 | +6g per level, +8% gold |
| Void's eye | 50 | +6% XP, +6% gold, +10% gem luck |
| Blue shield | 55 | +40% gem luck |
| Palm tree | 60 | +18g per level |
| Hourglass | 60 | +30% faster dungeon exploration |
| Librarian's candle | 65 | +15% faster dungeon exploration, +12% gem luck |
| Gemstone | 70 | +12% gold, +13% gem luck |
| Spear | 70 | +30% shard luck, +15% chance to find a dungeon |
| Rune gemstone | 80 | +10% XP, +10% gold |
| Tome of Beginnings | 90 | +1 prestige point per prestige |
| Ancient coin | 95 | +22g per level |
| Pilgrim's locket | 120 | +45% chance to find a dungeon, +15% 7-day streak reward |
| Dragon heart | 130 | +12% XP, +12% gold, +15% gem luck |

### Found in dungeons (16)

A [dungeon](#dungeons) treasure is the only place they come from. A dungeon never awards the same one twice, in either tier, and may add a [bonus item](#treasure-room). Some are rarer than others.

Each comes in two tiers. Tier 1 can drop at any level. Tier 2
starts dropping once you reach the specific item's tier 2 level, and until you own it, it takes the place of its tier 1 version, even if you
don't own that one yet. Once you own tier 2, tier 1 can drop again. Which item and tier you
get is decided when the branching offering it appears.

| Item | Chance | Level | Effect | Tier 2 level | Tier 2 effect |
|---|---|---|---|---|---|
| Bronze helm | 18% | 30 | +7% XP | 60 | +11% XP |
| Mushroom | 18% | 45 | +9% XP | 90 | +16% XP |
| Slingshot | 15% | 25 | +3g per level, +7% gold | 50 | +6g per level, +11% gold |
| Poison | 12% | 20 | +11% faster dungeon exploration | 40 | +16% faster dungeon exploration |
| Winged shoes | 12% | 40 | +38% chance to find a dungeon | 80 | +50% chance to find a dungeon |
| Skull scroll | 9% | 35 | +15% faster dungeon exploration | 70 | +24% faster dungeon exploration |
| Loot bag | 9% | 30 | +5% gold, +8% gem luck | 60 | +8% gold, +12% gem luck |
| Red-eyed skull | 6% | 60 | +20% gem luck | 120 | +36% gem luck |

Like everything else in your collection they are lost when you [prestige](#prestige), and go back
into the pool to be found again.

### Keys are a special case

Apart from the Prism, the three keys are the only items that grant no stats at all. Instead of making your rewards
bigger, they change how the shop behaves — and unlike everything else, they have to be collected
in order.

| Key | Level | How to get it | What it does |
|---|---|---|---|
| Bronze | 12 | 120 gold, crafting, or a [prestige unlock](#prestige) | Unlocks manual restocking: 1 free a day, then 15 gold, rising by 15 each time that day |
| Silver | 22 | Crafting, requiring Bronze, or a [prestige unlock](#prestige) | Shop restocks by itself every 2 hours instead of 4 |
| Golden | 45 | Crafting, requiring Silver | 2 free manual restocks a day instead of 1 |

Owning a higher tier key doesn't interfere with the effects of the previous tiers.

## Item quality

Items come in three qualities. The quality goes in front of the name, which is colored to match:

| Quality | Stats | Where it comes from |
|---|---|---|
| Normal | as listed | The shop and gem crafting |
| **Fine** (green) | ×1.25 | 5% of shop offers and crafts, 70% of dungeon items, or [refining](#refinement) a Normal item |
| **Superior** (purple) | ×1.6 | 30% of dungeon items, refining a Fine item, or a lucky refine |

For example a Fine Stone gives +1.25% XP instead of +1%. A Fine shop offer costs the same as a
Normal one. A dungeon item's quality is revealed in the treasure room.

The keys and the Prism have no stats, so they're always Normal. Prestige points aren't multiplied
either: each quality adds **+1 point** instead, but their refinement is 5 times more expensive than other items in the same level range.
Items granting prestige are always bought/crafted in normal quality.

Like the items themselves, quality is lost when you [prestige](#prestige).

### Refinement

Refinement is unlocked through [prestige](#prestige), one 30-level range at a time: the first level lets you
refine items up to level 30, the second up to 60, and so on up to 150.

It raises an owned item by one quality step: Normal to Fine, then Fine to Superior. It always
succeeds. It is done in the Items window by clicking a `Refine` button next to the item you want to refine.
The price is in [refinement shards](#refinement-shards): one for every 30 levels of the item's level. The
step from Fine to Superior costs twice that.

Once [milestone](#milestones) #17 is done, lucky refinements become possible. Refining a Normal item has a 10% chance to
make it Superior right away, for the price of the Fine step alone.

The items adding an extra prestige point cost **5 times** as much to refine:

| Item | To Fine | To Superior |
|---|---|---|
| Tome of Beginnings | 15 shards | 30 shards |
| Chronicle of Ascension | 20 shards | 40 shards |

### Refinement shards

Shards are the currency used in the refinement process. They only start appearing once refinement is unlocked, and like
gold and gems they're lost when you prestige. Your shards are shown after your gems in the bottom bar and in the Items window.

| Where shards come from | What you get |
|---|---|
| [Shards pathway](#branching-pathways) in dungeons | 100–150% shard chance, improved by shard luck |
| [Unmarked path](#branching-pathways) | Sometimes shards instead of gold or gems |
| Shop | 50 gold for 1 shard |

**Shard luck** comes from 6 items and a prestige upgrade, and works like gem luck: a chance past
100% gives one shard for sure and rolls the rest for another.

The items with shard luck are hidden and unobtainable until you unlock refinement. Until then you can still complete the collection of available items.

## Milestones

**Unlocks at level 10.** Once you've [prestiged](#prestige) it stays unlocked no matter what level you drop back to.

17 goals worked through one at a time, in a fixed order. Each gives a reward, and the next
one only opens when the current one is done. **Counters start from zero the moment a milestone
opens** — nothing you did before it counts.

The `CollectQuest` panel shows the one you're on. The `▸` button beside it opens the full track.

| # | Goal | Reward |
|---|---|---|
| 1 | Reach a new 4-day streak | Streak accumulator, +5% cap |
| 2 | Complete the bonus quest 3 times | Bonus quest XP +15% |
| 3 | Complete both daily quests 5 times | Craft gem-only items first |
| 4 | Reach a new 8-day streak | Bonus quest can award buffs (20%) |
| 5 | Craft 3 items | Accumulator to +10% cap |
| 6 | Complete the bonus quest 5 times | Quest reroll, once a week |
| 7 | Complete both daily quests 10 times | Shop offers 4 items |
| 8 | Prestige 2 times | Magnets appear in the shop |
| 9 | Reach a new 12-day streak | Accumulator also boosts gold |
| 10 | Craft 6 items | Bonus quest buff award chance to 25% |
| 11 | Complete the bonus quest 7 times | Bonus quest gold +20% |
| 12 | Complete both daily quests 15 times | Accumulator to +15% cap |
| 13 | Complete the bonus quest 10 times | Bonus quest buff award chance to 30% |
| 14 | Prestige 4 times | Accumulator to +20% cap |
| 15 | Loot 3 items from dungeons | Dungeons bigger by 1 branching |
| 16 | Reach a new 16-day streak | Buffs last 4 days |
| 17 | Refine 10 items to Superior | Refining can skip to Superior (10%) |

**Quest reroll** puts a `⟳` button on each unfinished daily quest once #6 is done. It swaps that
quest for a different kind, keeping the other one and its progress, and can be used once every
7 days. It only swaps to a quest that can still be finished today: at least its smallest
possible target must remain (due reviews, or new cards present in the collection), and the target it
rolls is capped at what remains. The reroll button can even be disabled if no other quest kind is completable today.

**Craft milestones state their position** rather than shrinking or quietly completing. If fewer
items remain craftable than the milestone still needs, the row reads `(will require prestiging)` —
prestiging empties your collection and so refills the pool. A level-up can take the note back off
by unlocking new items.

**Craft gem-only items first** narrows crafting to the 24 items that have no gold price — the ones
crafting is the only route to — at the usual cost. Once you own all of those that have unlocked at
your level, crafting goes back to drawing from everything.

**Loot 3 items from dungeons** counts every item a treasure pays, so a [bonus item](#treasure-room) counts too.

**Refine 10 items to Superior** counts every [refinement](#refinement) that makes an item Superior, whatever the item's level. A Fine step doesn't count, and neither does a Superior item found in a dungeon.

Milestones aren't affected by prestiging. They're supposed to be long-term goals rather than repeating objectives within a single prestige run.

### Streak accumulator

Unlocked by the first milestone and charges **1% per day**, up to a cap, and is lost when the streak breaks. Stat bonuses from the accumulator are multiplicative with your other stat sources.

Streak accumulator has to be progressively charged, so **it starts from 1 charge on the day you unlock it**, 
even if you already have a long streak going — the same rule every milestone objective follows.
The same applies when a cap raise is unlocked — it won't jump up in charges by more than 1 a day.

Once milestone #9 is done and its 5 magnets are found, the same charge multiplies your **gold** bonus as well.
You can see the current charge under **Streak accumulator** in the [Stats](#stats) window.

### Temporary buffs

From milestone #4 on, completing the bonus quest can award a buff. It lasts **3 days**, or 4 once
milestone #16 is done. The day it's awarded on doesn't count, so a 3-day buff awarded today runs
for the rest of today and the next 3 days. The chance is 20%, rising to 25%
and then 30% as more milestones are completed. Running buffs are listed under **Temporary buffs** in the
[Stats](#stats) window.

| Buff | Group | What it does |
|---|---|---|
| Reviews give 20% more XP | Reviews | Reviews only — quest and streak rewards are unaffected. Multiplies the XP after all other bonuses |
| Double quest rewards, bonus quest included | Quests | Doubles their XP, gold and gems |
| Everything in the shop costs 25% less gold | Shop | Items, gems, shards, magnets and paid restocks |
| Crafting skips your scarcest gem color | Crafting | The color you have fewest of is free |
| Every gem reward is the most-needed color | Crafting | Changes which gem arrives, never how many |
| Double gem rewards | Crafting | Every gem you're *awarded* — shop purchases are unaffected |
| All dungeon progression is 30% faster | Dungeons | Multiplies both dungeon progression stats by 1.3. Not awarded below level 15 |
| Double shard rewards | Dungeons | Every [shard](#refinement-shards) you're *awarded* — shop purchases are unaffected. Not awarded before refinement is unlocked |

**Only one buff per group runs at a time**. Different groups can run together. 
Doublers don't compound — with double quest rewards running alongside double gem rewards, 
a quest's gems are still only doubled once. The extra gems roll their own colors.

Temporary buffs stay active after prestiging.

### Magnets

Magnets upgrade the accumulator. The cap raises from milestones #5, #12 and #14 each open a faster
charge rate, and milestone #9 opens one that widens the charge to gold. They're collected in this order:

| Unlocked by | Magnets needed | What it does |
|---|---|---|
| Accumulator to +10% cap | 3 | charges 1.5% per day |
| Accumulator also boosts gold | 5 | the charge also multiplies **gold** bonus |
| Accumulator to +15% cap | 10 | charges 2% per day |
| Accumulator to +20% cap | 15 | charges 2.5% per day |

**Magnets only turn up while an upgrade is in progress.** With nothing to collect for, they stop
appearing — including in the gaps between filling one upgrade and the track unlocking the next.

Completing the bonus quest has a 20% chance of awarding one, rolled separately from the buff, so a
single completion can give both. This starts as soon as the first upgrade opens.

The shop only stocks them once milestone #8 is done, for 50 gold. At most one magnet a day is sold.

The upgrade completes itself the moment you find the last magnet.

## Dungeons

**Unlocks at level 15.** A `Dungeon` button appears in the `CollectQuest` window.

### Finding an entrance and exploring

Every answered card has a **1 in 300** chance of uncovering an entrance. `Again` is worth a fifth of
that, the same fifth it's worth of a review's XP. Only one dungeon run is active at a time — the current
one has to be finished before another entrance can be found.

Inside, every answer has a **1 in 150** (a fifth of that for `Again`) chance for discovering branching pathways, but they can't show up before **30 reviews** (including `Again` at full value) have passed. A lucky roll during those reviews means the branching shows up as soon as the minimum is reached. This required minimum resets after each branching.

Faster dungeon exploration speeds up both parts by the same amount (e.g. at +25% the wait is 24 reviews and the roll 1 in 120). Even with an increased chance, the minimum amount of reviews for progression will never go under 10.
Once a branching is found, the `Dungeon` button on the bottom bar will get highlighted. This can be turned off in `Options` → `Interface`.

Difficulty moves both dungeon chances (finding an entrance and the next branching) and the wait between
branchings by half as much as it moves XP: 15% faster on Casual, 15% slower on Heavy User.

| Difficulty | Entrance | Next branching | Minimum |
|---|---|---|---|
| Casual | 1 in 261 | 1 in 130 | 26 reviews |
| Steady | 1 in 300 | 1 in 150 | 30 reviews |
| Heavy User | 1 in 353 | 1 in 176 | 35 reviews |

Those are the chances per answer, before items, prestige upgrades, buffs and the bonus that builds up from the 100th answer with nothing found.

### Branching pathways

A branching offers **2 pathways**, or 3 a quarter of the time, and gives 110 XP for being found. Once [refinement](#refinement) is unlocked, a Shards pathway joins on top of them half the time, so a branching can then offer up to 4. Each pathway except "Unmarked path" shows exactly what reward it promises at the end before you take it.

| Pathway | What it offers | How often it appears |
|---|---|---|
| Gold | 35–55 gold | 83% |
| Gems | usually 1 or 2 gems | 39% |
| Gold & gems | 15–30 gold, and often a gem | 35% |
| Shards | usually 1 or 2 [shards](#refinement-shards) | 50%, once refinement is unlocked |
| Unmarked path | a random reward, or nothing | 47% |
| Unknown item | an item, named only at the treasure | 21% |

**The amounts are decided the moment the branching appears.**
[Temporary buffs](#temporary-buffs) work the same way — what the button showed is what the treasure
contains, whether or not the buff is still running by then. Gem *colors* are the one exception, and are
settled when you claim.

**Unknown item** pathway doesn't reveal what the received item will be. It promises a unique item you don't own yet and haven't found earlier in the same dungeon. Once this pathway is chosen anywhere in the dungeon, more unknown item paths will stop appearing until the end of that dungeon. If an unknown item pathway is offered but declined, it can still appear again.

**Unmarked path** is a gamble, and sometimes it awards nothing at all:

| What it turns out to hold | Chance | Before refinement is unlocked |
|---|---|---|
| Nothing | 24.2% | 29.6% |
| Gold | 15.2% | 18.5% |
| Gems | 15.2% | 18.5% |
| Gold & gems | 12.1% | 14.8% |
| Shards | 15.2% | — |
| Unknown item | 18.2% | 18.5% |

After you own every dungeon item, or every one your level can drop, Unknown item slot is replaced by a **double reward**, at the same chance. It doubles one of the other rewards above (can't be nothing at that point).

### Gem scrambler

Each branching you find has a **15%** chance to put a gem scrambler on the path ahead, but no more than one can be found per dungeon. It appears halfway through the minimum wait for the next branching (or the treasure), e.g. on the 15th review on Steady difficulty without faster exploration, so the next branching always comes at least that many reviews later. If you hold fewer than **6 gems** at that moment, it doesn't appear, and a later branching can roll for it again.

The scrambler takes every gem you hold and gives them back in random colors, but **one gem per 10**, rounded up, is destroyed in the process, e.g. by putting in 40 gems you get 36 back. Gems your pathways promised aren't yours until the treasure room, so they don't go in. Scrambling helps most when your gems lean heavily on a few colors. You can always choose to ignore it.

### Treasure room

The treasure is reached after **3 to 6 branchings** (determined randomly). Bigger dungeons can be discovered after completing milestones. It's found the same way as a branching, with the same chance and minimum.

Finding it gives 220 XP, and everything your pathways promised has been piling up quietly and is claimed here. Unique items found in the dungeon are revealed here too, each with its own [quality](#item-quality): 70% chance for Fine and 30% Superior.
If at least one of them is a tier 2 item, there's also a **33%** chance to get one bonus tier 1 item you don't own, different from every item this dungeon found. It will never be higher in level than the highest tier 2 among them, and has its own quality roll.
The Dungeon window has to be opened to claim the treasure. Claiming closes the dungeon and starts the search for the next entrance. Nothing expires, so an unclaimed treasure can sit there as long as you like.

Afterwards the Dungeon window keeps showing what that dungeon awarded and what you took at each
branching, until the next one starts.

### Reward breakdown

**Everything scales with your bonus stats**, the way quest rewards
already do, so the collection you've built is what makes a dungeon worth more.

| Event | Base reward |
|---|---|
| Branching pathway found | 110 XP |
| Treasure room reached | 220 XP |
| Gold pathway | 35–55g |
| Gems pathway | 110–160% gem chance |
| Gold & gems pathway | 15–30g, and a 50–100% gem chance |
| Shards pathway | 100–150% shard chance |

Gem pathways are a *chance* rather than a count, which is why one reads "2 gems" and the next "1 gem",
and why gem luck makes them worth more — a chance past 100% guarantees 1 gem and rolls the rest for
another, exactly as everywhere else in the game.

### Review queuing system

Reviews answered while a choice or a treasure is waiting are queued up, not thrown away. The
moment you finally pick, they count towards whatever comes next, so deciding
late costs nothing, and neither does reviewing on your phone. It is intentionally designed this way
so that you don't ever feel like you're forced into interrupting your flow of reviews in order to make
optimal progress within the game.

Queued reviews keep the temporary dungeon buff they were answered under: the ones answered while it ran still
get it if it has run out by the time you pick. Therefore there's no point in trying to "save up" your reviews until you roll this buff.

**Anki's undo feature never takes back something you've found.** An entrance, a branching, a treasure and the XP
they gave all survive this. Instead the dungeon sits out one review for every review you undo,
so undoing an answer to re-roll it costs exactly what it was trying to save. With this design, you can freely
undo reviews as intended by Anki, without worrying about losing dungeon progress.

From the 100th answer with nothing found, the chance of finding a dungeon entrance or a branching gets a 2% bonus, plus 2% more every 10 answers. It resets the moment you find something. The Dungeon window shows how many cards you've answered and what the current bonus is.

### Auto-pick

Unlocks after completing **3 dungeons**. Prestiging doesn't reset this. Until then the `Auto-pick` button in the Dungeon window shows how far off it is.

With it on, every branching resolves itself the instant it appears and the notification tells you
what was taken — nothing ever waits for you. You set a priority order once, by dragging the
pathway kinds into the order you'd like them taken, and the highest-ranked pathway on offer is the
one taken.

The default order is `Unique item`, `Shards`, `Unmarked path`, `Gold & gems`, `Gems`, `Gold`. `Shards` only shows in the list once refinement is unlocked.

The same window has a separate setting for the [gem scrambler](#gem-scrambler): `Decide manually` (the default), `Always scramble` or `Always ignore`.

Notifications for what auto-pick took or how it answered a scrambler can be turned off on their own, under `Options` → `Notifications` → `Auto-picked dungeon choices`.

Auto-pick is a convenience feature that comes at a cost. Picking rewards by hand will often allow you to pick a better reward. For example a random gem costs 30g at the shop, and in dungeon the offered amounts vary, so sometimes it'll be better to pick gold, other time gems. With auto-pick you can only control the type of reward, not its overall value.

Auto-pick only decides branching pathways. The treasure is still there for you to be claimed manually.

### Coming back to a big backlog

If a sync leaves **5,000 or more** reviews set aside and auto-pick isn't already handling them, the
Dungeon window offers to auto-pick that backlog to help with all the choices, even if auto-pick feature is still locked. You can set the order it should use, and what to do at a gem scrambler, before confirming. The scrambler choice applies to that backlog only, and one left on `Decide manually` stops the replay, just like a treasure. It's a one-time action: the regular auto-pick setting remains turned off. You still have to manually claim the treasures.

As mentioned previously though — auto-pick comes at a cost and extra reviews are always queued up, so alternatively
you can just take your time with the choices, even if there's a lot of them.

## Prestige

From **level 50** you can prestige: your XP, level, gold, gems, shards, items, house and any
[dungeon](#dungeons) you're in all reset, in exchange for permanent prestige points. You keep your prestige points, the upgrades and keys you've bought, your [milestones](#milestones) and [temporary buffs](#temporary-buffs).

Today's quests carry on with their progress. The reward amounts are recalculated.

A `Prestige` button appears in the `CollectQuest` window, left of `Options`, once prestige first unlocks. It will stay there from that point on.

**You lose the items themselves, not just access to them.** Your collection is emptied, except
for keys bought as prestige unlocks, and reaching an item's level again doesn't give it back — you
have to buy or craft it a second time, at full price. That's the real cost of prestiging early,
since items unlock as high as level 130.

**Your streak is not affected.** It's read from Anki's review history, so both the current run
and your all-time best reappear as soon as the game next checks, and a reward you've already
claimed isn't awarded a second time.

You gain **2 points at level 50, plus 1 more for every full 10 levels above it**. So level 60
awards 3, level 100 awards 7. The two tomes each add 1 more to every prestige you do while you hold
them, or 2 and 3 more as Fine and Superior, and the prestige window breaks down where your points are coming from.

**Trading gems for points.** The prestige window has a row that turns 3 of each color into
1 extra point. Each further trade in the same run costs one more of each: 4, then 5, and so on,
back to 3 after you prestige. The point isn't awarded at once — it's banked as "pending" and added
to your next prestige.

The points buy upgrades in two sections of the prestige window.

**Stat upgrades** boost what you earn during a run:

| Upgrade | Each level gives |
|---|---|
| XP bonus | +30% XP |
| Gold bonus | +30% gold |
| Gem luck | +30% gem luck |
| Streak reward | +30% 7-day streak rewards |
| Dungeon discovery | +20% chance to find a dungeon |
| Dungeon exploration | +20% faster dungeon exploration |
| Shard luck | +30% shard luck. Shown once refinement is unlocked |

**Boosts & unlocks** are what each run begins with, or can do:

| Upgrade | Cost | Gives |
|---|---|---|
| Starting gold | Per level | +100 gold at the start of each run |
| Refinement | 3, 4, 5, 6, then 7 points | [Refining](#refinement) items up to level 30, then 60, 90, 120 and 150 |
| Item mastery | 3 points, then 1 more per level | [+5% to every item stat](#item-mastery) per level |
| Bronze key | 5 points, once | A Bronze key, so you can restock the shop from level 1 |
| Silver key | 10 points, once, after Bronze key | A Silver key, so the shop restocks every 2 hours from level 1 |

Leveled upgrades get progressively more expensive: the first level costs 1 point, the second 2, the
third 3, and so on; Refinement and Item mastery start at 3 instead. Spreading points across several upgrades is much cheaper than pushing one to
the top. The keys are bought once and kept for good, and bought mid-run, the key is yours at once.

Some of these are hidden at first. A key shows up once you've owned that key at least once, in any run, and
the Silver key also requires the Bronze key's prestige unlock. [Item mastery](#item-mastery) shows up with enough stat upgrades.

Because each extra point costs another 10 levels, and levels keep getting more expensive,
prestiging soon after level 50 earns points faster than grinding far past it. The reason to
wait is the collection, which you have to rebuild from nothing each time.

### Item mastery

Each level raises every stat of every item you own by 5%, on top of its [quality](#item-quality). The raised numbers are shown everywhere, shop offers included.
Prestige points awarded by items aren't affected.

It unlocks by buying **stat upgrades**. Level 1 requires 14 stat upgrade levels and each subsequent level 7 more. It doesn't matter which stat upgrades you pick for this, to allow some freedom in progression.

The row appears in the prestige window once you have 7 stat upgrade levels.
