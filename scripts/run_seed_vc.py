#!/usr/bin/env python3
"""Compatibility wrapper for running Plachtaa/seed-vc on PyTorch 2.16+ / macOS."""
from __future__ import annotations

import os
import runpy
import sys
from pathlib import Path

import torch

if not hasattr(torch.jit, "script"):
    torch.jit.script = lambda fn, *args, **kwargs: fn  # type: ignore[attr-defined]

if os.getenv("SEED_VC_DEVICE", "cpu").lower() == "cpu" and hasattr(torch.backends, "mps"):
    _mps_false = lambda: False
    _mps_false.__wrapped__ = _mps_false  # type: ignore[attr-defined]
    torch.backends.mps.is_available = _mps_false  # type: ignore[method-assign]

# Avoid ARM64 oneDNN/Xbyak immediate-range crash in BigVGAN depthwise conv1d
if hasattr(torch.backends, "mkldnn"):
    torch.backends.mkldnn.enabled = False


def _patch_bigvgan_hf_compat() -> None:
    """Adapt older BigVGAN._from_pretrained signature to huggingface_hub >= 2.x."""
    from modules.bigvgan import bigvgan

    orig = bigvgan.BigVGAN._from_pretrained.__func__

    @classmethod
    def _compat(cls, *args, **kwargs):
        kwargs.setdefault("proxies", None)
        kwargs.setdefault("resume_download", False)
        return orig(cls, *args, **kwargs)

    bigvgan.BigVGAN._from_pretrained = _compat


def _patch_torchaudio_save() -> None:
    """Use soundfile instead of torchcodec when saving WAV outputs on torchaudio >= 2.9."""
    import soundfile as sf
    import torchaudio

    def _save_sf(uri, src, sample_rate, *args, **kwargs):
        out_path = Path(uri)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        wav = src.detach().cpu().numpy()
        if wav.ndim == 2:
            wav = wav.T
        sf.write(str(out_path), wav, int(sample_rate))

    torchaudio.save = _save_sf  # type: ignore[assignment]


def main() -> None:
    seed_vc_dir = Path(os.getenv("SEED_VC_DIR", "./external/seed-vc")).resolve()
    sys.path.insert(0, str(seed_vc_dir))
    os.chdir(str(seed_vc_dir))
    _patch_bigvgan_hf_compat()
    _patch_torchaudio_save()
    sys.argv = ["inference.py", *sys.argv[1:]]
    runpy.run_path("inference.py", run_name="__main__")


if __name__ == "__main__":
    main()
