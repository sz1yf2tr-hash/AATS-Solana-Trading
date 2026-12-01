
import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from aats.scout import run_scout
from aats.market_analysis import analyse_market
from aats.charts import (
    get_ohlcv,
    calculate_indicators,
    analyse_charts
)
from aats.holders import analyse_holders
from aats.security import inspect_token_security
from aats.skeptic import skeptic_agent
from aats.chief import chief_decision
from aats.risk_manager import risk_manager


# =========================================================
# CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="AATS | Solana AI Trading",
    page_icon="🚀",
    layout="wide"
)

INITIAL_CAPITAL_EUR = 100.00

for key, default in {
    "scan_results": None,
    "chart_report": None,
    "chart_data": None,
    "chart_mint": None,
    "chart_pair": None,
    "audit_report": None,
    "balance": INITIAL_CAPITAL_EUR,
    "positions": [],
    "history": []
}.items():
    if key not in st.session_state:
        st.session_state[key] = default


# =========================================================
# CACHE — EVITA PEDIDOS REPETIDOS À GECKOTERMINAL
# =========================================================

@st.cache_data(ttl=60, show_spinner=False)
def cached_ohlcv(pair_address, token_address):
    return get_ohlcv(
        pair_address=pair_address,
        token_address=token_address,
        timeframe="minute",
        aggregate=1,
        limit=100
    )


# =========================================================
# RPC SECRET
# =========================================================

try:
    RPC_URL = st.secrets.get("HELIUS_RPC_URL", "")
except Exception:
    RPC_URL = ""


# =========================================================
# HEADER
# =========================================================

st.title("🚀 AATS — AI Autonomous Trading System")

st.caption(
    "Solana Token Intelligence | Multi-Agent Analysis | Risk Management"
)

st.warning(
    "PAPER TRADING — Apenas análise e simulação. "
    "Não são executadas transações reais."
)

st.info(
    "NEWS e SENTIMENT ainda não estão implementados. "
    "O CHIEF mantém as operações bloqueadas até esses agentes "
    "terem aprovações reais."
)


# =========================================================
# SIDEBAR
# =========================================================

st.sidebar.title("AATS Control")
st.sidebar.write("**Network:** Solana")
st.sidebar.write("**Mode:** Paper Trading")
st.sidebar.write("**Initial capital:** €100")
st.sidebar.write("**Maximum trade:** €10")
st.sidebar.write("**Maximum daily loss:** €3")
st.sidebar.write("**Maximum open positions:** 3")

if RPC_URL:
    st.sidebar.success("Helius RPC configurada")
else:
    st.sidebar.warning("Helius RPC não configurada")

if st.sidebar.button("Reiniciar sessão"):
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    st.rerun()


# =========================================================
# PORTFOLIO SUMMARY
# =========================================================

invested_eur = sum(
    float(position.get("amount", 0))
    for position in st.session_state.positions
)

available_balance = float(st.session_state.balance)

col1, col2, col3 = st.columns(3)

col1.metric("Saldo virtual", f"€{available_balance:.2f}")
col2.metric("Capital investido", f"€{invested_eur:.2f}")
col3.metric("Posições abertas", len(st.session_state.positions))

st.divider()


# =========================================================
# SCOUT
# =========================================================

st.header("🔎 SCOUT — Solana Token Scanner")

st.write(
    "Descobre tokens e recolhe dados de mercado através do DexScreener."
)

if st.button("Executar SCOUT", type="primary"):

    with st.spinner("A procurar tokens Solana..."):

        try:
            scout_result = run_scout()
            raw_market_data = scout_result.get("market_data")

            market_df = analyse_market(raw_market_data)

            if market_df is None:
                market_df = pd.DataFrame()

            st.session_state.scan_results = market_df
            st.session_state.chart_report = None
            st.session_state.chart_data = None
            st.session_state.chart_mint = None
            st.session_state.chart_pair = None
            st.session_state.audit_report = None

            st.success(
                f"SCOUT concluído: {len(market_df)} tokens analisados."
            )

        except Exception as error:
            st.error(f"Erro durante o SCOUT: {error}")


