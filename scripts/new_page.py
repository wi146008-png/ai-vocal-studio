#!/usr/bin/env python3
"""Deterministic page generator governed by AGENTS.md.

Creates a new static page from templates/page.template.html and registers it
in docs/data/pages.json so navigation stays synchronized across the site.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_PATH = ROOT / "templates" / "page.template.html"
DOCS_DIR = ROOT / "docs"
PAGES_JSON = DOCS_DIR / "data" / "pages.json"


def validate_slug(slug: str) -> str:
    if not re.fullmatch(r"[a-z0-9-]+", slug):
        raise ValueError("Slug must contain only lowercase letters, numbers, and hyphens.")
    return slug


def create_page(
    slug: str,
    title: str,
    nav_label: str,
    description: str = "",
    eyebrow: str = "AI Vocal Studio",
    show_in_nav: bool = True,
) -> Path:
    slug = validate_slug(slug)
    out_path = DOCS_DIR / f"{slug}.html"
    if out_path.exists():
        raise FileExistsError(f"Page already exists: {out_path}")

    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    html = (
        template.replace("{{SLUG}}", slug)
        .replace("{{TITLE}}", f"{title} — AI Vocal Studio")
        .replace("{{HEADING}}", title)
        .replace("{{EYEBROW}}", eyebrow)
        .replace("{{DESCRIPTION}}", description or f"{title}頁面")
    )
    out_path.write_text(html, encoding="utf-8")

    pages = json.loads(PAGES_JSON.read_text(encoding="utf-8"))
    if not any(p.get("slug") == slug for p in pages):
        pages.append(
            {
                "slug": slug,
                "href": f"{slug}.html",
                "nav_label": nav_label,
                "title": f"{title} — AI Vocal Studio",
                "show_in_nav": show_in_nav,
            }
        )
        PAGES_JSON.write_text(
            json.dumps(pages, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a standardized page in docs/")
    parser.add_argument("--slug", required=True, help="URL slug, e.g. albums or studio-log")
    parser.add_argument("--title", required=True, help="Page title")
    parser.add_argument("--nav-label", required=True, help="Label shown in shared navbar")
    parser.add_argument("--description", default="", help="Meta & hero description")
    parser.add_argument("--eyebrow", default="AI Vocal Studio", help="Small eyebrow badge")
    parser.add_argument("--hidden", action="store_true", help="Hide from top navbar")
    args = parser.parse_args()

    path = create_page(
        slug=args.slug,
        title=args.title,
        nav_label=args.nav_label,
        description=args.description,
        eyebrow=args.eyebrow,
        show_in_nav=not args.hidden,
    )
    print(f"Created {path} and registered in {PAGES_JSON}")


if __name__ == "__main__":
    main()
