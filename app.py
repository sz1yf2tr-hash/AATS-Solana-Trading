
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
# AATS CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="AATS | Solana AI Trading",
    page_icon="🚀",
    layout="wide"
)

INITIAL_CAPITAL = 100.00

DEFAULTS = {
    "scan_results": None,
    "chart_report": None,
    "chart_pair": None,
    "chart_token": None,
    "audit_report": None,
    "balance": INITIAL_CAPITAL,
    "positions": [],
    "history": []
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value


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
    "Solana intelligence | Multi-agent analysis | Risk management"
)

st.warning(
    "PAPER TRADING — Apenas análise e simulação. "
    "Nenhuma transação real é executada."
)

st.info(
    "NEWS e SENTIMENT ainda não estão implementados. "
    "O CHIEF mantém as operações bloqueadas."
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

    for key in DEFAULTS:
        st.session_state.pop(key, None)

    st.rerun()


# ==========================================
# PORTFOLIO
# ==========================================

invested = sum(
    float(position["amount"])
    for position in st.session_state.positions
)

c1, c2, c3 = st.columns(3)

c1.metric(
    "Saldo virtual",
    f"€{st.session_state.balance:.2f}"
)

c2.metric(
    "Capital investido",
    f"€{invested:.2f}"
)

c3.metric(
    "Posições abertas",
    len(st.session_state.positions)
)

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
            st.session_state.chart_token = None
            st.session_state.audit_report = None

            st.success(
                f"Scanner concluído: "
                f"{len(market_df)} tokens analisados."
            )

        except Exception as error:

            st.error(f"Erro no SCOUT: {error}")


# ==========================================
# MARKET ANALYSIS
# ==========================================

if st.session_state.scan_results is not None:

    df = st.session_state.scan_results

    st.header("📊 Market Analysis")

    if df.empty:

        st.warning("Não foram encontrados dados de mercado.")

    else:

        st.metric("Tokens analisados", len(df))

        display_columns = [
            column for column in [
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
            if column in df.columns
        ]

        st.dataframe(
            df[display_columns],
            use_container_width=True,
            hide_index=True
        )

        # ==================================
        # TOKEN SELECTION
        # ==================================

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

        mint_address = str(
            selected.get("Address", "")
        )

        pair_value = selected.get("Pair_Address")

        pair_address = (
            str(pair_value)
            if pd.notna(pair_value)
            else ""
        )

        st.write("**Token Mint Address:**")
        st.code(mint_address)

        st.write("**Pool Address:**")

        if pair_address:
            st.code(pair_address)
        else:
            st.warning("Pool address indisponível.")


        # ==================================
        # CHARTS
        # ==================================

        st.divider()

        st.header("📈 CHARTS — Technical Analysis")

        st.write(
            "Análise técnica com RSI, EMA, MACD e momentum "
            "através de candles históricos de 5 minutos."
        )

        if not pair_address:

            st.error(
                "Não existe Pair_Address para este token. "
                "Não é possível executar a análise técnica."
            )

        elif st.button("📈 Executar CHARTS"):

            with st.spinner(
                "A recolher candles históricos..."
            ):

                try:

                    chart_result = analyse_charts(
                        pair_address=pair_address,
                        token_address=mint_address
                    )

                    st.session_state.chart_report = chart_result
                    st.session_state.chart_pair = pair_address
                    st.session_state.chart_token = mint_address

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

                    st.session_state.chart_pair = pair_address
                    st.session_state.chart_token = mint_address


        # ==================================
        # CHARTS RESULTS
        # ==================================

        chart_report = st.session_state.chart_report

        if (
            chart_report is not None
            and st.session_state.chart_pair == pair_address
            and st.session_state.chart_token == mint_address
        ):

            st.subheader("CHARTS Results")

            st.write(
                "**Decision:**",
                chart_report.get("decision")
            )

            st.write(
                "**Reason:**",
                chart_report.get("reason", "Not available")
            )

            c1, c2 = st.columns(2)

            c1.metric(
                "Technical Score",
                f"{chart_report.get('score', 0)}/100"
            )

            c2.metric(
                "Candles analysed",
                chart_report.get("candles", 0)
            )

            indicators = chart_report.get(
                "indicators", {}
            )

            if indicators:

                st.subheader("Technical Indicators")

                a, b, c = st.columns(3)

                a.metric(
                    "RSI 14",
                    indicators.get("RSI_14", "N/A")
                )

                b.metric(
                    "EMA 9",
                    f"{indicators.get('EMA_9', 0):.10f}"
                )

                c.metric(
                    "EMA 21",
                    f"{indicators.get('EMA_21', 0):.10f}"
                )

                d, e, f = st.columns(3)

                d.metric(
                    "MACD",
                    f"{indicators.get('MACD', 0):.10f}"
                )

                e.metric(
                    "MACD Signal",
                    f"{indicators.get('MACD_SIGNAL', 0):.10f}"
                )

                f.metric(
                    "Momentum",
                    f"{indicators.get('MOMENTUM_5_PERCENT', 0):.2f}%"
                )

            for warning in chart_report.get("warnings", []):
                st.warning(warning)

            if chart_report.get("approved") is True:
                st.success("CHARTS: Technical approval.")
            else:
                st.warning("CHARTS: No technical approval.")


        # ==================================
        # BLOCKCHAIN SECURITY AUDIT
        # ==================================

        st.divider()

        st.header("🛡️ Blockchain Security Audit")

        if not RPC_URL:

            st.warning(
                "Configura HELIUS_RPC_URL nos Secrets "
                "do Streamlit."
            )

        elif st.button("Executar auditoria completa"):

            with st.spinner(
                "A consultar a blockchain Solana..."
            ):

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
                    ratio = selected.get(
                        "Volume_Liquidity_Ratio"
                    )

                    skeptic_input = {

                        "liquidity_usd": (
                            float(liquidity)
                            if pd.notna(liquidity)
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

                        "extensions": security.get(
                            "extensions"
                        ),

                        "volume_liquidity_ratio": (
                            float(ratio)
                            if pd.notna(ratio)
                            else None
                        )
                    }

                    skeptic_report = skeptic_agent(
                        skeptic_input
                    )

                    # CHARTS approval must match selected token
                    current_chart = None

                    if (
                        st.session_state.chart_pair == pair_address
                        and st.session_state.chart_token == mint_address
                    ):
                        current_chart = st.session_state.chart_report

                    charts_approved = (
                        current_chart is not None
                        and current_chart.get("approved") is True
                    )

                    # NEWS and SENTIMENT are not implemented.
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
                        "token": str(
                            selected.get("Symbol", "Unknown")
                        )
                    }

                except Exception as error:

                    st.error(
                        f"Erro durante a auditoria: {error}"
                    )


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

    # SECURITY

    st.subheader("1. Security")

    st.write(
        "**Security status:**",
        security.get("security_status")
    )

    st.write(
        "**Token program:**",
        security.get("program")
    )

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

    st.write(
        "**Extensions:**",
        security.get("extensions")
    )

    # HOLDERS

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

    # SKEPTIC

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

    # CHARTS

    st.subheader("4. CHARTS")

    charts = report.get("charts")

    if charts is None:
        st.warning("CHARTS sem aprovação técnica.")
    else:
        st.write(
            "**Decision:**",
            charts.get("decision")
        )

        st.write(
            "**Technical Score:**",
            charts.get("score", 0)
        )

    # CHIEF

    st.subheader("5. CHIEF")

    st.write(
        "**Decision:**",
        chief.get("decision")
    )

    st.write(
        "**Reason:**",
        chief.get("reason")
    )

    if chief.get("rejected_agents"):
        st.error(
            "Agentes sem aprovação: "
            + ", ".join(chief["rejected_agents"])
        )

    # RISK MANAGER

    st.subheader("6. Risk Manager")

    st.caption(
        "Pré-verificação de risco. O cálculo diário de perdas "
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
            "Controlos básicos de risco aprovados."
        )

    else:

        st.error("Risk Manager: operação rejeitada.")

        for blocker in risk_report["blockers"]:
            st.write(f"• {blocker}")

    if chief.get("decision") != "APPROVED_FOR_RISK_REVIEW":

        st.error(
            "PAPER BUY BLOQUEADO — CHIEF não autorizou a operação."
        )


# ==========================================
# PAPER PORTFOLIO
# ==========================================

st.divider()

st.header("💶 Paper Trading Portfolio")

st.write(
    "A abertura de posições continua desativada "
    enquanto os agentes em falta não forem implementados."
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
    "AATS v0.4 | Solana | Paper Trading | "
    "Experimental technical analysis."
)
