
from ddgs import DDGS
from urllib.parse import urlparse
import unicodedata


def normalize(text):
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(
        c for c in text
        if not unicodedata.combining(c)
    )


def is_news_query(query):
    text = normalize(query)

    return any(word in text for word in [
        "najnowsz",
        "aktualnosci",
        "aktualne informacje",
        "wiadomosci",
        "latest",
        "news",
        "dzisiejsze"
    ])


def search_web(query, limit=5):
    results = []
    seen = set()
    news_mode = is_news_query(query)

    print(f"[SEARCH] Query: {query}")
    print(f"[SEARCH] News mode: {news_mode}")

    def collect(items):
        for item in items:
            url = item.get("url") or item.get("href") or ""
            parsed = urlparse(url)

            if parsed.scheme not in ("http", "https"):
                continue

            if not parsed.hostname or url in seen:
                continue

            if parsed.path.startswith("/go/v1/"):
                continue

            published = str(item.get("date") or "")
            body = str(item.get("body") or "")
            title = str(item.get("title") or "")

            if not body and not title:
                continue

            if news_mode and not published:
                continue

            seen.add(url)

            results.append(
                f"[{len(results)+1}] {title}\n"
                f"Data: {published or 'Brak daty'}\n"
                f"URL: {url}\n"
                f"Opis: {body[:700]}"
            )

            if len(results) >= limit:
                break

    if news_mode:
        for period in ["w", "m"]:
            for region in ["pl-pl", "us-en"]:
                try:
                    items = DDGS().news(
                        query,
                        region=region,
                        timelimit=period,
                        max_results=limit,
                        backend="auto"
                    )
                    collect(items)

                    if len(results) >= limit:
                        return "\n\n".join(results)

                except Exception as error:
                    print(f"[SEARCH ERROR] {error}")

            if results:
                break

    else:
        for backend in [
            "duckduckgo", "bing", "google"
        ]:
            try:
                items = DDGS().text(
                    query,
                    region="pl-pl",
                    max_results=limit,
                    backend=backend
                )

                collect(items)

                if len(results) >= limit:
                    break

            except Exception as error:
                print(f"[SEARCH ERROR] {error}")

    print(f"[SEARCH] Accepted results: {len(results)}")

    return "\n\n".join(results)
