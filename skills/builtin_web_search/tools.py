"""Web search skill — tool functions."""

from __future__ import annotations

import json
import urllib.request
import urllib.parse


def search_web(query: str, max_results: int = 5) -> str:
    """Search the web using DuckDuckGo Instant Answer API.

    Args:
        query: Search query string.
        max_results: Maximum number of results to return.

    Returns:
        JSON string with search results.
    """
    encoded = urllib.parse.urlencode({"q": query, "format": "json", "no_html": "1"})
    url = f"https://api.duckduckgo.com/?{encoded}"

    try:
        req = urllib.request.Request(url, headers={"User-Agent": "AgentRuntime/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())

        results = []
        # Abstract
        if data.get("Abstract"):
            results.append({
                "title": data.get("Heading", ""),
                "snippet": data["Abstract"],
                "url": data.get("AbstractURL", ""),
            })
        # Related topics
        for topic in data.get("RelatedTopics", [])[:max_results]:
            if isinstance(topic, dict) and "Text" in topic:
                results.append({
                    "title": topic.get("Text", "")[:100],
                    "snippet": topic.get("Text", ""),
                    "url": topic.get("FirstURL", ""),
                })

        return json.dumps(results[:max_results], ensure_ascii=False)
    except Exception as e:
        return json.dumps({"error": str(e)})


def fetch_page(url: str, max_length: int = 5000) -> str:
    """Fetch a web page and return its text content.

    Args:
        url: The URL to fetch.
        max_length: Maximum content length to return.

    Returns:
        The text content of the page (truncated if needed).
    """
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "AgentRuntime/1.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            content = resp.read().decode("utf-8", errors="replace")

        # Simple HTML tag removal
        import re
        text = re.sub(r"<[^>]+>", " ", content)
        text = re.sub(r"\s+", " ", text).strip()
        if len(text) > max_length:
            text = text[:max_length] + "... [truncated]"
        return text
    except Exception as e:
        return json.dumps({"error": str(e)})
