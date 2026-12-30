"""Pure deductive solver, hint engine, and uniqueness verifier for Tuxo Detektív."""
from __future__ import annotations

from dataclasses import dataclass
from .clues import (
    ADJACENT,
    BETWEEN,
    DIFF_COL,
    LEFT_OF,
    NEXT_NOT,
    NOT_ADJACENT,
    NOT_BETWEEN,
    SAME_COL,
    SAME_COL_3,
    Clue,
    holds_cols,
)


@dataclass
class SolveResult:
    solved: bool
    contradiction: bool
    rounds: int
    clue_steps: int
    single_steps: int
    assignment: list[list[int]] | None  # assignment[row][col] = item_idx


@dataclass
class Hint:
    action: str  # "place" or "eliminate"
    row: int
    col: int
    item: int
    clue_index: int | None
    reason: str  # "cell_single", "item_single", "clue_elim", "clue_place"


def _bit_positions(mask: int) -> list[int]:
    out: list[int] = []
    while mask:
        lsb = mask & -mask
        out.append(lsb.bit_length() - 1)
        mask ^= lsb
    return out


def _single_bit_index(mask: int) -> int:
    if mask and (mask & (mask - 1)) == 0:
        return mask.bit_length() - 1
    return -1


def propagate_clue(clue: Clue, item_cols: list[list[int]], full_mask: int) -> tuple[bool, list[tuple[int, int, int]]]:
    """Arc-consistency propagation for one clue.

    Returns (changed, eliminations) where each elimination is (row, col, item).
    """
    kind = clue.kind
    items = clue.items
    elims: list[tuple[int, int, int]] = []

    if len(items) == 2:
        (r0, v0), (r1, v1) = items
        m0 = item_cols[r0][v0]
        m1 = item_cols[r1][v1]
        if m0 == 0 or m1 == 0:
            return False, elims

        same_row = r0 == r1

        if kind == SAME_COL:
            if same_row:
                new0 = 0
                new1 = 0
            else:
                inter = m0 & m1
                new0 = inter
                new1 = inter
        elif kind == DIFF_COL:
            b1 = _single_bit_index(m1)
            new0 = m0 & ~(1 << b1) if b1 >= 0 else m0
            b0 = _single_bit_index(m0)
            new1 = m1 & ~(1 << b0) if b0 >= 0 else m1
        elif kind == ADJACENT:
            new0 = m0 & (((m1 << 1) | (m1 >> 1)) & full_mask)
            new1 = m1 & (((m0 << 1) | (m0 >> 1)) & full_mask)
        elif kind == LEFT_OF:
            max1 = m1.bit_length() - 1
            min0 = (m0 & -m0).bit_length() - 1
            new0 = m0 & ((1 << max1) - 1)
            new1 = m1 & (~((1 << (min0 + 1)) - 1) & full_mask)
        elif kind == NOT_ADJACENT:
            new0 = 0
            for c0 in _bit_positions(m0):
                forbid = ((1 << (c0 + 1)) | (1 << (c0 - 1) if c0 > 0 else 0)) & full_mask
                if same_row:
                    forbid |= 1 << c0
                if m1 & ~forbid:
                    new0 |= 1 << c0
            new1 = 0
            for c1 in _bit_positions(m1):
                forbid = ((1 << (c1 + 1)) | (1 << (c1 - 1) if c1 > 0 else 0)) & full_mask
                if same_row:
                    forbid |= 1 << c1
                if m0 & ~forbid:
                    new1 |= 1 << c1
        else:
            raise ValueError(f"Unexpected 2-item clue kind: {kind}")

        rem0 = m0 & ~new0
        rem1 = m1 & ~new1
        if rem0:
            item_cols[r0][v0] = new0
            for c in _bit_positions(rem0):
                elims.append((r0, c, v0))
        if rem1:
            item_cols[r1][v1] = new1
            for c in _bit_positions(rem1):
                elims.append((r1, c, v1))
        return bool(elims), elims

    # 3-item clues
    (r0, v0), (r1, v1), (r2, v2) = items
    m0 = item_cols[r0][v0]
    m1 = item_cols[r1][v1]
    m2 = item_cols[r2][v2]
    if m0 == 0 or m1 == 0 or m2 == 0:
        return False, elims

    if kind == SAME_COL_3:
        if r0 == r1 or r1 == r2 or r0 == r2:
            new0 = new1 = new2 = 0
        else:
            inter = m0 & m1 & m2
            new0 = new1 = new2 = inter
    else:
        same01 = r0 == r1
        same02 = r0 == r2
        same12 = r1 == r2
        c0s = _bit_positions(m0)
        c1s = _bit_positions(m1)
        c2s = _bit_positions(m2)
        new0 = 0
        new1 = 0
        new2 = 0

        if kind == BETWEEN:
            n_cols = full_mask.bit_length()
            for b in c1s:
                if b > 0 and (b + 1) < n_cols:
                    if (m0 & (1 << (b - 1))) and (m2 & (1 << (b + 1))):
                        new0 |= 1 << (b - 1)
                        new1 |= 1 << b
                        new2 |= 1 << (b + 1)
                    if (m0 & (1 << (b + 1))) and (m2 & (1 << (b - 1))):
                        new0 |= 1 << (b + 1)
                        new1 |= 1 << b
                        new2 |= 1 << (b - 1)
        else:
            for c0 in c0s:
                for c1 in c1s:
                    if same01 and c0 == c1:
                        continue
                    if kind == NEXT_NOT and abs(c0 - c1) != 1:
                        continue
                    for c2 in c2s:
                        if (same02 and c0 == c2) or (same12 and c1 == c2):
                            continue
                        if holds_cols(kind, (c0, c1, c2)):
                            new0 |= 1 << c0
                            new1 |= 1 << c1
                            new2 |= 1 << c2

    for (r, v, old_m, new_m) in ((r0, v0, m0, new0), (r1, v1, m1, new1), (r2, v2, m2, new2)):
        rem = old_m & ~new_m
        if rem:
            item_cols[r][v] = new_m
            for c in _bit_positions(rem):
                elims.append((r, c, v))
    return bool(elims), elims


