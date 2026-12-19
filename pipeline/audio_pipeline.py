"""Audio Engineering Agent: Demucs stem separation -> Seed-VC -> FFmpeg mix."""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from pipeline.schemas import VoiceProfile


def resolve_ffmpeg() -> str:
    """Returns system ffmpeg if available, else imageio-ffmpeg bundled binary."""
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError as exc:
        raise FileNotFoundError(
            "FFmpeg not found. Install FFmpeg or run: pip install imageio-ffmpeg"
        ) from exc


def separate_vocals_demucs(input_audio: Path, output_dir: Path) -> tuple[Path, Path]:
    """Separates vocals and instrumental backing using Demucs (defaults to htdemucs_ft HQ)."""
    output_dir.mkdir(parents=True, exist_ok=True)
    device = os.getenv("DEMUCS_DEVICE", "cpu")
    model_name = os.getenv("DEMUCS_MODEL", "htdemucs_ft")
    shifts = os.getenv("DEMUCS_SHIFTS", "2")
    overlap = os.getenv("DEMUCS_OVERLAP", "0.5")
    cmd = [
        os.getenv("PYTHON_BIN", "python3"),
        "-m",
        "demucs",
        "-d",
        device,
        "-n",
        model_name,
        "--shifts",
        shifts,
        "--overlap",
        overlap,
        "--two-stems=vocals",
        "-o",
        str(output_dir),
        str(input_audio),
    ]
    subprocess.run(cmd, check=True)

    stem_dir = output_dir / model_name / input_audio.stem
    vocals = stem_dir / "vocals.wav"
    no_vocals = stem_dir / "no_vocals.wav"
    if not vocals.exists() or not no_vocals.exists():
        raise FileNotFoundError(f"Expected Demucs stems missing in {stem_dir}")
    return vocals, no_vocals


def convert_voice_seed_vc(
    vocals_wav: Path,
    voice_profile: VoiceProfile,
    output_dir: Path,
) -> Path:
    """Runs zero-shot singing voice conversion using Plachtaa/seed-vc."""
    seed_vc_dir = Path(os.getenv("SEED_VC_DIR", "./external/seed-vc")).resolve()
    inference_script = seed_vc_dir / "inference.py"
    if not inference_script.exists():
        raise FileNotFoundError(
            f"Seed-VC not found at {seed_vc_dir}. "
            "Clone https://github.com/Plachtaa/seed-vc.git and set SEED_VC_DIR."
        )

    ref_audio = Path(voice_profile.reference_audio_path).resolve()
    if not ref_audio.exists():
        raise FileNotFoundError(f"Reference vocal sample not found: {ref_audio}")

    wrapper_script = Path(__file__).resolve().parent.parent / "scripts" / "run_seed_vc.py"
    output_dir.mkdir(parents=True, exist_ok=True)
    params = voice_profile.seed_vc_params
    cmd = [
        os.getenv("PYTHON_BIN", "python3"),
        str(wrapper_script),
        "--source",
        str(vocals_wav.resolve()),
        "--target",
        str(ref_audio),
        "--output",
        str(output_dir.resolve()),
        "--diffusion-steps",
        str(params.get("diffusion_steps", 35)),
        "--length-adjust",
        str(params.get("length_adjust", 1.0)),
        "--inference-cfg-rate",
        str(params.get("inference_cfg_rate", 0.7)),
        "--f0-condition",
        str(params.get("f0_condition", True)),
        "--auto-f0-adjust",
        str(params.get("auto_f0_adjust", False)),
    ]
    subprocess.run(cmd, check=True)

    converted_files = sorted(output_dir.glob("*.wav"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not converted_files:
        raise FileNotFoundError(f"Seed-VC produced no WAV output in {output_dir}")
    return converted_files[0]


def mix_and_normalize_ffmpeg(
    instrumental_wav: Path,
    converted_vocals_wav: Path,
    final_mp3: Path,
) -> Path:
    """Mixes converted vocals with backing track and normalizes to -14 LUFS."""
    final_mp3.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        resolve_ffmpeg(),
        "-y",
        "-i",
        str(instrumental_wav),
        "-i",
        str(converted_vocals_wav),
        "-filter_complex",
        "[1:a]highpass=f=80[voc];[0:a][voc]amix=inputs=2:duration=longest:weights=1 1.15,loudnorm=I=-14:TP=-1.5:LRA=11",
        "-codec:a",
        "libmp3lame",
        "-b:a",
        "320k",
        str(final_mp3),
    ]
    subprocess.run(cmd, check=True)
    return final_mp3
