"""Zoom desktop bridge for VITA Live Translate.

The bridge never injects into Zoom or bypasses permissions. It watches for a
running Zoom process and, after explicit user approval, discovers local Zoom
recording/transcript files and builds a local participant/file manifest.

When a transcript file contains a speaker name, a deterministic local
participant id is created. A future native Zoom user_id can replace the local
id without changing the local memory schema.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import threading
import time
from pathlib import Path
from typing import Callable, Dict, Iterable, Optional


POLL_SECONDS = 1.5
SCAN_SECONDS = 3.0
TEXT_EXTENSIONS = {".vtt", ".txt", ".srt", ".json"}


class ZoomBridge:
    def __init__(
        self,
        on_zoom_detected: Callable[[str], bool],
        on_caption: Callable[[str, str, str], None],
        on_status: Callable[[str], None],
    ) -> None:
        self.on_zoom_detected = on_zoom_detected
        self.on_caption = on_caption
        self.on_status = on_status
        self.running = False
        self._thread: Optional[threading.Thread] = None
        self._prompted_pids: set[int] = set()
        self._watched_files: Dict[str, int] = {}
        self._session_dir: Optional[Path] = None
        self._participants: Dict[str, dict] = {}
        self._manifest_path: Optional[Path] = None
        self._json_processed: set[str] = set()

    @staticmethod
    def _zoom_is_running() -> list[int]:
        """Detect Zoom with Windows tasklist; no third-party process package."""
        try:
            result = subprocess.run(
                ["tasklist", "/FI", "IMAGENAME eq Zoom.exe", "/FO", "CSV", "/NH"],
                capture_output=True,
                text=True,
                timeout=2.0,
                check=False,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except (OSError, subprocess.SubprocessError):
            return []
        pids: list[int] = []
        for line in result.stdout.splitlines():
            match = re.search(r'"Zoom\.exe","(\d+)"', line, re.IGNORECASE)
            if match:
                pids.append(int(match.group(1)))
        return pids

    @staticmethod
    def _candidate_roots() -> list[Path]:
        home = Path.home()
        # Only scan Zoom's conventional recording folders. Broad roots such as
        # Downloads, Desktop, or the entire application-data directory can
        # contain unrelated private documents and must never be crawled.
        roots = [
            home / "Documents" / "Zoom",
            home / "Videos" / "Zoom",
        ]
        return [p for p in roots if p.exists()]

    @classmethod
    def _recent_session_dirs(cls) -> Iterable[Path]:
        dirs: list[Path] = []
        cutoff = time.time() - 24 * 60 * 60
        for root in cls._candidate_roots():
            try:
                for child in root.rglob("*"):
                    if child.is_dir() and child.stat().st_mtime >= cutoff:
                        dirs.append(child)
            except (OSError, PermissionError):
                continue
        dirs.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        return dirs[:80]

    @staticmethod
    def stable_participant_id(display_name: str) -> str:
        normalized = " ".join(display_name.strip().lower().split())
        digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]
        return f"local-{digest}"

    def _write_manifest(self, folder: Path) -> None:
        folder.mkdir(parents=True, exist_ok=True)
        manifest = {
            "schema": "vita.zoom.session.v1",
            "created_at": time.time(),
            "session_dir": str(folder),
            "participant_ids": self._participants,
            "files": sorted(self._watched_files),
            "privacy": {
                "raw_audio_recording": False,
                "network_upload": False,
                "user_consent_required": True,
            },
        }
        path = folder / "vita-session-manifest.json"
        try:
            path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
            self._manifest_path = path
        except OSError as exc:
            self.on_status(f"Manifest yazılamadı: {exc}")

    def _discover_files(self) -> list[Path]:
        files: list[Path] = []
        roots = [self._session_dir] if self._session_dir else list(self._recent_session_dirs())
        for root in roots:
            if not root:
                continue
            try:
                for p in root.rglob("*"):
                    if p.is_file() and p.suffix.lower() in TEXT_EXTENSIONS:
                        if p.name == "vita-session-manifest.json":
                            continue
                        files.append(p)
            except (OSError, PermissionError):
                continue
        files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        return files[:120]

    @staticmethod
    def _name_from_line(line: str) -> Optional[str]:
        match = re.match(r"^\s*([^:]{1,80})\s*:\s*(.+)$", line)
        if match:
            name = match.group(1).strip()
            if name and not re.fullmatch(r"\d{1,2}:\d{2}(?::\d{2})?", name):
                return name
        return None

    def _participant(self, display_name: str) -> dict:
        pid = self.stable_participant_id(display_name)
        item = self._participants.setdefault(
            pid,
            {
                "local_id": pid,
                "display_name": display_name.strip(),
                "zoom_user_id": None,
                "files": [],
                "messages": 0,
            },
        )
        return item

    def _consume_text_file(self, path: Path) -> None:
        key = str(path)
        try:
            size = path.stat().st_size
            offset = self._watched_files.get(key, 0)
            if size < offset:
                offset = 0
            if size == offset:
                return
            with path.open("r", encoding="utf-8", errors="ignore") as fh:
                fh.seek(offset)
                chunk = fh.read()
                self._watched_files[key] = fh.tell()
        except (OSError, UnicodeError):
            return

        for raw_line in chunk.splitlines():
            line = raw_line.strip()
            if not line or line.startswith("WEBVTT") or "-->" in line or re.fullmatch(r"\d+", line):
                continue
            name = self._name_from_line(line)
            if name:
                text = line.split(":", 1)[1].strip()
            else:
                names = [p["display_name"] for p in self._participants.values()]
                name = names[0] if len(names) == 1 else "Transcript"
                text = line
            if not text:
                continue
            participant = self._participant(name)
            participant["messages"] += 1
            if str(path) not in participant["files"]:
                participant["files"].append(str(path))
            self.on_caption(participant["local_id"], participant["display_name"], text)

    def _consume_json_file(self, path: Path) -> None:
        """Best-effort extraction of participant ids/names from local JSON exports."""
        key = str(path)
        try:
            size = path.stat().st_size
            offset = self._watched_files.get(key, 0)
            if size == offset and key in self._watched_files:
                return
            data = json.loads(path.read_text(encoding="utf-8", errors="ignore"))
            self._watched_files[key] = size
        except (OSError, UnicodeError, ValueError):
            return

        def walk(obj):
            if isinstance(obj, dict):
                yield obj
                for value in obj.values():
                    yield from walk(value)
            elif isinstance(obj, list):
                for value in obj:
                    yield from walk(value)

        for item_index, item in enumerate(walk(data)):
            name = item.get("user_name") or item.get("display_name") or item.get("displayName") or item.get("name")
            user_id = item.get("user_id") or item.get("participant_id") or item.get("participantId") or item.get("userId")
            text = item.get("text") or item.get("transcript") or item.get("content") or item.get("caption")
            if not name or text is None:
                continue
            text = str(text).strip()
            if not text:
                continue
            signature = hashlib.sha256(
                f"{key}\\0{item_index}\\0{user_id}\\0{name}\\0{text}".encode("utf-8")
            ).hexdigest()
            if signature in self._json_processed:
                continue
            self._json_processed.add(signature)
            participant = self._participant(str(name))
            if user_id is not None:
                participant["zoom_user_id"] = str(user_id)
            if str(path) not in participant["files"]:
                participant["files"].append(str(path))
            participant["messages"] += 1
            self.on_caption(participant["local_id"], participant["display_name"], text)

    def _consume_file(self, path: Path) -> None:
        if path.suffix.lower() == ".json":
            self._consume_json_file(path)
        else:
            self._consume_text_file(path)

    def _select_session_dir(self) -> Optional[Path]:
        dirs = list(self._recent_session_dirs())
        return dirs[0] if dirs else None

    def _loop(self) -> None:
        last_scan = 0.0
        consented = False
        while self.running:
            pids = self._zoom_is_running()
            if pids and not consented:
                pid = pids[0]
                if pid not in self._prompted_pids:
                    self._prompted_pids.add(pid)
                    consented = bool(
                        self.on_zoom_detected(f"Zoom algılandı (PID {pid}). Canlı tercüme başlatılsın mı?")
                    )
                    if consented:
                        self._session_dir = self._select_session_dir()
                        self.on_status("Zoom köprüsü aktif — yerel transkript/metadata dosyaları aranıyor…")
                        if self._session_dir:
                            self._write_manifest(self._session_dir)
            if not pids:
                consented = False
                self._session_dir = None
                self._participants = {}
                self._watched_files = {}
                self._json_processed.clear()

            if consented and time.time() - last_scan >= SCAN_SECONDS:
                last_scan = time.time()
                for path in self._discover_files():
                    self._consume_file(path)
                if self._session_dir:
                    self._write_manifest(self._session_dir)
            time.sleep(POLL_SECONDS)

    def start(self) -> None:
        if self.running:
            return
        self.running = True
        self._thread = threading.Thread(target=self._loop, name="VITA-ZoomBridge", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self.running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.0)
        self._thread = None
