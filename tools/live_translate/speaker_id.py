import json
import os
from pathlib import Path
from typing import Dict, Optional, Tuple

import numpy as np

PROFILE_DIR = Path(os.getenv("LOCALAPPDATA", Path.home())) / "VITA" / "LiveTranslate"
PROFILE_FILE = PROFILE_DIR / "speaker_profiles.json"


class SpeakerIdentifier:
    """Offline voice enrollment + speaker identification.

    Voice profiles contain only local embedding vectors and names supplied by
    the user. No audio samples are persisted and nothing is uploaded.
    """

    def __init__(self, threshold: float = 0.70):
        self.threshold = threshold
        self.encoder = None
        self.profiles: Dict[str, np.ndarray] = {}
        self.names: Dict[str, str] = {}
        self._load()

    def _ensure_encoder(self):
        if self.encoder is None:
            from resemblyzer import VoiceEncoder
            self.encoder = VoiceEncoder("cpu")

    def _load(self):
        try:
            if not PROFILE_FILE.exists():
                return
            payload = json.loads(PROFILE_FILE.read_text(encoding="utf-8"))
            for key, item in payload.items():
                emb = np.asarray(item.get("embedding", []), dtype=np.float32)
                name = str(item.get("name", key)).strip()
                if emb.size and name:
                    norm = np.linalg.norm(emb)
                    self.profiles[key] = emb / norm if norm else emb
                    self.names[key] = name
        except (OSError, ValueError, TypeError):
            self.profiles = {}
            self.names = {}

    def _save(self):
        PROFILE_DIR.mkdir(parents=True, exist_ok=True)
        payload = {
            key: {"name": self.names[key], "embedding": self.profiles[key].tolist()}
            for key in self.profiles
        }
        tmp = PROFILE_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        tmp.replace(PROFILE_FILE)

    @staticmethod
    def _normalize(audio: np.ndarray) -> np.ndarray:
        x = np.asarray(audio, dtype=np.float32).reshape(-1)
        if x.size == 0:
            return x
        x = np.nan_to_num(x, copy=False)
        peak = float(np.max(np.abs(x)))
        if peak > 1.0:
            x = x / peak
        return x

    def embedding(self, audio: np.ndarray) -> np.ndarray:
        self._ensure_encoder()
        wav = self._normalize(audio)
        if wav.size < 16000:
            raise ValueError("Speaker tanıma için en az yaklaşık 1 saniye temiz konuşma gerekli.")
        emb = self.encoder.embed_utterance(wav)
        norm = np.linalg.norm(emb)
        return emb / norm if norm else emb

    def enroll(self, name: str, audio: np.ndarray) -> float:
        name = name.strip()
        if not name:
            raise ValueError("İsim boş olamaz.")
        emb = self.embedding(audio)
        key = name
        self.profiles[key] = emb
        self.names[key] = name
        self._save()
        return 1.0

    def identify(self, audio: np.ndarray) -> Tuple[Optional[str], float]:
        if not self.profiles:
            return None, 0.0
        try:
            probe = self.embedding(audio)
        except ValueError:
            return None, 0.0
        best_key = None
        best_score = -1.0
        for key, reference in self.profiles.items():
            score = float(np.dot(probe, reference))
            if score > best_score:
                best_key, best_score = key, score
        if best_key is None or best_score < self.threshold:
            return None, best_score
        return self.names[best_key], best_score

    def known_names(self):
        return list(self.names.values())
