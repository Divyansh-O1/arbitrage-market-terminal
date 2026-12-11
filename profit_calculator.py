"""Order-book execution and fee calculations used by the paper simulator."""

from __future__ import annotations

from typing import Iterable, Optional


def _level_values(level) -> tuple[float, float] | None:
    """Read price and base quantity without assuming the level has only 2 fields."""
    try:
        if len(level) < 2:
            return None
        price = float(level[0])
        amount = float(level[1])
        if price <= 0 or amount <= 0:
            return None
        return price, amount
    except (TypeError, ValueError, IndexError):
        return None


def calculate_execution(levels: Iterable, quantity: float) -> Optional[dict]:
    """Walk visible order-book levels to fill a base-asset quantity."""
    remaining = float(quantity)
    if remaining <= 0:
        return None

    total_value = 0.0
    filled_quantity = 0.0
    for level in levels:
        values = _level_values(level)
        if values is None:
            continue
        price, available = values
        take = min(remaining, available)
        total_value += take * price
        filled_quantity += take
        remaining -= take
        if remaining <= max(1e-12, quantity * 1e-12):
            remaining = 0.0
            break

    if remaining > max(1e-10, quantity * 1e-9) or filled_quantity <= 0:
        return None

    return {
        "quantity": filled_quantity,
        "value": total_value,
        "average_price": total_value / filled_quantity,
    }


def max_quantity_for_quote(levels: Iterable, quote_budget: float) -> float:
    """Return the base quantity affordable by walking asks within quote budget."""
    remaining_quote = float(quote_budget)
    if remaining_quote <= 0:
        return 0.0

    quantity = 0.0
    for level in levels:
        values = _level_values(level)
        if values is None:
            continue
        price, available = values
        take = min(available, remaining_quote / price)
        quantity += take
        remaining_quote -= take * price
        if remaining_quote <= max(1e-10, quote_budget * 1e-12):
            break
    return max(0.0, quantity)


def calculate_net_profit(
    buy_value: float,
    sell_value: float,
    buy_fee_rate: float = 0.001,
    sell_fee_rate: float = 0.001,
    extra_costs: float = 0.0,
) -> dict:
    """Estimate quote-currency P/L with fees normalized to quote notional."""
    buy_value = float(buy_value)
    sell_value = float(sell_value)
    extra_costs = float(extra_costs)
    if min(buy_value, sell_value, extra_costs) < 0:
        raise ValueError("Trade values and costs cannot be negative.")
    if not (0 <= buy_fee_rate < 1 and 0 <= sell_fee_rate < 1):
        raise ValueError("Fee rates must be fractions between 0 and 1.")

    buy_fee = buy_value * buy_fee_rate
    sell_fee = sell_value * sell_fee_rate
    total_cost = buy_value + buy_fee + extra_costs
    net_profit = sell_value - buy_value - buy_fee - sell_fee - extra_costs

    return {
        "buy_value": buy_value,
        "sell_value": sell_value,
        "buy_fee": buy_fee,
        "sell_fee": sell_fee,
        "total_fees": buy_fee + sell_fee,
        "extra_costs": extra_costs,
        "total_cost": total_cost,
        "net_profit": net_profit,
        "net_percentage": net_profit / total_cost * 100 if total_cost > 0 else 0.0,
        "gross_profit": sell_value - buy_value,
    }
