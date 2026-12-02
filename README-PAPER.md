Prototype local, not integrated into app.py. Copy aats/paper_trading.py and tests/test_paper.py to the feature branch. Run python -m unittest discover -s tests -v. SQLite persistence is local only; Streamlit Cloud can lose local files. Prices must be fresh EUR quotes supplied by a future feed. The approval flag must come from the verified CHIEF and SKEPTIC gate; do not hardcode it. Fees 0.3% and slippage 0.5% per side are illustrative assumptions. Daily loss is net realized P/L in UTC; it blocks new entries, not exits, and is not a guaranteed maximum loss. Unrealized valuation, quote freshness, strategy and UI integration remain pending. No real trades.

Phase 2: price_feed.py reads DexScreener and Frankfurter; strategy.py estimates net liquidation P/L and monitors existing positions. Experimental exit thresholds -8%/+15%. Quotes are checked for local receipt age, not exchange-side freshness. Tests use mock market responses; live endpoints not verified. No scheduler, entry automation or Streamlit integration yet. SQLite is local and may be ephemeral on cloud hosting. Run `python -m unittest discover -s tests -v` from repository root.

## Phase 3
`engine.run_cycle` coordinates exits and entries using injected discovery, audit and quote providers. All eight approval flags must be explicitly true and skeptic_veto false. Default entry EUR 5. `sentiment.analyse_sentiment` evaluates externally supplied scores from at least three distinct source labels; labels alone do not prove independence or authenticity. No live sentiment provider is configured, so missing evidence blocks entries. The cycle is not a scheduler and is not yet wired to the existing GitHub agents or Streamlit. Tests use synthetic inputs. SQLite persistence is local only.

## Phase 4
Copy this overlay into the feature branch of the original repository, retaining its existing agents and app.py. Run `streamlit run paper_app.py` with existing requirements and HELIUS_RPC_URL in Streamlit secrets. This separate dashboard preserves the original app. Integration uses the existing agent signatures; live API and Streamlit runtime not validated. Each button runs one cycle; no continuous scheduler. New entries fail closed because existing holders audit is partial and no sentiment provider is configured. Do not deploy the shared ledger publicly without access control. SQLite may be ephemeral. Never commit secrets or SQLite files.

## Phase 5
Added conservative holder and security gates, rejecting incomplete audits, invalid concentration and any nonempty extension list. This intentionally blocks even potentially harmless extensions pending explicit review. No new live data provider or full holder audit.

## Phase 6
Offline demo uses a separate temporary database and synthetic approvals/prices; never use its approvals in live analysis. Holder snapshot validator aggregates owners, rejects duplicates and reconciles supply. It requires a trusted complete same-slot snapshot; no live provider is included. Live sentiment and holder data remain unavailable, so live entries remain blocked. Dashboard adds an isolated demo button.

## Phase 7
Experimental advanced diagnostics in `aats/advanced.py`. Liquidity drop threshold 30%, volume/liquidity warning above 50, minimum smart-money sample 20 closed outcomes. These are unvalidated heuristics, not evidence of manipulation or wallet skill. Whale and smart-money functions require external historical data and are not connected to a provider. Performance and basic report supervision are displayed in paper_app.py. No changes to mandatory buy gates.

## Phase 8
Optional AI review in paper_app.py. Set OPENAI_API_KEY and OPENAI_MODEL in Streamlit Secrets; API usage may incur separate charges. Only boolean agent outcomes are transmitted. AI cannot override a failed deterministic gate. No live API call tested. The AI review is disabled by default; enabling it fails closed on errors. Existing holder and sentiment data blockers remain.

## Fase 9 — Worker independente (Linux)
Sobrepor o pacote ao repositório original. Configurar HELIUS_RPC_URL no ambiente e AATS_DB_PATH num volume persistente privado. Executar `python -m aats.worker --once` para verificar um ciclo ou `python -m aats.worker --interval 60` para execução contínua. Usar um supervisor de processos do servidor para reiniciar após falhas. O intervalo é contado após cada ciclo; falhas aplicam backoff. O ficheiro `.status.json` junto da base de dados contém o último resultado. Apenas uma instância do worker por base de dados local. Não executar ciclos manuais no Streamlit em simultâneo. O worker mantém os bloqueios de holders/sentiment e não ativa OpenAI. Não publicar a base de dados ou credenciais no GitHub. Não foi instalado num servidor.

## Phase 10 — evidence adapters
Full holder audit now attempts finalized getTokenSupply and getProgramAccounts with a mint filter. Both responses must share the same slot and reconcile supply; RPC providers may refuse or limit this query, in which case entries remain blocked. No live RPC verification was performed.
Optional AATS_SENTIMENT_FILE environment variable points to a trusted local JSON object keyed by mint, each value a list of {source,score,timestamp} records. Timestamps are Unix seconds. This is an input adapter, not an independent sentiment service. Do not supply fabricated evidence. Streamlit runtime was unavailable in the test environment. Keep existing repository agents and requirements when installing this overlay.

## Phase 11 — installation and CI
Overlay this ZIP on a feature branch of the original repository (not an empty repository). Keep the original requirements.txt and app.py. Include the hidden .github directory. Run `python -m aats.preflight --live` to check imports and public market quotes; environment configuration checks do not inspect Streamlit secrets. Run `streamlit run paper_app.py` for the separate dashboard. The GitHub Actions workflow runs offline tests and a Streamlit startup smoke test on push/PR. Do not expose the shared SQLite dashboard publicly without access control. No live orders. The sentiment file remains operator-supplied evidence, not an independent provider. Network and Streamlit startup could not be verified in the local development environment.

## Phase 12 — validation probes

Run `python -m aats.validate_live --mint So11111111111111111111111111111111111111112` on a network-enabled host. Set HELIUS_RPC_URL for holders and AATS_SENTIMENT_FILE for operator evidence. Independent sentiment remains unimplemented. Add `--ai` with OPENAI_API_KEY and OPENAI_MODEL in the environment only if you accept API charges. AI probe uses synthetic flags and never trades. The probe returns nonzero for incomplete validation. Streamlit AppTest remains in the existing workflow. No live validation or Streamlit installation was possible in the local environment. The AI gate now rejects incomplete flags before contacting the API.
