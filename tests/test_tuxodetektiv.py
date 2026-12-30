"""Comprehensive unittest suite for Tuxo Detektív v0.1.0."""
from __future__ import annotations

import datetime
import os
import time
import unittest

from tuxodetektiv.clues import (
    ADJACENT,
    ALL_CLUE_KINDS,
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
from tuxodetektiv.engine import HINT_PENALTY_SEC, MISTAKE_PENALTY_SEC, GameSession
from tuxodetektiv.generator import DIFFICULTIES, daily_seed_for_date, generate_puzzle
from tuxodetektiv.i18n import TEXTS, describe_clue, t
from tuxodetektiv.items import CATEGORIES
from tuxodetektiv.solver import count_solutions, next_hint, propagate_clue, solve_deductive


class TestClueSemanticsAndPropagation(unittest.TestCase):
    def test_all_nine_clue_semantics(self) -> None:
        self.assertEqual(len(ALL_CLUE_KINDS), 9)
        self.assertTrue(holds_cols(ADJACENT, (2, 3)))
        self.assertFalse(holds_cols(ADJACENT, (2, 4)))
        self.assertTrue(holds_cols(LEFT_OF, (1, 4)))
        self.assertFalse(holds_cols(LEFT_OF, (3, 3)))
        self.assertTrue(holds_cols(NEXT_NOT, (2, 3, 5)))
        self.assertFalse(holds_cols(NEXT_NOT, (2, 3, 1)))
        self.assertTrue(holds_cols(BETWEEN, (1, 2, 3)))
        self.assertTrue(holds_cols(BETWEEN, (3, 2, 1)))
        self.assertFalse(holds_cols(BETWEEN, (0, 2, 4)))
        self.assertTrue(holds_cols(NOT_ADJACENT, (0, 2)))
        self.assertTrue(holds_cols(NOT_ADJACENT, (2, 2)))
        self.assertFalse(holds_cols(NOT_ADJACENT, (2, 3)))
        self.assertFalse(holds_cols(NOT_BETWEEN, (1, 2, 3)))
        self.assertTrue(holds_cols(NOT_BETWEEN, (0, 2, 3)))
        self.assertTrue(holds_cols(SAME_COL, (4, 4)))
        self.assertFalse(holds_cols(SAME_COL, (4, 3)))
        self.assertTrue(holds_cols(DIFF_COL, (0, 1)))
        self.assertFalse(holds_cols(DIFF_COL, (2, 2)))
        self.assertTrue(holds_cols(SAME_COL_3, (5, 5, 5)))
        self.assertFalse(holds_cols(SAME_COL_3, (5, 5, 4)))

    def test_propagation_each_clue_type(self) -> None:
        full = (1 << 6) - 1

        # ADJACENT: A fixed at col 0 => B must be col 1
        ic = [[full] * 6 for _ in range(6)]
        ic[0][0] = 1 << 0
        ch, _ = propagate_clue(Clue(ADJACENT, ((0, 0), (1, 0))), ic, full)
        self.assertTrue(ch)
        self.assertEqual(ic[1][0], 1 << 1)

        # LEFT_OF: A at {2,3,4}, B at {0,1,2,3} => A in {2}, B in {3}
        ic = [[full] * 6 for _ in range(6)]
        ic[0][0] = (1 << 2) | (1 << 3) | (1 << 4)
        ic[1][0] = (1 << 0) | (1 << 1) | (1 << 2) | (1 << 3)
        ch, _ = propagate_clue(Clue(LEFT_OF, ((0, 0), (1, 0))), ic, full)
        self.assertTrue(ch)
        self.assertEqual(ic[0][0], 1 << 2)
        self.assertEqual(ic[1][0], 1 << 3)

        # NEXT_NOT: A in {1,2}, B at {2}, C at {1} => A cannot be 2 (would be adj to C=1), so A=1? Wait: |1-2|=1 and |1-1|=0 != 1!
        ic = [[full] * 6 for _ in range(6)]
        ic[0][0] = (1 << 1) | (1 << 2)
        ic[1][0] = 1 << 2
        ic[2][0] = 1 << 1
        ch, _ = propagate_clue(Clue(NEXT_NOT, ((0, 0), (1, 0), (2, 0))), ic, full)
        self.assertTrue(ch)
        self.assertEqual(ic[0][0], 1 << 1)

        # BETWEEN: B cannot be at edges 0 or 5
        ic = [[full] * 6 for _ in range(6)]
        ch, _ = propagate_clue(Clue(BETWEEN, ((0, 0), (1, 0), (2, 0))), ic, full)
        self.assertTrue(ch)
        self.assertEqual(ic[1][0] & ((1 << 0) | (1 << 5)), 0)

        # NOT_ADJACENT: B fixed at 2 => A loses 1 and 3
        ic = [[full] * 6 for _ in range(6)]
        ic[1][0] = 1 << 2
        ch, _ = propagate_clue(Clue(NOT_ADJACENT, ((0, 0), (1, 0))), ic, full)
        self.assertTrue(ch)
        self.assertEqual(ic[0][0] & ((1 << 1) | (1 << 3)), 0)

        # NOT_BETWEEN: A at 1, C at 3 => B cannot be 2
        ic = [[full] * 6 for _ in range(6)]
        ic[0][0] = 1 << 1
        ic[2][0] = 1 << 3
        ch, _ = propagate_clue(Clue(NOT_BETWEEN, ((0, 0), (1, 0), (2, 0))), ic, full)
        self.assertTrue(ch)
        self.assertEqual(ic[1][0] & (1 << 2), 0)

        # SAME_COL
        ic = [[full] * 6 for _ in range(6)]
        ic[0][0] = (1 << 2) | (1 << 4)
        ic[1][0] = (1 << 4) | (1 << 5)
        ch, _ = propagate_clue(Clue(SAME_COL, ((0, 0), (1, 0))), ic, full)
        self.assertTrue(ch)
        self.assertEqual(ic[0][0], 1 << 4)
        self.assertEqual(ic[1][0], 1 << 4)

        # DIFF_COL
        ic = [[full] * 6 for _ in range(6)]
        ic[0][0] = 1 << 3
        ch, _ = propagate_clue(Clue(DIFF_COL, ((0, 0), (1, 0))), ic, full)
        self.assertTrue(ch)
        self.assertEqual(ic[1][0] & (1 << 3), 0)

        # SAME_COL_3
        ic = [[full] * 6 for _ in range(6)]
        ic[0][0] = (1 << 1) | (1 << 2)
        ic[1][0] = (1 << 2) | (1 << 3)
        ic[2][0] = (1 << 0) | (1 << 2)
        ch, _ = propagate_clue(Clue(SAME_COL_3, ((0, 0), (1, 0), (2, 0))), ic, full)
        self.assertTrue(ch)
        self.assertEqual(ic[0][0], 1 << 2)
        self.assertEqual(ic[1][0], 1 << 2)
        self.assertEqual(ic[2][0], 1 << 2)


class TestGeneratorAndSolver(unittest.TestCase):
    def test_unique_and_deductive_across_difficulties(self) -> None:
        for diff, count in (("easy", 12), ("medium", 10), ("hard", 8)):
            cfg = DIFFICULTIES[diff]
            t0 = time.perf_counter()
            for seed in range(2000, 2000 + count):
                p = generate_puzzle(diff, seed=seed)
                self.assertEqual(p.grid_size, cfg.grid_size)
                self.assertLessEqual(len(p.horizontal_clues), cfg.max_horiz)
                self.assertLessEqual(len(p.vertical_clues), cfg.max_vert)

                res = solve_deductive(p.grid_size, p.clues, p.reveals)
                self.assertTrue(res.solved, f"{diff} seed={seed} not deductively solved")
                self.assertEqual(res.assignment, p.solution)

                # Verify exact uniqueness via backtracking
                if seed < 2004:
                    self.assertEqual(
                        count_solutions(p.grid_size, p.clues, p.reveals, limit=2),
                        1,
                        f"{diff} seed={seed} not unique",
                    )
            avg_sec = (time.perf_counter() - t0) / count
            self.assertLess(avg_sec, 1.5, f"{diff} generation too slow: {avg_sec:.2f}s")

    def test_seed_reproducibility_and_daily(self) -> None:
        p1 = generate_puzzle("medium", seed=4242)
        p2 = generate_puzzle("medium", seed=4242)
        self.assertEqual(p1.solution, p2.solution)
        self.assertEqual(p1.clues, p2.clues)
        self.assertEqual(p1.reveals, p2.reveals)

        s1, d1 = daily_seed_for_date(datetime.date(2026, 12, 30))
        s2, d2 = daily_seed_for_date(datetime.date(2026, 12, 30))
        self.assertEqual((s1, d1), (s2, d2))
        self.assertEqual(s1, 20261230)


class TestHintsAndSession(unittest.TestCase):
    def test_hints_solve_entire_puzzle_truthfully(self) -> None:
        p = generate_puzzle("medium", seed=3005)
        sess = GameSession(p, auto_place=True, relaxed=False, lang="hu")
        steps = 0
        while not sess.won:
            h = next_hint(sess.n, sess.candidates, sess.placed, p.clues)
            self.assertIsNotNone(h, "Solver hint returned None on unsolved deductive puzzle")
            assert h is not None
            if h.action == "place":
                self.assertEqual(p.solution[h.row][h.col], h.item)
                res = sess.assert_item(h.row, h.col, h.item)
                self.assertEqual(res, "placed")
            else:
                self.assertNotEqual(p.solution[h.row][h.col], h.item)
                res = sess.eliminate_item(h.row, h.col, h.item)
                self.assertEqual(res, "eliminated")
            steps += 1
            self.assertLess(steps, 250)
        self.assertTrue(sess.won)

    def test_undo_redo_and_penalties(self) -> None:
        p = generate_puzzle("easy", seed=1234)
        sess = GameSession(p, auto_place=False, relaxed=False, lang="hu")
        # Find an unplaced cell
        target = next((r, c) for r in range(sess.n) for c in range(sess.n) if sess.placed[r][c] is None)
        tr, tc = target
        true_v = p.solution[tr][tc]
        wrong_v = (true_v + 1) % sess.n

        # Wrong assert -> penalty
        self.assertEqual(sess.assert_item(tr, tc, wrong_v), "mistake")
        self.assertEqual(sess.mistakes, 1)
        self.assertEqual(sess.penalty_sec, MISTAKE_PENALTY_SEC)

        # Correct eliminate + undo + redo
        self.assertEqual(sess.eliminate_item(tr, tc, wrong_v), "eliminated")
        self.assertFalse(sess.candidates[tr][tc] & (1 << wrong_v))
        self.assertTrue(sess.undo())
        self.assertTrue(sess.candidates[tr][tc] & (1 << wrong_v))
        self.assertTrue(sess.redo())
        self.assertFalse(sess.candidates[tr][tc] & (1 << wrong_v))

        # Hint penalty
        ah = sess.request_hint()
        self.assertIsNotNone(ah)
        self.assertEqual(sess.penalty_sec, MISTAKE_PENALTY_SEC + HINT_PENALTY_SEC)

        # Relaxed mode: no penalties on mistake or hint
        rel = GameSession(p, auto_place=True, relaxed=True, lang="en")
        self.assertEqual(rel.assert_item(tr, tc, wrong_v), "mistake")
        self.assertEqual(rel.penalty_sec, 0)
        rel.request_hint()
        self.assertEqual(rel.penalty_sec, 0)


class TestI18nAndItems(unittest.TestCase):
    def test_i18n_keys_complete(self) -> None:
        hu_keys = set(TEXTS["hu"].keys())
        en_keys = set(TEXTS["en"].keys())
        self.assertEqual(hu_keys, en_keys)
        for kind in ALL_CLUE_KINDS:
            self.assertIn(f"clue_{kind}", hu_keys)
            self.assertIn(f"help_{kind}", hu_keys)
            items = ((0, 0), (1, 1)) if kind in (ADJACENT, LEFT_OF, NOT_ADJACENT, SAME_COL, DIFF_COL) else ((0, 0), (1, 1), (2, 2))
            for lang in ("hu", "en"):
                desc = describe_clue(Clue(kind, items), lang)
                self.assertTrue(len(desc) > 10)

    def test_items_6x6(self) -> None:
        self.assertEqual(len(CATEGORIES), 6)
        for r, cat in enumerate(CATEGORIES):
            self.assertEqual(cat.row, r)
            self.assertEqual(len(cat.items), 6)


class TestHeadlessSmoke(unittest.TestCase):
    def test_app_smoke_flow(self) -> None:
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"
        import pygame
        from tuxodetektiv.app import TuxoDetektivApp

        app = TuxoDetektivApp(lang_override="hu", mute=True)
        try:
            # Menu frame
            app.step(0.016)
            self.assertEqual(app.mode, "menu")
            self.assertIn("play", app.renderer.hitboxes)

            # Start easy game with fixed seed
            app.start_game("easy", seed=5555)
            app.step(0.016)
            self.assertEqual(app.mode, "game")
            assert app.session is not None

            # Request hint
            ah = app.session.request_hint()
            self.assertIsNotNone(ah)
            app.step(0.016)

            # Make a valid elimination and undo it
            h = ah.hint
            if h.action == "place":
                app.session.assert_item(h.row, h.col, h.item)
            else:
                app.session.eliminate_item(h.row, h.col, h.item)
            self.assertTrue(app.session.can_undo())
            app.session.undo()
            app.step(0.016)

            # Solve completely -> win overlay
            for r in range(app.session.n):
                for c in range(app.session.n):
                    if app.session.placed[r][c] is None:
                        app.session.assert_item(r, c, app.session.puzzle.solution[r][c])
            app._check_win_transition()
            app.step(0.016)
            self.assertEqual(app.overlay, "win")
        finally:
            pygame.quit()


if __name__ == "__main__":
    unittest.main()
