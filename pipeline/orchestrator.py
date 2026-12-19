"""End-to-end Multi-Agent Music Orchestrator.

Usage:
    python3 -m pipeline.orchestrator --topic "雨夜的高速公路" --dry-run
    python3 -m pipeline.orchestrator --topic "雨夜的高速公路"
"""
from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

from dotenv import load_dotenv

from pipeline.agents import LyricistAgent, ProducerAgent
from pipeline.audio_pipeline import (
    convert_voice_seed_vc,
    mix_and_normalize_ffmpeg,
    separate_vocals_demucs,
)
from pipeline.publisher import publish_track
from pipeline.schemas import JobManifest, VoiceProfile
from pipeline.suno_client import SunoApiClient

ROOT = Path(__file__).resolve().parent.parent
VOICE_PROFILE_PATH = ROOT / "voice_assets" / "voice_profile.json"
RUNS_DIR = ROOT / "workspace_runs"


def run_pipeline(
    topic: str,
    dry_run: bool = False,
    auto_push: bool = False,
    from_manifest: str | None = None,
    from_audio: str | None = None,
) -> JobManifest:
    load_dotenv(ROOT / ".env")
    voice_profile = VoiceProfile.model_validate(
        json.loads(VOICE_PROFILE_PATH.read_text(encoding="utf-8"))
    )

    if from_manifest:
        manifest_path = Path(from_manifest).resolve()
        manifest = JobManifest.model_validate(
            json.loads(manifest_path.read_text(encoding="utf-8"))
        )
        if not manifest.brief or not manifest.lyrics_output:
            raise ValueError(f"Manifest missing brief or lyrics_output: {manifest_path}")
        brief = manifest.brief
        lyrics_out = manifest.lyrics_output
        job_dir = manifest_path.parent
        print(f"[1/5] Loaded approved brief & lyrics from {manifest_path}")
    else:
        job_id = f"job-{int(time.time())}"
        job_dir = RUNS_DIR / job_id
        job_dir.mkdir(parents=True, exist_ok=True)
        manifest = JobManifest(job_id=job_id, topic=topic)

        print(f"[1/5] ProducerAgent & LyricistAgent (Gemini) starting for: {topic}")
        if dry_run and not os.getenv("GEMINI_API_KEY"):
            from pipeline.schemas import LyricsOutput, SongBrief

            brief = SongBrief(
                slug=f"demo-{int(time.time())}",
                title=f"{topic} (Dry Run)",
                genre="Indie Pop",
                mood="Warm",
                bpm=102,
                language="zh-TW",
                suno_tags=f"indie pop, {voice_profile.preferred_suno_vocal_tags}, 102 bpm",
                concept=f"Dry-run concept generated for topic: {topic}",
            )
            lyrics_out = LyricsOutput(
                title=brief.title,
                lyrics="[Verse 1]\n測試模式歌詞段落\n[Chorus]\n自動流程驗證成功",
                story="Dry-run verification track.",
            )
        else:
            producer = ProducerAgent()
            brief = producer.create_brief(topic, voice_profile)
            lyricist = LyricistAgent()
            lyrics_out = lyricist.write_lyrics(brief)

        manifest.brief = brief
        manifest.lyrics_output = lyrics_out
        (job_dir / "manifest.json").write_text(manifest.model_dump_json(indent=2), encoding="utf-8")

    if dry_run:
        print(f"[DRY-RUN] Brief & Lyrics generated for slug='{brief.slug}'.")
        print(f"[DRY-RUN] Manifest saved at {job_dir / 'manifest.json'}")
        return manifest

    if from_audio:
        raw_mp3 = Path(from_audio).resolve()
        if not raw_mp3.exists():
            raise FileNotFoundError(f"Input audio not found: {raw_mp3}")
        print(f"[2/5] Using provided Suno audio: {raw_mp3}")
    else:
        print("[2/5] SunoEngineer calling gcui-art/suno-api...")
        suno = SunoApiClient()
        suno.check_limit()
        tracks = suno.custom_generate(
            lyrics=lyrics_out.lyrics,
            tags=brief.suno_tags,
            title=lyrics_out.title,
        )
        selected = tracks[0]
        raw_mp3 = suno.download_audio(selected.audio_url, job_dir / "raw_suno.mp3")
        selected.local_audio_path = str(raw_mp3)
        manifest.suno_track = selected

    print("[3/5] AudioEngineer separating vocals with Demucs...")
    vocals_wav, instrumental_wav = separate_vocals_demucs(raw_mp3, job_dir / "stems")

    print("[4/5] AudioEngineer converting voice with Seed-VC & mixing with FFmpeg...")
    converted_vocals = convert_voice_seed_vc(vocals_wav, voice_profile, job_dir / "seed_vc")
    final_mp3 = mix_and_normalize_ffmpeg(
        instrumental_wav,
        converted_vocals,
        job_dir / f"{brief.slug}.mp3",
    )
    manifest.final_audio_path = str(final_mp3)

    print("[5/5] WebPublisher registering track & validating site...")
    publish_track(
        brief=brief,
        lyrics_out=lyrics_out,
        final_audio=final_mp3,
        git_push=auto_push,
    )
    manifest.published = True
    (job_dir / "manifest.json").write_text(manifest.model_dump_json(indent=2), encoding="utf-8")
    print(f"Done! Published '{brief.slug}' to docs/data/songs.json")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Run AI Music Creation & Publishing Pipeline")
    parser.add_argument("--topic", default="chat-approved-song", help="Song theme or prompt")
    parser.add_argument("--dry-run", action="store_true", help="Run planning only without Suno/Seed-VC")
    parser.add_argument("--from-manifest", default=None, help="Path to chat-approved manifest.json (skips Gemini API)")
    parser.add_argument("--from-audio", default=None, help="Path to downloaded Suno .mp3/.wav (skips Suno API)")
    parser.add_argument("--push", action="store_true", help="Auto git commit & push docs/ after publish")
    args = parser.parse_args()
    run_pipeline(
        topic=args.topic,
        dry_run=args.dry_run,
        auto_push=args.push,
        from_manifest=args.from_manifest,
        from_audio=args.from_audio,
    )


if __name__ == "__main__":
    main()
