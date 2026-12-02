"""Adapter for existing AATS agents. Missing sentiment fails closed."""
from .engine import run_cycle
from .diagnostics import holder_gate, security_gate
from .sentiment import analyse_sentiment
from .price_feed import get_quote

def run_live_cycle(ledger, rpc_url, evidence_provider=None, amount=5, ai_review=None):
    from .scout import run_scout
    from .market_analysis import analyse_market
    from .charts import get_ohlcv, calculate_indicators, analyse_charts
    from .security import inspect_token_security
    from .live_evidence import full_holder_report, file_sentiment_provider
    import os
    if evidence_provider is None and os.environ.get("AATS_SENTIMENT_FILE"):
        evidence_provider = file_sentiment_provider(os.environ["AATS_SENTIMENT_FILE"])
    from .news import analyse_news
    from .skeptic import skeptic_agent
    from .chief import chief_decision
    from .risk_manager import risk_manager
    rows = {}
    def discover():
        if not rpc_url:
            return []
        df = analyse_market(run_scout().get('market_data'))
        if df is None or df.empty:
            return []
        for _, row in df.sort_values('AATS_SCORE', ascending=False).iterrows():
            if row.get('STATUS') == 'WATCHLIST' and isinstance(row.get('Address'), str):
                rows[row['Address']] = row
        return list(rows)
    def audit(mint):
        row = rows[mint]
        pair = row['Pair_Address']
        candles = get_ohlcv(pair_address=pair, token_address=mint, timeframe='minute', aggregate=1, limit=100)
        charts = analyse_charts(pair_address=pair, token_address=mint, candles=candles, indicator_data=calculate_indicators(candles)) if candles is not None and not candles.empty else {}
        security = inspect_token_security(rpc_url, mint)
        holders = full_holder_report(rpc_url, mint, security.get("program"))
        news = analyse_news(token_name=str(row['Name']), token_symbol=str(row['Symbol']), max_items=10)
        sentiment = analyse_sentiment(evidence_provider(mint) if evidence_provider else ())
        skeptic = skeptic_agent(dict(liquidity_usd=row.get('Liquidity_USD'), volume_liquidity_ratio=row.get('Volume_Liquidity_Ratio'), top5_holder_pct=holders.get('top5_holder_pct'), **{k:security.get(k) for k in ('mint_authority_revoked','freeze_authority_revoked','extensions_verified','extensions')}))
        flags = dict(scout=True, charts=charts.get('approved') is True, news=news.get('approved') is True, sentiment=sentiment.get('approved') is True, security=security_gate(security), holders=holder_gate(holders), skeptic_veto=getattr(skeptic,'veto',None))
        chief = chief_decision(flags['scout'],flags['charts'],flags['news'],flags['sentiment'],skeptic)
        flags['chief'] = chief.get('decision')=='APPROVED_FOR_RISK_REVIEW'
        snap = ledger.snapshot()
        from datetime import datetime, timezone
        today = datetime.now(timezone.utc).date().isoformat()
        loss = max(0,-sum(t['pnl'] for t in snap['history'] if t['side']=='SELL' and t['time'][:10]==today))
        risk = risk_manager(skeptic,amount,loss,len(snap['positions']),sum(p['cost'] for p in snap['positions']),snap['account']['cash'])
        flags['risk'] = risk.get('approved') is True
        if ai_review is not None and all(flags.get(k) is True for k in ('scout','charts','security','holders','news','sentiment','chief','risk')) and flags.get('skeptic_veto') is False:
            flags['chief'] = ai_review(flags).get('approved') is True
        return flags
    return run_cycle(ledger,discover,audit,get_quote,amount=amount,max_candidates=3)
