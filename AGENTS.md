# AGENTS.md — AI Agent Development & Content Publishing Playbook

This repository is an **AI-orchestrated Music Creation, Zero-Shot Singing Voice Conversion (Seed-VC), and Extensible Showcase Website** platform.

Unlike one-off "vibe coding", **every new page, track, and pipeline module in this repository MUST follow the deterministic contracts and templates defined below** so any AI agent can extend the site cleanly and consistently.

---

## 1. Repository Architecture

```text
.
├── AGENTS.md                   # Canonical rules for all AI agents (this file)
├── CLAUDE.md                   # Entry point referencing AGENTS.md for Claude Code
├── README.md                   # Human quick-start guide
├── docker-compose.yml          # Local gcui-art/suno-api container
├── requirements.txt            # Python dependencies (google-genai, requests, etc.)
├── .env.example                # Required environment variables
├── voice_assets/
│   └── voice_profile.json      # Singer's vocal range, timbre notes, and ref audio path
├── pipeline/                   # Multi-agent Python automation (Gemini + Suno + Seed-VC)
│   ├── schemas.py              # Pydantic data contracts between agents
│   ├── agents.py               # Gemini API agents (Producer, Lyricist, CreativeDirector)
│   ├── suno_client.py          # gcui-art/suno-api REST client + async polling
│   ├── audio_pipeline.py       # Demucs separation + Seed-VC conversion + FFmpeg mix
│   ├── publisher.py            # Registers tracks into docs/data/songs.json
│   └── orchestrator.py         # End-to-end CLI runner
├── templates/
│   └── page.template.html      # Canonical HTML shell for creating new pages
├── scripts/
│   ├── new_page.py             # CLI to scaffold a new page & register in pages.json
│   ├── validate_site.py        # QA validator for JSON schemas, assets, and HTML rules
│   └── generate_demo_audio.py  # Generates local playable demo WAVs for testing
└── docs/                       # GitHub Pages root (zero-build static web app)
    ├── index.html              # Main showcase portal
    ├── track.html              # Track detail & synchronized lyrics view (?slug=...)
    ├── about.html              # Pipeline & voice-cloning architecture showcase
    ├── data/
    │   ├── songs.json          # Single source of truth for all published songs
    │   └── pages.json          # Single source of truth for navigation & site pages
    └── assets/
        ├── css/
        │   ├── tokens.css      # Design tokens (colors, fonts, spacing, radii)
        │   └── components.css  # Shared UI components
        ├── js/
        │   ├── layout.js       # Shared Navbar, Footer & Persistent Audio Player
        │   └── catalog.js      # Renders songs.json & track detail views
        ├── audio/              # Published audio files (.mp3 / .wav)
        └── covers/             # Published album/track cover art (.svg / .webp)
```

---

## 2. Design System & Frontend Rules (Non-Negotiable)

1. **Zero-Build Static Architecture (`docs/`)**:
   - All website files live under `docs/` so GitHub Pages serves them directly with no bundler required.
   - Use Vanilla ES Modules (`<script type="module">`) and CSS Custom Properties.
2. **Design Tokens Only (`docs/assets/css/tokens.css`)**:
   - **NEVER** hardcode hex colors, font families, or arbitrary spacing in page-specific HTML/CSS.
   - Always use variables from `tokens.css` (e.g., `var(--bg-primary)`, `var(--accent-primary)`, `var(--text-primary)`, `var(--radius-lg)`).
3. **Shared Shell Injection (`docs/assets/js/layout.js`)**:
   - Every HTML page MUST include `<header id="site-header"></header>`, `<main class="page-main">...</main>`, and `<footer id="site-footer"></footer>`, plus load `layout.js` as a module.
   - `layout.js` automatically renders the navigation bar (from `docs/data/pages.json`), footer, and persistent bottom audio player (`window.MusicPlayer`).
   - **NEVER** copy-paste navbar or footer HTML into individual pages.

---

