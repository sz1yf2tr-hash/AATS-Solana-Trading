# AATS 1.0 BETA — pacote de integração

Exclusivamente Paper Trading. Não contém execução de ordens reais.
Este pacote é um overlay: extrair na raiz de uma cópia do repositório AATS-Solana-Trading, na branch aats-v1-paper-engine, preservando os agentes originais e app.py. Não é uma aplicação independente.

## Instalação
Python 3.11 em Linux. Instalar as dependências originais e `pip install -r requirements-paper.txt`. Executar `python -m unittest discover -s tests -v`.
Configurar HELIUS_RPC_URL, OPENAI_API_KEY e OPENAI_MODEL como variáveis de ambiente no servidor, nunca no Git. Configurar AATS_DB_PATH num volume persistente privado. Para o dashboard manual, configurar também os segredos Streamlit correspondentes. Revogar qualquer chave anteriormente exposta.

## Execução
`streamlit run paper_app.py` — dashboard e ciclos manuais. Não expor sem autenticação.
`python -m aats.worker --once` — ciclo independente de diagnóstico.
`python -m aats.worker --interval 60` — worker Linux contínuo, requer servidor persistente. Não executar ciclos manuais em simultâneo com o worker; usar o dashboard apenas para consulta e suspensão de novas compras. O worker não garante disponibilidade 24/7.

## Validação
56 testes unitários locais passaram. Relatório V7: seis ciclos, zero erros no motor, zero compras, 18 rejeições, seis checkpoints locais; sem restauro entre sessões. Demonstração sintética separada. A integração com os agentes originais não foi novamente executada neste pacote. Sentimento específico, histórico smart money, erros RPC e compras/vendas com dados reais continuam pendentes. Não relaxar filtros para forçar operações.
