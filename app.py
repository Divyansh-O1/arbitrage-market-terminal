from __future__ import annotations

from datetime import datetime, timezone

import math
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from arbitrage import detect_opportunities
from config import (
    ALT_WATCH_PAIRS,
    EXCHANGES,
    FEE_PROFILES,
    FEE_REVIEW_DATE,
    MARKET_CACHE_SECONDS,
    OWNER_NAME,
    PROJECT_NAME,
    PROJECT_VERSION,
    TRADING_PAIRS,
    UI_REFRESH_SECONDS,
)
from market_data import create_exchange_clients, fetch_multi_exchange_watch, fetch_order_books


st.set_page_config(
    page_title=f"{PROJECT_NAME} · {OWNER_NAME}",
    page_icon="◆",
    layout="wide",
    initial_sidebar_state="collapsed",
)

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Manrope:wght@400;500;600;700;800&display=swap');
:root { --bg:#070b0d; --panel:#0d1417; --panel2:#111b1e; --line:#203036; --muted:#84979b; --text:#e8f1ef; --green:#00e59b; --red:#ff5364; }
html, body, [data-testid="stAppViewContainer"] { background:var(--bg); color:var(--text); font-family:'Manrope',sans-serif; }
[data-testid="stHeader"] { background:rgba(7,11,13,.92); }
[data-testid="stMainBlockContainer"] { padding: .75rem 1.25rem 1.0rem 1.25rem; max-width: 1900px; }
[data-testid="stToolbar"] { right:1rem; }
[data-testid="stMetric"] { background:linear-gradient(145deg,#10191c,#0a1012); border:1px solid var(--line); padding:9px 12px; border-radius:10px; }
[data-testid="stMetricLabel"] { color:#91a5a7 !important; font-family:'DM Mono',monospace; font-size:10px !important; letter-spacing:.12em; text-transform:uppercase; }
[data-testid="stMetricValue"] { color:#eff8f5 !important; font-family:'DM Mono',monospace; font-size:clamp(17px,1.7vw,25px) !important; }
[data-testid="stMetricDelta"] { font-family:'DM Mono',monospace; font-size:11px !important; }
[data-testid="stButton"] button { border-radius:7px; border:1px solid #25363b; background:#10191c; color:#aebfc0; min-height:31px; padding:3px 4px; font-family:'DM Mono',monospace; font-size:10px; font-weight:600; letter-spacing:.03em; }
[data-testid="stButton"] button:hover { border-color:var(--green); color:var(--green); }
[data-testid="stButton"] button[kind="primary"] { background:#0c3027; color:var(--green); border:1px solid #00a977; box-shadow:0 0 14px #00e59b16; }
[data-testid="stTextInput"] input, [data-testid="stNumberInput"] input, [data-testid="stSelectbox"] div[data-baseweb="select"] { background:#0b1215; border-color:#27383d; color:var(--text); }
[data-testid="stDataFrame"], [data-testid="stTable"] { border:1px solid var(--line); border-radius:9px; overflow:hidden; }
[data-testid="stPopover"] button { background:#10191c; border:1px solid var(--line); color:#d9e5e2; }
hr { border-color:var(--line); }
.nx-topline { display:flex; justify-content:space-between; align-items:center; padding:2px 0 9px; border-bottom:1px solid var(--line); margin-bottom:9px; }
.nx-brand { font-family:'DM Mono',monospace; letter-spacing:.18em; font-size:15px; color:#eef8f4; font-weight:500; }
.nx-brand b { color:var(--green); }
.nx-kicker { color:#73878b; font:10px 'DM Mono',monospace; letter-spacing:.14em; }
.nx-pulse { color:var(--green); font:10px 'DM Mono',monospace; }
.nx-section { color:#8ca0a3; font:10px 'DM Mono',monospace; letter-spacing:.16em; text-transform:uppercase; margin:3px 0 6px; }
.nx-card { background:linear-gradient(145deg,#111a1e,#0b1114); border:1px solid var(--line); border-radius:10px; padding:10px 12px; }
.nx-large { color:#eaf5f1; font:700 24px 'DM Mono',monospace; }
.nx-green { color:var(--green) !important; }
.nx-red { color:var(--red) !important; }
.nx-muted { color:#829599; }
.nx-small { color:#809397; font:10px 'DM Mono',monospace; }
.nx-profit { color:var(--green); font:700 18px 'DM Mono',monospace; }
.nx-loss { color:var(--red); font:700 18px 'DM Mono',monospace; }
.nx-pill { display:inline-block; border:1px solid #244139; border-radius:5px; padding:3px 6px; color:var(--green); font:9px 'DM Mono',monospace; letter-spacing:.08em; }
.nx-warning { color:#e6bd79; font-size:11px; }
.nx-intro { min-height:72vh; display:flex; flex-direction:column; justify-content:center; align-items:flex-start; padding:4vh 7vw; background:radial-gradient(ellipse at 75% 40%,#0c3b2e66 0%,#07101200 48%); }
.nx-intro-logo { color:var(--green); font:12px 'DM Mono',monospace; letter-spacing:.34em; }
.nx-intro-title { font-size:clamp(46px,8vw,104px); font-weight:800; line-height:.98; letter-spacing:-.075em; margin:16px 0; color:#eff8f5; }
.nx-intro-title span { color:var(--green); }
.nx-intro-sub { color:#8ea2a4; font:12px 'DM Mono',monospace; letter-spacing:.08em; }
.nx-gridline { border-top:1px solid #203036; margin-top:20px; padding-top:12px; width:min(760px,90%); }
@media(max-width:900px) {
 [data-testid="stMainBlockContainer"] { padding:.6rem .55rem 1rem; }
 .nx-brand { font-size:12px; }
 [data-testid="stMetric"] { padding:7px 8px; }
}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


@st.cache_resource(show_spinner=False)
def get_clients():
    return create_exchange_clients()


@st.cache_data(ttl=MARKET_CACHE_SECONDS, show_spinner=False)
def cached_order_books(symbol: str):
    return fetch_order_books(get_clients(), symbol)


@st.cache_data(ttl=MARKET_CACHE_SECONDS * 2, show_spinner=False)
def cached_multi_market_watch():
    featured_ids = [exchange_id for exchange_id, info in EXCHANGES.items() if info["featured"]]
    return fetch_multi_exchange_watch(get_clients(), ALT_WATCH_PAIRS, featured_ids)


def money(value, digits=2):
    if value is None:
        return "—"
    try:
        return f"{float(value):,.{digits}f}"
    except (TypeError, ValueError):
        return "—"


def signed_pct(value):
    if value is None:
        return "—"
    return f"{float(value):+.2f}%"


def ensure_state():
    st.session_state.setdefault("entered_terminal", False)
    st.session_state.setdefault("selected_exchange", "binance")
    st.session_state.setdefault("selected_pair", "BTC/USDT")
    st.session_state.setdefault("price_history", {})
    st.session_state.setdefault("fee_overrides", {k: float(v["taker"]) * 100 for k, v in FEE_PROFILES.items()})
    st.session_state.setdefault("budget_input", None)


def render_intro():
    st.markdown(
        f"""
        <div class="nx-intro">
          <div class="nx-intro-logo">◆ ARBITRAGE MARKET TERMINAL / MARKET INTELLIGENCE</div>
          <div class="nx-intro-title">READ THE<br><span>MARKET.</span></div>
          <div class="nx-intro-sub">CROSS-EXCHANGE SPOT MONITOR · ORDER-BOOK SIMULATION · PAPER MODE</div>
          <div class="nx-gridline">
            <div style="display:flex;justify-content:space-between;gap:20px;flex-wrap:wrap;">
              <span class="nx-small">BUILT FOR <b style="color:#e9f2ef">{OWNER_NAME.upper()}</b></span>
              <span class="nx-small">18 VENUES / PUBLIC DATA / NO ORDER EXECUTION</span>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    left, center, right = st.columns([1.2, 1, 2.5])
    with center:
        if st.button("ENTER TERMINAL  ↗", type="primary", width="stretch"):
            st.session_state.entered_terminal = True
            st.rerun()
    st.caption("ARBITRAGE MARKET TERMINAL is a research and paper-simulation interface. It never places trades or requests exchange API keys.")


def render_exchange_selector(statuses: dict):
    st.markdown('<div class="nx-section">01 / Exchange network · select a venue</div>', unsafe_allow_html=True)
    cols = st.columns(len(EXCHANGES), gap="small")
    for col, (exchange_id, info) in zip(cols, EXCHANGES.items()):
        status = statuses.get(exchange_id, {})
        is_online = bool(status.get("ok"))
        selected = st.session_state.selected_exchange == exchange_id
        prefix = "●" if is_online else "○"
        label = f"{'★' if info['featured'] else prefix} {info['short']}"
        with col:
            if st.button(
                label,
                key=f"venue_{exchange_id}",
                type="primary" if (selected or info["featured"]) else "secondary",
                help=f"{info['name']} · {'live order book available' if is_online else status.get('message', 'not responding for this pair')}",
                width="stretch",
            ):
                st.session_state.selected_exchange = exchange_id
                st.rerun()


def render_fee_editor():
    with st.popover("⚙ FEE CONTROL", width="content"):
        st.caption(f"Spot taker-fee assumptions. Values are percentages, not fractions. Reference review: {FEE_REVIEW_DATE}. Edit to match your own account tier.")
        fee_rows = []
        for exchange_id, info in EXCHANGES.items():
            profile = FEE_PROFILES[exchange_id]
            fee_rows.append({
                "Venue": info["name"],
                "Taker (%)": float(st.session_state.fee_overrides.get(exchange_id, profile["taker"] * 100)),
                "Basis": profile["status"],
                "Official / reference source": profile["source"],
            })
        edited = st.data_editor(
            pd.DataFrame(fee_rows),
            hide_index=True,
            width="stretch",
            height=390,
            disabled=["Venue", "Basis", "Official / reference source"],
            column_config={
                "Taker (%)": st.column_config.NumberColumn("Taker (%)", min_value=0.0, max_value=5.0, step=0.01, format="%.3f%%"),
                "Official / reference source": st.column_config.LinkColumn("Source", display_text="Open source"),
            },
            key="fee_editor_grid",
        )
        for exchange_id, row in zip(EXCHANGES, edited.to_dict("records")):
            try:
                value = float(row["Taker (%)"])
            except (TypeError, ValueError):
                value = float(FEE_PROFILES[exchange_id]["taker"]) * 100
            if not math.isfinite(value):
                value = float(FEE_PROFILES[exchange_id]["taker"]) * 100
            st.session_state.fee_overrides[exchange_id] = max(0.0, min(value, 5.0))
        st.caption("The simulator treats each percentage as a quote-currency-equivalent fee on that leg's notional.")


def add_history(exchange_id: str, symbol: str, book: dict | None):
    if not book:
        return
    mid = (float(book["bid"]) + float(book["ask"])) / 2
    stamp = int(book.get("timestamp") or datetime.now(timezone.utc).timestamp() * 1000)
    key = f"{exchange_id}:{symbol}"
    rows = st.session_state.price_history.setdefault(key, [])
    if not rows or stamp > rows[-1]["timestamp"]:
        rows.append({"timestamp": stamp, "mid": mid})
        if len(rows) > 240:
            del rows[:-240]


def price_chart(exchange_id: str, symbol: str):
    key = f"{exchange_id}:{symbol}"
    rows = st.session_state.price_history.get(key, [])
    fig = go.Figure()
    if rows:
        frame = pd.DataFrame(rows)
        frame["time"] = pd.to_datetime(frame["timestamp"], unit="ms", utc=True).dt.tz_convert(None)
        fig.add_trace(go.Scatter(
            x=frame["time"], y=frame["mid"], mode="lines",
            line={"color": "#00e59b", "width": 2},
            fill="tozeroy", fillcolor="rgba(0,229,155,0.055)",
            name="Mid price", hovertemplate="%{x|%H:%M:%S}<br>%{y:,.6f}<extra></extra>",
        ))
    fig.update_layout(
        height=220,
        margin={"l": 5, "r": 10, "t": 6, "b": 5},
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font={"color": "#91a5a7", "family": "DM Mono"},
        showlegend=False,
        xaxis={"showgrid": False, "zeroline": False, "tickfont": {"size": 9}, "linecolor": "#26363b"},
        yaxis={"showgrid": True, "gridcolor": "#1c2b30", "zeroline": False, "tickfont": {"size": 9}, "side": "right"},
        hovermode="x unified",
    )
    return fig



def profit_chart(opportunities: list[dict]):
    """Compact route P/L chart; labels show net return percentage."""
    rows = opportunities[:6]
    fig = go.Figure()
    if rows:
        labels = [f"{row['buy_exchange']} → {row['sell_exchange']}" for row in rows]
        values = [row["net_profit"] for row in rows]
        colors = ["#00e59b" if value >= 0 else "#ff5364" for value in values]
        text = [f"{row['net_percentage']:+.3f}%" for row in rows]
        fig.add_trace(go.Bar(
            x=values, y=labels, orientation="h",
            marker={"color": colors}, text=text, textposition="outside",
            hovertemplate="%{y}<br>Net P/L: %{x:,.4f} USDT<br>Net return: %{text}<extra></extra>",
        ))
        fig.update_yaxes(autorange="reversed")
    else:
        fig.add_annotation(text="ENTER CAPITAL · WAIT FOR LIVE ORDER BOOKS", x=.5, y=.5, xref="paper", yref="paper", showarrow=False, font={"color": "#6e8588", "size": 9})
    fig.update_layout(
        height=220, margin={"l": 4, "r": 38, "t": 6, "b": 5},
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font={"color": "#91a5a7", "family": "DM Mono", "size": 9},
        showlegend=False, bargap=.32,
        xaxis={"showgrid": True, "gridcolor": "#1c2b30", "zeroline": True, "zerolinecolor": "#52666a", "tickfont": {"size": 8}, "title": "NET P/L · USDT"},
        yaxis={"showgrid": False, "tickfont": {"size": 8}},
    )
    return fig


def aggregate_watch_rows(rows: list[dict]) -> list[dict]:
    aggregated = []
    for symbol in ALT_WATCH_PAIRS:
        same = [row for row in rows if row["symbol"] == symbol]
        bids = [row for row in same if row.get("bid") is not None]
        asks = [row for row in same if row.get("ask") is not None]
        if not bids and not asks:
            continue
        best_bid = max(bids, key=lambda row: row["bid"]) if bids else None
        best_ask = min(asks, key=lambda row: row["ask"]) if asks else None
        aggregated.append({
            "PAIR": symbol,
            "BID VENUE": best_bid["exchange"] if best_bid else "—",
            "BEST BID": best_bid["bid"] if best_bid else None,
            "ASK VENUE": best_ask["exchange"] if best_ask else "—",
            "BEST ASK": best_ask["ask"] if best_ask else None,
        })
    return aggregated

def render_terminal():
    # Fetch order books once per cache window; UI redraws every second independently.
    books, statuses = cached_order_books(st.session_state.selected_pair)

    st.markdown(
        f"""
        <div class="nx-topline">
          <div><span class="nx-brand"><b>◆</b> ARBITRAGE MARKET TERMINAL</span> <span class="nx-kicker">/ MARKET TERMINAL v{PROJECT_VERSION}</span></div>
          <div style="display:flex;gap:16px;align-items:center;">
            <span class="nx-pulse">● PAPER MODE</span>
            <span class="nx-kicker">OPERATOR: {OWNER_NAME.upper()}</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    render_exchange_selector(statuses)

    # Top controls: user supplies capital; there is no hard-coded trading cap.
    control_a, control_b, control_c, control_d, control_e = st.columns([1.45, 1.1, 1.05, 1.0, 1.0], vertical_alignment="bottom")
    with control_a:
        selected_pair = st.selectbox("MARKET PAIR", TRADING_PAIRS, key="selected_pair")
    with control_b:
        capital = st.number_input(
            "YOUR CAPITAL · USDT",
            min_value=1.0,
            value=None,
            placeholder="Enter capital",
            step=100.0,
            format="%.2f",
            key="budget_input",
            help="Buy-side quote capital. The modeled buy fee is reserved inside this amount.",
        )
    with control_c:
        selected_id = st.session_state.selected_exchange
        selected_name = EXCHANGES[selected_id]["name"]
        selected_fee = st.session_state.fee_overrides[selected_id]
        st.metric("SELECTED TAKER FEE", f"{selected_fee:.3f}%")
    with control_d:
        live_count = sum(1 for value in statuses.values() if value.get("ok"))
        st.metric("VENUES LIVE", f"{live_count} / {len(EXCHANGES)}")
    with control_e:
        render_fee_editor()

    # Pair changes cause a new fragment render; refresh snapshot variable after widget state update.
    selected_pair = st.session_state.selected_pair
    if not capital or capital <= 0:
        budget_value = None
    else:
        budget_value = float(capital)

    books_by_id = {row["exchange_id"]: row for row in books}
    selected_book = books_by_id.get(selected_id)
    add_history(selected_id, selected_pair, selected_book)
    market_watch = cached_multi_market_watch()
    watch_rows = aggregate_watch_rows(market_watch)
    selected_ticker = next((row for row in market_watch if row["exchange_id"] == selected_id and row["symbol"] == selected_pair), None)

    fee_profiles = {
        exchange_id: {"taker": float(st.session_state.fee_overrides.get(exchange_id, profile["taker"] * 100)) / 100.0}
        for exchange_id, profile in FEE_PROFILES.items()
    }
    clients = get_clients()
    opportunities = []
    if budget_value is not None and budget_value > 0 and books:
        all_routes = detect_opportunities(books, budget_value, clients, fee_profiles)
        # A venue click focuses the route matrix on trades that use that venue.
        opportunities = [
            route for route in all_routes
            if route["buy_exchange_id"] == selected_id or route["sell_exchange_id"] == selected_id
        ]

    left, right = st.columns([2.25, 1], gap="medium")
    with left:
        st.markdown(f'<div class="nx-section">02 / {selected_name} · {selected_pair} · venue intelligence</div>', unsafe_allow_html=True)
        if selected_book:
            last_mid = (selected_book["bid"] + selected_book["ask"]) / 2
            spread_abs = selected_book["ask"] - selected_book["bid"]
            spread_pct = spread_abs / last_mid * 100 if last_mid else 0
            m1, m2, m3, m4, m5, m6 = st.columns(6)
            m1.metric("MID PRICE", money(last_mid, 6))
            m2.metric("24H CHANGE", signed_pct(selected_ticker.get("change")) if selected_ticker else "—")
            m3.metric("BEST BID", money(selected_book["bid"], 6))
            m4.metric("BEST ASK", money(selected_book["ask"], 6))
            m5.metric("BOOK SPREAD", f"{spread_pct:.4f}%")
            m6.metric("24H QUOTE VOL", money(selected_ticker.get("quote_volume"), 0) if selected_ticker else "—")
        else:
            st.warning(f"{selected_name} is not returning a {selected_pair} order book. Select a different pair or venue.")
            m1, m2, m3, m4, m5, m6 = st.columns(6)
            m1.metric("MID PRICE", "—")
            m2.metric("24H CHANGE", "—")
            m3.metric("BEST BID", "—")
            m4.metric("BEST ASK", "—")
            m5.metric("BOOK SPREAD", "—")
            m6.metric("24H QUOTE VOL", "—")

        chart_a, chart_b = st.columns([1.35, 1], gap="small")
        with chart_a:
            st.markdown('<div class="nx-section">Live price trace · sampled mid-price</div>', unsafe_allow_html=True)
            st.plotly_chart(price_chart(selected_id, selected_pair), width="stretch", config={"displayModeBar": False, "scrollZoom": True})
        with chart_b:
            st.markdown('<div class="nx-section">Net P/L · return by route</div>', unsafe_allow_html=True)
            st.plotly_chart(profit_chart(opportunities), width="stretch", config={"displayModeBar": False})

        # The selected venue's own taker fee plus the best live cross-venue route.
        if budget_value is None:
            st.info("Enter your USDT capital above to activate the fee-aware arbitrage route scanner.")
        elif opportunities:
            best = opportunities[0]
            pnl_class = "nx-profit" if best["net_profit"] >= 0 else "nx-loss"
            st.markdown(
                f"""
                <div class="nx-card" style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;margin:3px 0 8px;">
                  <div><div class="nx-small">BEST ESTIMATED ROUTE · {selected_pair}</div>
                    <div style="font-size:13px;color:#e4efeb;margin-top:4px;">BUY <b>{best['buy_exchange']}</b> <span class="nx-muted">→</span> SELL <b>{best['sell_exchange']}</b></div>
                  </div>
                  <div style="text-align:right;"><div class="{pnl_class}">{best['net_profit']:+,.4f} USDT</div>
                    <div class="nx-small">NET RETURN {best['net_percentage']:+.4f}%</div>
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        elif budget_value is not None:
            st.info("No valid cross-venue route with the current budget, live books and fee assumptions.")

        st.markdown('<div class="nx-section">03 / Cross-exchange execution matrix · routes involving selected venue · fees included</div>', unsafe_allow_html=True)
        if budget_value is not None and opportunities:
            table_rows = []
            for row in opportunities[:8]:
                table_rows.append({
                    "BUY VENUE": row["buy_exchange"],
                    "SELL VENUE": row["sell_exchange"],
                    "QTY": row["quantity"],
                    "BUY AVG": row["buy_average"],
                    "SELL AVG": row["sell_average"],
                    "FEE % (B/S)": f"{row['buy_fee_rate'] * 100:.3f}/{row['sell_fee_rate'] * 100:.3f}%",
                    "FEE COST": row["total_fees"],
                    "NET P/L · USDT": row["net_profit"],
                    "NET %": row["net_percentage"],
                })
            df = pd.DataFrame(table_rows)
            st.dataframe(
                df,
                hide_index=True,
                width="stretch",
                height=245,
                column_config={
                    "QTY": st.column_config.NumberColumn(format="%.6f"),
                    "BUY AVG": st.column_config.NumberColumn(format="%.6f"),
                    "SELL AVG": st.column_config.NumberColumn(format="%.6f"),
                    "FEE COST": st.column_config.NumberColumn(format="%.4f"),
                    "NET P/L · USDT": st.column_config.NumberColumn(format="%+.4f"),
                    "NET %": st.column_config.NumberColumn(format="%+.4f%%"),
                },
            )
            st.caption(f"Showing best 8 of {len(opportunities)} routes involving {selected_name}. Capital includes buy-side fee reserve; market depth and venue precision applied.")
        else:
            st.dataframe(pd.DataFrame(columns=["BUY VENUE", "SELL VENUE", "QTY", "BUY AVG", "SELL AVG", "FEE % (B/S)", "FEE COST", "NET P/L · USDT", "NET %"]), hide_index=True, width="stretch", height=150)

    with right:
        st.markdown('<div class="nx-section">04 / Cross-venue multi-asset watch · featured platforms</div>', unsafe_allow_html=True)
        if watch_rows:
            watch_df = pd.DataFrame(watch_rows)
            st.dataframe(
                watch_df,
                hide_index=True,
                width="stretch",
                height=225,
                column_config={
                    "BEST BID": st.column_config.NumberColumn(format="%.6f"),
                    "BEST ASK": st.column_config.NumberColumn(format="%.6f"),
                },
            )
            st.caption("Best visible bid / ask across Binance, Bybit, OKX, Kraken, Coinbase and KuCoin where the pair is listed.")
        else:
            st.info("Cross-venue watchlist is waiting for public market tickers.")

        st.markdown('<div class="nx-section">Venue matrix · current pair</div>', unsafe_allow_html=True)
        venue_rows = []
        for exchange_id, info in EXCHANGES.items():
            row = books_by_id.get(exchange_id)
            if row:
                mid = (row["bid"] + row["ask"]) / 2
                spread = (row["ask"] - row["bid"]) / mid * 100 if mid else 0
                venue_rows.append({"VENUE": info["short"], "MID": mid, "SPREAD": spread})
        venue_rows.sort(key=lambda item: item["SPREAD"])
        if venue_rows:
            venue_df = pd.DataFrame(venue_rows[:9])
            st.dataframe(
                venue_df,
                hide_index=True,
                width="stretch",
                height=240,
                column_config={
                    "MID": st.column_config.NumberColumn(format="%.6f"),
                    "SPREAD": st.column_config.NumberColumn(format="%.4f%%"),
                },
            )
        else:
            st.warning("No venue quotes available for this pair yet.")

        if selected_book:
            st.markdown('<div class="nx-section">Selected venue fee basis</div>', unsafe_allow_html=True)
            profile = FEE_PROFILES[selected_id]
            st.markdown(
                f"""
                <div class="nx-card">
                  <div style="display:flex;justify-content:space-between;align-items:center;">
                    <b style="font-size:13px;">{selected_name}</b>
                    <span class="nx-pill">TAKER / SPOT</span>
                  </div>
                  <div class="nx-large" style="margin:6px 0;">{selected_fee:.3f}%</div>
                  <div class="nx-small">{profile['status']}</div>
                  <div style="margin-top:7px;"><a href="{profile['source']}" target="_blank" style="color:#00d996;font-size:10px;">VIEW FEE SOURCE ↗</a></div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    stamp_values = [row.get("timestamp") for row in books if row.get("timestamp")]
    if stamp_values:
        last_update = datetime.fromtimestamp(max(stamp_values) / 1000, tz=timezone.utc).strftime("%H:%M:%S UTC")
    else:
        last_update = "waiting for first quote"
    st.markdown(
        f"<div style='display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;border-top:1px solid #203036;margin-top:7px;padding-top:7px;color:#75898d;font:9px DM Mono,monospace;'><span>PUBLIC REST DATA · UI REFRESH {UI_REFRESH_SECONDS}s · SNAPSHOT CACHE {MARKET_CACHE_SECONDS}s · LAST BOOK UPDATE {last_update}</span><span>NO PRIVATE KEYS · NO ORDERS · PRE-FUNDED CEX BALANCES REQUIRED</span></div>",
        unsafe_allow_html=True,
    )

    # Always visible model limitations: these prevent a false impression of guaranteed execution.
    st.caption("Model limitations: public REST snapshots are not synchronized; network/withdrawal costs, taxes, transfer delay, balances, latency and venue-specific fee-currency effects are excluded. Positive simulated P/L is not guaranteed executable profit.")


def main():
    ensure_state()
    if not st.session_state.entered_terminal:
        render_intro()
        return

    # The terminal fragment refreshes on a timer; cached REST calls update less often to reduce flicker and API load.
    fragment = getattr(st, "fragment", None)
    if fragment:
        @st.fragment(run_every=UI_REFRESH_SECONDS)
        def live_terminal():
            render_terminal()
        live_terminal()
    else:
        render_terminal()
        st.caption("Automatic fragment refresh requires Streamlit 1.37 or newer. Update dependencies to enable it.")


if __name__ == "__main__":
    main()
