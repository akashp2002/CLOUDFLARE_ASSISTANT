"""
Text shared by indexing and search, so the index and the queries match.

A passage on its own often lacks the facts a question names: "What caused the
July 2, 2019 outage?" matches a passage about a regex in the WAF only through
its post's title and date, which the passage text never repeats. Every
passage is therefore indexed (BM25 and embeddings) with a short header
holding its post's title, publication date and section. The stored passage
text, which the LLM reads and the UI shows, is unchanged.
"""

import datetime
import re

# Lowercased words and numbers. Keeps "1.1.1.1", "p99" and "cloudflare's"
# whole, and drops the punctuation that whitespace splitting leaves attached
# ("outage?" and "2019," would otherwise never match "outage" or "2019").
_TOKEN = re.compile(r"[a-z0-9]+(?:[.'][a-z0-9]+)*")


def tokenize(text: str) -> list[str]:
    """Tokens for BM25, applied identically to passages and queries."""
    return _TOKEN.findall(text.lower().replace("’", "'"))


def human_date(iso_date: str) -> str:
    """'2019-07-02' -> 'July 2, 2019', the form questions use. '' if unparsable."""
    try:
        date = datetime.date.fromisoformat(iso_date)
    except (TypeError, ValueError):
        return ""
    return f"{date:%B} {date.day}, {date.year}"


def contextual_header(metadata: dict) -> str:
    """'<title>. Published <date>. Section: <heading>' for one passage."""
    title = metadata.get("title", "")
    parts = [title]
    published = human_date(metadata.get("date", ""))
    if published:
        parts.append(f"Published {published}")
    section = metadata.get("section_heading", "")
    if section and section != title:
        parts.append(f"Section: {section}")
    return ". ".join(part for part in parts if part)


def contextual_text(chunk: dict) -> str:
    """The text a passage is indexed and reranked by: header, blank line, passage."""
    header = contextual_header(chunk.get("metadata", {}))
    return f"{header}\n\n{chunk['text']}" if header else chunk["text"]