def solve_deductive(
    n: int,
    clues: list[Clue],
    reveals: list[tuple[int, int, int]],
) -> SolveResult:
    """Solve purely by deductive propagation (no guessing / backtracking)."""
    full_mask = (1 << n) - 1
    item_cols = [[full_mask] * n for _ in range(n)]

    for r, c, v in reveals:
        item_cols[r][v] &= 1 << c
        for ov in range(n):
            if ov != v:
                item_cols[r][ov] &= ~(1 << c)

    rounds = 0
    clue_steps = 0
    single_steps = 0

    while True:
        rounds += 1
        changed = False

        for r in range(n):
            for v in range(n):
                m = item_cols[r][v]
                if m == 0:
                    return SolveResult(False, True, rounds, clue_steps, single_steps, None)
                c = _single_bit_index(m)
                if c >= 0:
                    bit_c = 1 << c
                    for ov in range(n):
                        if ov != v and (item_cols[r][ov] & bit_c):
                            item_cols[r][ov] &= ~bit_c
                            single_steps += 1
                            changed = True

            for c in range(n):
                bit_c = 1 << c
                found_v = -1
                count = 0
                for v in range(n):
                    if item_cols[r][v] & bit_c:
                        found_v = v
                        count += 1
                        if count > 1:
                            break
                if count == 0:
                    return SolveResult(False, True, rounds, clue_steps, single_steps, None)
                if count == 1 and item_cols[r][found_v] != bit_c:
                    item_cols[r][found_v] = bit_c
                    single_steps += 1
                    changed = True

        for clue in clues:
            c_changed, elims = propagate_clue(clue, item_cols, full_mask)
            if c_changed:
                clue_steps += len(elims)
                changed = True
                for r, v in clue.items:
                    if item_cols[r][v] == 0:
                        return SolveResult(False, True, rounds, clue_steps, single_steps, None)

        if not changed:
            break

    assignment = [[-1] * n for _ in range(n)]
    item_pos = [[-1] * n for _ in range(n)]
    for r in range(n):
        for v in range(n):
            c = _single_bit_index(item_cols[r][v])
            if c < 0:
                return SolveResult(False, False, rounds, clue_steps, single_steps, None)
            if assignment[r][c] != -1:
                return SolveResult(False, True, rounds, clue_steps, single_steps, None)
            assignment[r][c] = v
            item_pos[r][v] = c

    for clue in clues:
        cols = tuple(item_pos[r][v] for (r, v) in clue.items)
        if not holds_cols(clue.kind, cols):
            return SolveResult(False, True, rounds, clue_steps, single_steps, None)

    return SolveResult(True, False, rounds, clue_steps, single_steps, assignment)


