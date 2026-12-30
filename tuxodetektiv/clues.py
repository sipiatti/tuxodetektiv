"""Clue types and exact semantics for Tuxo Detektív."""
from __future__ import annotations

from dataclasses import dataclass

# Horizontal clue kinds
ADJACENT = "ADJACENT"          # |col(A) - col(B)| == 1
LEFT_OF = "LEFT_OF"            # col(A) < col(B)
NEXT_NOT = "NEXT_NOT"          # |col(A) - col(B)| == 1 and |col(A) - col(C)| != 1
BETWEEN = "BETWEEN"            # B immediately between A and C in either order
NOT_ADJACENT = "NOT_ADJACENT"  # |col(A) - col(B)| != 1
NOT_BETWEEN = "NOT_BETWEEN"    # not BETWEEN(A, B, C)

# Vertical clue kinds
SAME_COL = "SAME_COL"          # col(A) == col(B)
DIFF_COL = "DIFF_COL"          # col(A) != col(B)
SAME_COL_3 = "SAME_COL_3"      # col(A) == col(B) == col(C)

HORIZONTAL_KINDS = (ADJACENT, LEFT_OF, NEXT_NOT, BETWEEN, NOT_ADJACENT, NOT_BETWEEN)
VERTICAL_KINDS = (SAME_COL, DIFF_COL, SAME_COL_3)
ALL_CLUE_KINDS = HORIZONTAL_KINDS + VERTICAL_KINDS

ItemRef = tuple[int, int]  # (row, item_index)


@dataclass(frozen=True)
class Clue:
    kind: str
    items: tuple[ItemRef, ...]

    @property
    def is_horizontal(self) -> bool:
        return self.kind in HORIZONTAL_KINDS

    @property
    def is_vertical(self) -> bool:
        return self.kind in VERTICAL_KINDS


def holds_cols(kind: str, cols: tuple[int, ...]) -> bool:
    """Return True if column positions satisfy the clue kind."""
    if kind == ADJACENT:
        return abs(cols[0] - cols[1]) == 1
    if kind == LEFT_OF:
        return cols[0] < cols[1]
    if kind == NEXT_NOT:
        return abs(cols[0] - cols[1]) == 1 and abs(cols[0] - cols[2]) != 1
    if kind == BETWEEN:
        a, b, c = cols
        return (a + 1 == b and b + 1 == c) or (c + 1 == b and b + 1 == a)
    if kind == NOT_ADJACENT:
        return abs(cols[0] - cols[1]) != 1
    if kind == NOT_BETWEEN:
        a, b, c = cols
        return not ((a + 1 == b and b + 1 == c) or (c + 1 == b and b + 1 == a))
    if kind == SAME_COL:
        return cols[0] == cols[1]
    if kind == DIFF_COL:
        return cols[0] != cols[1]
    if kind == SAME_COL_3:
        return cols[0] == cols[1] == cols[2]
    raise ValueError(f"Unknown clue kind: {kind}")


def clue_holds_solution(clue: Clue, item_col: list[list[int]]) -> bool:
    """Check whether a clue holds for a complete solution (item_col[row][item] = col)."""
    cols = tuple(item_col[r][v] for (r, v) in clue.items)
    return holds_cols(clue.kind, cols)
