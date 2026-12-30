"""Main pygame application and CLI entry point for Tuxo Detektív."""
from __future__ import annotations

import argparse
import os
import sys
import pygame

from . import theme
from .audio import AudioManager
from .engine import GameSession
from .generator import daily_seed_for_date, generate_puzzle
from .i18n import t
from .progress import Progress, load_progress, save_progress
from .renderer import UIRenderer


class TuxoDetektivApp:
    """Main application controller."""

    def __init__(self, lang_override: str | None = None, mute: bool = False) -> None:
        pygame.init()
        self.progress: Progress = load_progress()
        if lang_override in ("hu", "en"):
            self.progress.lang = lang_override
        if mute:
            self.progress.music_enabled = False
            self.progress.sfx_enabled = False

        self.screen = pygame.display.set_mode((theme.WIDTH, theme.HEIGHT), pygame.RESIZABLE)
        self._update_caption()
        self._load_window_icon()

        self.clock = pygame.time.Clock()
        self.audio = AudioManager(
            music_enabled=self.progress.music_enabled,
            sfx_enabled=self.progress.sfx_enabled,
            mute=mute,
        )
        self.audio.start_music()

        self.renderer = UIRenderer()
        self.running = True
        self.mode: str = "menu"  # "menu" | "game"
        self.overlay: str | None = None  # None | "help" | "settings" | "win" | "confirm_menu" | "confirm_quit"

        self.selected_diff: str = self.progress.last_difficulty
        self.seed_text: str = ""
        self.seed_focused: bool = False
        self.session: GameSession | None = None
        self._win_recorded: bool = False

    def _update_caption(self) -> None:
        pygame.display.set_caption(t("title", self.progress.lang))

    def _load_window_icon(self) -> None:
        icon_path = os.path.join(os.path.dirname(__file__), "..", "packaging", "tuxodetektiv.png")
        if os.path.exists(icon_path):
            try:
                pygame.display.set_icon(pygame.image.load(icon_path))
            except pygame.error:
                pass

    def start_game(
        self,
        difficulty: str | None = None,
        seed: int | None = None,
        is_daily: bool = False,
        daily_date: str | None = None,
    ) -> None:
        diff = difficulty or self.selected_diff
        self.selected_diff = diff
        self.progress.last_difficulty = diff
        save_progress(self.progress)

        puzzle = generate_puzzle(diff, seed=seed, is_daily=is_daily, daily_date=daily_date)
        self.session = GameSession(
            puzzle,
            auto_place=self.progress.auto_place,
            relaxed=self.progress.relaxed,
            lang=self.progress.lang,
        )
        self._win_recorded = False
        self.mode = "game"
        self.overlay = None
        self.seed_focused = False
        self.audio.play("ui_click")

    def start_daily(self) -> None:
        seed, iso = daily_seed_for_date()
        self.start_game(difficulty="medium", seed=seed, is_daily=True, daily_date=iso)

    def _toggle_lang(self) -> None:
        self.progress.lang = "en" if self.progress.lang == "hu" else "hu"
        if self.session is not None:
            self.session.lang = self.progress.lang
        save_progress(self.progress)
        self._update_caption()
        self.audio.play("ui_click")

    def _toggle_music(self) -> None:
        self.progress.music_enabled = self.audio.toggle_music()
        save_progress(self.progress)

    def _toggle_sfx(self) -> None:
        self.progress.sfx_enabled = self.audio.toggle_sfx()
        save_progress(self.progress)

    def _check_win_transition(self) -> None:
        if self.session is not None and self.session.won and not self._win_recorded:
            self._win_recorded = True
            is_best = self.progress.record_win(
                self.session.puzzle.difficulty,
                self.session.total_time,
                daily_date=self.session.puzzle.daily_date if self.session.puzzle.is_daily else None,
            )
            self.session.is_new_best = is_best
            save_progress(self.progress)
            self.overlay = "win"
            self.audio.play("win")

    def run(self) -> None:
        while self.running:
            dt = self.clock.tick(theme.FPS) / 1000.0
            self.step(dt)
            pygame.display.flip()
        pygame.quit()

    def step(self, dt: float) -> None:
        """Process events, update state, and render one frame (also used by smoke tests)."""
        self._handle_events()
        self._update(dt)
        self._render()

    def _handle_events(self) -> None:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                self.running = False
                return
            if ev.type == pygame.VIDEORESIZE:
                nw = max(theme.MIN_WIDTH, ev.w)
                nh = max(theme.MIN_HEIGHT, ev.h)
                self.screen = pygame.display.set_mode((nw, nh), pygame.RESIZABLE)
            elif ev.type == pygame.KEYDOWN:
                self._on_keydown(ev)
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button in (1, 3):
                self._on_click(ev.pos, ev.button)

    def _on_keydown(self, ev: pygame.event.Event) -> None:
        k = ev.key
        mods = ev.mod

        # Seed input capture when focused on menu
        if self.mode == "menu" and self.overlay is None and self.seed_focused:
            if k == pygame.K_RETURN:
                self._launch_seed_input()
                return
            if k == pygame.K_ESCAPE:
                self.seed_focused = False
                return
            if k == pygame.K_BACKSPACE:
                self.seed_text = self.seed_text[:-1]
                return
            if ev.unicode and ev.unicode.isdigit() and len(self.seed_text) < 9:
                self.seed_text += ev.unicode
                return

        # Global audio shortcuts
        if k == pygame.K_m:
            self._toggle_music()
            return
        if k == pygame.K_s and (mods & pygame.KMOD_SHIFT):
            self._toggle_sfx()
            return

        # Overlays
        if self.overlay == "help":
            if k in (pygame.K_ESCAPE, pygame.K_F1, pygame.K_RETURN, pygame.K_SPACE):
                self.overlay = None
                self.audio.play("ui_click")
            return
        if self.overlay == "settings":
            if k in (pygame.K_ESCAPE, pygame.K_RETURN):
                self.overlay = None
                self.audio.play("ui_click")
            return
        if self.overlay == "confirm_menu":
            if k in (pygame.K_ESCAPE, pygame.K_n):
                self.overlay = None
                self.audio.play("ui_click")
            elif k in (pygame.K_RETURN, pygame.K_y):
                self.overlay = None
                self.mode = "menu"
                self.session = None
                self.audio.play("ui_click")
            return
        if self.overlay == "confirm_quit":
            if k in (pygame.K_ESCAPE, pygame.K_n):
                self.overlay = None
                self.audio.play("ui_click")
            elif k in (pygame.K_RETURN, pygame.K_y):
                self.running = False
            return
        if self.overlay == "win":
            if k == pygame.K_ESCAPE:
                self.overlay = None
                self.mode = "menu"
                self.session = None
                self.audio.play("ui_click")
            elif k == pygame.K_RETURN and self.session is not None:
                self.start_game(self.session.puzzle.difficulty)
            return

        # F1 Help everywhere
        if k == pygame.K_F1:
            self.overlay = "help"
            self.audio.play("ui_click")
            return

        if self.mode == "menu":
            if k == pygame.K_ESCAPE:
                self.overlay = "confirm_quit"
                self.audio.play("ui_click")
            elif k == pygame.K_RETURN:
                self.start_game()
            return

        # Game mode shortcuts
        if self.mode == "game" and self.session is not None:
            if k == pygame.K_ESCAPE:
                self.overlay = "confirm_menu"
                self.audio.play("ui_click")
            elif k == pygame.K_h:
                if self.session.request_hint() is not None:
                    self.audio.play("hint")
            elif k == pygame.K_z:
                if self.session.undo():
                    self.audio.play("undo")
            elif k == pygame.K_y:
                if self.session.redo():
                    self.audio.play("undo")
                    self._check_win_transition()

    def _launch_seed_input(self) -> None:
        if self.seed_text.strip().isdigit():
            self.start_game(self.selected_diff, seed=int(self.seed_text.strip()))
        else:
            self.start_game(self.selected_diff)

    def _on_click(self, pos: tuple[int, int], button: int) -> None:
        hb = self.renderer.hitboxes

        # Overlay clicks
        if self.overlay == "help":
            if button == 1 and "overlay_close" in hb and hb["overlay_close"].collidepoint(pos):
                self.overlay = None
                self.audio.play("ui_click")
            return

        if self.overlay == "settings":
            if button != 1:
                return
            if "overlay_close" in hb and hb["overlay_close"].collidepoint(pos):
                self.overlay = None
                self.audio.play("ui_click")
            elif "set_lang" in hb and hb["set_lang"].collidepoint(pos):
                self._toggle_lang()
            elif "set_music" in hb and hb["set_music"].collidepoint(pos):
                self._toggle_music()
            elif "set_sfx" in hb and hb["set_sfx"].collidepoint(pos):
                self._toggle_sfx()
            elif "set_auto_place" in hb and hb["set_auto_place"].collidepoint(pos):
                self.progress.auto_place = not self.progress.auto_place
                if self.session is not None:
                    self.session.auto_place = self.progress.auto_place
                save_progress(self.progress)
                self.audio.play("ui_click")
            elif "set_relaxed" in hb and hb["set_relaxed"].collidepoint(pos):
                self.progress.relaxed = not self.progress.relaxed
                if self.session is not None:
                    self.session.relaxed = self.progress.relaxed
                save_progress(self.progress)
                self.audio.play("ui_click")
            return

        if self.overlay == "confirm_menu":
            if button != 1:
                return
            if "confirm_yes" in hb and hb["confirm_yes"].collidepoint(pos):
                self.overlay = None
                self.mode = "menu"
                self.session = None
                self.audio.play("ui_click")
            elif "confirm_no" in hb and hb["confirm_no"].collidepoint(pos):
                self.overlay = None
                self.audio.play("ui_click")
            return

        if self.overlay == "confirm_quit":
            if button != 1:
                return
            if "confirm_yes" in hb and hb["confirm_yes"].collidepoint(pos):
                self.running = False
            elif "confirm_no" in hb and hb["confirm_no"].collidepoint(pos):
                self.overlay = None
                self.audio.play("ui_click")
            return

        if self.overlay == "win" and self.session is not None:
            if button != 1:
                return
            if "win_new" in hb and hb["win_new"].collidepoint(pos):
                self.start_game(self.session.puzzle.difficulty)
            elif "win_replay" in hb and hb["win_replay"].collidepoint(pos):
                self.start_game(
                    self.session.puzzle.difficulty,
                    seed=self.session.puzzle.seed,
                    is_daily=self.session.puzzle.is_daily,
                    daily_date=self.session.puzzle.daily_date,
                )
            elif "win_menu" in hb and hb["win_menu"].collidepoint(pos):
                self.overlay = None
                self.mode = "menu"
                self.session = None
                self.audio.play("ui_click")
            return

        # Common top-bar buttons
        if button == 1:
            if "lang" in hb and hb["lang"].collidepoint(pos):
                self._toggle_lang()
                return
            if "music" in hb and hb["music"].collidepoint(pos):
                self._toggle_music()
                return
            if "sfx" in hb and hb["sfx"].collidepoint(pos):
                self._toggle_sfx()
                return

        if self.mode == "menu":
            if button != 1:
                return
            self.seed_focused = "seed_input" in hb and hb["seed_input"].collidepoint(pos)
            for diff in ("easy", "medium", "hard"):
                key = f"diff_{diff}"
                if key in hb and hb[key].collidepoint(pos):
                    self.selected_diff = diff
                    self.progress.last_difficulty = diff
                    save_progress(self.progress)
                    self.audio.play("ui_click")
                    return
            if "play" in hb and hb["play"].collidepoint(pos):
                self.start_game(self.selected_diff)
                return
            if "daily" in hb and hb["daily"].collidepoint(pos):
                self.start_daily()
                return
            if "seed_go" in hb and hb["seed_go"].collidepoint(pos):
                self._launch_seed_input()
                return
            if "help" in hb and hb["help"].collidepoint(pos):
                self.overlay = "help"
                self.audio.play("ui_click")
                return
            if "settings" in hb and hb["settings"].collidepoint(pos):
                self.overlay = "settings"
                self.audio.play("ui_click")
                return
            if "quit" in hb and hb["quit"].collidepoint(pos):
                self.overlay = "confirm_quit"
                self.audio.play("ui_click")
                return
            return

        # Game mode clicks
        if self.mode == "game" and self.session is not None:
            if button == 1:
                if "to_menu" in hb and hb["to_menu"].collidepoint(pos):
                    self.overlay = "confirm_menu"
                    self.audio.play("ui_click")
                    return
                if "undo" in hb and hb["undo"].collidepoint(pos):
                    if self.session.undo():
                        self.audio.play("undo")
                    return
                if "redo" in hb and hb["redo"].collidepoint(pos):
                    if self.session.redo():
                        self.audio.play("undo")
                        self._check_win_transition()
                    return
                if "hint" in hb and hb["hint"].collidepoint(pos):
                    if self.session.request_hint() is not None:
                        self.audio.play("hint")
                    return
                if "help" in hb and hb["help"].collidepoint(pos):
                    self.overlay = "help"
                    self.audio.play("ui_click")
                    return

                # Clue click -> toggle used/crossed out
                for rect, cidx in self.renderer.clue_hitboxes:
                    if rect.collidepoint(pos):
                        self.session.toggle_clue_used(cidx)
                        self.audio.play("clue_toggle")
                        return

            # Candidate mini-icon click (Left = assert, Right = eliminate)
            for rect, r, c, v in self.renderer.cand_hitboxes:
                if rect.collidepoint(pos):
                    if button == 1:
                        res = self.session.assert_item(r, c, v)
                        if res == "placed":
                            self.audio.play("assert_ok")
                            self._check_win_transition()
                        elif res == "mistake":
                            self.audio.play("error")
                    elif button == 3:
                        res = self.session.eliminate_item(r, c, v)
                        if res == "eliminated":
                            self.audio.play("eliminate")
                            self._check_win_transition()
                        elif res == "mistake":
                            self.audio.play("error")
                    return

    def _update(self, dt: float) -> None:
        self.renderer.update(dt)
        if self.mode == "game" and self.session is not None and self.overlay is None:
            self.session.update(dt)

    def _render(self) -> None:
        mouse_pos = pygame.mouse.get_pos()
        if self.mode == "menu":
            self.renderer.render_menu(
                self.screen,
                self.progress,
                self.selected_diff,
                self.seed_text,
                self.seed_focused,
                mouse_pos,
            )
        elif self.mode == "game" and self.session is not None:
            self.renderer.render_game(self.screen, self.session, self.progress, mouse_pos)

        if self.overlay == "help":
            self.renderer.render_help_overlay(self.screen, self.progress.lang, mouse_pos)
        elif self.overlay == "settings":
            self.renderer.render_settings_overlay(self.screen, self.progress, mouse_pos)
        elif self.overlay == "win" and self.session is not None:
            self.renderer.render_win_overlay(self.screen, self.session, self.progress.lang, mouse_pos)
        elif self.overlay == "confirm_menu":
            self.renderer.render_confirm_overlay(
                self.screen, "confirm_menu_title", "confirm_menu_body", self.progress.lang, mouse_pos
            )
        elif self.overlay == "confirm_quit":
            self.renderer.render_confirm_overlay(
                self.screen, "confirm_quit_title", "confirm_quit_body", self.progress.lang, mouse_pos
            )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Tuxo Detektív — Antarctic deductive logic puzzle")
    parser.add_argument("--lang", choices=("hu", "en"), default=None, help="UI language (hu or en)")
    parser.add_argument("--mute", action="store_true", help="Start with music and SFX muted")
    args = parser.parse_args(argv)
    app = TuxoDetektivApp(lang_override=args.lang, mute=args.mute)
    app.run()
    return 0
