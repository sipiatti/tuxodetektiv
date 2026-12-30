"""Game session engine for Tuxo Detektív: assertions, eliminations, undo/redo, hints, penalties."""
from __future__ import annotations

from dataclasses import dataclass
from .generator import Puzzle
from .i18n import t
from .items import item_name
from .solver import Hint, next_hint

MISTAKE_PENALTY_SEC = 15
HINT_PENALTY_SEC = 20


@dataclass
class BoardSnapshot:
    candidates: list[list[int]]
    placed: list[list[int | None]]
    clue_used: list[bool]


@dataclass
class ActiveHint:
    hint: Hint
    message: str
    timer: float = 8.0


@dataclass
class ErrorBanner:
    message: str
    row: int
    col: int
    timer: float = 2.6


class GameSession:
    """Interactive puzzle state for one Tuxo Detektív game."""

    def __init__(
        self,
        puzzle: Puzzle,
        auto_place: bool = True,
        relaxed: bool = False,
        lang: str = "hu",
    ) -> None:
        self.puzzle = puzzle
        self.n = puzzle.grid_size
        self.auto_place = auto_place
        self.relaxed = relaxed
        self.lang = lang

        full_mask = (1 << self.n) - 1
        self.candidates: list[list[int]] = [[full_mask] * self.n for _ in range(self.n)]
        self.placed: list[list[int | None]] = [[None] * self.n for _ in range(self.n)]
        self.revealed_cells: set[tuple[int, int]] = set()
        self.clue_used: list[bool] = [False] * len(puzzle.clues)

        # Apply starting reveals
        for r, c, v in puzzle.reveals:
            self.revealed_cells.add((r, c))
            self._apply_place(r, c, v)

        if self.auto_place:
            self._cascade_singles()

        self.undo_stack: list[BoardSnapshot] = []
        self.redo_stack: list[BoardSnapshot] = []

        self.elapsed_sec: float = 0.0
        self.penalty_sec: int = 0
        self.mistakes: int = 0
        self.hints_used: int = 0
        self.won: bool = False
        self.is_new_best: bool = False

        self.active_hint: ActiveHint | None = None
        self.error_banner: ErrorBanner | None = None
        self.recent_placed: list[tuple[int, int, float]] = []

        self._check_win()

    @property
    def total_time(self) -> float:
        return self.elapsed_sec + self.penalty_sec

    @property
    def solved_cells(self) -> int:
        return sum(1 for r in range(self.n) for c in range(self.n) if self.placed[r][c] is not None)

    @property
    def total_cells(self) -> int:
        return self.n * self.n

    def _snapshot(self) -> BoardSnapshot:
        return BoardSnapshot(
            candidates=[row[:] for row in self.candidates],
            placed=[row[:] for row in self.placed],
            clue_used=self.clue_used[:],
        )

    def _restore(self, snap: BoardSnapshot) -> None:
        self.candidates = [row[:] for row in snap.candidates]
        self.placed = [row[:] for row in snap.placed]
        self.clue_used = snap.clue_used[:]

    def _apply_place(self, r: int, c: int, v: int) -> None:
        bit_v = 1 << v
        self.placed[r][c] = v
        self.candidates[r][c] = bit_v
        for oc in range(self.n):
            if oc != c:
                self.candidates[r][oc] &= ~bit_v

    def _cascade_singles(self) -> list[tuple[int, int]]:
        """Auto-place cells with 1 candidate or items with 1 possible column."""
        newly_placed: list[tuple[int, int]] = []
        while True:
            changed = False
            # 1. Cell with single candidate
            for r in range(self.n):
                for c in range(self.n):
                    if self.placed[r][c] is None:
                        m = self.candidates[r][c]
                        if m and (m & (m - 1)) == 0:
                            v = m.bit_length() - 1
                            self._apply_place(r, c, v)
                            newly_placed.append((r, c))
                            changed = True
            # 2. Item with single remaining column in its row
            for r in range(self.n):
                for v in range(self.n):
                    bit_v = 1 << v
                    found_c = -1
                    cnt = 0
                    for c in range(self.n):
                        if self.candidates[r][c] & bit_v:
                            found_c = c
                            cnt += 1
                            if cnt > 1:
                                break
                    if cnt == 1 and self.placed[r][found_c] is None:
                        self._apply_place(r, found_c, v)
                        newly_placed.append((r, found_c))
                        changed = True
            if not changed:
                break
        return newly_placed

    def _check_win(self) -> bool:
        for r in range(self.n):
            for c in range(self.n):
                if self.placed[r][c] != self.puzzle.solution[r][c]:
                    return False
        self.won = True
        self.active_hint = None
        return True

    def update(self, dt: float) -> None:
        if not self.won:
            self.elapsed_sec += dt
        if self.active_hint is not None:
            self.active_hint.timer -= dt
            if self.active_hint.timer <= 0:
                self.active_hint = None
        if self.error_banner is not None:
            self.error_banner.timer -= dt
            if self.error_banner.timer <= 0:
                self.error_banner = None
        if self.recent_placed:
            self.recent_placed = [(r, c, tm - dt) for (r, c, tm) in self.recent_placed if tm - dt > 0]

    def assert_item(self, r: int, c: int, v: int) -> str:
        """Left-click on candidate v at (r, c). Returns 'placed', 'mistake', or 'noop'."""
        if self.won or self.placed[r][c] is not None:
            return "noop"
        if not (self.candidates[r][c] & (1 << v)):
            return "noop"

        if self.puzzle.solution[r][c] == v:
            self.undo_stack.append(self._snapshot())
            self.redo_stack.clear()
            self._apply_place(r, c, v)
            self.recent_placed.append((r, c, 0.45))
            if self.auto_place:
                for (nr, nc) in self._cascade_singles():
                    self.recent_placed.append((nr, nc, 0.45))
            self.active_hint = None
            self.error_banner = None
            self._check_win()
            return "placed"

        # Mistake
        self.mistakes += 1
        if self.relaxed:
            msg = t("err_wrong_assert_relaxed", self.lang)
        else:
            self.penalty_sec += MISTAKE_PENALTY_SEC
            msg = t("err_wrong_assert", self.lang, sec=MISTAKE_PENALTY_SEC)
        self.error_banner = ErrorBanner(msg, r, c)
        return "mistake"

    def eliminate_item(self, r: int, c: int, v: int) -> str:
        """Right-click on candidate v at (r, c). Returns 'eliminated', 'mistake', or 'noop'."""
        if self.won or self.placed[r][c] is not None:
            return "noop"
        if not (self.candidates[r][c] & (1 << v)):
            return "noop"

        if self.puzzle.solution[r][c] != v:
            self.undo_stack.append(self._snapshot())
            self.redo_stack.clear()
            self.candidates[r][c] &= ~(1 << v)
            if self.auto_place:
                for (nr, nc) in self._cascade_singles():
                    self.recent_placed.append((nr, nc, 0.45))
            self.active_hint = None
            self.error_banner = None
            self._check_win()
            return "eliminated"

        # Mistake: trying to eliminate the true item
        self.mistakes += 1
        if self.relaxed:
            msg = t("err_wrong_elim_relaxed", self.lang)
        else:
            self.penalty_sec += MISTAKE_PENALTY_SEC
            msg = t("err_wrong_elim", self.lang, sec=MISTAKE_PENALTY_SEC)
        self.error_banner = ErrorBanner(msg, r, c)
        return "mistake"

    def toggle_clue_used(self, clue_idx: int) -> None:
        if 0 <= clue_idx < len(self.clue_used):
            self.undo_stack.append(self._snapshot())
            self.redo_stack.clear()
            self.clue_used[clue_idx] = not self.clue_used[clue_idx]

    def can_undo(self) -> bool:
        return bool(self.undo_stack) and not self.won

    def can_redo(self) -> bool:
        return bool(self.redo_stack) and not self.won

    def undo(self) -> bool:
        if not self.can_undo():
            return False
        self.redo_stack.append(self._snapshot())
        self._restore(self.undo_stack.pop())
        self.active_hint = None
        return True

    def redo(self) -> bool:
        if not self.can_redo():
            return False
        self.undo_stack.append(self._snapshot())
        self._restore(self.redo_stack.pop())
        self.active_hint = None
        self._check_win()
        return True

    def request_hint(self) -> ActiveHint | None:
        """Compute next deductive hint, apply hint penalty (unless relaxed), and activate highlight."""
        if self.won:
            return None
        h = next_hint(self.n, self.candidates, self.placed, self.puzzle.clues)
        if h is None:
            return None
        self.hints_used += 1
        if not self.relaxed:
            self.penalty_sec += HINT_PENALTY_SEC

        name = item_name(h.row, h.item, self.lang)
        col1 = h.col + 1
        key_map = {
            "cell_single": "hint_place_single",
            "item_single": "hint_item_single",
            "clue_elim": "hint_clue_elim",
            "clue_place": "hint_clue_place",
        }
        msg = t(key_map[h.reason], self.lang, item=name, col=col1)
        self.active_hint = ActiveHint(hint=h, message=msg, timer=10.0)
        self.error_banner = None
        return self.active_hint