def next_hint(
    n: int,
    cell_candidates: list[list[int]],
    placed: list[list[int | None]],
    clues: list[Clue],
) -> Hint | None:
    """Return the next deductive step the player can take from their current board."""
    full_mask = (1 << n) - 1
    item_cols = [[0] * n for _ in range(n)]
    for r in range(n):
        for c in range(n):
            cm = cell_candidates[r][c]
            for v in _bit_positions(cm):
                item_cols[r][v] |= 1 << c

    for r in range(n):
        for c in range(n):
            if placed[r][c] is None:
                v = _single_bit_index(cell_candidates[r][c])
                if v >= 0:
                    return Hint("place", r, c, v, None, "cell_single")

    for r in range(n):
        for v in range(n):
            c = _single_bit_index(item_cols[r][v])
            if c >= 0 and placed[r][c] is None:
                return Hint("place", r, c, v, None, "item_single")

    for idx, clue in enumerate(clues):
        work = [row[:] for row in item_cols]
        changed, elims = propagate_clue(clue, work, full_mask)
        if changed and elims:
            for (er, ec, ev) in elims:
                rem_c = _single_bit_index(work[er][ev])
                if rem_c >= 0 and placed[er][rem_c] is None:
                    return Hint("place", er, rem_c, ev, idx, "clue_place")
            er, ec, ev = elims[0]
            return Hint("eliminate", er, ec, ev, idx, "clue_elim")

    return None


def count_solutions(
    n: int,
    clues: list[Clue],
    reveals: list[tuple[int, int, int]],
    limit: int = 2,
) -> int:
    """Count total valid solutions (up to limit) via backtracking + propagation."""
    full_mask = (1 << n) - 1
    item_cols = [[full_mask] * n for _ in range(n)]
    for r, c, v in reveals:
        item_cols[r][v] &= 1 << c
        for ov in range(n):
            if ov != v:
                item_cols[r][ov] &= ~(1 << c)

    found = 0

    def propagate_state(state: list[list[int]]) -> bool:
        while True:
            changed = False
            for r in range(n):
                for v in range(n):
                    m = state[r][v]
                    if m == 0:
                        return False
                    c = _single_bit_index(m)
                    if c >= 0:
                        bit_c = 1 << c
                        for ov in range(n):
                            if ov != v and (state[r][ov] & bit_c):
                                state[r][ov] &= ~bit_c
                                changed = True
                for c in range(n):
                    bit_c = 1 << c
                    found_v = -1
                    cnt = 0
                    for v in range(n):
                        if state[r][v] & bit_c:
                            found_v = v
                            cnt += 1
                            if cnt > 1:
                                break
                    if cnt == 0:
                        return False
                    if cnt == 1 and state[r][found_v] != bit_c:
                        state[r][found_v] = bit_c
                        changed = True
            for clue in clues:
                c_ch, _ = propagate_clue(clue, state, full_mask)
                if c_ch:
                    changed = True
                    for r, v in clue.items:
                        if state[r][v] == 0:
                            return False
            if not changed:
                return True

    def backtrack(state: list[list[int]]) -> None:
        nonlocal found
        if found >= limit:
            return
        if not propagate_state(state):
            return
        best = None
        best_cnt = n + 1
        for r in range(n):
            for v in range(n):
                m = state[r][v]
                cnt = m.bit_count()
                if 1 < cnt < best_cnt:
                    best_cnt = cnt
                    best = (r, v)
        if best is None:
            pos = [[_single_bit_index(state[r][v]) for v in range(n)] for r in range(n)]
            for clue in clues:
                if not holds_cols(clue.kind, tuple(pos[r][v] for (r, v) in clue.items)):
                    return
            found += 1
            return
        br, bv = best
        for c in _bit_positions(state[br][bv]):
            nxt = [row[:] for row in state]
            nxt[br][bv] = 1 << c
            backtrack(nxt)
            if found >= limit:
                return

    backtrack(item_cols)
    return found