# =========================================================
# MARKET ANALYSIS
# =========================================================

df = st.session_state.scan_results

if df is not None:

    st.divider()
    st.header("📊 Market Analysis")

    if df.empty:

        st.warning("Não foram encontrados dados de mercado.")

    else:

        st.metric("Tokens analisados", len(df))

        wanted_columns = [
            "Name",
            "Symbol",
            "Address",
            "Pair_Address",
            "Price_USD",
            "Liquidity_USD",
            "Market_Cap_USD",
            "Volume_24h_USD",
            "Buy_Pressure",
            "AATS_SCORE",
            "STATUS"
        ]

        display_columns = [
            column for column in wanted_columns
            if column in df.columns
        ]

        st.dataframe(
            df[display_columns],
            use_container_width=True,
            hide_index=True
        )

        # -------------------------------------------------
        # TOKEN SELECTION
        # -------------------------------------------------

        st.subheader("Selecionar token")

        selected_index = st.selectbox(
            "Token para análise",
            list(range(len(df))),
            format_func=lambda index: (
                f"{df.iloc[index].get('Symbol', 'N/A')} — "
                f"{df.iloc[index].get('Name', 'Unknown')} — "
                f"Score {df.iloc[index].get('AATS_SCORE', 0)}"
            )
        )

        selected = df.iloc[selected_index]

        mint_value = selected.get("Address")
        pair_value = selected.get("Pair_Address")

        mint_address = (
            str(mint_value).strip()
            if pd.notna(mint_value) else ""
        )

        pair_address = (
            str(pair_value).strip()
            if pd.notna(pair_value) else ""
        )

        st.write("**Token Mint Address**")
        st.code(mint_address or "Indisponível")

        st.write("**Pool / Pair Address**")
        st.code(pair_address or "Indisponível")


        # =================================================
        # CHARTS — ONE API REQUEST
        # =================================================

        st.divider()
        st.header("📈 CHARTS — Technical Analysis")

        st.write(
            "RSI, EMA 9, EMA 21, MACD e Momentum através "
            "de candles históricos."
        )

        if not mint_address:

            st.error("Endereço Mint indisponível.")

        elif not pair_address:

            st.warning("Este token não tem Pair Address identificado.")

        elif st.button("Executar CHARTS"):

            with st.spinner(
                "A recolher candles e a calcular indicadores..."
            ):

                try:
                    # ÚNICA consulta à GeckoTerminal nesta análise.
                    candles = cached_ohlcv(
                        pair_address,
                        mint_address
                    )

                    if candles is None or candles.empty:

                        error_message = (
                            candles.attrs.get(
                                "error",
                                "Não foram recebidos candles."
                            )
                            if candles is not None
                            else "Não foram recebidos candles."
                        )

                        chart_result = {
                            "decision": "INSUFFICIENT DATA",
                            "approved": False,
                            "reason": error_message,
                            "score": 0,
                            "candles": 0,
                            "indicators": {},
                            "warnings": []
                        }

                        indicator_data = None

                    else:

                        # Calcular indicadores uma única vez.
                        indicator_data = calculate_indicators(candles)

                        # Reutilizar os mesmos candles e indicadores.
                        chart_result = analyse_charts(
                            pair_address=pair_address,
                            token_address=mint_address,
                            candles=candles,
                            indicator_data=indicator_data
                        )

                    st.session_state.chart_report = chart_result

                    st.session_state.chart_data = (
                        indicator_data
                        if indicator_data is not None
                        else None
                    )

                    st.session_state.chart_mint = mint_address
                    st.session_state.chart_pair = pair_address

                    st.session_state.audit_report = None

                except Exception as error:

                    st.session_state.chart_report = {
                        "decision": "ERROR",
                        "approved": False,
                        "reason": str(error),
                        "score": 0,
                        "candles": 0,
                        "indicators": {},
                        "warnings": []
                    }

                    st.session_state.chart_data = None
                    st.session_state.chart_mint = mint_address
                    st.session_state.chart_pair = pair_address


        # =================================================
        # DISPLAY CHARTS RESULTS
        # =================================================

        chart_report = st.session_state.chart_report

        current_chart = (
            chart_report is not None
            and st.session_state.chart_mint == mint_address
            and st.session_state.chart_pair == pair_address
        )

        if current_chart:

            st.subheader("CHARTS Results")

            st.write(
                "**Decision:**",
                chart_report.get("decision", "UNKNOWN")
            )

            st.write(
                "**Reason:**",
                chart_report.get("reason", "Sem explicação.")
            )

            metric1, metric2 = st.columns(2)

            metric1.metric(
                "Technical Score",
                f"{chart_report.get('score', 0)}/100"
            )

            metric2.metric(
                "Candles analysed",
                chart_report.get("candles", 0)
            )

            indicators = chart_report.get("indicators") or {}

            if indicators:

                st.subheader("Technical Indicators")

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "RSI 14",
                    str(indicators.get("RSI_14", "N/A"))
                )

                col2.metric(
                    "EMA 9",
                    f"{indicators.get('EMA_9', 0):.10g}"
                    if isinstance(indicators.get("EMA_9"), (int, float))
                    else "N/A"
                )

                col3.metric(
                    "EMA 21",
                    f"{indicators.get('EMA_21', 0):.10g}"
                    if isinstance(indicators.get("EMA_21"), (int, float))
                    else "N/A"
                )

                col4, col5, col6 = st.columns(3)

                col4.metric(
                    "MACD",
                    f"{indicators.get('MACD', 0):.10g}"
                    if isinstance(indicators.get("MACD"), (int, float))
                    else "N/A"
                )

                col5.metric(
                    "MACD Signal",
                    f"{indicators.get('MACD_SIGNAL', 0):.10g}"
                    if isinstance(indicators.get("MACD_SIGNAL"), (int, float))
                    else "N/A"
                )

                col6.metric(
                    "Momentum",
                    f"{indicators.get('MOMENTUM_5_PERCENT', 0):.2f}%"
                    if isinstance(
                        indicators.get("MOMENTUM_5_PERCENT"),
                        (int, float)
                    )
                    else "N/A"
                )


            # -------------------------------------------------
            # CANDLESTICK + EMA
            # -------------------------------------------------

            chart_df = st.session_state.chart_data

            if chart_df is not None and not chart_df.empty:

                st.divider()
                st.subheader("🕯️ Candlestick Chart — EMA 9 / EMA 21")

                plot_df = chart_df.copy()

                plot_df["date"] = pd.to_datetime(
                    plot_df["timestamp"],
                    unit="s",
                    utc=True
                )

                figure = go.Figure()

                figure.add_trace(
                    go.Candlestick(
                        x=plot_df["date"],
                        open=plot_df["open"],
                        high=plot_df["high"],
                        low=plot_df["low"],
                        close=plot_df["close"],
                        name="Preço"
                    )
                )

                figure.add_trace(
                    go.Scatter(
                        x=plot_df["date"],
                        y=plot_df["EMA_9"],
                        name="EMA 9",
                        mode="lines"
                    )
                )

                figure.add_trace(
                    go.Scatter(
                        x=plot_df["date"],
                        y=plot_df["EMA_21"],
                        name="EMA 21",
                        mode="lines"
                    )
                )

                figure.update_layout(
                    title="Preço e médias móveis",
                    xaxis_title="Hora",
                    yaxis_title="Preço USD",
                    xaxis_rangeslider_visible=False,
                    height=500,
                    template="plotly_dark",
                    legend=dict(orientation="h")
                )

                st.plotly_chart(
                    figure,
                    use_container_width=True
                )


                # -------------------------------------------------
                # RSI
                # -------------------------------------------------

                st.subheader("RSI — Relative Strength Index")

                rsi_figure = go.Figure()

                rsi_figure.add_trace(
                    go.Scatter(
                        x=plot_df["date"],
                        y=plot_df["RSI_14"],
                        name="RSI 14",
                        mode="lines"
                    )
                )

                rsi_figure.add_hline(
                    y=70,
                    line_dash="dash",
                    annotation_text="Sobrecompra"
                )

                rsi_figure.add_hline(
                    y=30,
                    line_dash="dash",
                    annotation_text="Sobrevenda"
                )

                rsi_figure.update_layout(
                    title="RSI 14",
                    yaxis=dict(range=[0, 100]),
                    height=320,
                    template="plotly_dark"
                )

                st.plotly_chart(
                    rsi_figure,
                    use_container_width=True
                )

            else:

                st.warning(
                    "Não existem candles suficientes para desenhar "
                    "os gráficos. São necessários pelo menos 35."
                )

            for warning in chart_report.get("warnings", []):
                st.warning(warning)

            if chart_report.get("approved") is True:
                st.success("CHARTS: aprovação técnica preliminar.")
            else:
                st.warning("CHARTS: sem aprovação técnica.")


        # =================================================
        # BLOCKCHAIN SECURITY AUDIT
        # =================================================

        st.divider()
        st.header("🛡️ Blockchain Security Audit")

        if not RPC_URL:

            st.warning(
                "Configura HELIUS_RPC_URL nos Streamlit Secrets "
                "para ativar a auditoria on-chain."
            )

        elif not mint_address:

            st.warning("Endereço Mint indisponível.")

        elif st.button("Executar auditoria completa"):

            with st.spinner("A consultar a blockchain Solana..."):

                try:

                    security = inspect_token_security(
                        RPC_URL,
                        mint_address
                    )

                    holders = analyse_holders(
                        RPC_URL,
                        mint_address
                    )

                    liquidity_value = selected.get("Liquidity_USD")
                    ratio_value = selected.get("Volume_Liquidity_Ratio")

                    skeptic_input = {
                        "liquidity_usd": (
                            float(liquidity_value)
                            if pd.notna(liquidity_value)
                            else None
                        ),
                        "top5_holder_pct": holders.get(
                            "top5_holder_pct"
                        ),
                        "mint_authority_revoked": security.get(
                            "mint_authority_revoked"
                        ),
                        "freeze_authority_revoked": security.get(
                            "freeze_authority_revoked"
                        ),
                        "extensions_verified": security.get(
                            "extensions_verified"
                        ),
                        "extensions": security.get("extensions"),
                        "volume_liquidity_ratio": (
                            float(ratio_value)
                            if pd.notna(ratio_value)
                            else None
                        )
                    }

                    skeptic_report = skeptic_agent(skeptic_input)

                    charts_approved = (
                        current_chart
                        and chart_report.get("approved") is True
                    )

                    chief_report = chief_decision(
                        scout_approved=(
                            selected.get("STATUS") == "WATCHLIST"
                        ),
                        charts_approved=charts_approved,
                        news_approved=False,
                        sentiment_approved=False,
                        skeptic_report=skeptic_report
                    )

                    st.session_state.audit_report = {
                        "token": str(
                            selected.get("Symbol", "Unknown")
                        ),
                        "security": security,
                        "holders": holders,
                        "skeptic": skeptic_report,
                        "chief": chief_report,
                        "charts": (
                            chart_report if current_chart else None
                        )
                    }

                except Exception as error:

                    st.error(
                        f"Erro durante a auditoria: {error}"
                    )


