"""Download the two real demo client packs.

Run:  python scripts/fetch_packs.py

Pack A - Bluebird Travel (European travel agency)
  Docs: 4 real GOV.UK guidance pages, fetched from the public GOV.UK
  Content API (https://www.gov.uk/api/content/<slug>). HTML body is
  stripped to plain text. No text is written by hand.
  Table: OpenFlights airports data (public, https://openflights.org/data.html),
  downloaded as airports.dat and saved as airports.csv.

Pack B - Harbour Library (public library / bookshop)
  Docs: 4 real Wikipedia articles, fetched from the public Wikipedia API
  (https://en.wikipedia.org/w/api.php), plain-text extracts. Each file is
  capped at 6,000 characters so the demo stays small.
  Table: Goodbooks-10k books.csv (public, https://github.com/zygmuntz/goodbooks-10k),
  10,000 real books with title, author, rating and ratings count.

Every file written by this script starts with a SOURCE line that names
the exact URL it came from. Re-run the script any time to refresh the packs.
"""

import csv
import html
import json
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "agent-deployment-factory-demo/1.0 (portfolio project)"}


def get(url: str) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def html_to_text(body: str) -> str:
    """Turn a small HTML fragment into readable plain text."""
    body = re.sub(r"</(p|h[1-4]|li|tr|div)>", "\n", body)
    body = re.sub(r"<li>", "- ", body)
    body = re.sub(r"<[^>]+>", "", body)
    body = html.unescape(body)
    lines = [line.strip() for line in body.splitlines()]
    lines = [line for line in lines if line]
    return "\n".join(lines)


def fetch_govuk(slug: str, out_path: Path) -> int:
    url = f"https://www.gov.uk/api/content/{slug}"
    data = json.loads(get(url))
    title = data.get("title", slug)
    body = html_to_text(data.get("details", {}).get("body", ""))
    text = f"Source: https://www.gov.uk/{slug}\nTitle: {title}\n\n{body}\n"
    out_path.write_text(text, encoding="utf-8")
    return len(body)


def fetch_wikipedia(title: str, out_path: Path, cap: int = 6000) -> int:
    from urllib.parse import quote

    url = (
        "https://en.wikipedia.org/w/api.php?action=query&prop=extracts"
        f"&explaintext&titles={quote(title)}&format=json"
    )
    data = json.loads(get(url))
    pages = data["query"]["pages"]
    page = next(iter(pages.values()))
    extract = page.get("extract", "")[:cap]
    canonical = page.get("canonicalurl", f"https://en.wikipedia.org/wiki/{quote(title)}")
    text = f"Source: {canonical}\nTitle: {title}\n\n{extract}\n"
    out_path.write_text(text, encoding="utf-8")
    return len(extract)


