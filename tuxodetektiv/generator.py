"""Fast seeded puzzle generator for Tuxo Detektív."""
from __future__ import annotations

import datetime
import random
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
)
from .solver import solve_deductive


@dataclass(frozen=True)
class DifficultyConfig:
    id: str
    grid_size: int
    reveals: int
    max_horiz: int
    max_vert: int
    min_rounds: int
    clue_weights: dict[str, float]
    prune_order_prefer_easy: bool


DIFFICULTIES: dict[str, DifficultyConfig] = {
    "easy": DifficultyConfig(
        id="easy",
        grid_size=4,
        reveals=3,
        max_horiz=10,
        max_vert=6,
        min_rounds=2,
        clue_weights={
            SAME_COL: 3.0,
            ADJACENT: 3.0,
            LEFT_OF: 2.5,
            BETWEEN: 2.2,
            DIFF_COL: 1.8,
            SAME_COL_3: 1.2,
            NEXT_NOT: 0.8,
            NOT_ADJACENT: 0.6,
            NOT_BETWEEN: 0.2,
        },
        prune_order_prefer_easy=False,
    ),
    "medium": DifficultyConfig(
        id="medium",
        grid_size=6,
        reveals=4,
        max_horiz=18,
        max_vert=10,
        min_rounds=4,
        clue_weights={
            SAME_COL: 2.2,
            ADJACENT: 2.4,
            LEFT_OF: 2.5,
            BETWEEN: 2.5,
            NEXT_NOT: 2.0,
            DIFF_COL: 2.0,
            NOT_ADJACENT: 1.6,
            SAME_COL_3: 1.6,
            NOT_BETWEEN: 1.0,
        },
        prune_order_prefer_easy=False,
    ),
    "hard": DifficultyConfig(
        id="hard",
        grid_size=6,
        reveals=2,
        max_horiz=18,
        max_vert=10,
        min_rounds=6,
        clue_weights={
            LEFT_OF: 2.8,
            NEXT_NOT: 2.6,
            BETWEEN: 2.5,
            NOT_ADJACENT: 2.2,
            DIFF_COL: 2.2,
            NOT_BETWEEN: 1.8,
            ADJACENT: 1.6,
            SAME_COL_3: 1.2,
            SAME_COL: 1.0,
        },
        prune_order_prefer_easy=True,
    ),
}

_EASY_KINDS = {SAME_COL, SAME_COL_3, ADJACENT, BETWEEN}


@dataclass
class Puzzle:
    seed: int
    difficulty: str
    grid_size: int
    solution: list[list[int]]            # solution[row][col] = item_index
    reveals: list[tuple[int, int, int]]  # (row, col, item_index)
    clues: list[Clue]
    solver_rounds: int
    solver_clue_steps: int
    is_daily: bool = False
    daily_date: str | None = None

    @property
    def horizontal_clues(self) -> list[tuple[int, Clue]]:
        return [(i, c) for i, c in enumerate(self.clues) if c.is_horizontal]

    @property
    def vertical_clues(self) -> list[tuple[int, Clue]]:
        return [(i, c) for i, c in enumerate(self.clues) if c.is_vertical]


def daily_seed_for_date(day: datetime.date | None = None) -> tuple[int, str]:
    d = day or datetime.date.today()
    iso = d.isoformat()
    seed = int(d.strftime("%Y%m%d"))
    return seed, iso


