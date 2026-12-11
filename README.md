# Arbitrage Market Terminal — Divyansh Tiwari

A dark, market-terminal-style **spot-market research and paper-arbitrage simulator** built with Python, Streamlit, Plotly and CCXT.

> **Safety notice:** this project uses public market data only. It does not connect with exchange accounts, request API keys, place orders, or execute flash loans. Simulated opportunities are estimates, not guaranteed executable profits.

## Features

- Intro screen branded for Divyansh Tiwari.
- 18 exchange venues, with six featured venues highlighted.
- Public spot order-book snapshots through CCXT; no API keys required.
- User-entered USDT capital; modeled buy notional plus buy-side fee must fit within the entered capital.
- Cross-exchange route estimates using visible order-book depth, venue amount precision, and market min/max limits when supplied by CCXT.
- Editable per-exchange taker-fee assumptions with source and confidence notes.
- Selected-venue price history chart, bid/ask/spread metrics, route P/L chart, and multi-asset watch panel.
- Green positive P/L and red negative P/L.
- Local-only Streamlit binding by default (`127.0.0.1`).

## Windows quick start

1. Install Python 3.11 or newer.
2. Download or clone this repository.
3. Open the project folder and double-click `start_windows.bat`.
4. Wait for Streamlit to start, then open `http://127.0.0.1:8501` if it does not open automatically.

The launcher creates an isolated `.venv` and installs dependencies from `requirements.txt`. This keeps this project separate from other Python environments on your computer.

## Manual setup (PowerShell)

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address 127.0.0.1
```

## Tests and local checks

```powershell
python -m unittest discover -s tests -v
python -m compileall -q .
python security_check.py
```

The unit tests use synthetic order books and mocked exchange precision. They do not place trades or require network access. The security script is a basic accidental-secret and unsafe-call scan, not a complete security audit.

## Fee assumptions

The app uses spot **taker-fee assumptions** because the modeled strategy buys against asks and sells against bids. Published fee schedules can vary by country, trading pair, 30-day volume, VIP tier, fee token, account type and promotions. Some displayed values are estimates or provisional planning assumptions rather than verified personal account rates. Review the source link in the app and replace each value with the rate shown in your own exchange account before using the estimates.

The model expresses both fees as quote-currency-equivalent percentages of each leg's notional. Actual fee-currency treatment can differ. Withdrawal/network fees, deposit fees, taxes, transfer delays, pre-funded balances, latency, and risks from unsynchronized snapshots are not fully modeled.

## Important model limitations

- This is **centralized-exchange spot arbitrage simulation**, not an on-chain flash-loan executor.
- Cross-exchange spot arbitrage generally requires assets pre-funded at both venues; transfers are not atomic.
- Public REST snapshots may be delayed, stale, rate-limited, region-restricted or unavailable.
- The interface refreshes every second while market data is cached for a longer interval to reduce API load. Streamlit still redraws the live terminal fragment; this is not a zero-redraw native trading client.
- A positive simulated P/L is not a promise that both legs can be filled at those prices.

## Security

- No exchange API credentials are needed or read by the application.
- Only public market-data endpoints are used by the market-data module.
- No order-placement or private balance workflow is part of the simulator.
- `.gitignore` excludes `.env`, virtual environments, Streamlit secrets and private-key files.
- The launcher binds to `127.0.0.1`. Do not expose the app to a public network without adding authentication and a security review.
- Never commit `.env`, API keys, passwords, private keys, or account exports to GitHub.

## Repository structure

```text
app.py                  Streamlit user interface
config.py               Exchange list, fee assumptions and app settings
market_data.py          Public CCXT market-data adapters
arbitrage.py            Budget-aware route evaluation
profit_calculator.py    Order-book execution and P/L calculations
security_check.py       Basic source-tree safety scan
tests/                  Offline unit tests
requirements.txt        Python dependencies
start_windows.bat       Windows launcher
```

## License

Choose a license before making the repository public. If you do not want others reusing or modifying the code, do not add an open-source license until you have decided on the terms.
