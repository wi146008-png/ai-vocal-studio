"""Client for gcui-art/suno-api (Docker or remote deployment)."""
from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Optional

import requests

from pipeline.schemas import SunoTrackResult


class SunoApiClient:
    """Wraps gcui-art/suno-api endpoints with async polling and retries."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        cookie: Optional[str] = None,
    ) -> None:
        self.base_url = (base_url or os.getenv("SUNO_API_URL", "http://localhost:3000")).rstrip("/")
        self.cookie = cookie or os.getenv("SUNO_COOKIE", "")

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.cookie:
            headers["Cookie"] = self.cookie
        return headers

    def check_limit(self) -> dict:
        resp = requests.get(
            f"{self.base_url}/api/get_limit",
            headers=self._headers(),
            timeout=15,
        )
        resp.raise_for_status()
        return resp.json()

    def custom_generate(
        self,
        lyrics: str,
        tags: str,
        title: str,
        instrumental: bool = False,
        poll_timeout_s: int = 300,
    ) -> list[SunoTrackResult]:
        resp = requests.post(
            f"{self.base_url}/api/custom_generate",
            headers=self._headers(),
            json={
                "prompt": lyrics,
                "tags": tags,
                "title": title,
                "make_instrumental": instrumental,
                "wait_audio": False,
            },
            timeout=30,
        )
        resp.raise_for_status()
        clips = resp.json()
        clip_ids = ",".join(c["id"] for c in clips)

        deadline = time.time() + poll_timeout_s
        while time.time() < deadline:
            status_resp = requests.get(
                f"{self.base_url}/api/get",
                params={"ids": clip_ids},
                headers=self._headers(),
                timeout=20,
            )
            status_resp.raise_for_status()
            items = status_resp.json()
            if items and all(
                item.get("status") == "complete" and item.get("audio_url")
                for item in items
            ):
                return [
                    SunoTrackResult(
                        clip_id=item["id"],
                        title=item.get("title", title),
                        audio_url=item["audio_url"],
                        image_url=item.get("image_url"),
                        duration_seconds=item.get("duration"),
                    )
                    for item in items
                ]
            time.sleep(5)

        raise TimeoutError(f"Suno generation timed out after {poll_timeout_s}s for {clip_ids}")

    def download_audio(self, audio_url: str, dest_path: Path) -> Path:
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        with requests.get(audio_url, stream=True, timeout=60) as resp:
            resp.raise_for_status()
            with dest_path.open("wb") as fh:
                for chunk in resp.iter_content(chunk_size=8192):
                    if chunk:
                        fh.write(chunk)
        return dest_path
