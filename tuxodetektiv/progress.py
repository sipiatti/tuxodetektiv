"""Persistent settings, best times, solved counts, and daily completions."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field


def _save_path() -> str:
    xdg = os.environ.get("XDG_DATA_HOME")
    base = xdg if xdg else os.path.join(os.path.expanduser("~"), ".local", "share")
    return os.path.join(base, "tuxodetektiv", "progress.json")


@dataclass
class Progress:
    lang: str = "hu"
    music_enabled: bool = True
    sfx_enabled: bool = True
    auto_place: bool = True
    relaxed: bool = False
    last_difficulty: str = "medium"
    solved_counts: dict[str, int] = field(
        default_factory=lambda: {"easy": 0, "medium": 0, "hard": 0}
    )
    best_times: dict[str, float | None] = field(
        default_factory=lambda: {"easy": None, "medium": None, "hard": None}
    )
    daily_completed: list[str] = field(default_factory=list)

    def record_win(self, difficulty: str, total_seconds: float, daily_date: str | None = None) -> bool:
        """Record a solved puzzle. Returns True if a new best time was set."""
        self.solved_counts[difficulty] = self.solved_counts.get(difficulty, 0) + 1
        prev = self.best_times.get(difficulty)
        is_best = prev is None or total_seconds < prev
        if is_best:
            self.best_times[difficulty] = round(total_seconds, 1)
        if daily_date and daily_date not in self.daily_completed:
            self.daily_completed.append(daily_date)
            # Keep last 120 dates
            if len(self.daily_completed) > 120:
                self.daily_completed = self.daily_completed[-120:]
        return is_best


def load_progress() -> Progress:
    path = _save_path()
    if not os.path.exists(path):
        return Progress()
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        p = Progress()
        if data.get("lang") in ("hu", "en"):
            p.lang = data["lang"]
        p.music_enabled = bool(data.get("music_enabled", True))
        p.sfx_enabled = bool(data.get("sfx_enabled", True))
        p.auto_place = bool(data.get("auto_place", True))
        p.relaxed = bool(data.get("relaxed", False))
        if data.get("last_difficulty") in ("easy", "medium", "hard"):
            p.last_difficulty = data["last_difficulty"]
        sc = data.get("solved_counts")
        if isinstance(sc, dict):
            for k in ("easy", "medium", "hard"):
                if isinstance(sc.get(k), int) and sc[k] >= 0:
                    p.solved_counts[k] = sc[k]
        bt = data.get("best_times")
        if isinstance(bt, dict):
            for k in ("easy", "medium", "hard"):
                v = bt.get(k)
                if isinstance(v, (int, float)) and v >= 0:
                    p.best_times[k] = float(v)
        dc = data.get("daily_completed")
        if isinstance(dc, list):
            p.daily_completed = [str(x) for x in dc[-120:]]
        return p
    except (OSError, ValueError, TypeError):
        return Progress()


def save_progress(p: Progress) -> None:
    path = _save_path()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        payload = {
            "lang": p.lang,
            "music_enabled": p.music_enabled,
            "sfx_enabled": p.sfx_enabled,
            "auto_place": p.auto_place,
            "relaxed": p.relaxed,
            "last_difficulty": p.last_difficulty,
            "solved_counts": p.solved_counts,
            "best_times": p.best_times,
            "daily_completed": p.daily_completed,
        }
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, ensure_ascii=False)
    except OSError:
        pass
