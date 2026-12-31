"""Shop content widget and its dialog entry point."""
from __future__ import annotations

from typing import Callable
from aqt.qt import (
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QTimer,
    QVBoxLayout,
    QWidget,
    Qt,
)
from aqt.utils import tooltip
from .. import milestones, shop as shop_mod, storage, streak as streak_mod, xp
from .assets import _WrappedLabel, _icon_pixmap, _label_with_pixmap, _pixmap, add_detail_window_close_row, add_detail_window_header, add_section_heading, drawn_button, exec_dialog, finish_drawn_button, item_row_widgets, clear_layout, equalize_button_widths, gem_counts_row_widget, item_boost_label, load_save, pad_detail_window, refit_dialog, slim_progress_bar, RefitOnActivate
from .constants import _CLOSED_SHOP_LINE_GAP, _CLOSED_SHOP_SIGN_EXTRA, _DIALOG_BUTTON_MIN_WIDTH, _HEADER_ICON_GAP, _POPUP_MAX_WIDTH, _POPUP_SHOP_DIALOG_OPEN_WIDTH, _POPUP_SHOP_DIALOG_WIDTH, _SHOP_SECTION_GAP
from .hover_tip import set_hover_tip

def build_shop_content_widget(
    parent: QWidget,
    on_refresh: Callable[[], None] | None,
    on_close: Callable[[], None],
    for_panel: bool = False,
) -> QWidget:
    """Build the shop UI (gold, daily items, buy/craft, restock). When for_panel=False (dialog), adds Close button and focuses it; when for_panel=True (dock), no Close and no focus."""
    root = QWidget(parent)
    if for_panel:
        # Dock only, so it can be dragged narrow; in the dialog it clipped the header.
        root.setMinimumWidth(1)
    main_layout = QVBoxLayout(root)
    # Match progress panel: small, even margins; avoid extra left gutter in the dock.
    main_layout.setContentsMargins(6, 5, 6, 5)

    # Header: the shop sign, with the title and the gold/Shards lines centered on its right
    header_row = QHBoxLayout()
    header_row.setSpacing(8)
    shop_lbl = QLabel()
    shop_lbl.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
    header_row.addWidget(shop_lbl, 0, Qt.AlignmentFlag.AlignTop)
    # Topped up to the Items bag's gap here only, so the Dock button's side stays as it was.
    header_row.addSpacing(_HEADER_ICON_GAP - header_row.spacing())
    # In a widget so the sign can be sized to it before the window shows.
    title_box = QWidget()
    title_col = QVBoxLayout(title_box)
    title_col.setContentsMargins(0, 0, 0, 0)
    title_col.setSpacing(0)
    title_line1 = QLabel("Shop")
    title_line1.setStyleSheet("font-weight: bold; font-size: 14px;")
    title_col.addWidget(title_line1)
    money_col = QVBoxLayout()
    money_col.setSpacing(0)
    title_col.addLayout(money_col)
    header_row.addWidget(title_box, 0, Qt.AlignmentFlag.AlignVCenter)
    header_row.addStretch()
    if for_panel and parent is not None and getattr(parent, "isFloating", None) is not None:
        shop_dock_btn = QPushButton("⊞ Dock")
        shop_dock_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        shop_dock_btn.setStyleSheet(
            "QPushButton { font-size: 10px; color: #888; padding: 1px 6px; border: 1px solid palette(window); border-radius: 2px; "
            "background: transparent; min-width: 0; outline: none; } "
            "QPushButton:hover, QPushButton:focus, QPushButton:pressed { background: transparent; border: 1px solid palette(window); outline: none; }"
        )
        set_hover_tip(shop_dock_btn, "Attach panel to main window (left or right). Uses other side if current is occupied.")
        shop_dock_btn.setVisible(parent.isFloating())
        # Imported here rather than at module scope: docks imports this module to build its panel
        # content, so a top-level import would close the loop. Deferring to click time breaks it.
        from .docks import _dock_shop_panel

        shop_dock_btn.clicked.connect(lambda: _dock_shop_panel(parent))
        if getattr(parent, "topLevelChanged", None) is not None:
            def _on_shop_float_changed(floating: bool) -> None:
                try:
                    shop_dock_btn.setVisible(floating)
                except RuntimeError:
                    pass  # content may have been replaced (e.g. on re-dock)
            parent.topLevelChanged.connect(_on_shop_float_changed)
        header_row.addWidget(shop_dock_btn)
    main_layout.addLayout(header_row)

    content = QWidget()
    content_layout = QVBoxLayout(content)
    # Remove extra indent inside the scrollable content so the shop body lines up with the header text
    content_layout.setContentsMargins(0, 0, 0, 0)
    main_layout.addWidget(content, 1)  # content takes all available space; stretch is inside

    def _add_section_heading(
        layout: QVBoxLayout, title: str, owned_ids: set[str], pool: list[dict]
    ) -> None:
        """This window's headings, through the shared helper the Items window also draws."""
        add_section_heading(layout, title, owned_ids, pool, for_panel=for_panel)

    def _fill_money_lines(money: int, data: dict) -> None:
        """The header's gold line, and Shards below it once refinement is unlocked. The
        sign is as tall as the title and both lines, even while only gold shows."""
        clear_layout(money_col)
        # Same-size canvases fitted to the art, so both labels start at one x.
        lines = [("currency/gold.png", f"Gold: {money}")]
        if shop_mod.refinement_unlocked(data):
            lines.append(("currency/shard.png", f"Refinement shards: {shop_mod.shards(data)}"))
        for image, label in lines:
            pm = _icon_pixmap(image, 20, content=18)
            text = QLabel(label)
            line = _label_with_pixmap(pm, text) if pm else text
            money_col.addWidget(line)
        title_box.ensurePolished()
        side = title_box.sizeHint().height()
        if len(lines) == 1:
            side += line.sizeHint().height()
        sign = _pixmap("ui/shop.png", side)
        if sign:
            shop_lbl.setPixmap(sign)
        shop_lbl.setVisible(bool(sign))

    def _add_refresh_controls(
        layout: QVBoxLayout, data: dict, money: int, on_click: Callable[[], None]
    ) -> QPushButton | None:
        """Add the restock countdown and return the restock button (for the caller to seat beside
        Close), or None without a key."""
        remaining_sec = shop_mod.get_shop_refresh_remaining(data)
        if remaining_sec > 0:
            # Rounded up to a whole minute, since the label never ticks.
            total_mins = -(-remaining_sec // 60)
            hours, mins = divmod(total_mins, 60)
            remaining_str = f"{hours}h {mins}m" if hours else f"{mins}m"
            timer_lbl = QLabel(f"New stock arrives in {remaining_str}.")
            timer_lbl.setStyleSheet("color: #666; font-size: 11px;")
            layout.addWidget(timer_lbl)

        if shop_mod.has_refresh_unlocked(data):
            refresh_cost = shop_mod.get_refresh_cost(data)
            if shop_mod.has_free_refresh_available(data):
                refresh_btn = QPushButton("Restock now")
                refresh_btn.setEnabled(True)
            else:
                refresh_btn = QPushButton(f"Restock now ({refresh_cost}g)")
                refresh_btn.setEnabled(money >= refresh_cost)
            refresh_btn.clicked.connect(on_click)
            return refresh_btn
        return None

    def _add_trade_note(layout: QVBoxLayout) -> None:
        """What explains a smaller level-up after a trade; see review_rewards.grant_level_up."""
        note = _WrappedLabel("XP from trading doesn't earn level-up gold.")
        note.setWordWrap(True)
        note.setStyleSheet("font-size: 10px; color: #666;")
        layout.addWidget(note)

    def _trade_message(what: str, xp_added: int, before_level: int, data: dict) -> str:
        """One line for the whole trade: the XP, and the level reached if any (explaining the
        level-up gold)."""
        msg = f"Traded {what} for +{xp_added} XP!"
        new_level = data.get("level", before_level)
        if new_level > before_level:
            msg += f" Reached level {new_level}!"
        return msg

    def on_trade_gold_for_xp():
        data = load_save()
        if not shop_mod.owns_all_gold_items(data):
            refresh()  # a stale panel, e.g. a dock left open through a prestige
            return
        before_level = data.get("level", 1)
        xp_added = shop_mod.trade_gold_for_xp(data)
        if xp_added <= 0:
            tooltip("No gold to trade.")
            return
        storage.save(data)
        tooltip(_trade_message("gold", xp_added, before_level, data))
        refresh()
        if on_refresh:
            on_refresh()

    def on_trade_gems_for_xp():
        data = load_save()
        if not shop_mod.owns_all_craftable(data):
            refresh()
            return
        before_level = data.get("level", 1)
        xp_added = shop_mod.trade_gems_for_xp(data)
        if xp_added <= 0:
            tooltip("No gems to trade.")
            return
        storage.save(data)
        tooltip(_trade_message("gems", xp_added, before_level, data))
        refresh()
        if on_refresh:
            on_refresh()

    def on_buy_gem_slot(slot_index: int):
        data = load_save()
        slots = data.get("shop_daily_slots", [])
        if slot_index < 0 or slot_index >= len(slots):
            return
        slot = slots[slot_index]
        if not shop_mod.buy_gem_option(data, slot):
            tooltip("Not enough gold.")
            return
        storage.save(data)
        # No confirmation tooltip: the refresh below shows the gold drop, the slot marked sold, and
        # the gem counter going up.
        refresh()
        if on_refresh:
            on_refresh()

    def on_buy_shards(slot_index: int):
        data = load_save()
        slots = data.get("shop_daily_slots", [])
        if slot_index < 0 or slot_index >= len(slots):
            return
        if not shop_mod.buy_shards(data, slots[slot_index]):
            tooltip("Not enough gold.")
            return
        storage.save(data)
        refresh()
        if on_refresh:
            on_refresh()

    def on_buy_magnet(slot_index: int):
        data = load_save()
        slots = data.get("shop_daily_slots", [])
        if slot_index < 0 or slot_index >= len(slots):
            return
        result = shop_mod.buy_magnet(data, slots[slot_index])
        if isinstance(result, str):
            # Names the actual reason, since most failures aren't about gold.
            tooltip(shop_mod.MAGNET_BUY_MESSAGES.get(result, "Could not buy that."))
            return
        storage.save(data)
        # Only the last Magnet of a stage gets a message; others show in the row and the milestones
        # count.
        if isinstance(result, dict):
            tooltip(milestones.stage_completed_message(result))
        refresh()
        if on_refresh:
            on_refresh()

    def on_buy(cid: str):
        data = load_save()
        level = xp.level_from_total_xp(data.get("total_xp", 0))
        # Only what today's slots offer, so a stale panel can't sell an item the shop no longer shows.
        if not shop_mod.buy_collectible(data, cid, level):
            refresh()
            return
        storage.save(data)
        # No confirmation tooltip: the refresh below already shows the gold drop, the slot going,
        # and the item appearing in Items.
        refresh()
        if on_refresh:
            on_refresh()

    def on_spend_gems(shown: tuple):
        from aqt import mw as _mw

        data = load_save()
        level = xp.level_from_total_xp(data.get("total_xp", 0))
        # Like the trade: the panel isn't rebuilt when gems change, so only the craft shown is made,
        # and a stale button is redrawn instead. No tooltip.
        offer = shop_mod.craft_offer(data, level)
        if offer != shown or not shop_mod.can_craft(data.get("gems", shop_mod.default_gems()), offer):
            refresh()
            return
        cid, c = shop_mod.craft_next(data, level, _mw.col if _mw else None)
        if c is None:
            refresh()
            return
        # Shown as a row under the Craft button by the rebuild below, not a tooltip.
        data["shop_last_crafted_id"] = cid
        data["shop_last_crafted_quality"] = shop_mod.item_quality(data, cid)
        storage.save(data)
        refresh()
        if on_refresh:
            on_refresh()

    def on_trade_gem_colors(shown: tuple[str, int, str]):
        data = load_save()
        # The panel isn't rebuilt when gems change, so only the trade the button names is made.
        traded = shop_mod.gem_trade_offer(data) == shown and shop_mod.trade_gem_colors(data) is not None
        if traded:
            storage.save(data)
        # Rebuilt either way, so an out-of-date button shows the current trade. No tooltip.
        refresh()
        if traded and on_refresh:
            on_refresh()

    def on_refresh_shop():
        data = load_save()
        level = xp.level_from_total_xp(data.get("total_xp", 0))
        if not shop_mod.refresh_shop(data, level):
            if not shop_mod.has_refresh_unlocked(data):
                tooltip("Own a key (Bronze, Silver, or Golden) to restock the shop.")
            else:
                cost = shop_mod.get_refresh_cost(data)
                tooltip(f"Need {cost}g to restock (15g first each day, +15g per use).")
            return
        storage.save(data)
        # No confirmation tooltip: the slots visibly change.
        refresh()
        if on_refresh:
            on_refresh()

    def _build_shop_content(layout: QVBoxLayout, close_callback: Callable[[], None], add_close: bool) -> None:
        data = load_save()
        money = data.get("money", 0)
        gems = data.get("gems", shop_mod.default_gems())
        level = xp.level_from_total_xp(data.get("total_xp", 0))
        # Each XP trade opens once its currency has no item left to buy, at any level.
        gold_done = shop_mod.owns_all_gold_items(data)
        crafts_done = shop_mod.owns_all_craftable(data)
        owned = set(data.get("owned_collectibles", []))
        # Both roll and mutate data, which the save below persists.
        daily_slots = shop_mod.get_daily_slots(data, level)
        craft = None if crafts_done else shop_mod.craft_offer(data, level)
        has_prism = shop_mod.has_gem_trade(data)
        trade_offer = shop_mod.gem_trade_offer(data) if has_prism else None
        storage.save(data)
        gold_rate = shop_mod.TRADE_GOLD_TO_XP_RATE
        gem_rate = shop_mod.TRADE_GEM_TO_XP_RATE

        # --- TOP section (aligned to top): gold, the day's offers, and the gold trade once open ---
        if gold_done and crafts_done:
            # "everything the shop sells", since dungeon loot is never sold.
            layout.addWidget(QLabel("You own everything the shop sells!"))
        _fill_money_lines(money, data)
        layout.addSpacing(_SHOP_SECTION_GAP)
        boost = shop_mod.item_stat_boost(data)
        boost_lbl = item_boost_label(data)
        if boost_lbl is not None:
            layout.addWidget(boost_lbl)
        # Every item with a gold price, not just today's slots.
        _add_section_heading(layout, "Purchasable items", owned, shop_mod.collectibles_for_gold(data))
        daily_grid = QGridLayout()
        daily_grid.setContentsMargins(0, 0, 0, 0)
        daily_grid.setColumnStretch(1, 1)

        def _add_price_cells(r: int, sold: bool, cost: int, on_click: Callable[[], None]) -> None:
            """Price and Buy, or "Sold" over a hidden Buy that keeps its space so rows stay aligned."""
            daily_grid.addWidget(QLabel("Sold" if sold else f"{cost}g"), r, 2)
            buy_btn = QPushButton("Buy")
            buy_btn.setStyleSheet("padding: 0 5px;")
            if sold:
                policy = buy_btn.sizePolicy()
                policy.setRetainSizeWhenHidden(True)
                buy_btn.setSizePolicy(policy)
                buy_btn.hide()
            else:
                buy_btn.setEnabled(money >= cost)
                buy_btn.clicked.connect(on_click)
            daily_grid.addWidget(buy_btn, r, 3)

        for r, slot in enumerate(daily_slots):
            if slot.get("type") == "collectible":
                cid = slot.get("id", "")
                c = shop_mod.get_collectible(cid)
                if not c:
                    continue
                icon, name_cell = item_row_widgets(c, int(slot.get("quality", 0) or 0), boost=boost)
                if icon is not None:
                    daily_grid.addWidget(icon, r, 0)
                daily_grid.addWidget(name_cell, r, 1)
                # Same word the spent gem and magnet slots use; the pool is unowned-only, so an
                # owned item was bought here or granted since (a prestige key unlock), shown alike.
                _add_price_cells(
                    r, cid in owned, shop_mod.effective_cost_gold(c, level, data),
                    lambda checked=False, cid=cid: on_buy(cid),
                )
            elif slot.get("type") == "shards":
                sold = slot.get("sold", False)
                pm = _icon_pixmap("currency/shard.png")
                if pm:
                    icon = QLabel()
                    icon.setPixmap(pm)
                    icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    daily_grid.addWidget(icon, r, 0)
                daily_grid.addWidget(QLabel("Refinement shard"), r, 1)
                _add_price_cells(
                    r, sold, shop_mod.slot_cost(data, slot, shop_mod.SHARD_COST_GOLD),
                    lambda checked=False, idx=r: on_buy_shards(idx),
                )
            elif slot.get("type") == "magnet":
                # The same icon the milestones window counts them with, so the thing found in
                # the shop and the thing counted in the window are visibly one object.
                sold = slot.get("sold", False)
                cost = shop_mod.slot_cost(data, slot, shop_mod.MAGNET_COST_GOLD)
                pm = _icon_pixmap("ui/magnet.png")
                if pm:
                    icon = QLabel()
                    icon.setPixmap(pm)
                    icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    daily_grid.addWidget(icon, r, 0)
                daily_grid.addWidget(QLabel("Magnet"), r, 1)
                _add_price_cells(r, sold, cost, lambda checked=False, idx=r: on_buy_magnet(idx))
            else:
                sold = slot.get("sold", False)
                cost = shop_mod.slot_cost(data, slot)
                if slot.get("random"):
                    # The color is only decided on purchase, so the slot shows the unknown-gem
                    # icon rather than one color standing in for all five.
                    pm = _icon_pixmap("gems/unknown_gem.png")
                    label = "Random gem"
                else:
                    color = slot.get("color", "")
                    img_name = next((img for col, img in shop_mod.GEM_COLORS if col == color), "gems/blue_gem.png")
                    pm = _icon_pixmap(img_name)
                    # A most-needed slot names its purpose; the icon already shows the color.
                    label = "Most needed gem" if slot.get("most_needed") else f"{color.capitalize()} gem"
                if pm:
                    icon = QLabel()
                    icon.setPixmap(pm)
                    icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    daily_grid.addWidget(icon, r, 0)
                daily_grid.addWidget(QLabel(label), r, 1)
                _add_price_cells(r, sold, cost, lambda checked=False, idx=r: on_buy_gem_slot(idx))
        layout.addLayout(daily_grid)

        if gold_done:
            # Rates read from the constants, so the label cannot promise one exchange while the
            # trade performs another. "all" is load-bearing: both trades empty the pile outright.
            trade_gold_btn = QPushButton(f"Trade all gold for XP (1g = {gold_rate} XP)")
            # Disabled with nothing to trade; trade_gold_for_xp's zero guard stays the authority.
            trade_gold_btn.setEnabled(money > 0)
            trade_gold_btn.clicked.connect(on_trade_gold_for_xp)
            layout.addWidget(trade_gold_btn)
            _add_trade_note(layout)

        # --- Stretch: pushes top section up, bottom section down ---
        layout.addStretch()
        # The stretch collapses in a fitted window, so the gap needs its own spacing.
        layout.addSpacing(_SHOP_SECTION_GAP)

        # --- BOTTOM section: gems and what spends them, then refresh and close ---
        # Counted over the gem-only items alone; the rest are counted under Purchasable items
        # above, so the two headings partition the collection instead of double-counting it.
        _add_section_heading(layout, "Gem crafting", owned, shop_mod.gem_only_collectibles(data))
        # Omitted with nothing craftable at this level: the disabled button below already says so.
        if crafts_done or craft is not None:
            gem_info_lbl = QLabel("Nothing left to craft." if crafts_done else "Your next craft is priced by its level.")
            gem_info_lbl.setStyleSheet("font-size: 10px; color: #666;")
            layout.addWidget(gem_info_lbl)

        layout.addWidget(gem_counts_row_widget(gems))
        if crafts_done:
            spend_gems_btn = QPushButton(f"Trade all gems for XP (1 gem = {gem_rate} XP)")
            spend_gems_btn.setEnabled(sum(gems.values()) > 0)
            spend_gems_btn.clicked.connect(on_trade_gems_for_xp)
        elif craft is None:
            spend_gems_btn = QPushButton("Nothing left to craft at your level")
            spend_gems_btn.setEnabled(False)
        else:
            item, each, craft_colors = craft
            text = f"Craft a level {shop_mod.craft_band_label(item)} item"
            # While the discount buff runs, the charged colors are drawn rather than spelled out.
            if len(craft_colors) == len(shop_mod.GEM_COLORS):
                spend_gems_btn = QPushButton(f"{text} ({each} of each)")
            else:
                spend_gems_btn = _gem_craft_button(text, craft_colors, each)
            spend_gems_btn.setEnabled(shop_mod.can_craft(gems, craft))
            spend_gems_btn.clicked.connect(lambda checked=False, shown=craft: on_spend_gems(shown))
        layout.addWidget(spend_gems_btn)
        if crafts_done and not gold_done:
            _add_trade_note(layout)  # else it's already under the gold trade

        # The tie's pick was kept by the save above, so the next build names the same colors.
        if has_prism:
            trade_info_lbl = _WrappedLabel("Trade your most common color for your rarest.")
            trade_info_lbl.setStyleSheet("font-size: 10px; color: #666;")
            trade_info_lbl.setWordWrap(True)
            layout.addWidget(trade_info_lbl)
            spend_gems_btn.ensurePolished()  # so its height includes Anki's button style
            trade_btn = _gem_trade_button(trade_offer, spend_gems_btn.sizeHint().height())
            trade_btn.clicked.connect(lambda checked=False, shown=trade_offer: on_trade_gem_colors(shown))
            layout.addWidget(trade_btn)

        # A completed collection still has a last craft worth naming: a record, not an invitation.
        last_crafted_id = data.get("shop_last_crafted_id")
        crafted = shop_mod.get_collectible(last_crafted_id) if last_crafted_id else None
        if crafted:
            layout.addWidget(QLabel("Last crafted item"))
            crafted_row = QHBoxLayout()
            crafted_row.setContentsMargins(0, 0, 0, 0)
            # The quality it was crafted at, not what refining has made of it since.
            icon, name_cell = item_row_widgets(
                crafted, int(data.get("shop_last_crafted_quality") or 0), boost=boost
            )
            if icon is not None:
                crafted_row.addWidget(icon)
            crafted_row.addWidget(name_cell, 1)
            layout.addLayout(crafted_row)
            if crafted.get("cost_gold") is None:
                gem_only_lbl = QLabel("This is a gem-only item!")
                gem_only_lbl.setStyleSheet("color: #666; font-size: 11px;")
                layout.addWidget(gem_only_lbl)

        # Gems stay on sale at every stage, so restocking always has something to reroll.
        refresh_btn = _add_refresh_controls(layout, data, money, on_refresh_shop)

        if add_close:
            close_btn = QPushButton("Close")
            close_btn.clicked.connect(close_callback)
            # Right-aligned, Close last. Sized separately so Close matches the CollectQuest window's
            # rather than stretching to Restock's longer label.
            btn_row = QHBoxLayout()
            btn_row.addStretch()
            if refresh_btn is not None:
                btn_row.addWidget(refresh_btn)
                equalize_button_widths(refresh_btn, minimum=_DIALOG_BUTTON_MIN_WIDTH)
            btn_row.addWidget(close_btn)
            equalize_button_widths(close_btn, minimum=_DIALOG_BUTTON_MIN_WIDTH)
            layout.addLayout(btn_row)
            QTimer.singleShot(0, close_btn.setFocus)
        elif refresh_btn is not None:
            # The dock has no Close to pair with, and shrinks to a sliver, so the button keeps the
            # full width rather than a fixed one it could not shrink below.
            layout.addWidget(refresh_btn)

    def refresh() -> None:
        clear_layout(content_layout)
        _build_shop_content(content_layout, on_close, add_close=not for_panel)
        if not for_panel:
            # Dialog only: the dock panel's size belongs to the dock.
            QTimer.singleShot(0, lambda: refit_dialog(root))

    refresh()
    return root


def _gem_craft_button(text: str, colors: tuple[str, ...], each: int) -> QPushButton:
    """The Craft button while the discount buff runs: `text`, then the charged colors' icons, then ×each."""
    btn, row = drawn_button(f"{text}, {each} each of {', '.join(colors)}", spacing=1)
    row.addWidget(QLabel(text))
    row.addSpacing(6)
    images = dict(shop_mod.GEM_COLORS)
    for color in colors:
        pm = _pixmap(images[color], 18)
        icon = QLabel() if pm else QLabel(color)
        if pm:
            icon.setPixmap(pm)
        row.addWidget(icon)
    row.addSpacing(2)
    row.addWidget(QLabel(f"\u00d7{each}"))
    return finish_drawn_button(btn, row)


def _gem_trade_button(offer: tuple[str, int, str] | None, height: int) -> QPushButton:
    """The Trade button, its colors drawn as the gem row's icons, or disabled saying why there's no
    trade. `height` matches it to the text buttons around it."""
    if offer is None:
        btn = QPushButton("Trade (nothing to even out)")
        btn.setEnabled(False)
        return btn
    give, cost, get = offer
    images = dict(shop_mod.GEM_COLORS)
    btn, row = drawn_button(f"Trade {cost} {give} for 1 {get}", spacing=3)
    btn.setMinimumHeight(height)
    for part in ("Trade", (give, cost), "for", (get, 1)):
        if isinstance(part, str):
            row.addSpacing(3)
            row.addWidget(QLabel(part))
            row.addSpacing(3)
            continue
        color, count = part
        pm = _pixmap(images[color], 18)
        row.addWidget(_label_with_pixmap(pm, QLabel(f"\u00d7{count}")) if pm else QLabel(f"{color} \u00d7{count}"))
    return finish_drawn_button(btn, row)


def _show_closed_shop(parent: QWidget | None, reviews_today: int) -> None:
    """The shop before the day's first SHOP_MIN_REVIEWS reviews: what opens it, and how far along
    that is."""
    d = QDialog(parent)
    d.setWindowTitle("CollectQuest — Shop")
    layout = QVBoxLayout(d)
    pad_detail_window(layout)
    needed = shop_mod.SHOP_MIN_REVIEWS
    # In a widget kept at its own width, so the bar and count end where the text above them does.
    block = QWidget()
    lines = QVBoxLayout(block)
    lines.setContentsMargins(0, 0, 0, 0)
    lines.setSpacing(_CLOSED_SHOP_LINE_GAP)
    lines.addWidget(QLabel(shop_mod.OPENS_AFTER_LABEL))
    progress = QHBoxLayout()
    progress.setSpacing(8)
    progress.addWidget(slim_progress_bar(reviews_today, needed), 1)
    progress.addWidget(QLabel(f"{reviews_today} / {needed}"))
    lines.addLayout(progress)
    beneath = QVBoxLayout()
    beneath.setContentsMargins(0, _CLOSED_SHOP_LINE_GAP, 0, 0)
    beneath.addWidget(block, 0, Qt.AlignmentFlag.AlignLeft)
    add_detail_window_header(layout, "ui/shop.png", "Shop", None, beneath=beneath,
                             hidden_h=_CLOSED_SHOP_SIGN_EXTRA)
    close_btn = add_detail_window_close_row(layout, d)
    close_btn.setDefault(True)
    close_btn.setFocus()

    # Fitted to the text, so Close ends where it does too; the floor leaves room for the window title.
    d.ensurePolished()
    width = max(_POPUP_SHOP_DIALOG_WIDTH, d.minimumSizeHint().width())
    d.setMinimumWidth(width)
    refit_dialog(d, width)
    d.installEventFilter(RefitOnActivate(d, lambda: refit_dialog(d, width)))
    exec_dialog(d)


def show_shop_dialog(parent: QWidget | None = None, on_refresh: Callable[[], None] | None = None) -> None:
    """Open the shop, if already opened today (shop_gate_date) or reviews_today >= SHOP_MIN_REVIEWS;
    opening stamps the date so it stays open all day."""
    data = load_save()
    today = streak_mod.today_str()
    reviews_today = shop_mod.reviews_counted_today(data, today)
    gate_before = data.get("shop_gate_date", "")
    shop_unlocked = shop_mod.open_for_today(data, today)
    if data.get("shop_gate_date", "") != gate_before:
        storage.save(data)
    if not shop_unlocked:
        _show_closed_shop(parent, reviews_today)
        return

    d = QDialog(parent)
    d.setWindowTitle("CollectQuest — Shop")
    layout = QVBoxLayout(d)
    layout.addWidget(build_shop_content_widget(d, on_refresh, d.accept, for_panel=False))

    # Width bounds start from the content's needs, since setMinimumWidth overrides minimumSizeHint
    # and clipped fixed text at larger fonts. Polished first, so the measures include Anki's styles.
    d.ensurePolished()
    needed_width = d.minimumSizeHint().width()
    d.setMinimumWidth(max(_POPUP_SHOP_DIALOG_WIDTH, needed_width))
    d.setMaximumWidth(max(_POPUP_MAX_WIDTH, needed_width))

    # Opens at the constant unless the content needs more (a larger font, say). Fitted before showing,
    # so the first size KWin gets is already right.
    open_width = max(_POPUP_SHOP_DIALOG_OPEN_WIDTH, needed_width)
    refit_dialog(d, open_width)
    # Again once shown: on a slow first open KWin can still impose its own size.
    d.installEventFilter(RefitOnActivate(d, lambda: refit_dialog(d, open_width)))
    exec_dialog(d)