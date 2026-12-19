import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "live_translate"))

from app import LocalBrain


class FakeSpeakerIdentifier:
    def __init__(self):
        self.calls = []

    def enroll(self, name, audio):
        self.calls.append((name, audio))
        return 1.0


def test_local_brain_exposes_speaker_enrollment_without_persisting_audio():
    brain = LocalBrain(lambda _message: None)
    fake = FakeSpeakerIdentifier()
    brain.speakers = fake

    result = brain.enroll_speaker("Test Speaker", [0.1, 0.2])

    assert result == 1.0
    assert fake.calls == [("Test Speaker", [0.1, 0.2])]
