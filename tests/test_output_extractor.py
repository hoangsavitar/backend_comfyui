from __future__ import annotations

from app.core.output_extractor import OutputExtractor
from app.schemas.media import MediaType


def test_extracts_image_video_and_audio_outputs():
    history = {
        "prompt-1": {
            "outputs": {
                "image-node": {"images": [{"filename": "x.png", "subfolder": "", "type": "output"}]},
                "video-node": {"videos": [{"filename": "y.mp4", "subfolder": "video", "type": "output"}]},
                "audio-node": {"audios": [{"filename": "z.mp3", "subfolder": "audio", "type": "output"}]},
            }
        }
    }

    artifacts = OutputExtractor().extract(history)

    assert [item.type for item in artifacts] == [MediaType.image, MediaType.video, MediaType.audio]
    assert artifacts[0].mime_type == "image/png"
    assert artifacts[1].mime_type == "video/mp4"
    assert artifacts[2].mime_type == "audio/mpeg"


def test_extracts_files_by_extension():
    history = {
        "prompt-1": {
            "outputs": {
                "files-node": {
                    "files": [
                        {"filename": "a.webp", "subfolder": "", "type": "output"},
                        {"filename": "b.wav", "subfolder": "", "type": "output"},
                    ]
                }
            }
        }
    }

    artifacts = OutputExtractor().extract(history)

    assert [item.type for item in artifacts] == [MediaType.image, MediaType.audio]


def test_extracts_comfy_audio_singular_key():
    history = {
        "prompt-1": {
            "outputs": {
                "audio-node": {
                    "audio": [
                        {"filename": "qwen3_voice_00001_.mp3", "subfolder": "audio", "type": "output"}
                    ]
                }
            }
        }
    }

    artifacts = OutputExtractor().extract(history)

    assert len(artifacts) == 1
    assert artifacts[0].type == MediaType.audio
    assert artifacts[0].filename == "qwen3_voice_00001_.mp3"
