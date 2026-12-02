"""Conservative sentiment gate; independent evidence must be supplied by a provider."""
import math
import time

def analyse_sentiment(evidence=(), now=None):
    now = time.time() if now is None else now
    sources = {}
    for item in evidence:
        try:
            source = item['source'].strip().lower()
            score = float(item['score'])
            age = now - float(item['timestamp'])
            if source and math.isfinite(score) and -1 <= score <= 1 and 0 <= age <= 3600:
                sources.setdefault(source, []).append(score)
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
    if len(sources) < 3:
        return dict(approved=False, decision='INSUFFICIENT DATA', sources=len(sources))
    scores = [sum(v)/len(v) for v in sources.values()]
    score = sum(scores)/len(scores)
    approved = score >= .2 and min(scores) > -.5
    return dict(approved=approved, decision='APPROVED' if approved else 'REJECT', score=score, sources=len(sources))
