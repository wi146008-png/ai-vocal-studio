"""Web Publisher & QA Agent: registers new tracks into docs/ and validates."""
from __future__ import annotations

import datetime
import html
import json
import shutil
import subprocess
from pathlib import Path
from typing import Optional

from pipeline.schemas import LyricsOutput, SongBrief

ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "docs"
SONGS_JSON = DOCS_DIR / "data" / "songs.json"


def generate_svg_cover(brief: SongBrief, dest_svg: Path) -> Path:
    dest_svg.parent.mkdir(parents=True, exist_ok=True)
    safe_title = html.escape(brief.title)
    safe_genre = html.escape(f"{brief.genre} · Seed-VC AI Vocal")
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 600" width="600" height="600">
  <defs>
    <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#1e1b4b" />
      <stop offset="55%" stop-color="#6d28d9" />
      <stop offset="100%" stop-color="#db2777" />
    </linearGradient>
  </defs>
  <rect width="600" height="600" fill="url(#bg)" />
  <circle cx="300" cy="240" r="120" fill="#f59e0b" opacity="0.25" />
  <circle cx="300" cy="240" r="78" fill="#ec4899" opacity="0.4" />
  <text x="44" y="500" fill="#f5f5f7" font-family="sans-serif" font-size="36" font-weight="700">{safe_title}</text>
  <text x="44" y="544" fill="#e9d5ff" font-family="sans-serif" font-size="20">{safe_genre}</text>
</svg>
"""
    dest_svg.write_text(svg, encoding="utf-8")
    return dest_svg


def publish_track(
    brief: SongBrief,
    lyrics_out: LyricsOutput,
    final_audio: Path,
    duration: str = "03:00",
    cover_source: Optional[Path] = None,
    git_push: bool = False,
) -> dict:
    audio_ext = final_audio.suffix or ".mp3"
    dest_audio = DOCS_DIR / "assets" / "audio" / f"{brief.slug}{audio_ext}"
    dest_audio.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(final_audio, dest_audio)

    if cover_source and cover_source.exists():
        dest_cover = DOCS_DIR / "assets" / "covers" / f"{brief.slug}{cover_source.suffix}"
        dest_cover.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(cover_source, dest_cover)
    else:
        dest_cover = DOCS_DIR / "assets" / "covers" / f"{brief.slug}.svg"
        generate_svg_cover(brief, dest_cover)

    songs = json.loads(SONGS_JSON.read_text(encoding="utf-8"))
    next_id = f"track-{len(songs) + 1:03d}"

    entry = {
        "id": next_id,
        "slug": brief.slug,
        "title": lyrics_out.title or brief.title,
        "subtitle": f"{brief.genre} · AI Vocal (Seed-VC Zero-Shot)",
        "genre": brief.genre,
        "mood": brief.mood,
        "bpm": brief.bpm,
        "duration": duration,
        "created_at": datetime.date.today().isoformat(),
        "audio_url": f"assets/audio/{dest_audio.name}",
        "cover_url": f"assets/covers/{dest_cover.name}",
        "voice_model": "Seed-VC (10s Zero-Shot)",
        "suno_tags": brief.suno_tags,
        "story": lyrics_out.story,
        "lyrics": lyrics_out.lyrics,
    }

    songs = [s for s in songs if s.get("slug") != brief.slug]
    songs.insert(0, entry)
    SONGS_JSON.write_text(json.dumps(songs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    subprocess.run(["python3", str(ROOT / "scripts" / "validate_site.py")], check=True)

    if git_push:
        subprocess.run(["git", "add", "docs/"], cwd=str(ROOT), check=True)
        subprocess.run(
            ["git", "commit", "-m", f"feat(music): publish {brief.slug}"],
            cwd=str(ROOT),
            check=True,
        )
        subprocess.run(["git", "push"], cwd=str(ROOT), check=True)

    return entry
