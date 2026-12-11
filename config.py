"""Arbitrage Market Terminal configuration. Public market data only; no trading keys."""

PROJECT_NAME = "ARBITRAGE MARKET TERMINAL"
PROJECT_VERSION = "5.0.0"
FEE_REVIEW_DATE = "2026-12-11"
OWNER_NAME = "Divyansh Tiwari"

# CCXT exchange IDs. Availability and market symbols vary by region and venue.
EXCHANGES = {
    "binance":   {"name": "Binance",    "short": "BIN", "featured": True},
    "bybit":     {"name": "Bybit",      "short": "BYB", "featured": True},
    "okx":       {"name": "OKX",        "short": "OKX", "featured": True},
    "kraken":    {"name": "Kraken",     "short": "KRA", "featured": True},
    "coinbase":  {"name": "Coinbase",   "short": "CB",  "featured": True},
    "kucoin":    {"name": "KuCoin",     "short": "KUC", "featured": True},
    "gateio":    {"name": "Gate.io",    "short": "GATE", "featured": False},
    "bitget":    {"name": "Bitget",     "short": "BITG", "featured": False},
    "mexc":      {"name": "MEXC",       "short": "MEXC", "featured": False},
    "htx":       {"name": "HTX",        "short": "HTX", "featured": False},
    "cryptocom": {"name": "Crypto.com", "short": "CDC", "featured": False},
    "bitstamp":  {"name": "Bitstamp",   "short": "BITS", "featured": False},
    "gemini":    {"name": "Gemini",     "short": "GEM",  "featured": False},
    "bitfinex":  {"name": "Bitfinex",   "short": "BFX",  "featured": False},
    "whitebit":  {"name": "WhiteBIT",   "short": "WBIT", "featured": False},
    "bingx":     {"name": "BingX",      "short": "BING", "featured": False},
    "coinex":    {"name": "CoinEx",     "short": "CEX",  "featured": False},
    "poloniex":  {"name": "Poloniex",   "short": "POL",  "featured": False},
}

# Fee defaults are standard-tier spot TAKER assumptions. Rates are fractions,
# e.g. 0.001 == 0.10%. They are editable in the UI and are NOT account guarantees.
# "verified" means an official public source explicitly showed the baseline rate.
FEE_PROFILES = {
    "binance":   {"taker": 0.0010, "status": "Published standard", "source": "https://www.binance.com/en/fee/trading"},
    "bybit":     {"taker": 0.0010, "status": "Published non-VIP", "source": "https://www.bybit.com/en/help-center/article/Bybit-Spot-Fees-Explained"},
    "okx":       {"taker": 0.0010, "status": "Baseline estimate — account tier and pair specific", "source": "https://www.okx.com/help/trading-fee-rules-faq"},
    "kraken":    {"taker": 0.0080, "status": "Published Tier 1", "source": "https://support.kraken.com/articles/cross-platform-fee-tier-changes"},
    "coinbase":  {"taker": 0.0120, "status": "Provisional conservative assumption — not a public fixed rate", "source": "https://help.coinbase.com/en/coinbase/trading-and-funding/advanced-trade/advanced-trade-fees"},
    "kucoin":    {"taker": 0.0010, "status": "Published standard pairs; pair exceptions", "source": "https://www.kucoin.com/support/360015188494"},
    "gateio":    {"taker": 0.0010, "status": "Published VIP 0 baseline; recheck current tier", "source": "https://www.gate.com/en-us/fee"},
    "bitget":    {"taker": 0.0010, "status": "Published standard", "source": "https://www.bitget.com/support/articles/12560603892734"},
    "mexc":      {"taker": 0.0005, "status": "Published spot taker baseline", "source": "https://www.mexc.com/support/article/beginner-s-guide-to-spot-trading-faq-332253318490269696"},
    "htx":       {"taker": 0.0020, "status": "Secondary reference only — confirm with HTX account fee page", "source": "https://www.htx.com/"},
    "cryptocom": {"taker": 0.0050, "status": "Published Level 1; account/CRO tier changes", "source": "https://crypto.com/exchange/document/fees-limits"},
    "bitstamp":  {"taker": 0.0016, "status": "Official API sample rate; pair/account-specific", "source": "https://www.bitstamp.net/api/"},
    "gemini":    {"taker": 0.0080, "status": "Published entry tier ActiveTrader", "source": "https://www.gemini.com/fees/activetrader-fee-schedule/"},
    "bitfinex":  {"taker": 0.0020, "status": "Editable planning estimate — verify with account fee page", "source": "https://www.bitfinex.com/fees/"},
    "whitebit":  {"taker": 0.0010, "status": "Published standard; some pairs differ", "source": "https://whitebit.com/trading-data/trading-fees"},
    "bingx":     {"taker": 0.0010, "status": "Planning baseline — fee schedule is account/pair specific", "source": "https://bingx.com/en/support/costs/"},
    "coinex":    {"taker": 0.0020, "status": "Planning baseline — VIP/market-maker tier changes", "source": "https://www.coinex.com/en/fees"},
    "poloniex":  {"taker": 0.0020, "status": "Published VIP 0", "source": "https://www.poloniex.com/app/fee"},
}

TRADING_PAIRS = [
    "BTC/USDT", "ETH/USDT", "SOL/USDT", "XRP/USDT",
    "DOGE/USDT", "BNB/USDT", "ADA/USDT", "LINK/USDT",
]

ALT_WATCH_PAIRS = ["BTC/USDT", "ETH/USDT", "SOL/USDT", "XRP/USDT", "DOGE/USDT", "BNB/USDT"]
ORDER_BOOK_LIMIT = 20
HTTP_TIMEOUT_MS = 10000
UI_REFRESH_SECONDS = 1
MARKET_CACHE_SECONDS = 5
PAPER_TRADING_ONLY = True
ALLOW_PRIVATE_API = False
ALLOW_ORDERS = False
