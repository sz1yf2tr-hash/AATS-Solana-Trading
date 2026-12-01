
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import math

from aats.scout import run_scout
from aats.market_analysis import analyse_market
from aats.charts import analyse_charts
from aats.holders import analyse_holders
from aats.security import inspect_token_security
from aats.skeptic import skeptic_agent
from aats.chief import chief_decision
from aats.risk_manager import risk_manager


# =====================================================
# AATS - AI AUTONOMOUS TRADING SYSTEM
# PAPER TRADING / READ ONLY
# =====================================================

st.set_page_config(
    page_title="AATS | Solana AI Trading",
    page_icon="🚀",
    layout="wide"
)

INITIAL_CAPITAL_EUR = 100.00


# =====================================================
# SESSION STATE
# =====================================================

DEFAULTS = {
    "scan_results": None,
    "chart_report": None,
    "chart_mint": None,
    "chart_pair": None,
    "audit_report": None,
    "balance": INITIAL_CAPITAL_EUR,
    "positions": [],
    "history": []
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value


# =====================================================
# HELPERS
# =====================================================

def safe_float(value):
    try:
        number = float(value)
        if math.isfinite(number):
            return number
    except (TypeError, ValueError):
        pass
    return None


def get_text(value):
    if value is None:
        return ""
    try:
        if pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass
    return str(value).strip()


def show_error(message):
    st.error(str(message))


# =====================================================
# HELIUS RPC
# =====================================================

try:
    RPC_URL = st.secrets.get("HELIUS_RPC_URL", "")
except Exception:
    RPC_URL = ""


# =====================================================
# HEADER
# =====================================================

st.title("🚀 AATS — AI Autonomous Trading System")

st.caption(
    "Solana intelligence | Technical analysis | "
    "Blockchain security | Risk management"
)

st.warning(
    "PAPER TRADING — Apenas análise e simulação. "
    "Esta aplicação não executa transações reais."
)

st.info(
    "NEWS e SENTIMENT ainda não estão implementados. "
    "O CHIEF bloqueia operações enquanto estes agentes "
    "não apresentarem aprovação válida."
)


# =====================================================
# SIDEBAR
# =====================================================

st.sidebar.title("⚙️ AATS Control")

st.sidebar.write("Network: Solana")
st.sidebar.write("Mode: Paper Trading")
st.sidebar.write("Initial capital: €100")
st.sidebar.write("Maximum trade: €10")
st.sidebar.write("Maximum daily loss: €3")
st.sidebar.write("Maximum positions: 3")

if RPC_URL:
    st.sidebar.success("Helius RPC configurada")
else:
    st.sidebar.warning("Helius RPC não configurada")

if st.sidebar.button("Reiniciar sessão"):
    for key in DEFAULTS:
        st.session_state.pop(key, None)
    st.rerun()


# =====================================================
# PORTFOLIO SUMMARY
# =====================================================

invested = sum(
    safe_float(position.get("amount")) or 0
    for position in st.session_state.positions
)

balance = safe_float(st.session_state.balance) or 0

col1, col2, col3 = st.columns(3)

col1.metric("Saldo virtual", f"€{balance:.2f}")
col2.metric("Capital investido", f"€{invested:.2f}")
col3.metric("Posições abertas", len(st.session_state.positions))

st.divider()


# =====================================================
# SCOUT
# =====================================================

st.header("🔎 SCOUT — Solana Token Scanner")

st.write(
    "Descoberta de tokens e recolha de dados de mercado "
    "através do DexScreener."
)

if st.button("🚀 Executar SCOUT", type="primary"):

    with st.spinner("A procurar tokens Solana..."):

        try:
            scout_result = run_scout()

            if not isinstance(scout_result, dict):
                raise ValueError(
                    "O SCOUT não devolveu um resultado válido."
                )

            raw_data = scout_result.get("market_data")

            market_df = analyse_market(raw_data)

            if market_df is None:
                market_df = pd.DataFrame()

            st.session_state.scan_results = market_df
            st.session_state.chart_report = None
            st.session_state.chart_mint = None
            st.session_state.chart_pair = None
            st.session_state.audit_report = None

            st.success(
                f"SCOUT concluído: {len(market_df)} tokens analisados."
            )

        except Exception as error:
            show_error(f"Erro durante o SCOUT: {error}")


# =====================================================
# MARKET ANALYSIS
# =====================================================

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

        # =============================================
        # TOKEN SELECTION
        # =============================================

        st.subheader("🔍 Selecionar token")

        selected_index = st.selectbox(
            "Token para análise",
            options=list(range(len(df))),
            format_func=lambda index: (
                f"{get_text(df.iloc[index].get('Symbol')) or 'N/A'}"
                f" — {get_text(df.iloc[index].get('Name')) or 'Unknown'}"
                f" — Score {df.iloc[index].get('AATS_SCORE', 0)}"
            )
        )

        selected = df.iloc[selected_index]

        mint_address = get_text(selected.get("Address"))
        pair_address = get_text(selected.get("Pair_Address"))

        st.write("**Token Mint Address**")
        st.code(mint_address or "Indisponível")

        st.write("**Pool / Pair Address**")
        st.code(pair_address or "Indisponível")

        # =============================================
        # CHARTS
        # =============================================

        st.divider()
        st.header("📈 CHARTS — Technical Analysis")

        st.write(
            "RSI, EMA, MACD e Momentum através de candles históricos."
        )

        if not mint_address:
            st.warning("O Mint Address deste token não está disponível.")

        elif not pair_address:
            st.warning(
                "Este token não tem Pair_Address. "
                "Seleciona outro token com um pool identificado."
            )

        elif st.button("Executar CHARTS"):

            with st.spinner("A recolher candles históricos..."):

                try:
                    # Compatible with charts.py:
                    # analyse_charts(pair_address, token_address=None)

                    chart_result = analyse_charts(
                        pair_address,
                        token_address=mint_address
                    )

                    if not isinstance(chart_result, dict):
                        raise ValueError(
                            "CHARTS devolveu um resultado inválido."
                        )

                    st.session_state.chart_report = chart_result
                    st.session_state.chart_mint = mint_address
                    st.session_state.chart_pair = pair_address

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

                    st.session_state.chart_mint = mint_address
                    st.session_state.chart_pair = pair_address

        # =============================================
        # CHARTS RESULTS
        # =============================================

        chart_report = st.session_state.chart_report

        if (
            chart_report is not None
            and st.session_state.chart_mint == mint_address
            and st.session_state.chart_pair == pair_address
        ):

            st.subheader("CHARTS Results")

            st.write(
                "**Decision:**",
                chart_report.get("decision", "UNKNOWN")
            )

            st.write(
                "**Reason:**",
                chart_report.get("reason", "No details available.")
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

                cols = st.columns(3)

                cols[0].metric(
                    "RSI 14",
                    str(indicators.get("RSI_14", "N/A"))
                )

                for index, key in enumerate(
                    ["EMA_9", "EMA_21"],
                    start=1
                ):
                    value = safe_float(indicators.get(key))
                    cols[index].metric(
                        key,
                        f"{value:.10g}" if value is not None else "N/A"
                    )

                cols2 = st.columns(3)

                for index, key in enumerate(
                    ["MACD", "MACD_SIGNAL", "MOMENTUM_5_PERCENT"]
                ):
                    value = safe_float(indicators.get(key))

                    suffix = "%" if key == "MOMENTUM_5_PERCENT" else ""

                    cols2[index].metric(
                        key,
                        f"{value:.6g}{suffix}"
                        if value is not None else "N/A"
                    )

            for warning in chart_report.get("warnings", []):
                st.warning(warning)

            if chart_report.get("approved") is True:
                st.success("CHARTS: aprovação técnica preliminar.")
            else:
                st.warning("CHARTS: sem aprovação técnica.")

        # =============================================
        # BLOCKCHAIN SECURITY AUDIT
        # =============================================

        st.divider()
        st.header("🛡️ Blockchain Security Audit")

        if not RPC_URL:

            st.warning(
                "Configura HELIUS_RPC_URL nos Streamlit Secrets."
            )

        elif not mint_address:

            st.warning("Mint Address indisponível.")

        elif st.button("Executar auditoria completa"):

            with st.spinner("A consultar a blockchain Solana..."):

                try:

                    security = inspect_token_security(
                        RPC_URL,
                        mint_address
                    )

                    if security.get("security_status") != "DATA_RETRIEVED":
                        raise RuntimeError(
                            "Auditoria de segurança incompleta: "
                            + str(security.get("security_status"))
                        )

                    holders = analyse_holders(
                        RPC_URL,
                        mint_address
                    )

                    liquidity = safe_float(
                        selected.get("Liquidity_USD")
                    )

                    ratio = safe_float(
                        selected.get("Volume_Liquidity_Ratio")
                    )

                    skeptic_input = {
                        "liquidity_usd": liquidity,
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
                        "volume_liquidity_ratio": ratio
                    }

                    skeptic = skeptic_agent(skeptic_input)

                    current_chart = None

                    if (
                        st.session_state.chart_mint == mint_address
                        and st.session_state.chart_pair == pair_address
                    ):
                        current_chart = st.session_state.chart_report

                    charts_approved = (
                        isinstance(current_chart, dict)
                        and current_chart.get("approved") is True
                    )

                    chief = chief_decision(
                        scout_approved=(
                            selected.get("STATUS") == "WATCHLIST"
                        ),
                        charts_approved=charts_approved,
                        news_approved=False,
                        sentiment_approved=False,
                        skeptic_report=skeptic
                    )

                    st.session_state.audit_report = {
                        "token": get_text(selected.get("Symbol")),
                        "security": security,
                        "holders": holders,
                        "skeptic": skeptic,
                        "chief": chief,
                        "charts": current_chart
                    }

                except Exception as error:
                    st.session_state.audit_report = None
                    show_error(f"Erro durante a auditoria: {error}")


# =====================================================
# AUDIT REPORT
# =====================================================

report = st.session_state.audit_report

if report is not None:

    st.divider()
    st.header("🧠 AATS Multi-Agent Report")

    security = report["security"]
    holders = report["holders"]
    skeptic = report["skeptic"]
    chief = report["chief"]
    charts = report.get("charts")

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

    col1, col2 = st.columns(2)

    col1.metric(
        "Top 5 concentration",
        f"{holders.get('top5_holder_pct', 0):.2f}%"
    )

    col2.metric(
        "Top 10 concentration",
        f"{holders.get('top10_holder_pct', 0):.2f}%"
    )

    st.warning(
        "Auditoria parcial: apenas as 20 maiores contas foram analisadas. "
        "Não representa todos os detentores."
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

    if charts is None:
        st.warning("CHARTS ainda não aprovou este token.")
    else:
        st.write("**Decision:**", charts.get("decision"))
        st.write("**Score:**", charts.get("score", 0))

    st.subheader("5. CHIEF")

    st.write("**Decision:**", chief.get("decision"))
    st.write("**Reason:**", chief.get("reason"))

    rejected = chief.get("rejected_agents", [])

    if rejected:
        st.error(
            "Agentes sem aprovação: " + ", ".join(rejected)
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
        total_exposure=invested,
        available_balance=balance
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


# =====================================================
# PAPER PORTFOLIO
# =====================================================

st.divider()
st.header("💶 Paper Trading Portfolio")

st.write(
    "Abertura e fecho de posições continuam desativados. "
    "A carteira apresentada é apenas virtual."
)

if st.session_state.positions:

    st.dataframe(
        pd.DataFrame(st.session_state.positions),
        use_container_width=True
    )

else:

    st.info("Ainda não existem posições abertas.")


# =====================================================
# TRADING HISTORY
# =====================================================

st.divider()
st.header("📜 Trading History")

if st.session_state.history:

    st.dataframe(
        pd.DataFrame(st.session_state.history),
        use_container_width=True
    )

else:

    st.info("Ainda não existem operações registadas.")


# =====================================================
# FOOTER
# =====================================================

st.divider()

st.caption(
    "AATS v0.6 | Solana | Paper Trading | "
    "Sistema experimental — não constitui aconselhamento financeiro."
)
