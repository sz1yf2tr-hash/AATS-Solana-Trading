
import streamlit as st
import pandas as pd
from datetime import datetime, timezone

from aats.scout import run_scout
from aats.market_analysis import analyse_market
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

if "scan_results" not in st.session_state:
    st.session_state.scan_results = None

if "audit_report" not in st.session_state:
    st.session_state.audit_report = None

if "balance" not in st.session_state:
    st.session_state.balance = INITIAL_CAPITAL

if "positions" not in st.session_state:
    st.session_state.positions = []

if "history" not in st.session_state:
    st.session_state.history = []


# ==========================================
# HELIUS RPC SECRET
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
    "CHARTS, NEWS e SENTIMENT ainda não estão implementados. "
    "O CHIEF bloqueia operações enquanto estes agentes não aprovarem."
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

col1, col2, col3 = st.columns(3)

col1.metric(
    "Saldo virtual",
    f"€{st.session_state.balance:.2f}"
)

col2.metric(
    "Capital investido",
    f"€{invested:.2f}"
)

col3.metric(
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
    "de dados de mercado através do DexScreener."
)

if st.button("🚀 Executar SCOUT", type="primary"):

    with st.spinner("A procurar tokens Solana..."):

        try:
            scout_result = run_scout()

            market_df = analyse_market(
                scout_result["market_data"]
            )

            st.session_state.scan_results = market_df
            st.session_state.audit_report = None

            st.success(
                f"Scanner concluído. "
                f"{len(market_df)} tokens com dados de mercado."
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

        st.metric(
            "Tokens analisados",
            len(df)
        )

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

        # Select token
        st.subheader("🔍 Selecionar token para auditoria")

        options = list(range(len(df)))

        selected_index = st.selectbox(
            "Token",
            options,
            format_func=lambda i: (
                f"{df.iloc[i].get('Symbol', 'N/A')} — "
                f"{df.iloc[i].get('Name', 'Unknown')} — "
                f"Score {df.iloc[i].get('AATS_SCORE', 0)}"
            )
        )

        selected = df.iloc[selected_index]

        st.code(str(selected.get("Address", "")))

        # ==================================
        # SECURITY + HOLDERS AUDIT
        # ==================================

        st.subheader("🛡️ Blockchain Security Audit")

        if not RPC_URL:

            st.warning(
                "Configura HELIUS_RPC_URL nos Secrets "
                "do Streamlit para ativar a auditoria on-chain."
            )

        elif st.button("Executar auditoria completa"):

            mint_address = str(selected.get("Address", ""))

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
                            if pd.notna(liquidity) else None
                        ),
                        "top5_holder_pct": (
                            holders.get("top5_holder_pct")
                        ),
                        "mint_authority_revoked": (
                            security.get("mint_authority_revoked")
                        ),
                        "freeze_authority_revoked": (
                            security.get("freeze_authority_revoked")
                        ),
                        "extensions_verified": (
                            security.get("extensions_verified")
                        ),
                        "extensions": security.get("extensions"),
                        "volume_liquidity_ratio": (
                            float(ratio)
                            if pd.notna(ratio) else None
                        )
                    }

                    skeptic_report = skeptic_agent(
                        skeptic_input
                    )

                    # Missing agents remain unapproved.
                    chief_report = chief_decision(
                        scout_approved=(
                            selected.get("STATUS") == "WATCHLIST"
                        ),
                        charts_approved=False,
                        news_approved=False,
                        sentiment_approved=False,
                        skeptic_report=skeptic_report
                    )

                    st.session_state.audit_report = {
                        "security": security,
                        "holders": holders,
                        "skeptic": skeptic_report,
                        "chief": chief_report,
                        "token": str(
                            selected.get("Symbol", "Unknown")
                        )
                    }

                except Exception as error:
                    st.error(
                        f"Erro durante a auditoria: {error}"
                    )


# ==========================================
# AUDIT RESULTS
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

    st.subheader("2. Holders")

    st.metric(
        "Top 5 concentration",
        f"{holders['top5_holder_pct']:.2f}%"
    )

    st.metric(
        "Top 10 concentration",
        f"{holders['top10_holder_pct']:.2f}%"
    )

    st.warning(
        "Auditoria parcial: apenas as 20 maiores contas "
        "foram analisadas. Não representa todos os detentores."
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

    st.subheader("4. CHIEF")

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

    # ==================================
    # RISK MANAGER — READINESS CHECK
    # ==================================

    st.subheader("5. Risk Manager")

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
            "Controlos de risco aprovados para uma "
            "eventual revisão adicional."
        )
    else:
        st.error("Risk Manager: operação rejeitada.")

        for blocker in risk_report["blockers"]:
            st.write(f"• {blocker}")

    # The Chief gate is mandatory.
    if chief.get("decision") != "APPROVED_FOR_RISK_REVIEW":
        st.error(
            "PAPER BUY BLOQUEADO — O CHIEF não autorizou "
            "a operação."
        )

    else:
        st.warning(
            "A aprovação do CHIEF não executa uma compra. "
            "É necessária uma revisão adicional."
        )


# ==========================================
# PAPER PORTFOLIO
# ==========================================

st.divider()
st.header("💶 Paper Trading Portfolio")

st.write(
    "A abertura de posições está desativada nesta versão. "
    "Primeiro temos de implementar e validar os agentes em falta."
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
    "AATS v0.2 | Solana | Paper Trading | "
    "Análise experimental — não constitui aconselhamento financeiro."
)
