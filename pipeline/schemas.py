"""Pydantic data contracts shared across all AI agents in the pipeline."""
from __future__ import annotations

from typing import Optional
from pydantic import BaseModel, Field


class VoiceProfile(BaseModel):
    artist_name: str
    vocal_gender: str
    vocal_range: str
    timbre_notes: str
    preferred_suno_vocal_tags: str
    reference_audio_path: str
    seed_vc_params: dict = Field(default_factory=dict)


class SongBrief(BaseModel):
    slug: str = Field(description="Lowercase kebab-case URL slug, e.g. neon-rain-taipei")
    title: str = Field(description="Song title")
    genre: str = Field(description="Primary genre, e.g. City Pop, Lo-Fi Indie")
    mood: str = Field(description="Emotional mood, e.g. Nostalgic, Chill")
    bpm: int = Field(description="Target tempo in BPM, e.g. 108")
    language: str = Field(description="Primary lyrics language, e.g. zh-TW")
    suno_tags: str = Field(
        description="Comma-separated Suno style and vocal tags aligned with the singer's vocal range"
    )
    concept: str = Field(description="2-3 sentence creative direction for the lyricist")


class LyricsOutput(BaseModel):
    title: str
    lyrics: str = Field(
        description="Full song lyrics formatted with Suno structural tags like [Verse 1], [Chorus], [Bridge], [Outro]"
    )
    story: str = Field(description="Short 1-2 sentence liner notes for the showcase website")


class SunoTrackResult(BaseModel):
    clip_id: str
    title: str
    audio_url: str
    image_url: Optional[str] = None
    duration_seconds: Optional[float] = None
    local_audio_path: Optional[str] = None


class JobManifest(BaseModel):
    job_id: str
    topic: str
    brief: Optional[SongBrief] = None
    lyrics_output: Optional[LyricsOutput] = None
    suno_track: Optional[SunoTrackResult] = None
    final_audio_path: Optional[str] = None
    cover_path: Optional[str] = None
    published: bool = False
