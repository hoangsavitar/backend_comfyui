from __future__ import annotations

from pathlib import Path
from typing import Any

from app.schemas.media import MediaArtifact, MediaType


IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
VIDEO_EXTS = {".mp4", ".webm", ".mov", ".gif"}
AUDIO_EXTS = {".mp3", ".wav", ".flac", ".ogg", ".m4a"}


def media_type_from_filename(filename: str, fallback: MediaType | None = None) -> MediaType | None:
    ext = Path(filename).suffix.lower()
    if ext in IMAGE_EXTS:
        return MediaType.image
    if ext in VIDEO_EXTS:
        return MediaType.video
    if ext in AUDIO_EXTS:
        return MediaType.audio
    return fallback


def mime_type_for(media_type: MediaType, filename: str) -> str:
    ext = Path(filename).suffix.lower()
    if media_type == MediaType.image:
        return "image/jpeg" if ext in {".jpg", ".jpeg"} else f"image/{ext.lstrip('.') or 'png'}"
    if media_type == MediaType.video:
        return "image/gif" if ext == ".gif" else f"video/{ext.lstrip('.') or 'mp4'}"
    if ext == ".mp3":
        return "audio/mpeg"
    return f"audio/{ext.lstrip('.') or 'wav'}"


class OutputExtractor:
    def extract(self, history: dict[str, Any], expected: MediaType | None = None) -> list[MediaArtifact]:
        artifacts: list[MediaArtifact] = []
        if not history:
            return artifacts
        for run in history.values():
            outputs = run.get("outputs", {}) if isinstance(run, dict) else {}
            for value in outputs.values():
                if not isinstance(value, dict):
                    continue
                self._extract_items(artifacts, value.get("images"), MediaType.image)
                self._extract_items(artifacts, value.get("videos"), MediaType.video)
                self._extract_items(artifacts, value.get("gifs"), MediaType.video)
                self._extract_items(artifacts, value.get("audios"), MediaType.audio)
                self._extract_items(artifacts, value.get("audio"), MediaType.audio)
                self._extract_items(artifacts, value.get("files"), expected)
        return artifacts

    def _extract_items(
        self,
        artifacts: list[MediaArtifact],
        items: Any,
        fallback_type: MediaType | None,
    ) -> None:
        if not isinstance(items, list):
            return
        for item in items:
            if not isinstance(item, dict) or not item.get("filename"):
                continue
            filename = str(item["filename"])
            media_type = media_type_from_filename(filename, fallback_type)
            if not media_type:
                continue
            artifacts.append(
                MediaArtifact(
                    id=f"artifact_{len(artifacts)}",
                    type=media_type,
                    filename=filename,
                    subfolder=str(item.get("subfolder", "")),
                    type_in_comfy=str(item.get("type", "output")),
                    mime_type=mime_type_for(media_type, filename),
                )
            )
