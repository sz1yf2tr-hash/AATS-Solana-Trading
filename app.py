
import streamlit as st
import pandas as pd
from datetime import datetime

# ==========================================
# AATS - AI AUTONOMOUS TRADING SYSTEM
# PAPER TRADING VERSION
# ==========================================

st.set_page_config(
    page_title="AATS | Solana AI Trading",
    page_icon="🚀",
    layout="wide"
)

# CONFIGURAÇÕES
INITIAL_BALANCE = 100.0
MAX_TRADE = 10.0
MAX_DAILY_LOSS = 3.0
MAX_POSITIONS = 5

# ==========================================
# ESTADO DA APLICAÇÃO
# ==========================================

if "balance" not in st.session_state:
    st.session_state.balance = INITIAL_BALANCE

if "positions" not in st.session_state:
    st.session_state.positions = []

if "history" not in st.session_state:
    st.session_state.history = []

if "daily_pnl" not in st.session_state:
    st.session_state.daily_pnl = 0.0

if "analysis" not in st.session_state:
    st.session_state.analysis = None

# ==========================================
# AGENTE SCOUT
# ==========================================

def scout_analysis(market_cap, volume, liquidity,
                   holder_growth, top5, dev_holding):

    score = 0
    warnings = []

    if market_cap <= 3_000_000:
        score += 1
    else:
        warnings.append("Market cap acima de 3M")

    if liquidity >= 3_000:
        score += 1
    else:
        warnings.append("Liquidez insuficiente")

    if market_cap > 0 and volume / market_cap >= 0.10:
        score += 1
    else:
        warnings.append("Volume relativo baixo")

    if holder_growth >= 30:
        score += 1
    else:
        warnings.append("Crescimento de holders baixo")

    if top5 < 30:
        score += 1
    else:
        warnings.append("Concentração elevada nos Top 5")

    if dev_holding < 10:
        score += 1
    else:
        warnings.append("Holdings do developer elevadas")

    return score, warnings


# ==========================================
# AGENTE SKEPTIC
# ==========================================

def skeptic_review(data):
    critical_risks = []
    missing_data = []

    if not data["mint_revoked"]:
        critical_risks.append("Mint authority não revogada")

    if not data["freeze_revoked"]:
        critical_risks.append("Freeze authority não revogada")

    if not data["metadata_verified"]:
        missing_data.append("Metadata não verificada")

    if not data["holders_verified"]:
        missing_data.append("Distribuição de holders não verificada")

    if data["liquidity"] < 3000:
        critical_risks.append("Liquidez abaixo do mínimo")

    veto = bool(critical_risks or missing_data)

    return {
        "veto": veto,
        "critical_risks": critical_risks,
        "missing_data": missing_data
    }


# ==========================================
# RISK MANAGER
# ==========================================

def risk_manager(amount, skeptic, score):
    blockers = []

    if skeptic["veto"]:
        blockers.append("SKEPTIC VETO ACTIVE")

    if amount <= 0 or amount > MAX_TRADE:
        blockers.append("Valor da operação inválido")

    if amount > st.session_state.balance:
        blockers.append("Saldo insuficiente")

    if len(st.session_state.positions) >= MAX_POSITIONS:
        blockers.append("Máximo de posições atingido")

    if st.session_state.daily_pnl <= -MAX_DAILY_LOSS:
        blockers.append("Limite de perda diária atingido")

    if score < 4:
        blockers.append("SCOUT score insuficiente")

    return {
        "approved": len(blockers) == 0,
        "blockers": blockers
    }


# ==========================================
# INTERFACE
# ==========================================

st.title("🚀 AATS — Solana AI Trading System")
st.caption("Autonomous analysis | Risk control | Paper Trading")
st.warning("MODO SIMULAÇÃO — Nenhum dinheiro real será utilizado.")

# SALDOS
invested = sum(p["amount"] for p in st.session_state.positions)
total_value = st.session_state.balance + invested

c1, c2, c3, c4 = st.columns(4)

c1.metric("Saldo disponível", f"€{st.session_state.balance:.2f}")
c2.metric("Capital inicial", f"€{INITIAL_BALANCE:.2f}")
c3.metric("Investido", f"€{invested:.2f}")
c4.metric("Resultado diário", f"€{st.session_state.daily_pnl:.2f}")

st.divider()

# ==========================================
# SIDEBAR
# ==========================================

st.sidebar.title("⚙️ AATS Control")

st.sidebar.write("**Estado:** PAPER TRADING")
st.sidebar.write("**Rede:** Solana")
st.sidebar.write("**Capital virtual:** €100")
st.sidebar.write("**Máximo por operação:** €10")
st.sidebar.write("**Máximo de posições:** 5")

if st.sidebar.button("🔄 Reiniciar simulação"):
    for key in ["balance", "positions", "history",
                "daily_pnl", "analysis"]:
        if key in st.session_state:
            del st.session_state[key]
    st.rerun()

# ==========================================
# SCANNER MANUAL
# ==========================================

st.header("🔎 Token Scanner")

