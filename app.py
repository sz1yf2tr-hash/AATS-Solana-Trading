
import streamlit as st
import pandas as pd

from aats.scout import run_scout
from aats.market_analysis import analyse_market
from aats.charts import analyse_charts
from aats.holders import analyse_holders
from aats.security import inspect_token_security
from aats.skeptic import skeptic_agent
from aats.chief import chief_decision
from aats.risk_manager import risk_manager


# ==========================================
# AATS — PAPER TRADING
# ==========================================

st.set_page_config(
    page_title="AATS | Solana AI Trading",
    page_icon="🚀",
    layout="wide"
)

INITIAL_CAPITAL = 100.00

for key, default in {
    "scan_results": None,
    "chart_report": None,
    "chart_pair": None,
    "audit_report": None,
    "balance": INITIAL_CAPITAL,
    "positions": [],
    "history": []
}.items():
    if key not in st.session_state:
        st.session_state[key] = default


# ==========================================
# HELIUS RPC
# ==========================================

try:
    RPC_URL = st.secrets.get("HELIUS_RPC_URL", "")
except Exception:
    RPC_URL = ""


# ==========================================
# HEADER
# ==========================================

st.title("🚀 AATS — AI Autonomous Trading System")

st.caption(
    "Solana token intelligence | Multi-agent analysis | Risk management"
)

st.warning(
    "PAPER TRADING — Apenas análise e simulação. "
    "Não são executadas transações reais."
)

st.info(
    "NEWS e SENTIMENT ainda não estão implementados. "
    "O CHIEF continuará a bloquear operações."
)


# ==========================================
# SIDEBAR
# ==========================================

st.sidebar.title("⚙️ AATS Control")
st.sidebar.write("**Network:** Solana")
st.sidebar.write("**Mode:** Paper Trading")
st.sidebar.write("**Initial capital:** €100")
st.sidebar.write("**Maximum trade:** €10")
st.sidebar.write("**Maximum daily loss:** €3")
st.sidebar.write("**Maximum positions:** 3")

if RPC_URL:
    st.sidebar.success("RPC configurada")
else:
    st.sidebar.warning("RPC não configurada")

if st.sidebar.button("Reiniciar dados da sessão"):
    for key in [
        "scan_results",
        "chart_report",
        "chart_pair",
        "audit_report",
        "balance",
        "positions",
        "history"
    ]:
        st.session_state.pop(key, None)

    st.rerun()


# ==========================================
# PORTFOLIO
# ==========================================

invested = sum(
    position["amount"]
    for position in st.session_state.positions
)

c1, c2, c3 = st.columns(3)

c1.metric("Saldo virtual", f"€{st.session_state.balance:.2f}")
c2.metric("Capital investido", f"€{invested:.2f}")
c3.metric("Posições abertas", len(st.session_state.positions))

st.divider()


# ==========================================
# SCOUT
# ==========================================

st.header("🔎 SCOUT — Solana Token Scanner")

st.write(
    "Descoberta de tokens recentes e recolha automática "
    "de dados através do DexScreener."
)

if st.button("🚀 Executar SCOUT", type="primary"):

    with st.spinner("A procurar tokens Solana..."):

        try:
            scout_result = run_scout()

            market_df = analyse_market(
                scout_result["market_data"]
            )

            st.session_state.scan_results = market_df
            st.session_state.chart_report = None
            st.session_state.chart_pair = None
            st.session_state.audit_report = None

            st.success(
                f"Scanner concluído: {len(market_df)} tokens analisados."
            )

        except Exception as error:
            st.error(f"Erro no SCOUT: {error}")


# ==========================================
# MARKET ANALYSIS
# ==========================================

