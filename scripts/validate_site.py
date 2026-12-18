#!/usr/bin/env python3
"""Site integrity & AGENTS.md contract validator."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "docs"
SONGS_JSON = DOCS_DIR / "data" / "songs.json"
PAGES_JSON = DOCS_DIR / "data" / "pages.json"

REQUIRED_SONG_FIELDS = {
    "id",
    "slug",
    "title",
    "subtitle",
    "genre",
    "bpm",
    "duration",
    "created_at",
    "audio_url",
    "cover_url",
    "voice_model",
    "suno_tags",
    "lyrics",
}


def validate() -> list[str]:
    errors: list[str] = []

    if not SONGS_JSON.exists():
        errors.append(f"Missing {SONGS_JSON}")
        return errors
    if not PAGES_JSON.exists():
        errors.append(f"Missing {PAGES_JSON}")
        return errors

    songs = json.loads(SONGS_JSON.read_text(encoding="utf-8"))
    pages = json.loads(PAGES_JSON.read_text(encoding="utf-8"))

    seen_slugs: set[str] = set()
    for idx, song in enumerate(songs):
        missing = REQUIRED_SONG_FIELDS - set(song.keys())
        if missing:
            errors.append(f"songs[{idx}] missing fields: {sorted(missing)}")
        slug = song.get("slug", "")
        if slug in seen_slugs:
            errors.append(f"Duplicate song slug: {slug}")
        seen_slugs.add(slug)

        for key in ("audio_url", "cover_url"):
            rel = song.get(key, "")
            if rel and not rel.startswith(("http://", "https://")):
                if not (DOCS_DIR / rel).exists():
                    errors.append(f"songs[{idx}] {key} file not found: docs/{rel}")

    for idx, page in enumerate(pages):
        href = page.get("href", "")
        html_path = DOCS_DIR / href
        if not html_path.exists():
            errors.append(f"pages[{idx}] HTML not found: docs/{href}")
            continue
        text = html_path.read_text(encoding="utf-8")
        for token in ("tokens.css", "components.css", "layout.js", 'id="site-header"', 'id="site-footer"'):
            if token not in text:
                errors.append(f"docs/{href} violates AGENTS.md shell rule (missing '{token}')")

    return errors


def main() -> int:
    errors = validate()
    if errors:
        print("Site validation FAILED:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    print("Site validation PASSED: all schemas, assets, and AGENTS.md shell rules OK.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