def _build_candidate_pool(
    n: int,
    solution: list[list[int]],
    rng: random.Random,
    weights: dict[str, float],
    pool_size: int,
) -> list[Clue]:
    """Sample a diverse pool of true clues for solution according to clue weights."""
    kinds = list(weights.keys())
    w_vals = [weights[k] for k in kinds]
    seen: set[Clue] = set()
    pool: list[Clue] = []

    def rand_item_at_col(col: int, exclude_rows: set[int] | None = None) -> tuple[int, int]:
        rows = [r for r in range(n) if not exclude_rows or r not in exclude_rows]
        r = rng.choice(rows)
        return (r, solution[r][col])

    attempts = 0
    max_attempts = pool_size * 8
    while len(pool) < pool_size and attempts < max_attempts:
        attempts += 1
        kind = rng.choices(kinds, weights=w_vals, k=1)[0]
        clue: Clue | None = None

        if kind == SAME_COL:
            col = rng.randrange(n)
            r0, r1 = rng.sample(range(n), 2)
            a, b = (r0, solution[r0][col]), (r1, solution[r1][col])
            if a > b:
                a, b = b, a
            clue = Clue(SAME_COL, (a, b))

        elif kind == SAME_COL_3:
            if n >= 3:
                col = rng.randrange(n)
                rs = sorted(rng.sample(range(n), 3))
                clue = Clue(SAME_COL_3, tuple((r, solution[r][col]) for r in rs))

        elif kind == DIFF_COL:
            c0, c1 = rng.sample(range(n), 2)
            r0, r1 = rng.sample(range(n), 2)
            a, b = (r0, solution[r0][c0]), (r1, solution[r1][c1])
            if a > b:
                a, b = b, a
            clue = Clue(DIFF_COL, (a, b))

        elif kind == ADJACENT:
            c0 = rng.randrange(n - 1)
            c1 = c0 + 1
            if rng.random() < 0.5:
                c0, c1 = c1, c0
            a = rand_item_at_col(c0)
            b = rand_item_at_col(c1)
            if a > b:
                a, b = b, a
            clue = Clue(ADJACENT, (a, b))

        elif kind == LEFT_OF:
            c0, c1 = sorted(rng.sample(range(n), 2))
            a = rand_item_at_col(c0)
            b = rand_item_at_col(c1)
            clue = Clue(LEFT_OF, (a, b))

        elif kind == NOT_ADJACENT:
            c0 = rng.randrange(n)
            valid_c1 = [c for c in range(n) if abs(c - c0) != 1]
            if not valid_c1:
                continue
            c1 = rng.choice(valid_c1)
            a = rand_item_at_col(c0)
            ex = {a[0]} if c0 == c1 else None
            b = rand_item_at_col(c1, ex)
            if a > b:
                a, b = b, a
            clue = Clue(NOT_ADJACENT, (a, b))

        elif kind == BETWEEN:
            b_col = rng.randrange(1, n - 1)
            left_c, right_c = b_col - 1, b_col + 1
            if rng.random() < 0.5:
                left_c, right_c = right_c, left_c
            a = rand_item_at_col(left_c)
            b = rand_item_at_col(b_col)
            c = rand_item_at_col(right_c)
            if a > c:
                a, c = c, a
            clue = Clue(BETWEEN, (a, b, c))

        elif kind == NEXT_NOT:
            c_a = rng.randrange(n)
            adj = [c for c in (c_a - 1, c_a + 1) if 0 <= c < n]
            non_adj = [c for c in range(n) if abs(c - c_a) != 1]
            if not adj or not non_adj:
                continue
            c_b = rng.choice(adj)
            c_c = rng.choice(non_adj)
            a = rand_item_at_col(c_a)
            b = rand_item_at_col(c_b)
            ex = {a[0]} if c_c == c_a else None
            c = rand_item_at_col(c_c, ex)
            if b == c:
                continue
            clue = Clue(NEXT_NOT, (a, b, c))

        elif kind == NOT_BETWEEN:
            c_a = rng.randrange(n)
            c_b = rng.randrange(n)
            c_c = rng.randrange(n)
            if (c_a + 1 == c_b and c_b + 1 == c_c) or (c_c + 1 == c_b and c_b + 1 == c_a):
                continue
            if not (abs(c_a - c_c) == 2 or abs(c_a - c_b) == 1 or abs(c_b - c_c) == 1):
                continue
            a = rand_item_at_col(c_a)
            b = rand_item_at_col(c_b, {a[0]} if c_b == c_a else None)
            ex_c = set()
            if c_c == c_a:
                ex_c.add(a[0])
            if c_c == c_b:
                ex_c.add(b[0])
            if len(ex_c) >= n:
                continue
            c = rand_item_at_col(c_c, ex_c)
            if a > c:
                a, c = c, a
            clue = Clue(NOT_BETWEEN, (a, b, c))

        if clue is not None and clue not in seen:
            seen.add(clue)
            pool.append(clue)

    return pool


