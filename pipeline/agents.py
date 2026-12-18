"""Gemini API multi-role agents (Producer, Lyricist, Creative Director).

Uses the current `google-genai` SDK (`client.interactions.create`) with
`gemini-4-hydrogen` and structured JSON schema `response_format`.
"""
from __future__ import annotations

import json
import os
from typing import Type, TypeVar

from pydantic import BaseModel

from pipeline.schemas import LyricsOutput, SongBrief, VoiceProfile

T = TypeVar("T", bound=BaseModel)

DEFAULT_MODEL = "gemini-4-hydrogen"


class GeminiAgentBase:
    """Base class for structured-output Gemini agents."""

    role_name: str = "Agent"
    system_instruction: str = ""

    def __init__(self, model: str = DEFAULT_MODEL) -> None:
        from google import genai  # Lazy import so --dry-run works even before pip install

        api_key = os.getenv("GEMINI_API_KEY")
        self.client = genai.Client(api_key=api_key) if api_key else genai.Client()
        self.model = model

    def run_structured(self, prompt: str, schema_cls: Type[T]) -> T:
        interaction = self.client.interactions.create(
            model=self.model,
            system_instruction=self.system_instruction,
            input=prompt,
            response_format={
                "type": "text",
                "mime_type": "application/json",
                "schema": schema_cls.model_json_schema(),
            },
        )
        raw = interaction.output_text or "{}"
        return schema_cls.model_validate(json.loads(raw))


class ProducerAgent(GeminiAgentBase):
    role_name = "Music Producer"
    system_instruction = (
        "You are an experienced music producer. Given a song topic and the singer's "
        "vocal profile, design a cohesive song brief. Ensure `suno_tags` strictly "
        "matches the singer's vocal gender and vocal range so downstream Seed-VC "
        "singing voice conversion sounds natural without extreme pitch shifts."
    )

    def create_brief(self, topic: str, voice_profile: VoiceProfile) -> SongBrief:
        prompt = (
            f"Topic: {topic}\n"
            f"Singer Vocal Profile:\n"
            f"- Gender: {voice_profile.vocal_gender}\n"
            f"- Range: {voice_profile.vocal_range}\n"
            f"- Timbre: {voice_profile.timbre_notes}\n"
            f"- Preferred Suno Vocal Tags: {voice_profile.preferred_suno_vocal_tags}\n\n"
            "Produce a SongBrief JSON with a clean lowercase kebab-case `slug`."
        )
        return self.run_structured(prompt, SongBrief)


class LyricistAgent(GeminiAgentBase):
    role_name = "Lyricist"
    system_instruction = (
        "You are a professional bilingual lyricist. Write singable, rhythmic lyrics "
        "structured with Suno metatags ([Intro], [Verse 1], [Pre-Chorus], [Chorus], "
        "[Verse 2], [Bridge], [Outro]). Keep syllable counts natural for the BPM."
    )

    def write_lyrics(self, brief: SongBrief) -> LyricsOutput:
        prompt = (
            f"Title: {brief.title}\n"
            f"Genre: {brief.genre} | Mood: {brief.mood} | BPM: {brief.bpm}\n"
            f"Language: {brief.language}\n"
            f"Creative Concept: {brief.concept}\n\n"
            "Write full structured lyrics and short 1-2 sentence liner notes (`story`)."
        )
        return self.run_structured(prompt, LyricsOutput)
