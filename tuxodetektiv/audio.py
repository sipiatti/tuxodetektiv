"""Procedural cozy-detective BGM and crisp SFX for Tuxo Detektív."""
from __future__ import annotations

import numpy as np
import pygame

SAMPLE_RATE = 22050


def _make_sound(samples: np.ndarray, gain: float = 2.0) -> pygame.mixer.Sound:
    boosted = np.tanh(samples * gain) * 0.9
    pcm = (boosted * 32767).astype(np.int16)
    stereo = np.column_stack((pcm, pcm))
    return pygame.sndarray.make_sound(stereo)


def _tone(freq: float, dur: float, wave: str = "triangle", vol: float = 0.25) -> np.ndarray:
    n = max(1, int(SAMPLE_RATE * dur))
    t = np.linspace(0.0, dur, n, endpoint=False)
    if freq <= 0:
        return np.zeros(n, dtype=np.float32)
    phase = 2.0 * np.pi * freq * t
    if wave == "sine":
        s = np.sin(phase)
    elif wave == "square":
        s = np.sign(np.sin(phase)) * 0.7
    else:
        s = 2.0 * np.abs(2.0 * (t * freq - np.floor(t * freq + 0.5))) - 1.0
    env = np.minimum(1.0, t / 0.012) * np.exp(-t * 3.8)
    return (s * env * vol).astype(np.float32)


def _build_bgm() -> pygame.mixer.Sound:
    """Gentle pizzicato detective loop in D minor / F major."""
    bpm = 104
    step = 60.0 / bpm / 2.0  # eighth note
    # Cozy inquisitive motif (frequencies in Hz, 0 = rest)
    melody = [
        293.66, 0, 349.23, 392.00, 440.00, 0, 392.00, 349.23,
        329.63, 0, 293.66, 329.63, 349.23, 0, 0, 0,
        293.66, 0, 349.23, 440.00, 523.25, 0, 440.00, 392.00,
        349.23, 329.63, 293.66, 0, 261.63, 0, 293.66, 0,
    ]
    bass = [
        146.83, 0, 0, 0, 174.61, 0, 0, 0,
        164.81, 0, 0, 0, 146.83, 0, 130.81, 0,
        146.83, 0, 0, 0, 174.61, 0, 0, 0,
        196.00, 0, 164.81, 0, 146.83, 0, 0, 0,
    ]
    n_step = int(SAMPLE_RATE * step)
    total = n_step * len(melody)
    buf = np.zeros(total, dtype=np.float32)
    for i, (mf, bf) in enumerate(zip(melody, bass)):
        start = i * n_step
        if mf > 0:
            seg = _tone(mf, step * 1.35, "triangle", 0.14)
            end = min(total, start + len(seg))
            buf[start:end] += seg[: end - start]
        if bf > 0:
            seg = _tone(bf, step * 1.8, "sine", 0.12)
            end = min(total, start + len(seg))
            buf[start:end] += seg[: end - start]
    return _make_sound(buf, gain=1.6)


class AudioManager:
    """Manages procedural BGM and SFX with graceful fallback when audio is unavailable."""

    def __init__(self, music_enabled: bool = True, sfx_enabled: bool = True, mute: bool = False) -> None:
        self.available = False
        self.music_enabled = False if mute else music_enabled
        self.sfx_enabled = False if mute else sfx_enabled
        self._sounds: dict[str, pygame.mixer.Sound] = {}
        self._bgm: pygame.mixer.Sound | None = None
        self._bgm_channel: pygame.mixer.Channel | None = None

        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=2, buffer=512)
            self.available = True
            self._init_sounds()
        except pygame.error:
            self.available = False

    def _init_sounds(self) -> None:
        self._sounds["ui_click"] = _make_sound(_tone(620, 0.055, "triangle", 0.24))
        self._sounds["assert_ok"] = _make_sound(
            np.concatenate([_tone(523.25, 0.06, "triangle", 0.24), _tone(783.99, 0.11, "triangle", 0.26)])
        )
        self._sounds["eliminate"] = _make_sound(_tone(340, 0.055, "sine", 0.20))
        self._sounds["clue_toggle"] = _make_sound(_tone(480, 0.045, "sine", 0.18))
        self._sounds["undo"] = _make_sound(
            np.concatenate([_tone(440, 0.045, "triangle", 0.18), _tone(350, 0.06, "triangle", 0.16)])
        )
        self._sounds["error"] = _make_sound(
            np.concatenate([_tone(210, 0.09, "square", 0.16), _tone(165, 0.14, "square", 0.14)])
        )
        self._sounds["hint"] = _make_sound(
            np.concatenate([
                _tone(587.33, 0.07, "sine", 0.22),
                _tone(783.99, 0.07, "sine", 0.22),
                _tone(987.77, 0.14, "sine", 0.24),
            ])
        )
        self._sounds["win"] = _make_sound(
            np.concatenate([
                _tone(523.25, 0.09, "triangle", 0.25),
                _tone(659.25, 0.09, "triangle", 0.25),
                _tone(783.99, 0.09, "triangle", 0.25),
                _tone(1046.5, 0.28, "triangle", 0.30),
            ])
        )
        self._bgm = _build_bgm()
        self._bgm.set_volume(0.32)

    def start_music(self) -> None:
        if not self.available or not self.music_enabled or self._bgm is None:
            return
        if self._bgm_channel is None or not self._bgm_channel.get_busy():
            self._bgm_channel = self._bgm.play(loops=-1)

    def stop_music(self) -> None:
        if self._bgm_channel is not None:
            self._bgm_channel.stop()

    def toggle_music(self) -> bool:
        self.music_enabled = not self.music_enabled
        if self.music_enabled:
            self.start_music()
        else:
            self.stop_music()
        return self.music_enabled

    def toggle_sfx(self) -> bool:
        self.sfx_enabled = not self.sfx_enabled
        if self.sfx_enabled:
            self.play("ui_click")
        return self.sfx_enabled

    def play(self, name: str) -> None:
        if not self.available or not self.sfx_enabled:
            return
        snd = self._sounds.get(name)
        if snd is not None:
            snd.play()