# =========================================================
# MULTI-AGENT REPORT
# =========================================================

audit_report = st.session_state.audit_report

if audit_report is not None:

    st.divider()
    st.header("🤖 AATS Multi-Agent Report")

    security = audit_report["security"]
    holders = audit_report["holders"]
    skeptic = audit_report["skeptic"]
    chief = audit_report["chief"]
    charts = audit_report.get("charts")

    st.subheader("1. Security")

    st.write("**Security status:**", security.get("security_status"))
    st.write("**Token program:**", security.get("program"))
    st.write(
        "**Mint authority revoked:**",
        security.get("mint_authority_revoked")
    )
    st.write(
        "**Freeze authority revoked:**",
        security.get("freeze_authority_revoked")
    )
    st.write(
        "**Extensions verified:**",
        security.get("extensions_verified")
    )
    st.write("**Extensions:**", security.get("extensions"))

    st.subheader("2. Holders")

    holder_col1, holder_col2 = st.columns(2)

    holder_col1.metric(
        "Top 5 concentration",
        f"{holders.get('top5_holder_pct', 0):.2f}%"
    )

    holder_col2.metric(
        "Top 10 concentration",
        f"{holders.get('top10_holder_pct', 0):.2f}%"
    )

    st.warning(
        "Auditoria parcial: apenas as 20 maiores contas consultadas "
        "foram analisadas. Não representa todos os detentores."
    )

    st.subheader("3. SKEPTIC")

    st.write(
        "**Decision:**",
        getattr(skeptic, "decision", "UNKNOWN")
    )

    if getattr(skeptic, "veto", True):
        st.error("SKEPTIC VETO — Token bloqueado.")
    else:
        st.success("Sem veto nos controlos implementados.")

    for risk in getattr(skeptic, "critical_risks", []):
        st.error(risk)

    for warning in getattr(skeptic, "warnings", []):
        st.warning(warning)

    for missing in getattr(skeptic, "missing_data", []):
        st.warning(missing)

    st.subheader("4. CHARTS")

    if charts is None:
        st.warning("Não existe aprovação técnica para este token.")
    else:
        st.write("**Decision:**", charts.get("decision"))
        st.write("**Technical score:**", charts.get("score", 0))

    st.subheader("5. CHIEF")

    st.write("**Decision:**", chief.get("decision"))
    st.write("**Reason:**", chief.get("reason"))

    rejected_agents = chief.get("rejected_agents", [])

    if rejected_agents:
        st.error(
            "Agentes sem aprovação: "
            + ", ".join(rejected_agents)
        )

    st.subheader("6. Risk Manager")

    st.caption(
        "Pré-verificação de risco. O P/L diário e a contabilidade "
        "de posições ainda não estão integrados."
    )

    risk_result = risk_manager(
        skeptic_report=skeptic,
        trade_amount=5.0,
        daily_loss=0.0,
        open_positions=len(st.session_state.positions),
        total_exposure=invested_eur,
        available_balance=available_balance
    )

    if risk_result.get("approved"):
        st.success("Controlos básicos de risco aprovados.")
    else:
        st.error("Risk Manager: operação rejeitada.")

        for blocker in risk_result.get("blockers", []):
            st.write(f"- {blocker}")

    if chief.get("decision") != "APPROVED_FOR_RISK_REVIEW":
        st.error(
            "PAPER BUY BLOQUEADO — o CHIEF não autorizou a operação."
        )


# =========================================================
# PAPER PORTFOLIO
# =========================================================

st.divider()
st.header("💼 Paper Trading Portfolio")

st.write(
    "A abertura e o fecho de posições continuam desativados. "
    "Esta versão serve para validar os dados e os agentes."
)

if st.session_state.positions:
    st.dataframe(
        pd.DataFrame(st.session_state.positions),
        use_container_width=True
    )
else:
    st.info("Ainda não existem posições abertas.")


# =========================================================
# TRADING HISTORY
# =========================================================

st.divider()
st.header("Trading History")

if st.session_state.history:
    st.dataframe(
        pd.DataFrame(st.session_state.history),
        use_container_width=True
    )
else:
    st.info("Ainda não existem operações registadas.")


# =========================================================
# FOOTER
# =========================================================

st.divider()

st.caption(
    "AATS v0.7 | Solana | Paper Trading | "
    "Sistema experimental — não constitui aconselhamento financeiro."
)