with st.form("token_analysis"):

    token_name = st.text_input("Nome do token", "DERP")
    mint = st.text_input("Solana Token Mint Address")

    col1, col2 = st.columns(2)

    with col1:
        market_cap = st.number_input(
            "Market Cap (€)",
            min_value=0.0,
            value=500000.0
        )

        volume = st.number_input(
            "Volume 24h (€)",
            min_value=0.0,
            value=100000.0
        )

        liquidity = st.number_input(
            "Liquidez (€)",
            min_value=0.0,
            value=15000.0
        )

    with col2:
        holder_growth = st.number_input(
            "Crescimento de holders (%)",
            value=35.0
        )

        top5 = st.number_input(
            "Top 5 holders (%)",
            min_value=0.0,
            max_value=100.0,
            value=20.0
        )

        dev_holding = st.number_input(
            "Developer holdings (%)",
            min_value=0.0,
            max_value=100.0,
            value=5.0
        )

    st.subheader("Verificações de segurança")

    mint_revoked = st.checkbox(
        "Mint authority revogada",
        value=False
    )

    freeze_revoked = st.checkbox(
        "Freeze authority revogada",
        value=False
    )

    metadata_verified = st.checkbox(
        "Metadata verificada",
        value=False
    )

    holders_verified = st.checkbox(
        "Distribuição de holders verificada",
        value=False
    )

    analyze = st.form_submit_button("🧠 Analisar token")


if analyze:

    if not mint.strip():
        st.error("Introduz o endereço Mint do token.")
    else:
        score, warnings = scout_analysis(
            market_cap,
            volume,
            liquidity,
            holder_growth,
            top5,
            dev_holding
        )

        skeptic = skeptic_review({
            "mint_revoked": mint_revoked,
            "freeze_revoked": freeze_revoked,
            "metadata_verified": metadata_verified,
            "holders_verified": holders_verified,
            "liquidity": liquidity
        })

        st.session_state.analysis = {
            "name": token_name,
            "mint": mint,
            "score": score,
            "warnings": warnings,
            "skeptic": skeptic
        }

# ==========================================
# RESULTADO DA ANÁLISE
# ==========================================

if st.session_state.analysis:

    report = st.session_state.analysis

    st.divider()
    st.header("🧠 AATS Multi-Agent Analysis")

    a, b, c = st.columns(3)

    a.metric("SCOUT SCORE", f"{report['score']}/6")

    b.metric(
        "SKEPTIC",
        "VETO" if report["skeptic"]["veto"] else "APPROVED"
    )

    c.metric(
        "Token",
        report["name"]
    )

    st.subheader("⚠️ SCOUT warnings")

    if report["warnings"]:
        for warning in report["warnings"]:
            st.warning(warning)
    else:
        st.success("SCOUT não identificou alertas nos critérios analisados.")

    st.subheader("🛡️ SKEPTIC review")

    for risk in report["skeptic"]["critical_risks"]:
        st.error(risk)

    for missing in report["skeptic"]["missing_data"]:
        st.warning(missing)

    if not report["skeptic"]["veto"]:
        st.success("SKEPTIC: sem veto nos controlos disponíveis.")

    st.divider()
    st.subheader("💶 Paper Trade")

    amount = st.number_input(
        "Valor virtual da compra (€)",
        min_value=0.0,
        max_value=MAX_TRADE,
        value=5.0,
        step=1.0,
        key="trade_amount"
    )

    if st.button("🚀 Executar compra simulada"):

        risk = risk_manager(
            amount,
            report["skeptic"],
            report["score"]
        )

        if risk["approved"]:

            st.session_state.balance -= amount

            st.session_state.positions.append({
                "token": report["name"],
                "mint": report["mint"],
                "amount": amount,
                "entry": datetime.now().isoformat()
            })

            st.session_state.history.append({
                "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "token": report["name"],
                "action": "PAPER BUY",
                "amount": amount
            })

            st.success("Compra simulada executada!")
            st.rerun()

        else:
            st.error("RISK MANAGER: OPERAÇÃO REJEITADA")

            for blocker in risk["blockers"]:
                st.error(blocker)

# ==========================================
# POSIÇÕES ABERTAS
# ==========================================

st.divider()
st.header("📊 Open Positions")

if st.session_state.positions:

    for index, position in enumerate(
        st.session_state.positions
    ):

        col1, col2, col3 = st.columns(3)

        col1.write(f"**{position['token']}**")
        col2.write(f"Investido: €{position['amount']:.2f}")

        if col3.button("Fechar posição", key=f"close_{index}"):

            amount = position["amount"]

            st.session_state.balance += amount

            st.session_state.history.append({
                "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "token": position["token"],
                "action": "PAPER SELL",
                "amount": amount
            })

            st.session_state.positions.pop(index)
            st.rerun()

else:
    st.info("Ainda não existem posições abertas.")

# ==========================================
# HISTÓRICO
# ==========================================

st.divider()
st.header("📜 Trading History")

if st.session_state.history:

    df = pd.DataFrame(st.session_state.history)
    st.dataframe(df, use_container_width=True)

else:
    st.info("Ainda não foram realizadas operações.")

# ==========================================
# RODAPÉ
# ==========================================

st.divider()

st.caption(
    "AATS v0.1 | Paper Trading | "
    "Simulação educativa — não constitui aconselhamento financeiro."
)
