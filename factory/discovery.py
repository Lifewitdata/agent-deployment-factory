"""Discovery: read a messy client folder and write a structured brief.

This is step 1 of the factory. It only reads files, it changes nothing.
It finds .md and .txt docs, .csv tables, works out the domain from the
words in the docs, pulls out the most common topics, and lists the gaps
(for example, a pack with no table, or very few docs).
"""

from __future__ import annotations

import csv
import re
from collections import Counter
from pathlib import Path

from .models import ClientBrief, TableInfo

# Words that point at a domain. A doc scores 1 point per hit.
DOMAIN_WORDS: dict[str, list[str]] = {
    "travel": ["flight", "passport", "driving", "insurance", "travel",
               "airport", "passenger", "journey", "abroad", "vehicle"],
    "library": ["library", "book", "borrow", "loan", "reading",
                "catalog", "lending", "bookmobile", "librarian"],
}

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "have", "has",
    "are", "was", "were", "will", "can", "you", "your", "they", "their",
    "not", "but", "all", "also", "more", "when", "which", "about", "into",
    "than", "then", "there", "been", "being", "such", "other", "some",
    "what", "how", "who", "its", "our", "use", "used", "using", "may",
    "should", "would", "could", "one", "two", "per", "via", "etc",
}


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z][a-z\-]{2,}", text.lower())


def discover(pack_dir: str | Path) -> ClientBrief:
    pack = Path(pack_dir)
    if not pack.is_dir():
        raise FileNotFoundError(f"client pack not found: {pack}")

    doc_files = sorted(p for p in (pack / "docs").glob("*") if p.suffix in {".md", ".txt"}) \
        if (pack / "docs").is_dir() else []
    if not doc_files:  # also accept docs at the pack root
        doc_files = sorted(p for p in pack.glob("*") if p.suffix in {".md", ".txt"})

    texts: dict[str, str] = {}
    doc_chars = 0
    for path in doc_files:
        text = path.read_text(encoding="utf-8", errors="ignore")
        texts[path.name] = text
        doc_chars += len(text)

    tables: list[TableInfo] = []
    table_dir = pack / "tables"
    csv_files = sorted(table_dir.glob("*.csv")) if table_dir.is_dir() else []
    for path in csv_files:
        with open(path, newline="", encoding="utf-8") as fh:
            reader = csv.reader(fh)
            columns = next(reader, [])
            rows = sum(1 for _ in reader)
        tables.append(TableInfo(name=path.stem, path=str(path), rows=rows, columns=columns))

    all_text = "\n".join(texts.values())
    words = [w for w in _words(all_text) if w not in STOPWORDS]
    topics = [word for word, _ in Counter(words).most_common(8)]

    scores = {domain: sum(all_text.lower().count(w) for w in keys)
              for domain, keys in DOMAIN_WORDS.items()}
    domain = max(scores, key=scores.get) if max(scores.values(), default=0) > 0 else "general"

    gaps: list[str] = []
    if len(doc_files) < 3:
        gaps.append(f"only {len(doc_files)} docs found, fewer than 3")
    if not tables:
        gaps.append("no structured table found, lookup tool will have nothing to search")
    if "contact" not in all_text.lower() and "support" not in all_text.lower():
        gaps.append("no support contact named in the docs")

    return ClientBrief(
        client=pack.name,
        domain=domain,
        doc_files=[p.name for p in doc_files],
        doc_chars=doc_chars,
        tables=tables,
        topics=topics,
        gaps=gaps,
    )


def read_docs(pack_dir: str | Path) -> dict[str, str]:
    """Return {filename: text} for every doc in the pack."""
    pack = Path(pack_dir)
    docs_dir = pack / "docs"
    files = sorted(docs_dir.glob("*")) if docs_dir.is_dir() else sorted(pack.glob("*.md"))
    out = {}
    for path in files:
        if path.suffix in {".md", ".txt"}:
            out[path.name] = path.read_text(encoding="utf-8", errors="ignore")
    return out
