import os
import streamlit as st
import pandas as pd
from aats.paper_trading import PaperEngine
from aats.integration import run_live_cycle
from aats.price_feed import get_quote
from aats.strategy import evaluate

st.set_page_config(page_title='AATS 1.0 Paper Trading',layout='wide')
st.title('AATS 1.0 — Paper Trading')
st.warning('Exclusivamente virtual. SQLite local; não utilizar uma instância pública partilhada sem autenticação.')
ledger=PaperEngine(os.environ.get('AATS_DB_PATH','paper.sqlite3'))
try:
    rpc=st.secrets.get('HELIUS_RPC_URL','')
except Exception:
    rpc=''
st.info('Entradas bloqueadas enquanto não existir auditoria completa de holders e fonte de sentimento validada.')
a,b=st.columns(2)
if a.button('Parar novas compras'):
    ledger.halt(True)
if b.button('Reativar compras'):
    ledger.halt(False)
amount=st.number_input('Montante virtual por compra (€)',min_value=1.,max_value=10.,value=5.)
use_ai=st.checkbox('Exigir revisão AI STRATEGIST', value=False)
from aats.ai_strategist import assess
def ai_review(flags):
    try:
        return assess(flags, st.secrets.get('OPENAI_API_KEY',''), st.secrets.get('OPENAI_MODEL',''))
    except Exception:
        return {'approved':False}
if st.button('Executar ciclo de análise'):
    try:
        st.session_state.paper_report=run_live_cycle(ledger,rpc,amount=amount,ai_review=ai_review if use_ai else None)
    except Exception:
        st.error('Falha no ciclo. Verifica a configuração e disponibilidade das APIs.')
if 'paper_report' in st.session_state:
    st.json(st.session_state.paper_report)
snap=ledger.snapshot()
st.metric('Saldo virtual',f"€{snap['account']['cash']:.2f}")
st.metric('P/L realizado',f"€{sum(t['pnl'] for t in snap['history'] if t['side']=='SELL'):.2f}")
st.write('Compras suspensas' if snap['account']['halted'] else 'Compras sujeitas à aprovação dos agentes')
st.subheader('Posições abertas')
st.dataframe(pd.DataFrame(snap['positions']))
if st.button('Atualizar valorização'):
    marks=[]
    for p in snap['positions']:
        try:
            marks.append(dict(mint=p['mint'],**evaluate(p,get_quote(p['mint']))))
        except Exception:
            marks.append(dict(mint=p['mint'],action='SEM PREÇO'))
    st.dataframe(pd.DataFrame(marks))
    if all('net_value' in m for m in marks):
        st.metric('Valor estimado da carteira',f"€{snap['account']['cash']+sum(m['net_value'] for m in marks):.2f}")
st.subheader('Histórico')
st.dataframe(pd.DataFrame(snap['history']))

st.divider()
st.subheader('Demonstração offline — dados fictícios')
if st.button('Testar compra e venda fictícias'):
    import tempfile
    from pathlib import Path
    from aats.demo import run_demo
    with tempfile.TemporaryDirectory() as directory:
        st.json(run_demo(str(Path(directory)/'demo.db')))

from aats.advanced import performance, supervisor
st.subheader('Performance e supervisão')
st.json(performance(ledger.snapshot()))
st.json(supervisor(st.session_state.get('paper_report')))
