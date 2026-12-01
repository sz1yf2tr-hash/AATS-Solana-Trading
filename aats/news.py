
import requests
import xml.etree.ElementTree as ET

from urllib.parse import quote_plus
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone


GOOGLE_NEWS_RSS = "https://news.google.com/rss/search"
TIMEOUT = 20

POSITIVE_KEYWORDS = [
    "partnership", "integration", "adoption",
    "launch", "funding", "growth", "upgrade",
    "listing", "bullish", "investment",
    "parceria", "integração", "adoção",
    "lançamento", "crescimento", "investimento"
]

NEGATIVE_KEYWORDS = [
    "hack", "hacked", "exploit", "scam",
    "rug pull", "fraud", "lawsuit",
    "investigation", "insolvency", "bankruptcy",
    "breach", "stolen", "attack",
    "burla", "fraude", "investigação",
    "ataque", "roubo"
]


def empty_report(reason):
    return {
        "decision": "INSUFFICIENT DATA",
        "approved": False,
        "score": 0,
        "reason": reason,
        "articles_found": 0,
        "positive_count": 0,
        "negative_count": 0,
        "articles": [],
        "warnings": [reason]
    }


def parse_date(value):
    if not value:
        return None

    try:
        date = parsedate_to_datetime(value)

        if date.tzinfo is None:
            date = date.replace(tzinfo=timezone.utc)

        return date
    except (TypeError, ValueError, OverflowError):
        return None


def search_news(token_name, token_symbol, max_items=10):
    """
    Search Google News RSS for Solana token-related news.
    Read-only. Does not execute transactions.
    """

    name = str(token_name or "").strip()
    symbol = str(token_symbol or "").strip()

    if not name and not symbol:
        return []

    search_terms = []

    if name:
        search_terms.append(f'"{name}"')

    if symbol and symbol.lower() != name.lower():
        search_terms.append(f'"{symbol}"')

    query = " OR ".join(search_terms) + " Solana crypto"

    url = (
        f"{GOOGLE_NEWS_RSS}?q={quote_plus(query)}"
        "&hl=en-US&gl=US&ceid=US:en"
    )

    try:
        response = requests.get(
            url,
            headers={"User-Agent": "AATS-News-Agent/1.0"},
            timeout=TIMEOUT
        )

        response.raise_for_status()

        root = ET.fromstring(response.content)
        articles = []

        for item in root.findall(".//item")[:max_items]:
            title = item.findtext("title", default="").strip()
            link = item.findtext("link", default="").strip()
            source = item.findtext("source", default="").strip()
            published_text = item.findtext(
                "pubDate", default=""
            ).strip()

            published = parse_date(published_text)

            if not title or not link:
                continue

            if published:
                age_hours = (
                    datetime.now(timezone.utc) - published
                ).total_seconds() / 3600

                if age_hours < -1:
                    continue
            else:
                age_hours = None

            articles.append({
                "title": title,
                "source": source,
                "url": link,
                "published": published_text,
                "age_hours": (
                    round(age_hours, 1)
                    if age_hours is not None else None
                )
            })

        return articles

    except requests.RequestException as error:
        raise RuntimeError(
            f"Erro de ligação ao serviço de notícias: {error}"
        ) from error

    except ET.ParseError as error:
        raise RuntimeError(
            f"Não foi possível interpretar o RSS: {error}"
        ) from error


def analyse_news(
    token_name,
    token_symbol,
    max_items=10
):
    """
    Preliminary news risk analysis.

    This is a keyword-based filter, not an AI fact-checker.
    Missing news never counts as approval.
    """

    try:
        articles = search_news(
            token_name=token_name,
            token_symbol=token_symbol,
            max_items=max_items
        )

    except Exception as error:
        return empty_report(str(error))

    if not articles:
        return empty_report(
            "Não foram encontradas notícias relevantes."
        )

    positive_count = 0
    negative_count = 0
    warnings = []

    for article in articles:
        title = article["title"].lower()

        positive_hits = sum(
            1 for word in POSITIVE_KEYWORDS
            if word in title
        )

        negative_hits = sum(
            1 for word in NEGATIVE_KEYWORDS
            if word in title
        )

        article["positive_signals"] = positive_hits
        article["negative_signals"] = negative_hits

        if positive_hits > 0:
            positive_count += 1

        if negative_hits > 0:
            negative_count += 1
            warnings.append(
                "Possível notícia negativa: " + article["title"]
            )

    total = len(articles)

    score = round(
        50 + (
            (positive_count - negative_count)
            / total
        ) * 50
    )

    score = max(0, min(100, score))

    # Conservative approval:
    # at least 3 articles and no detected negative headlines.
    approved = (
        total >= 3
        and negative_count == 0
        and score >= 50
    )

    if negative_count > 0:
        decision = "NEGATIVE NEWS RISK"
        reason = "Foram detetados possíveis sinais negativos."

    elif total < 3:
        decision = "INSUFFICIENT DATA"
        reason = "Existem poucas notícias para uma avaliação."

    elif approved:
        decision = "NEWS CHECK PASSED"
        reason = "Não foram detetados sinais negativos pelas regras."

    else:
        decision = "NO NEWS APPROVAL"
        reason = "Os critérios de aprovação não foram satisfeitos."

    if not warnings:
        warnings.append(
            "A análise usa palavras-chave e não confirma a veracidade "
            "das notícias."
        )

    return {
        "decision": decision,
        "approved": approved,
        "score": score,
        "reason": reason,
        "articles_found": total,
        "positive_count": positive_count,
        "negative_count": negative_count,
        "articles": articles,
        "warnings": warnings
    }


# Compatibility alias for future integrations.
news_agent = analyse_news
