"""
Phase 2: Ingest Cloudflare blog posts as markdown
----------------------------------------------------
Reads the list of source URLs from data/sources.txt (one URL per line, '#' for
comments), downloads each post with trafilatura, and saves it as a markdown file
with a small front-matter header in data/raw/. Then rebuilds data/raw/manifest.json
from every source that has a saved file.

Posts already saved are skipped, so adding URLs to sources.txt and re-running
only fetches the new ones. Pass --refresh to re-download everything.

The blog's robots.txt allows crawling and content use for AI input
(Content-Signal: ai-input=yes); requests are spaced out to stay polite.

Usage:
    python -m pipeline.ingest [--refresh]
"""

import argparse
import json
import re
import time
from pathlib import Path

import trafilatura
from rag.paths import BACKEND_DIR, DATA_DIR

SOURCES_PATH = DATA_DIR / "sources.txt"
OUTPUT_DIR = DATA_DIR / "raw"
REQUEST_DELAY_SECONDS = 1.0


def slugify(url: str) -> str:
    """Turn the URL path into a readable filename."""
    slug = url.rstrip("/").split("/")[-1]
    slug = re.sub(r"[^a-zA-Z0-9\-]", "", slug)
    return slug[:80]  # keep filenames sane


def read_sources() -> list[str]:
    """Source URLs in file order, without comments, blanks or duplicates."""
    urls: list[str] = []
    for line in SOURCES_PATH.read_text(encoding="utf-8").splitlines():
        url = line.split("#", 1)[0].strip()
        if url and url not in urls:
            urls.append(url if url.endswith("/") else url + "/")
    return urls


def read_front_matter(md_path: Path) -> dict:
    match = re.match(r"^---\n(.*?)\n---\n", md_path.read_text(encoding="utf-8"), re.DOTALL)
    meta = {}
    if match:
        for line in match.group(1).split("\n"):
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip()
    return meta


def fetch(url: str, md_path: Path) -> bool:
    downloaded = trafilatura.fetch_url(url)
    if downloaded is None:
        print(f"  FAILED to download: {url}")
        return False

    # extract_metadata gives title/date; extract() gives the body text
    metadata = trafilatura.extract_metadata(downloaded)
    text = trafilatura.extract(downloaded, include_formatting=True, include_links=False)
    if not text:
        print(f"  FAILED to extract text: {url}")
        return False

    with open(md_path, "w", encoding="utf-8") as f:
        # Front-matter style header, read back by the chunker for metadata
        f.write("---\n")
        f.write(f"title: {metadata.title if metadata else ''}\n")
        f.write(f"url: {url}\n")
        f.write(f"date: {metadata.date if metadata else ''}\n")
        f.write("---\n\n")
        f.write(text)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    parser.add_argument("--refresh", action="store_true", help="Re-download posts already saved.")
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    urls = read_sources()
    print(f"{len(urls)} source URLs in {SOURCES_PATH}")

    fetched = skipped = failed = 0
    for url in urls:
        md_path = OUTPUT_DIR / f"{slugify(url)}.md"
        if md_path.exists() and not args.refresh:
            skipped += 1
            continue
        print(f"Fetching: {url}")
        try:
            if fetch(url, md_path):
                fetched += 1
                print(f"  Saved: {md_path}")
            else:
                failed += 1
        except Exception as error:  # noqa: BLE001 -- one bad page shouldn't stop the run
            failed += 1
            print(f"  ERROR on {url}: {error}")
        time.sleep(REQUEST_DELAY_SECONDS)  # be polite to the server

    # Rebuild the manifest from every source that has a saved file, in source order.
    manifest = []
    for url in urls:
        slug = slugify(url)
        md_path = OUTPUT_DIR / f"{slug}.md"
        if not md_path.exists():
            continue
        meta = read_front_matter(md_path)
        manifest.append({
            "slug": slug,
            "url": url,
            "title": meta.get("title") or None,
            "date": meta.get("date") or None,
            "file": md_path.relative_to(BACKEND_DIR).as_posix(),  # stable across machines
        })

    with open(OUTPUT_DIR / "manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    print(
        f"\nDone. Fetched {fetched}, skipped {skipped} already saved, failed {failed}. "
        f"Manifest lists {len(manifest)} documents."
    )


if __name__ == "__main__":
    main()
