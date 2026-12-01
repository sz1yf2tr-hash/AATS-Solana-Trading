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


# =========================================================
# AATS - AI AUTONOMOUS TRADING SYSTEM
# PAPER TRADING / READ-ONLY VERSION
# =========================================================

st.set_page_config(
    page_title="AATS | Solana AI Trading",
    page_icon="🚀",
    layout="wide"
)

INITIAL_CAPITAL_EUR = 100.00

DEFAULT_STATE = {
    "scan_results": None,
    "selected_mint": None,
    "selected_pair": None,
    "chart_report": None,
    "chart_mint": None,
    "chart_pair": None,
    "audit_report": None,
    "balance": INITIAL_CAPITAL_EUR,
    "positions": [],
    "history": []
}

for state_key, default_value in DEFAULT_STATE.items():
    if state_key not in st.session_state:
        st.session_state[state_key] = default_value


# =========================================================
# HELIUS RPC SECRET
# =========================================================

try:
    RPC_URL = st.secrets.get("HELIUS_RPC_URL", "")
except Exception:
    RPC_URL = ""


# =========================================================
# HEADER AND SIDEBAR
# =========================================================

st.title("🚀 AATS — AI Autonomous Trading System")
st.caption(
    "Solana token intelligence | Multi-agent analysis | Risk management"
)

st.warning(
    "PAPER TRADING — Apenas análise e simulação. "
    "Esta aplicação não executa transações reais."
)

st.info(
    "NEWS e SENTIMENT ainda não estão implementados. "
    "Por segurança, o CHIEF mantém qualquer operação bloqueada."
)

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

if st.sidebar.button("Reiniciar dados da sessão"):
    for state_key in DEFAULT_STATE:
        st.session_state.pop(state_key, None)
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

st.header("SCOUT — Solana Token Scanner")
st.write(
    "Descobre tokens recentes e recolhe dados de mercado "
    "através do DexScreener."
)

if st.button("Executar SCOUT", type="primary"):
    with st.spinner("A procurar tokens Solana..."):
        try:
            scout_result = run_scout()
            raw_market_data = scout_result.get("market_data")

            market_df = analyse_market(raw_market_data)

            st.session_state.scan_results = market_df
            st.session_state.selected_mint = None
            st.session_state.selected_pair = None
            st.session_state.chart_report = None
            st.session_state.chart_mint = None
            st.session_state.chart_pair = None
            st.session_state.audit_report = None

            st.success(
                f"SCOUT concluído: {len(market_df)} tokens com dados de mercado."
            )
        except Exception as error:
            st.error(f"Erro durante o SCOUT: {error}")


# =========================================================
# MARKET ANALYSIS AND TOKEN SELECTION
# =========================================================

df = st.session_state.scan_results