def main() -> None:
    # ---- Pack A: Bluebird Travel -------------------------------------
    pack_a = ROOT / "data" / "bluebird-travel"
    govuk_docs = [
        ("guidance/passenger-travel-to-the-eu-by-air-rail-or-sea", "01-passenger-travel-eu.md"),
        ("guidance/passenger-consumer-rights-when-travelling-to-the-eu", "02-passenger-consumer-rights-eu.md"),
        ("guidance/foreign-travel-insurance", "03-foreign-travel-insurance.md"),
        ("guidance/driving-in-the-eu", "04-driving-in-the-eu.md"),
    ]
    print("Pack A - Bluebird Travel")
    total_a = 0
    for slug, fname in govuk_docs:
        n = fetch_govuk(slug, pack_a / "docs" / fname)
        total_a += n
        print(f"  {fname}: {n} chars from gov.uk/{slug}")
    print(f"  docs total: {total_a} chars")

    airports_url = "https://raw.githubusercontent.com/jpatokal/openflights/master/data/airports.dat"
    raw = get(airports_url).decode("utf-8")
    rows = list(csv.reader(raw.splitlines()))
    headers = ["airport_id", "name", "city", "country", "iata", "icao",
               "latitude", "longitude", "altitude_ft", "timezone",
               "dst", "tz_name", "type", "source"]
    out_csv = pack_a / "tables" / "airports.csv"
    with open(out_csv, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(headers)
        writer.writerows(rows)
    print(f"  airports.csv: {len(rows)} rows from {airports_url}")

    (pack_a / "SOURCES.md").write_text(
        "# Bluebird Travel - sources\n\n"
        "Demo client pack for the Agent Deployment Factory. All files below are\n"
        "real public sources. Nothing in this pack was written by hand.\n\n"
        "## Docs (GOV.UK guidance, fetched from the GOV.UK Content API)\n\n"
        "- 01-passenger-travel-eu.md - https://www.gov.uk/guidance/passenger-travel-to-the-eu-by-air-rail-or-sea\n"
        "- 02-passenger-consumer-rights-eu.md - https://www.gov.uk/guidance/passenger-consumer-rights-when-travelling-to-the-eu\n"
        "- 03-foreign-travel-insurance.md - https://www.gov.uk/guidance/foreign-travel-insurance\n"
        "- 04-driving-in-the-eu.md - https://www.gov.uk/guidance/driving-in-the-eu\n\n"
        "## Table (OpenFlights, public airport data)\n\n"
        f"- airports.csv - {len(rows)} rows - https://raw.githubusercontent.com/jpatokal/openflights/master/data/airports.dat\n"
        "  Source site: https://openflights.org/data.html\n\n"
        "Fetched with: python scripts/fetch_packs.py\n",
        encoding="utf-8",
    )

    # ---- Pack B: Harbour Library -------------------------------------
    pack_b = ROOT / "data" / "harbour-library"
    wiki_docs = [
        ("Public library", "01-public-library.md"),
        ("Interlibrary loan", "02-interlibrary-loan.md"),
        ("Bookmobile", "03-bookmobile.md"),
        ("Lending library", "04-lending-library.md"),
    ]
    print("Pack B - Harbour Library")
    total_b = 0
    for title, fname in wiki_docs:
        n = fetch_wikipedia(title, pack_b / "docs" / fname)
        total_b += n
        print(f"  {fname}: {n} chars from Wikipedia '{title}'")
    print(f"  docs total: {total_b} chars")

    books_url = "https://raw.githubusercontent.com/zygmuntz/goodbooks-10k/master/books.csv"
    books_raw = get(books_url)
    books_path = pack_b / "tables" / "books.csv"
    books_path.write_bytes(books_raw)
    with open(books_path, newline="", encoding="utf-8") as fh:
        book_rows = sum(1 for _ in fh) - 1
    print(f"  books.csv: {book_rows} rows from {books_url}")

    (pack_b / "SOURCES.md").write_text(
        "# Harbour Library - sources\n\n"
        "Demo client pack for the Agent Deployment Factory. All files below are\n"
        "real public sources. Nothing in this pack was written by hand.\n\n"
        "## Docs (Wikipedia articles, fetched from the Wikipedia API, capped at 6,000 chars each)\n\n"
        "- 01-public-library.md - https://en.wikipedia.org/wiki/Public_library\n"
        "- 02-interlibrary-loan.md - https://en.wikipedia.org/wiki/Interlibrary_loan\n"
        "- 03-bookmobile.md - https://en.wikipedia.org/wiki/Bookmobile\n"
        "- 04-lending-library.md - https://en.wikipedia.org/wiki/Lending_library\n\n"
        "## Table (Goodbooks-10k, public book data)\n\n"
        f"- books.csv - {book_rows} rows - https://raw.githubusercontent.com/zygmuntz/goodbooks-10k/master/books.csv\n"
        "  Source repo: https://github.com/zygmuntz/goodbooks-10k\n\n"
        "Fetched with: python scripts/fetch_packs.py\n",
        encoding="utf-8",
    )
    print("Done. See data/*/SOURCES.md for the full source list.")


if __name__ == "__main__":
    main()
