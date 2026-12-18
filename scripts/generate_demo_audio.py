#!/usr/bin/env python3
"""Generates pleasant chord-progression demo WAV files for the showcase player."""
from __future__ import annotations

import math
import struct
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUDIO_DIR = ROOT / "docs" / "assets" / "audio"


def write_ambient_wav(path: Path, chords: list[list[float]], seconds_per_chord: float = 4.5, sr: int = 22050) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frames = bytearray()
    total_samples = int(len(chords) * seconds_per_chord * sr)
    chord_samples = int(seconds_per_chord * sr)

    for i in range(total_samples):
        chord_idx = min(i // chord_samples, len(chords) - 1)
        local_i = i % chord_samples
        t = i / sr
        local_t = local_i / sr

        # Smooth fade-in and fade-out envelope per chord
        env = min(local_t / 0.35, 1.0) * min((seconds_per_chord - local_t) / 0.45, 1.0)
        env = max(0.0, env)

        freqs = chords[chord_idx]
        sample_val = 0.0
        for f in freqs:
            sample_val += math.sin(2.0 * math.pi * f * t)
            sample_val += 0.25 * math.sin(2.0 * math.pi * (f * 2.0) * t)
        sample_val = (sample_val / (len(freqs) * 1.4)) * env * 0.45
        pcm = max(-32767, min(32767, int(sample_val * 32767)))
        frames.extend(struct.pack("<h", pcm))

    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(bytes(frames))


def main() -> None:
    # City Pop style maj7 progression (Fmaj7 -> Em7 -> Dm7 -> Cmaj7)
    write_ambient_wav(
        AUDIO_DIR / "neon-rain-taipei.wav",
        [
            [174.61, 220.00, 261.63, 329.63],
            [164.81, 196.00, 246.94, 293.66],
            [146.83, 174.61, 220.00, 261.63],
            [130.81, 164.81, 196.00, 246.94],
        ],
    )
    # Lo-Fi Indie progression (Am7 -> Fmaj7 -> Cmaj7 -> G6)
    write_ambient_wav(
        AUDIO_DIR / "midnight-code-lofi.wav",
        [
            [220.00, 261.63, 329.63, 392.00],
            [174.61, 220.00, 261.63, 329.63],
            [130.81, 164.81, 196.00, 246.94],
            [196.00, 246.94, 293.66, 329.63],
        ],
    )
    print("Generated demo WAV tracks in docs/assets/audio/")


if __name__ == "__main__":
    main()