if st.session_state.scan_results is not None:

    df = st.session_state.scan_results

    st.subheader("📊 Market Analysis")

    if df.empty:

        st.warning("Não foram encontrados dados de mercado.")

    else:

        st.metric("Tokens analisados", len(df))

        display_columns = [
            column for column in [
                "Name",
                "Symbol",
                "Address",
                "Price_USD",
                "Liquidity_USD",
                "Market_Cap_USD",
                "Volume_24h_USD",
                "Buy_Pressure",
                "AATS_SCORE",
                "STATUS"
            ]
            if column in df.columns
        ]

        st.dataframe(
            df[display_columns],
            use_container_width=True,
            hide_index=True
        )

        st.divider()
        st.subheader("🔍 Selecionar token")

        options = list(range(len(df)))

        selected_index = st.selectbox(
            "Token para análise",
            options,
            format_func=lambda i: (
                f"{df.iloc[i].get('Symbol', 'N/A')} — "
                f"{df.iloc[i].get('Name', 'Unknown')} — "
                f"Score {df.iloc[i].get('AATS_SCORE', 0)}"
            )
        )

        selected = df.iloc[selected_index]

        mint_address = str(selected.get("Address", ""))
        pair_address = selected.get("Pair_Address")

        st.write("**Token mint address:**")
        st.code(mint_address)

        # ==================================
        # CHARTS
        # ==================================

        st.divider()
        st.header("📈 CHARTS — Technical Analysis")

        if not pair_address or pd.isna(pair_address):

            st.warning(
                "Este resultado não contém Pair_Address. "
                "Executa novamente o SCOUT com a versão atualizada de scout.py."
            )

        else:

            st.write(
                "Análise técnica com RSI, EMA, MACD e momentum "
                "através de candles históricos."
            )

            if st.button("📈 Executar CHARTS"):

                with st.spinner(
                    "A recolher candles e calcular indicadores..."
                ):

                    try:
                        chart_result = analyse_charts(
                            str(pair_address)
                        )

                        st.session_state.chart_report = chart_result
                        st.session_state.chart_pair = str(pair_address)

                    except Exception as error:
                        st.session_state.chart_report = None
                        st.error(f"Erro no CHARTS: {error}")

            chart_report = st.session_state.chart_report

            if (
                chart_report is not None
                and st.session_state.chart_pair == str(pair_address)
            ):

                st.subheader("CHARTS Results")

                st.write(
                    "**Decision:**",
                    chart_report.get("decision")
                )

                st.metric(
                    "Technical Score",
                    f"{chart_report.get('score', 0)}/100"
                )

                st.write(
                    "**Candles analisados:**",
                    chart_report.get("candles", 0)
                )

                indicators = chart_report.get("indicators", {})

                if indicators:

                    i1, i2, i3 = st.columns(3)

                    i1.metric(
                        "RSI 14",
                        indicators.get("RSI_14", "N/A")
                    )

                    i2.metric(
                        "EMA 9",
                        f"{indicators.get('EMA_9', 0):.10f}"
                    )

                    i3.metric(
                        "EMA 21",
                        f"{indicators.get('EMA_21', 0):.10f}"
                    )

                    i4, i5, i6 = st.columns(3)

                    i4.metric(
                        "MACD",
                        f"{indicators.get('MACD', 0):.10f}"
                    )

                    i5.metric(
                        "MACD Signal",
                        f"{indicators.get('MACD_SIGNAL', 0):.10f}"
                    )

                    i6.metric(
                        "Momentum 5 candles",
                        f"{indicators.get('MOMENTUM_5_PERCENT', 0):.2f}%"
                    )

                for warning in chart_report.get("warnings", []):
                    st.warning(warning)

                if chart_report.get("approved") is True:
                    st.success("CHARTS: Technical approval.")
                else:
                    st.warning("CHARTS: Sem aprovação técnica.")

        # ==================================
        # SECURITY + HOLDERS + SKEPTIC
        # ==================================

        st.divider()
        st.header("🛡️ Blockchain Security Audit")

        if not RPC_URL:

            st.warning(
                "Configura HELIUS_RPC_URL nos Secrets "
                "do Streamlit para ativar a auditoria."
            )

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

                    liquidity = selected.get("Liquidity_USD")
                    ratio = selected.get("Volume_Liquidity_Ratio")

                    skeptic_input = {
                        "liquidity_usd": (
                            float(liquidity)
                            if pd.notna(liquidity) else None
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
                            float(ratio)
                            if pd.notna(ratio) else None
                        )
                    }

                    skeptic_report = skeptic_agent(skeptic_input)

                    current_chart = (
                        st.session_state.chart_report
                        if st.session_state.chart_pair == str(pair_address)
                        else None
                    )

                    charts_approved = (
                        current_chart is not None
                        and current_chart.get("approved") is True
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
                        "security": security,
                        "holders": holders,
                        "skeptic": skeptic_report,
                        "chief": chief_report,
                        "charts": current_chart,
                        "token": str(selected.get("Symbol", "Unknown"))
                    }

                except Exception as error:
                    st.error(f"Erro durante a auditoria: {error}")