if df is not None:
    st.divider()
    st.header("Market Analysis")

    if df.empty:
        st.warning("O SCOUT não devolveu dados de mercado.")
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

        st.subheader("Selecionar token")

        token_options = list(range(len(df)))

        selected_index = st.selectbox(
            "Token para análise",
            token_options,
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

        st.session_state.selected_mint = mint_address
        st.session_state.selected_pair = pair_address

        st.write("**Token Mint Address**")
        st.code(mint_address or "Indisponível")

        st.write("**Pool / Pair Address**")
        st.code(pair_address or "Indisponível")

        # =================================================
        # CHARTS TECHNICAL ANALYSIS
        # =================================================

        st.divider()
        st.header("CHARTS — Technical Analysis")
        st.write(
            "Análise técnica com RSI, EMA, MACD e momentum "
            "utilizando candles históricos."
        )

        if not mint_address:
            st.error("O endereço Mint do token não está disponível.")
        elif not pair_address:
            st.warning(
                "Este token não tem Pair_Address. "
                "Escolhe outro token com um pool identificado."
            )
        elif st.button("Executar CHARTS"):
            with st.spinner("A recolher candles históricos..."):
                try:
                    # Positional arguments avoid a keyword-name mismatch
                    # if the deployed module has a different parameter label.
                    chart_result = analyse_charts(
                        pair_address,
                        mint_address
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

        chart_report = st.session_state.chart_report

        # Only display a chart report for the currently selected token.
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
                chart_report.get("reason", "No explanation returned.")
            )

            metric_col1, metric_col2 = st.columns(2)
            metric_col1.metric(
                "Technical Score",
                f"{chart_report.get('score', 0)}/100"
            )
            metric_col2.metric(
                "Candles analysed",
                chart_report.get("candles", 0)
            )

            indicators = chart_report.get("indicators") or {}

            if indicators:
                st.subheader("Technical Indicators")

                indicator_cols = st.columns(3)
                indicator_cols[0].metric(
                    "RSI 14",
                    str(indicators.get("RSI_14", "N/A"))
                )

                ema9 = indicators.get("EMA_9")
                ema21 = indicators.get("EMA_21")
                macd = indicators.get("MACD")
                macd_signal = indicators.get("MACD_SIGNAL")
                momentum = indicators.get("MOMENTUM_5_PERCENT")

                indicator_cols[1].metric(
                    "EMA 9",
                    f"{ema9:.10g}" if isinstance(ema9, (int, float)) else "N/A"
                )
                indicator_cols[2].metric(
                    "EMA 21",
                    f"{ema21:.10g}" if isinstance(ema21, (int, float)) else "N/A"
                )

                more_cols = st.columns(3)
                more_cols[0].metric(
                    "MACD",
                    f"{macd:.10g}" if isinstance(macd, (int, float)) else "N/A"
                )
                more_cols[1].metric(
                    "MACD Signal",
                    f"{macd_signal:.10g}" if isinstance(macd_signal, (int, float)) else "N/A"
                )
                more_cols[2].metric(
                    "Momentum",
                    f"{momentum:.2f}%" if isinstance(momentum, (int, float)) else "N/A"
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
        st.header("Blockchain Security Audit")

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
                            if pd.notna(liquidity_value) else None
                        ),
                        "top5_holder_pct": holders.get("top5_holder_pct"),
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
                            if pd.notna(ratio_value) else None
                        )
                    }

                    skeptic_report = skeptic_agent(skeptic_input)

                    current_chart = None
                    if (
                        st.session_state.chart_mint == mint_address
                        and st.session_state.chart_pair == pair_address
                    ):
                        current_chart = st.session_state.chart_report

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
                        "token": str(selected.get("Symbol", "Unknown")),
                        "security": security,
                        "holders": holders,
                        "skeptic": skeptic_report,
                        "chief": chief_report,
                        "charts": current_chart
                    }

                except Exception as error:
                    st.error(f"Erro durante a auditoria: {error}")


# =========================================================
# AUDIT REPORT
# =========================================================

audit_report = st.session_state.audit_report

if audit_report is not None:
    st.divider()
    st.header("AATS Multi-Agent Report")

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
            "Agentes sem aprovação: " + ", ".join(rejected_agents)
        )

    st.subheader("6. Risk Manager")
    st.caption(
        "Pré-verificação de risco apenas. O P/L diário e a contabilidade "
        "de posições ainda não estão integrados nesta versão."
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
# PAPER PORTFOLIO AND HISTORY
# =========================================================

st.divider()
st.header("Paper Trading Portfolio")
st.write(
    "A abertura e o fecho de posições estão desativados nesta versão. "
    "Primeiro é necessário validar os agentes, os dados e a contabilidade "
    "da simulação."
)

if st.session_state.positions:
    st.dataframe(
        pd.DataFrame(st.session_state.positions),
        use_container_width=True
    )
else:
    st.info("Ainda não existem posições abertas.")

st.divider()
st.header("Trading History")

if st.session_state.history:
    st.dataframe(
        pd.DataFrame(st.session_state.history),
        use_container_width=True
    )
else:
    st.info("Ainda não existem operações registadas.")

st.divider()
st.caption(
    "AATS v0.5 | Solana | Paper Trading | "
    "Ferramenta experimental, não constitui aconselhamento financeiro."
)
