from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

from tools.live_translate.zoom_bridge import ZoomBridge


def make_bridge(captions):
    return ZoomBridge(
        on_zoom_detected=lambda _message: True,
        on_caption=lambda participant_id, name, text: captions.append(
            (participant_id, name, text)
        ),
        on_status=lambda _message: None,
    )


def test_candidate_roots_are_limited_to_zoom_recording_folders(tmp_path):
    documents_zoom = tmp_path / "Documents" / "Zoom"
    videos_zoom = tmp_path / "Videos" / "Zoom"
    (tmp_path / "Downloads").mkdir()
    (tmp_path / "Desktop").mkdir()
    documents_zoom.mkdir(parents=True)
    videos_zoom.mkdir(parents=True)

    with patch("pathlib.Path.home", return_value=tmp_path):
        roots = ZoomBridge._candidate_roots()

    assert set(roots) == {documents_zoom, videos_zoom}
    assert tmp_path / "Downloads" not in roots
    assert tmp_path / "Desktop" not in roots


def test_json_transcript_captions_are_emitted_once_even_when_file_grows(tmp_path):
    captions = []
    bridge = make_bridge(captions)
    transcript = tmp_path / "meeting.json"
    transcript.write_text(
        json.dumps([{"user_name": "Alice", "user_id": "u-1", "text": "Hello"}]),
        encoding="utf-8",
    )

    bridge._consume_json_file(transcript)
    assert [(name, text) for _, name, text in captions] == [("Alice", "Hello")]

    transcript.write_text(
        json.dumps([
            {"user_name": "Alice", "user_id": "u-1", "text": "Hello"},
            {"user_name": "Bob", "user_id": "u-2", "text": "Merhaba"},
        ]),
        encoding="utf-8",
    )
    bridge._consume_json_file(transcript)

    assert [(name, text) for _, name, text in captions] == [
        ("Alice", "Hello"),
        ("Bob", "Merhaba"),
    ]
