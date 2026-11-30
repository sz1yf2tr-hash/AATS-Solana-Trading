import streamlit as st
import pandas as pd
from datetime import datetime

# CONFIGURAÇÃO
st.set_page_config(
    page_title="AATS - Solana AI Trading",
    page_icon="🚀",
    layout="wide"
)

# ESTADO DA SESSÃO
if "balance" not in st.session_state:
    st.session_state.balance = 100.00

if "trades" not in st.session_state:
    st.session_state.trades = []

if "mode" not in st.session_state:
    st.session_state.mode = "PAPER TRADING"

# CABEÇALHO
st.title("🚀 AATS — AI Autonomous Trading System")
st.caption("Solana | Multi-Agent Analysis | Risk Management")

st.success("🟢 PAPER TRADING ACTIVE — NO REAL MONEY")

# MÉTRICAS
col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Virtual Balance", f"€{st.session_state.balance:.2f}")

with col2:
    st.metric("Total Trades", len(st.session_state.trades))

with col3:
    st.metric("Trading Mode", st.session_state.mode)

st.divider()

# PAINEL
st.subheader("🧠 AATS Control Panel")

st.info(
    "O sistema está em modo de simulação. "
    "Ainda não executa compras reais nem liga a carteiras."
)

# SIMULAÇÃO
st.subheader("📊 Paper Trading")

amount = st.number_input(
    "Valor virtual da operação (€)",
    min_value=1.0,
    max_value=100.0,
    value=10.0,
    step=1.0
)

token = st.text_input(
    "Nome do token",
    placeholder="Exemplo: SOL"
)

if st.button("Simular compra"):
    if not token.strip():
        st.warning("Introduz o nome do token.")
    elif amount > st.session_state.balance:
        st.error("Saldo virtual insuficiente.")
    else:
        st.session_state.balance -= amount

        st.session_state.trades.append({
            "Data": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "Token": token.upper(),
            "Valor (€)": amount,
            "Tipo": "PAPER BUY"
        })

        st.success(f"Compra simulada de €{amount:.2f} em {token.upper()}.")

# HISTÓRICO
st.divider()
st.subheader("📜 Histórico de operações")

if st.session_state.trades:
    df = pd.DataFrame(st.session_state.trades)
    st.dataframe(df, use_container_width=True)
else:
    st.write("Ainda não existem operações.")

# RODAPÉ
st.divider()
st.caption("AATS v0.1 | Simulation only | Built for Solana")