## 3. How to Add a New Page (Repeatable Rule)

When asked to create a new page (e.g., an album page, studio log, or genre collection):

1. **Run the page generator script** (do NOT hand-craft boilerplate HTML):
   ```bash
   python3 scripts/new_page.py --slug "<slug>" --title "<Page Title>" --nav-label "<Nav Label>" --description "<Short description>"
   ```
   This automatically:
   - Copies `templates/page.template.html` to `docs/<slug>.html`
   - Registers the page in `docs/data/pages.json` so it appears in the shared navbar.
2. **Edit only the `<main class="page-main">` content** inside `docs/<slug>.html`, using classes from `docs/assets/css/components.css` (`.hero-compact`, `.section-header`, `.card-grid`, `.glass-panel`, `.badge`, `.btn-primary`).
3. **Run validation** before finishing:
   ```bash
   python3 scripts/validate_site.py
   ```

---

## 4. How to Publish a New Song (Data Contract)

All tracks live in `docs/data/songs.json` as an array of objects matching this schema:

```json
{
  "id": "track-001",
  "slug": "neon-rain-taipei",
  "title": "霓虹雨夜 Taipei",
  "subtitle": "Synthwave / City Pop · AI Vocal (Seed-VC)",
  "genre": "City Pop",
  "mood": "Nostalgic",
  "bpm": 108,
  "duration": "03:12",
  "created_at": "2026-12-18",
  "audio_url": "assets/audio/neon-rain-taipei.mp3",
  "cover_url": "assets/covers/neon-rain-taipei.svg",
  "voice_model": "Seed-VC (Zero-Shot)",
  "suno_tags": "city pop, synthwave, warm male vocal, 108 bpm",
  "story": "Brief creative story generated by CreativeDirectorAgent.",
  "lyrics": "[Verse 1]\n..."
}
```

- Audio files go in `docs/assets/audio/<slug>.mp3` (or `.wav`).
- Cover files go in `docs/assets/covers/<slug>.svg` (or `.webp`/`.png`).
- **Rule**: Never edit `songs.json` with broken relative paths; `scripts/validate_site.py` verifies every `audio_url` and `cover_url` resolves on disk.

---

## 5. Multi-Agent Pipeline Rules (`pipeline/`)

- **Chat-First Interactive Mode (Recommended)**:
  - The AI agent in chat can act directly as **ProducerAgent + LyricistAgent** (discussing song concept, Suno Styles tags aligned with `voice_assets/voice_profile.json`, and structured lyrics with `[Verse]`/`[Chorus]`/`[Bridge]` tags), then write `workspace_runs/<slug>/manifest.json`.
  - Downstream execution supports skipping Gemini API and/or Suno API:
    ```bash
    # Use chat-approved manifest + downloaded Suno MP3 (Demucs -> Seed-VC -> FFmpeg -> Publish)
    .venv/bin/python -m pipeline.orchestrator --from-manifest workspace_runs/<slug>/manifest.json --from-audio workspace_runs/<slug>/raw_suno.mp3
    ```
- **LLM SDK (Automated Mode)**: Always use `google-genai` (`from google import genai`) and `client.interactions.create(...)` with `model="gemini-4-hydrogen"` and structured JSON `response_format`. Never use deprecated `google-generativeai` or `gemini-1.5`/`2.0`/`2.5` models.
- **Suno Integration**: Use `POST /api/custom_generate` with `wait_audio=False` and poll `GET /api/get?ids=...` until `status == "complete"`. Always check `GET /api/get_limit` first.
- **Voice Conversion**: Separate vocals first with `Demucs` (`htdemucs`), convert with `Seed-VC` using `voice_assets/voice_profile.json`, and normalize final mix to `-14 LUFS` with `FFmpeg` (falls back to `imageio-ffmpeg` when system `ffmpeg` is absent).

---

## 6. Verification Checklist (Run Before Every Commit)

```bash
python3 scripts/validate_site.py
python3 -m unittest discover -s tests
```
