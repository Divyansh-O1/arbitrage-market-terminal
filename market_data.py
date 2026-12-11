"""Public CCXT market-data adapters. No authenticated/private endpoints are used."""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

import ccxt

from config import EXCHANGES, HTTP_TIMEOUT_MS, ORDER_BOOK_LIMIT


def create_exchange_clients() -> dict:
    clients = {}
    for exchange_id in EXCHANGES:
        exchange_class = getattr(ccxt, exchange_id, None)
        if exchange_class is None:
            continue
        try:
            clients[exchange_id] = exchange_class({
                "enableRateLimit": True,
                "timeout": HTTP_TIMEOUT_MS,
                "options": {"defaultType": "spot"},
            })
        except Exception:
            # One unavailable adapter must not prevent the remaining venues loading.
            continue
    return clients


def _safe_num(value):
    try:
        value = float(value)
        return value if value == value and abs(value) != float("inf") else None
    except (TypeError, ValueError):
        return None


def _get_book(exchange_id: str, client, symbol: str) -> tuple[str, dict | None, str | None]:
    try:
        if not client.markets:
            client.load_markets()
        if symbol not in client.markets:
            return exchange_id, None, f"{symbol} not listed"
        book = client.fetch_order_book(symbol, limit=ORDER_BOOK_LIMIT)
        bids = book.get("bids") or []
        asks = book.get("asks") or []
        if not bids or not asks:
            return exchange_id, None, "Empty order book"

        market = client.market(symbol)
        timestamp = book.get("timestamp") or int(time.time() * 1000)
        return exchange_id, {
            "exchange_id": exchange_id,
            "exchange": EXCHANGES[exchange_id]["name"],
            "symbol": symbol,
            "bid": float(bids[0][0]),
            "ask": float(asks[0][0]),
            "bids": bids,
            "asks": asks,
            "bid_volume": sum(float(level[1]) for level in bids if len(level) >= 2),
            "ask_volume": sum(float(level[1]) for level in asks if len(level) >= 2),
            "timestamp": int(timestamp),
            "market_limits": market.get("limits") or {},
            "active": market.get("active", True),
        }, None
    except Exception as exc:
        message = str(exc).replace("\n", " ")[:160]
        return exchange_id, None, message or exc.__class__.__name__


def fetch_order_books(clients: dict, symbol: str) -> tuple[list[dict], dict]:
    """Fetch the selected pair from all 18 platforms concurrently with per-client rate limits."""
    books: list[dict] = []
    statuses: dict = {key: {"ok": False, "message": "No CCXT adapter"} for key in EXCHANGES}
    workers = min(8, max(1, len(clients)))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {
            pool.submit(_get_book, exchange_id, client, symbol): exchange_id
            for exchange_id, client in clients.items()
        }
        for future in as_completed(futures):
            exchange_id = futures[future]
            try:
                key, item, error = future.result()
                if item:
                    books.append(item)
                    statuses[key] = {"ok": True, "message": "Live order book", "bid": item["bid"], "ask": item["ask"]}
                else:
                    statuses[key] = {"ok": False, "message": error or "Unavailable"}
            except Exception as exc:
                statuses[exchange_id] = {"ok": False, "message": str(exc)[:160]}
    books.sort(key=lambda row: row["exchange"])
    return books, statuses


def _get_ticker(exchange_id: str, client, symbol: str):
    try:
        if not client.markets:
            client.load_markets()
        if symbol not in client.markets:
            return symbol, None
        t = client.fetch_ticker(symbol)
        return symbol, {
            "symbol": symbol,
            "last": _safe_num(t.get("last")),
            "bid": _safe_num(t.get("bid")),
            "ask": _safe_num(t.get("ask")),
            "change": _safe_num(t.get("percentage")),
            "quote_volume": _safe_num(t.get("quoteVolume")),
            "timestamp": t.get("timestamp") or int(time.time() * 1000),
        }
    except Exception:
        return symbol, None


def fetch_alt_tickers(clients: dict, exchange_id: str, symbols: list[str]) -> list[dict]:
    """Fetch a compact watchlist serially through one rate-limited CCXT client."""
    client = clients.get(exchange_id)
    if client is None:
        return []
    rows = []
    try:
        if not client.markets:
            client.load_markets()
    except Exception:
        return []
    for symbol in symbols:
        try:
            if symbol not in client.markets:
                continue
            t = client.fetch_ticker(symbol)
            row = {
                "symbol": symbol,
                "last": _safe_num(t.get("last")),
                "bid": _safe_num(t.get("bid")),
                "ask": _safe_num(t.get("ask")),
                "change": _safe_num(t.get("percentage")),
                "quote_volume": _safe_num(t.get("quoteVolume")),
                "timestamp": t.get("timestamp") or int(time.time() * 1000),
            }
            if row["last"] is not None:
                rows.append(row)
        except Exception:
            continue
    return sorted(rows, key=lambda row: row["symbol"])


def fetch_multi_exchange_watch(clients: dict, symbols: list[str], exchange_ids: list[str]) -> list[dict]:
    """Fetch a small multi-asset watchlist from the featured venues only."""
    rows = []

    def get_venue_rows(exchange_id: str):
        client = clients.get(exchange_id)
        if client is None:
            return []
        try:
            if not client.markets:
                client.load_markets()
            valid_symbols = [symbol for symbol in symbols if symbol in client.markets]
            if not valid_symbols:
                return []

            ticker_map = {}
            if client.has.get("fetchTickers"):
                try:
                    ticker_map = client.fetch_tickers(valid_symbols) or {}
                except Exception:
                    ticker_map = {}
            output = []
            for symbol in valid_symbols:
                ticker = ticker_map.get(symbol)
                if ticker is None:
                    try:
                        ticker = client.fetch_ticker(symbol)
                    except Exception:
                        continue
                bid = _safe_num(ticker.get("bid"))
                ask = _safe_num(ticker.get("ask"))
                last = _safe_num(ticker.get("last"))
                if bid is None and ask is None and last is None:
                    continue
                output.append({
                    "exchange_id": exchange_id,
                    "exchange": EXCHANGES[exchange_id]["name"],
                    "symbol": symbol,
                    "bid": bid,
                    "ask": ask,
                    "last": last,
                    "change": _safe_num(ticker.get("percentage")),
                    "timestamp": ticker.get("timestamp") or int(time.time() * 1000),
                })
            return output
        except Exception:
            return []

    with ThreadPoolExecutor(max_workers=min(6, max(1, len(exchange_ids)))) as pool:
        futures = [pool.submit(get_venue_rows, exchange_id) for exchange_id in exchange_ids]
        for future in as_completed(futures):
            try:
                rows.extend(future.result())
            except Exception:
                continue
    return rows
