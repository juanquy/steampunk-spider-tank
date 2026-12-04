"""Offline Voice Command Listener & Natural Intent Parser for the Steampunk Spider-Tank."""

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class VoiceIntent:
    """Structured command parsed from spoken phrases."""

    action: str                  # Idle, Stand, Walk, Run, Turn Left, Turn Right, Jump, Wave, Grab, Scan
    target_label: str | None = None
    raw_text: str = ""


KNOWN_TARGETS = ("bottle", "cup", "ball", "apple", "orange", "phone", "remote", "mouse", "book")


def parse_voice_command(text: str, wake_word: str = "spider") -> VoiceIntent | None:
    """Parse transcribed speech into a Spider-Tank action + optional object target."""
    clean = re.sub(r"[^a-z0-9\s]", " ", text.lower()).strip()
    if not clean:
        return None
    if wake_word and wake_word in clean:
        clean = clean.split(wake_word, 1)[1].strip()
    if not clean:
        return VoiceIntent(action="Stand", raw_text=text)

    target = next((t for t in KNOWN_TARGETS if t in clean.split()), None)

    if any(k in clean for k in ("stop", "halt", "freeze", "idle")):
        return VoiceIntent(action="Idle", raw_text=text)
    if any(k in clean for k in ("grab", "pick", "fetch", "bring", "get")):
        return VoiceIntent(action="Grab", target_label=target or "bottle", raw_text=text)
    if any(k in clean for k in ("find", "search", "scan", "look for")):
        return VoiceIntent(action="Scan", target_label=target or "bottle", raw_text=text)
    if "run" in clean or "sprint" in clean or "fast" in clean:
        return VoiceIntent(action="Run", raw_text=text)
    if any(k in clean for k in ("walk back", "backward", "reverse", "back up")):
        return VoiceIntent(action="Walk Back", raw_text=text)
    if "walk" in clean or "forward" in clean or "advance" in clean:
        return VoiceIntent(action="Walk", raw_text=text)
    if "turn left" in clean or clean == "left":
        return VoiceIntent(action="Turn Left", raw_text=text)
    if "turn right" in clean or clean == "right":
        return VoiceIntent(action="Turn Right", raw_text=text)
    if "jump" in clean or "hop" in clean:
        return VoiceIntent(action="Jump", raw_text=text)
    if "wave" in clean or "hello" in clean or "hi" in clean:
        return VoiceIntent(action="Wave", raw_text=text)
    if "stand" in clean or "ready" in clean:
        return VoiceIntent(action="Stand", raw_text=text)
    return None


class VoiceCommandListener:
    """Audio listener (USB/BT mic -> openWakeWord + Vosk/faster-whisper on Pi 5)."""

    def __init__(self, wake_word: str = "spider", mock: bool = True) -> None:
        self.wake_word = wake_word
        self.mock = mock
        self._queue: list[str] = []

    def push_mock_utterance(self, text: str) -> None:
        self._queue.append(text)

    def poll_intent(self) -> VoiceIntent | None:
        if self.mock:
            if not self._queue:
                return None
            return parse_voice_command(self._queue.pop(0), wake_word=self.wake_word)
        # On Pi 5: read audio chunk from USB mic -> Vosk / faster-whisper -> parse_voice_command(...)
        return None