# ==========================================
# MULTI-AGENT REPORT
# ==========================================

if st.session_state.audit_report:

    report = st.session_state.audit_report

    st.divider()
    st.header("🧠 AATS Multi-Agent Report")

    security = report["security"]
    holders = report["holders"]
    skeptic = report["skeptic"]
    chief = report["chief"]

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

    h1, h2 = st.columns(2)

    h1.metric(
        "Top 5 concentration",
        f"{holders['top5_holder_pct']:.2f}%"
    )

    h2.metric(
        "Top 10 concentration",
        f"{holders['top10_holder_pct']:.2f}%"
    )

    st.warning(
        "Auditoria parcial: apenas as 20 maiores contas "
        "foram analisadas."
    )

    st.subheader("3. SKEPTIC")

    st.write("**Decision:**", skeptic.decision)

    if skeptic.veto:
        st.error("SKEPTIC VETO — Token bloqueado.")
    else:
        st.success("Sem veto nos controlos implementados.")

    for risk in skeptic.critical_risks:
        st.error(risk)

    for warning in skeptic.warnings:
        st.warning(warning)

    for missing in skeptic.missing_data:
        st.warning(missing)

    st.subheader("4. CHARTS")

    charts = report.get("charts")

    if charts is None:
        st.warning("CHARTS ainda não aprovou este token.")
    else:
        st.write("**Decision:**", charts.get("decision"))
        st.write("**Score:**", charts.get("score", 0))
        st.write("**Approved:**", charts.get("approved"))

    st.subheader("5. CHIEF")

    st.write("**Decision:**", chief.get("decision"))
    st.write("**Reason:**", chief.get("reason"))

    if chief.get("rejected_agents"):
        st.error(
            "Agentes sem aprovação: "
            + ", ".join(chief["rejected_agents"])
        )

    st.subheader("6. Risk Manager")

    st.caption(
        "Pré-verificação ilustrativa: o cálculo diário de perdas "
        "ainda não está ligado a um histórico diário de P/L."
    )

    risk_report = risk_manager(
        skeptic_report=skeptic,
        trade_amount=5.0,
        daily_loss=0.0,
        open_positions=len(st.session_state.positions),
        total_exposure=invested,
        available_balance=st.session_state.balance
    )

    if risk_report["approved"]:
        st.success(
            "Controlos básicos de risco aprovados para revisão adicional."
        )
    else:
        st.error("Risk Manager: operação rejeitada.")

        for blocker in risk_report["blockers"]:
            st.write(f"• {blocker}")

    if chief.get("decision") != "APPROVED_FOR_RISK_REVIEW":
        st.error(
            "PAPER BUY BLOQUEADO — O CHIEF não autorizou a operação."
        )


# ==========================================
# PAPER PORTFOLIO
# ==========================================

st.divider()
st.header("💶 Paper Trading Portfolio")

st.write(
    "A abertura de posições continua desativada. "
    "Estamos a validar os agentes antes de implementar a simulação."
)

if st.session_state.positions:

    st.dataframe(
        pd.DataFrame(st.session_state.positions),
        use_container_width=True
    )

else:

    st.info("Ainda não existem posições abertas.")


# ==========================================
# HISTORY
# ==========================================

st.divider()
st.header("📜 Trading History")

if st.session_state.history:

    st.dataframe(
        pd.DataFrame(st.session_state.history),
        use_container_width=True
    )

else:

    st.info("Ainda não existem operações registadas.")


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.caption(
    "AATS v0.3 | Solana | Paper Trading | "
    "Análise experimental — não constitui aconselhamento financeiro."
)
