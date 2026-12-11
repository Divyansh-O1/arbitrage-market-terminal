"""Budget-constrained, order-book-walked cross-exchange paper arbitrage."""

from __future__ import annotations

from profit_calculator import calculate_execution, calculate_net_profit, max_quantity_for_quote


def _precision_amount(client, symbol: str, amount: float) -> float:
    try:
        return float(client.amount_to_precision(symbol, amount))
    except Exception:
        return 0.0


def _limit_value(limits: dict, group: str, bound: str):
    try:
        value = limits.get(group, {}).get(bound)
        return float(value) if value is not None else None
    except (TypeError, ValueError, AttributeError):
        return None


def _valid_market_size(quantity: float, cost: float, limits: dict) -> tuple[bool, str | None]:
    checks = (
        ("amount", "min", quantity, "below minimum amount"),
        ("amount", "max", quantity, "above maximum amount"),
        ("cost", "min", cost, "below minimum notional"),
        ("cost", "max", cost, "above maximum notional"),
    )
    for group, bound, value, reason in checks:
        limit = _limit_value(limits, group, bound)
        if limit is None:
            continue
        if bound == "min" and value + 1e-12 < limit:
            return False, reason
        if bound == "max" and value - 1e-12 > limit:
            return False, reason
    return True, None


def evaluate_route(
    buy: dict,
    sell: dict,
    budget: float,
    clients: dict,
    buy_fee_rate: float,
    sell_fee_rate: float,
) -> tuple[dict | None, str | None]:
    """Evaluate one buy/sell route. The buy notional plus buy fee cannot exceed budget."""
    if buy["exchange_id"] == sell["exchange_id"]:
        return None, "same venue"
    if budget <= 0:
        return None, "budget must be positive"

    buy_client = clients.get(buy["exchange_id"])
    sell_client = clients.get(sell["exchange_id"])
    if buy_client is None or sell_client is None:
        return None, "exchange adapter unavailable"

    # Reserve the buy fee inside the user's entered quote-currency capital.
    buy_notional_budget = budget / (1.0 + buy_fee_rate)
    affordable_qty = max_quantity_for_quote(buy["asks"], buy_notional_budget)
    sell_depth_qty = sum(float(level[1]) for level in sell["bids"] if len(level) >= 2)
    quantity = min(affordable_qty, sell_depth_qty)
    if quantity <= 0:
        return None, "insufficient visible depth"

    # Cross-venue quantity must satisfy both venues' own amount precision.
    # Some exchange precision modes can round rather than strictly truncate, so
    # re-check the actual walked quote cost and step down if it exceeds capital.
    seen_quantity = None
    buy_execution = None
    sell_execution = None
    result = None
    for _attempt in range(48):
        buy_qty = _precision_amount(buy_client, buy["symbol"], quantity)
        sell_qty = _precision_amount(sell_client, sell["symbol"], quantity)
        common_qty = min(buy_qty, sell_qty)
        if common_qty <= 0:
            return None, "below minimum amount after venue precision / capital cap"

        buy_execution = calculate_execution(buy["asks"], common_qty)
        sell_execution = calculate_execution(sell["bids"], common_qty)
        if not buy_execution or not sell_execution:
            return None, "insufficient depth for common quantity"

        result = calculate_net_profit(
            buy_execution["value"],
            sell_execution["value"],
            buy_fee_rate,
            sell_fee_rate,
        )
        if result["total_cost"] <= budget + max(1e-7, budget * 1e-10):
            quantity = common_qty
            break

        if seen_quantity is not None and common_qty >= seen_quantity - 1e-14:
            # The precision formatter returned the same rounded amount. Move
            # the raw candidate materially lower so it cannot round back up.
            quantity = common_qty * 0.90
        else:
            quantity = common_qty * 0.99
        seen_quantity = common_qty
    else:
        return None, "budget too small to satisfy venue precision / minimum order size"

    if result is None or result["total_cost"] > budget + max(1e-7, budget * 1e-10):
        return None, "exceeds entered capital after fees"

    buy_limits = buy.get("market_limits") or {}
    sell_limits = sell.get("market_limits") or {}
    valid, reason = _valid_market_size(quantity, buy_execution["value"], buy_limits)
    if not valid:
        return None, f"buy venue {reason}"
    valid, reason = _valid_market_size(quantity, sell_execution["value"], sell_limits)
    if not valid:
        return None, f"sell venue {reason}"

    gross_spread_pct = (
        (sell_execution["average_price"] / buy_execution["average_price"] - 1) * 100
        if buy_execution["average_price"] > 0 else 0.0
    )
    return {
        "symbol": buy["symbol"],
        "buy_exchange": buy["exchange"],
        "buy_exchange_id": buy["exchange_id"],
        "sell_exchange": sell["exchange"],
        "sell_exchange_id": sell["exchange_id"],
        "quantity": quantity,
        "buy_average": buy_execution["average_price"],
        "sell_average": sell_execution["average_price"],
        "buy_fee_rate": buy_fee_rate,
        "sell_fee_rate": sell_fee_rate,
        "gross_spread_pct": gross_spread_pct,
        "budget": budget,
        **result,
    }, None


def detect_opportunities(order_books: list[dict], budget: float, clients: dict, fee_profiles: dict) -> list[dict]:
    opportunities = []
    for buy in order_books:
        for sell in order_books:
            if buy["exchange_id"] == sell["exchange_id"]:
                continue
            buy_fee = float(fee_profiles[buy["exchange_id"]]["taker"])
            sell_fee = float(fee_profiles[sell["exchange_id"]]["taker"])
            item, _reason = evaluate_route(buy, sell, budget, clients, buy_fee, sell_fee)
            if item is not None:
                opportunities.append(item)
    return sorted(opportunities, key=lambda row: row["net_profit"], reverse=True)
