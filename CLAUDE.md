# CLAUDE.md

Read and strictly follow **`AGENTS.md`** in the repository root for all architecture, design-token, page-creation, data-schema, and multi-agent pipeline rules.

Quick commands:
- Create a new page: `python3 scripts/new_page.py --slug "<slug>" --title "<Title>" --nav-label "<Nav>"`
- Validate site & assets: `python3 scripts/validate_site.py`
- Run pipeline (dry-run): `python3 -m pipeline.orchestrator --topic "深夜台北的雨" --dry-run`
- Preview site locally: `python3 -m http.server 8000 --directory docs`