def _generate_one(
    seed: int,
    sub_seed: int,
    cfg: DifficultyConfig,
    is_daily: bool = False,
    daily_date: str | None = None,
) -> Puzzle | None:
    rng = random.Random(sub_seed)
    n = cfg.grid_size

    solution: list[list[int]] = []
    for _ in range(n):
        row = list(range(n))
        rng.shuffle(row)
        solution.append(row)

    rows = list(range(n))
    cols = list(range(n))
    rng.shuffle(rows)
    rng.shuffle(cols)
    reveals: list[tuple[int, int, int]] = []
    for i in range(cfg.reveals):
        r = rows[i % n]
        c = cols[i % n]
        reveals.append((r, c, solution[r][c]))

    pool_size = 70 if n == 4 else 160
    pool = _build_candidate_pool(n, solution, rng, cfg.clue_weights, pool_size)

    active: list[Clue] = []
    solved = False
    batch = 3 if n == 4 else 6
    for i in range(0, len(pool), batch):
        active.extend(pool[i : i + batch])
        res = solve_deductive(n, active, reveals)
        if res.solved:
            solved = True
            break

    if not solved:
        return None

    indices = list(range(len(active)))
    rng.shuffle(indices)
    if cfg.prune_order_prefer_easy:
        indices.sort(key=lambda idx: 0 if active[idx].kind in _EASY_KINDS else 1)

    kept = [True] * len(active)
    for idx in indices:
        kept[idx] = False
        trial = [active[j] for j in range(len(active)) if kept[j]]
        if not solve_deductive(n, trial, reveals).solved:
            kept[idx] = True

    final_clues = [active[j] for j in range(len(active)) if kept[j]]
    h_clues = [c for c in final_clues if c.is_horizontal]
    v_clues = [c for c in final_clues if c.is_vertical]

    if len(h_clues) > cfg.max_horiz or len(v_clues) > cfg.max_vert:
        return None

    rng.shuffle(h_clues)
    rng.shuffle(v_clues)
    ordered = h_clues + v_clues

    final_res = solve_deductive(n, ordered, reveals)
    if not final_res.solved or final_res.assignment != solution:
        return None

    return Puzzle(
        seed=seed,
        difficulty=cfg.id,
        grid_size=n,
        solution=solution,
        reveals=reveals,
        clues=ordered,
        solver_rounds=final_res.rounds,
        solver_clue_steps=final_res.clue_steps,
        is_daily=is_daily,
        daily_date=daily_date,
    )


def generate_puzzle(
    difficulty: str = "medium",
    seed: int | None = None,
    is_daily: bool = False,
    daily_date: str | None = None,
) -> Puzzle:
    """Generate a uniquely, deductively solvable puzzle for the given difficulty and seed."""
    cfg = DIFFICULTIES[difficulty]
    if seed is None:
        seed = random.SystemRandom().randint(1000, 999999)

    best: Puzzle | None = None
    best_score = -1

    diff_salt = {"easy": 101, "medium": 202, "hard": 303}[difficulty]
    max_tries = 12 if difficulty == "hard" else 8

    for attempt in range(max_tries):
        sub_seed = (seed * 1000003 + diff_salt * 9176 + attempt * 7919) & 0xFFFFFFFF
        p = _generate_one(seed, sub_seed, cfg, is_daily=is_daily, daily_date=daily_date)
        if p is None:
            continue
        score = p.solver_rounds * 10 + p.solver_clue_steps
        if p.solver_rounds >= cfg.min_rounds:
            return p
        if score > best_score:
            best_score = score
            best = p

    if best is not None:
        return best

    for attempt in range(max_tries, max_tries + 30):
        sub_seed = (seed * 1000003 + diff_salt * 9176 + attempt * 7919) & 0xFFFFFFFF
        p = _generate_one(seed, sub_seed, cfg, is_daily=is_daily, daily_date=daily_date)
        if p is not None:
            return p

    raise RuntimeError(f"Failed to generate puzzle for difficulty={difficulty}, seed={seed}")
