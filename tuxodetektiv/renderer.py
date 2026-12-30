"""Pygame renderer and responsive layout engine for Tuxo Detektív."""
from __future__ import annotations

import math
import pygame

from . import theme
from .clues import (
    ADJACENT,
    BETWEEN,
    DIFF_COL,
    HORIZONTAL_KINDS,
    LEFT_OF,
    NEXT_NOT,
    NOT_ADJACENT,
    NOT_BETWEEN,
    SAME_COL,
    SAME_COL_3,
    VERTICAL_KINDS,
    Clue,
)
from .engine import GameSession
from .generator import DIFFICULTIES, daily_seed_for_date
from .i18n import describe_clue, format_time, t
from .items import category_name, item_name
from .progress import Progress
from .sprites import draw_detective_mascot, get_item_icon


def _draw_gradient_bg(surf: pygame.Surface) -> None:
    w, h = surf.get_size()
    # Fast vertical gradient via 1px wide strip scaled up
    strip = pygame.Surface((1, h))
    top, bot = theme.BG_TOP, theme.BG_BOTTOM
    for y in range(h):
        f = y / max(1, h - 1)
        c = (
            int(top[0] + (bot[0] - top[0]) * f),
            int(top[1] + (bot[1] - top[1]) * f),
            int(top[2] + (bot[2] - top[2]) * f),
        )
        strip.set_at((0, y), c)
    surf.blit(pygame.transform.scale(strip, (w, h)), (0, 0))


def _draw_button(
    surf: pygame.Surface,
    rect: pygame.Rect,
    label: str,
    palette: tuple[tuple[int, int, int], tuple[int, int, int]],
    font: pygame.font.Font,
    hovered: bool = False,
    disabled: bool = False,
    text_color: tuple[int, int, int] = theme.WHITE,
    radius: int = 12,
) -> None:
    fill, border = theme.BTN_GREY if disabled else palette
    if hovered and not disabled:
        fill = tuple(min(255, int(c + (255 - c) * 0.16)) for c in fill)
    shadow = rect.move(0, 3)
    pygame.draw.rect(surf, border, shadow, border_radius=radius)
    pygame.draw.rect(surf, fill, rect, border_radius=radius)
    pygame.draw.rect(surf, border, rect, 2, border_radius=radius)
    tc = theme.TEXT_SOFT if disabled else text_color
    txt = font.render(label, True, tc)
    surf.blit(txt, txt.get_rect(center=rect.center))


def _draw_card(
    surf: pygame.Surface,
    rect: pygame.Rect,
    bg: tuple[int, int, int] = theme.PANEL_BG,
    border: tuple[int, int, int] = theme.PANEL_BORDER,
    radius: int = 16,
    border_w: int = 2,
) -> None:
    sh = rect.move(0, 3)
    pygame.draw.rect(surf, theme.PANEL_SHADOW, sh, border_radius=radius)
    pygame.draw.rect(surf, bg, rect, border_radius=radius)
    pygame.draw.rect(surf, border, rect, border_w, border_radius=radius)


def draw_audio_buttons(
    surf: pygame.Surface,
    music_rect: pygame.Rect,
    sfx_rect: pygame.Rect,
    lang_rect: pygame.Rect,
    music_on: bool,
    sfx_on: bool,
    lang: str,
    mouse_pos: tuple[int, int],
) -> None:
    """Draw clickable Language, Music (M), and SFX (Shift+S) indicator pills."""
    f_sm = theme.get_font(15, "bold")

    # Language button
    hov_l = lang_rect.collidepoint(mouse_pos)
    _draw_button(
        surf,
        lang_rect,
        "HU / EN" if lang == "hu" else "EN / HU",
        theme.BTN_BLUE,
        f_sm,
        hovered=hov_l,
        radius=10,
    )

    # Music icon button
    hov_m = music_rect.collidepoint(mouse_pos)
    pal_m = theme.BTN_MINT if music_on else theme.BTN_GREY
    _draw_button(surf, music_rect, "", pal_m, f_sm, hovered=hov_m, radius=10)
    cx, cy = music_rect.center
    col = theme.WHITE if music_on else theme.TEXT_SOFT
    # Musical note icon
    pygame.draw.circle(surf, col, (cx - 5, cy + 5), 4)
    pygame.draw.circle(surf, col, (cx + 5, cy + 3), 4)
    pygame.draw.line(surf, col, (cx - 1, cy + 5), (cx - 1, cy - 8), 2)
    pygame.draw.line(surf, col, (cx + 9, cy + 3), (cx + 9, cy - 10), 2)
    pygame.draw.line(surf, col, (cx - 1, cy - 8), (cx + 9, cy - 10), 3)
    if not music_on:
        pygame.draw.line(surf, theme.BAD, (cx - 10, cy - 9), (cx + 10, cy + 9), 3)

    # SFX icon button
    hov_s = sfx_rect.collidepoint(mouse_pos)
    pal_s = theme.BTN_TEAL if sfx_on else theme.BTN_GREY
    _draw_button(surf, sfx_rect, "", pal_s, f_sm, hovered=hov_s, radius=10)
    cx, cy = sfx_rect.center
    col = theme.WHITE if sfx_on else theme.TEXT_SOFT
    # Speaker icon
    pygame.draw.polygon(
        surf,
        col,
        [(cx - 9, cy - 3), (cx - 4, cy - 3), (cx + 2, cy - 8), (cx + 2, cy + 8), (cx - 4, cy + 3), (cx - 9, cy + 3)],
    )
    if sfx_on:
        pygame.draw.arc(surf, col, (cx + 1, cy - 6, 8, 12), -0.9, 0.9, 2)
        pygame.draw.arc(surf, col, (cx + 3, cy - 9, 11, 18), -0.9, 0.9, 2)
    else:
        pygame.draw.line(surf, theme.BAD, (cx - 10, cy - 9), (cx + 10, cy + 9), 3)


def draw_clue_tile(
    surf: pygame.Surface,
    rect: pygame.Rect,
    clue: Clue,
    used: bool = False,
    hovered: bool = False,
    highlighted: bool = False,
) -> None:
    """Render one horizontal or vertical clue tile with clear visual symbols."""
    if highlighted:
        bg = theme.CLUE_HINT_BG
        border = theme.CLUE_HINT_BORDER
        bw = 3
    elif used:
        bg = theme.CLUE_USED_BG
        border = theme.PANEL_BORDER
        bw = 2
    elif hovered:
        bg = theme.CLUE_HOVER_BG
        border = theme.ACCENT_BLUE
        bw = 2
    else:
        bg = theme.CLUE_BG
        border = theme.PANEL_BORDER
        bw = 2

    pygame.draw.rect(surf, bg, rect, border_radius=10)
    pygame.draw.rect(surf, border, rect, bw, border_radius=10)

    dim = used and not highlighted
    kind = clue.kind
    items = clue.items

    if clue.is_horizontal:
        icon_sz = max(24, min(40, rect.height - 14, (rect.width - 42) // max(2, len(items))))
        cy = rect.centery
        if len(items) == 2:
            ic0 = get_item_icon(items[0][0], items[0][1], icon_sz, dimmed=dim)
            ic1 = get_item_icon(items[1][0], items[1][1], icon_sz, dimmed=dim)
            x0 = rect.centerx - icon_sz - 14
            x1 = rect.centerx + 14
            surf.blit(ic0, (x0, cy - icon_sz // 2))
            surf.blit(ic1, (x1, cy - icon_sz // 2))

            mx = rect.centerx
            if kind == ADJACENT:
                c = theme.ACCENT_TEAL if not dim else theme.TEXT_MUTED
                pygame.draw.line(surf, c, (mx - 10, cy), (mx + 10, cy), 3)
                pygame.draw.polygon(surf, c, [(mx - 12, cy), (mx - 6, cy - 5), (mx - 6, cy + 5)])
                pygame.draw.polygon(surf, c, [(mx + 12, cy), (mx + 6, cy - 5), (mx + 6, cy + 5)])
            elif kind == LEFT_OF:
                c = theme.ACCENT_BLUE if not dim else theme.TEXT_MUTED
                for dx in (-9, -3, 3):
                    pygame.draw.circle(surf, c, (mx + dx, cy), 2)
                pygame.draw.polygon(surf, c, [(mx + 12, cy), (mx + 5, cy - 6), (mx + 5, cy + 6)])
            elif kind == NOT_ADJACENT:
                c = theme.TEXT_SOFT if not dim else theme.TEXT_MUTED
                pygame.draw.line(surf, c, (mx - 10, cy), (mx + 10, cy), 2)
                xc = theme.BAD if not dim else theme.TEXT_MUTED
                pygame.draw.line(surf, xc, (mx - 7, cy - 8), (mx + 7, cy + 8), 3)
                pygame.draw.line(surf, xc, (mx + 7, cy - 8), (mx - 7, cy + 8), 3)
        else:
            # 3-item horizontal clue: BETWEEN, NOT_BETWEEN, NEXT_NOT
            gap = max(8, (rect.width - 3 * icon_sz - 20) // 2)
            total_w = 3 * icon_sz + 2 * gap
            start_x = rect.centerx - total_w // 2
            xs = [start_x + i * (icon_sz + gap) for i in range(3)]
            for i, (r, v) in enumerate(items):
                ic = get_item_icon(r, v, icon_sz, dimmed=dim)
                surf.blit(ic, (xs[i], cy - icon_sz // 2 - (3 if kind in (BETWEEN, NOT_BETWEEN) else 0)))

            if kind == BETWEEN:
                c = theme.ACCENT_MINT if not dim else theme.TEXT_MUTED
                by = rect.bottom - 7
                pygame.draw.line(surf, c, (xs[0] + 6, by), (xs[2] + icon_sz - 6, by), 3)
                pygame.draw.polygon(surf, c, [(xs[0] + 2, by), (xs[0] + 9, by - 4), (xs[0] + 9, by + 4)])
                pygame.draw.polygon(
                    surf,
                    c,
                    [(xs[2] + icon_sz - 2, by), (xs[2] + icon_sz - 9, by - 4), (xs[2] + icon_sz - 9, by + 4)],
                )
            elif kind == NOT_BETWEEN:
                c = theme.BAD if not dim else theme.TEXT_MUTED
                by = rect.bottom - 7
                pygame.draw.line(surf, theme.TEXT_MUTED, (xs[0] + 8, by), (xs[2] + icon_sz - 8, by), 2)
                # Bold red X over middle icon corner & bar
                mx = rect.centerx
                pygame.draw.line(surf, c, (mx - 10, cy - 12), (mx + 10, cy + 12), 4)
                pygame.draw.line(surf, c, (mx + 10, cy - 12), (mx - 10, cy + 12), 4)
            elif kind == NEXT_NOT:
                # Connector between A and B; red X over C
                c = theme.ACCENT_TEAL if not dim else theme.TEXT_MUTED
                mx01 = (xs[0] + icon_sz + xs[1]) // 2
                pygame.draw.line(surf, c, (mx01 - 5, cy), (mx01 + 5, cy), 3)
                pygame.draw.polygon(surf, c, [(mx01 - 7, cy), (mx01 - 2, cy - 4), (mx01 - 2, cy + 4)])
                pygame.draw.polygon(surf, c, [(mx01 + 7, cy), (mx01 + 2, cy - 4), (mx01 + 2, cy + 4)])
                # Small red X over C
                xc = theme.BAD if not dim else theme.TEXT_MUTED
                cx2 = xs[2] + icon_sz // 2
                r_x = icon_sz // 2 - 4
                pygame.draw.line(surf, xc, (cx2 - r_x, cy - r_x), (cx2 + r_x, cy + r_x), 4)
                pygame.draw.line(surf, xc, (cx2 + r_x, cy - r_x), (cx2 - r_x, cy + r_x), 4)
    else:
        # Vertical clues: SAME_COL, DIFF_COL, SAME_COL_3
        cx = rect.centerx
        if len(items) == 2:
            icon_sz = max(24, min(40, rect.width - 12, (rect.height - 32) // 2))
            y0 = rect.centery - icon_sz - 7
            y1 = rect.centery + 7
            surf.blit(get_item_icon(items[0][0], items[0][1], icon_sz, dimmed=dim), (cx - icon_sz // 2, y0))
            surf.blit(get_item_icon(items[1][0], items[1][1], icon_sz, dimmed=dim), (cx - icon_sz // 2, y1))
            my = rect.centery
            if kind == SAME_COL:
                c = theme.ACCENT_MINT if not dim else theme.TEXT_MUTED
                pygame.draw.line(surf, c, (cx, y0 + icon_sz + 1), (cx, y1 - 1), 4)
                pygame.draw.circle(surf, c, (cx, my), 4)
            elif kind == DIFF_COL:
                c = theme.BAD if not dim else theme.TEXT_MUTED
                pygame.draw.line(surf, c, (cx - 9, my - 6), (cx + 9, my + 6), 3)
                pygame.draw.line(surf, c, (cx + 9, my - 6), (cx - 9, my + 6), 3)
        else:
            # SAME_COL_3
            icon_sz = max(22, min(36, rect.width - 10, (rect.height - 22) // 3))
            gap = 4
            tot_h = 3 * icon_sz + 2 * gap
            sy = rect.centery - tot_h // 2
            c = theme.ACCENT_MINT if not dim else theme.TEXT_MUTED
            pygame.draw.line(surf, c, (cx, sy + icon_sz // 2), (cx, sy + tot_h - icon_sz // 2), 3)
            for i, (r, v) in enumerate(items):
                yy = sy + i * (icon_sz + gap)
                surf.blit(get_item_icon(r, v, icon_sz, dimmed=dim), (cx - icon_sz // 2, yy))

    if used:
        # Small corner check badge
        chk_c = (130, 152, 184)
        rx, ry = rect.right - 12, rect.top + 10
        pygame.draw.lines(surf, chk_c, False, [(rx - 4, ry), (rx - 1, ry + 3), (rx + 5, ry - 4)], 2)


class UIRenderer:
    """Computes responsive hitboxes and renders all screens for Tuxo Detektív."""

    def __init__(self) -> None:
        self.hitboxes: dict[str, pygame.Rect] = {}
        self.cand_hitboxes: list[tuple[pygame.Rect, int, int, int]] = []  # (rect, r, c, v)
        self.cell_hitboxes: list[tuple[pygame.Rect, int, int]] = []       # (rect, r, c)
        self.clue_hitboxes: list[tuple[pygame.Rect, int]] = []            # (rect, clue_idx)
        self.anim_time: float = 0.0

    def update(self, dt: float) -> None:
        self.anim_time += dt

    def _top_audio_rects(self, w: int, y: int = 11) -> tuple[pygame.Rect, pygame.Rect, pygame.Rect]:
        sfx_r = pygame.Rect(w - 50, y, 36, 34)
        mus_r = pygame.Rect(w - 94, y, 36, 34)
        lang_r = pygame.Rect(w - 178, y, 76, 34)
        return lang_r, mus_r, sfx_r

    def render_menu(
        self,
        surf: pygame.Surface,
        progress: Progress,
        selected_diff: str,
        seed_text: str,
        seed_focused: bool,
        mouse_pos: tuple[int, int],
    ) -> None:
        self.hitboxes.clear()
        self.cand_hitboxes.clear()
        self.cell_hitboxes.clear()
        self.clue_hitboxes.clear()

        w, h = surf.get_size()
        lang = progress.lang
        _draw_gradient_bg(surf)

        # Soft snow hill silhouette at bottom
        pygame.draw.ellipse(surf, theme.BG_DECOR_FAR, (-120, h - 160, w // 2 + 280, 260))
        pygame.draw.ellipse(surf, theme.BG_DECOR_NEAR, (w // 3, h - 135, w // 2 + 340, 240))

        # Top-right controls
        lang_r, mus_r, sfx_r = self._top_audio_rects(w, y=16)
        self.hitboxes["lang"] = lang_r
        self.hitboxes["music"] = mus_r
        self.hitboxes["sfx"] = sfx_r
        draw_audio_buttons(surf, mus_r, sfx_r, lang_r, progress.music_enabled, progress.sfx_enabled, lang, mouse_pos)

        # Title & Mascot header
        bob = math.sin(self.anim_time * 2.4) * 4.0
        draw_detective_mascot(surf, w // 2 - 220, 128, scale=1.12, bob=bob)

        f_title = theme.get_font(56, "extrabold")
        f_sub = theme.get_font(22, "bold")
        f_tag = theme.get_font(16, "medium")

        t_surf = f_title.render(t("title", lang), True, theme.TEXT)
        surf.blit(t_surf, (w // 2 - 120, 62))
        s_surf = f_sub.render(t("subtitle", lang), True, theme.ACCENT_BLUE)
        surf.blit(s_surf, (w // 2 - 118, 130))
        g_surf = f_tag.render(t("tagline", lang), True, theme.TEXT_SOFT)
        surf.blit(g_surf, (w // 2 - 118, 162))

        # Difficulty cards
        card_w = min(290, (w - 160) // 3)
        card_h = 152
        gap = 24
        tot_w = 3 * card_w + 2 * gap
        start_x = (w - tot_w) // 2
        card_y = 228

        f_card_t = theme.get_font(26, "extrabold")
        f_card_d = theme.get_font(15, "medium")
        f_card_s = theme.get_font(15, "bold")

        diff_accent = {
            "easy": theme.ACCENT_MINT,
            "medium": theme.ACCENT_BLUE,
            "hard": theme.ACCENT_PURPLE,
        }
        for i, diff in enumerate(("easy", "medium", "hard")):
            rect = pygame.Rect(start_x + i * (card_w + gap), card_y, card_w, card_h)
            self.hitboxes[f"diff_{diff}"] = rect
            sel = diff == selected_diff
            hov = rect.collidepoint(mouse_pos)
            bg = (242, 250, 255) if sel else (theme.CLUE_HOVER_BG if hov else theme.PANEL_CARD)
            bcol = diff_accent[diff] if sel else (theme.ACCENT_BLUE if hov else theme.PANEL_BORDER)
            _draw_card(surf, rect, bg=bg, border=bcol, radius=18, border_w=4 if sel else 2)

            # Top accent pill
            pygame.draw.rect(surf, diff_accent[diff], (rect.x + 18, rect.y + 16, 48, 8), border_radius=4)

            dt = f_card_t.render(t(f"diff_{diff}", lang), True, theme.TEXT)
            surf.blit(dt, (rect.x + 18, rect.y + 30))
            dd = f_card_d.render(t(f"diff_{diff}_desc", lang), True, theme.TEXT_SOFT)
            surf.blit(dd, (rect.x + 18, rect.y + 68))

            solved = progress.solved_counts.get(diff, 0)
            best = progress.best_times.get(diff)
            sc_txt = f_card_s.render(t("solved_count", lang, count=solved), True, theme.TEXT)
            bt_str = t("best_time", lang, time=format_time(best)) if best is not None else t("best_none", lang)
            bt_txt = f_card_s.render(bt_str, True, diff_accent[diff])
            surf.blit(sc_txt, (rect.x + 18, rect.y + 102))
            surf.blit(bt_txt, (rect.x + 18, rect.y + 124))

        # Main action buttons row
        f_btn = theme.get_font(22, "extrabold")
        f_btn_sm = theme.get_font(18, "bold")
        btn_y = card_y + card_h + 32

        play_r = pygame.Rect(w // 2 - 255, btn_y, 240, 58)
        daily_r = pygame.Rect(w // 2 + 15, btn_y, 240, 58)
        self.hitboxes["play"] = play_r
        self.hitboxes["daily"] = daily_r

        _draw_button(surf, play_r, t("play", lang), theme.BTN_MINT, f_btn, hovered=play_r.collidepoint(mouse_pos), radius=14)

        _, today_iso = daily_seed_for_date()
        daily_done = today_iso in progress.daily_completed
        daily_label = f"{t('daily', lang)}" + (f" ({t('daily_done', lang)})" if daily_done else "")
        _draw_button(
            surf,
            daily_r,
            daily_label,
            theme.BTN_ORANGE if not daily_done else theme.BTN_TEAL,
            f_btn,
            hovered=daily_r.collidepoint(mouse_pos),
            radius=14,
        )

        # Custom #seed entry card
        seed_card = pygame.Rect(w // 2 - 255, btn_y + 78, 510, 56)
        _draw_card(surf, seed_card, bg=theme.PANEL_CARD, radius=14)
        sl = f_btn_sm.render(t("seed_label", lang) + ":", True, theme.TEXT)
        surf.blit(sl, (seed_card.x + 16, seed_card.centery - sl.get_height() // 2))

        inp_r = pygame.Rect(seed_card.x + 190, seed_card.y + 9, 200, 38)
        go_r = pygame.Rect(seed_card.right - 104, seed_card.y + 9, 90, 38)
        self.hitboxes["seed_input"] = inp_r
        self.hitboxes["seed_go"] = go_r

        pygame.draw.rect(surf, (246, 250, 255), inp_r, border_radius=8)
        pygame.draw.rect(surf, theme.ACCENT_BLUE if seed_focused else theme.PANEL_BORDER, inp_r, 2, border_radius=8)
        disp = f"#{seed_text}" if seed_text else t("seed_placeholder", lang)
        if seed_focused and int(self.anim_time * 2) % 2 == 0:
            disp = f"#{seed_text}|"
        dcol = theme.TEXT if seed_text or seed_focused else theme.TEXT_MUTED
        dt_s = f_btn_sm.render(disp, True, dcol)
        surf.blit(dt_s, (inp_r.x + 12, inp_r.centery - dt_s.get_height() // 2))
        _draw_button(surf, go_r, t("seed_play", lang), theme.BTN_BLUE, f_btn_sm, hovered=go_r.collidepoint(mouse_pos), radius=8)

        # Secondary buttons row: Help, Settings, Quit
        sec_y = btn_y + 156
        bw = 160
        sgap = 16
        sx = w // 2 - (3 * bw + 2 * sgap) // 2
        help_r = pygame.Rect(sx, sec_y, bw, 46)
        set_r = pygame.Rect(sx + bw + sgap, sec_y, bw, 46)
        quit_r = pygame.Rect(sx + 2 * (bw + sgap), sec_y, bw, 46)
        self.hitboxes["help"] = help_r
        self.hitboxes["settings"] = set_r
        self.hitboxes["quit"] = quit_r

        _draw_button(surf, help_r, f"{t('help', lang)} (F1)", theme.BTN_PURPLE, f_btn_sm, hovered=help_r.collidepoint(mouse_pos), radius=12)
        _draw_button(surf, set_r, t("settings", lang), theme.BTN_BLUE, f_btn_sm, hovered=set_r.collidepoint(mouse_pos), radius=12)
        _draw_button(surf, quit_r, t("quit", lang), theme.BTN_PINK, f_btn_sm, hovered=quit_r.collidepoint(mouse_pos), radius=12)

        # Footer version
        f_ft = theme.get_font(13, "medium")
        ft = f_ft.render("Tuxo Detektív v0.1.0  ·  MIT © 2026 Siposs Attila", True, theme.TEXT_SOFT)
        surf.blit(ft, (w // 2 - ft.get_width() // 2, h - 28))

    def render_game(
        self,
        surf: pygame.Surface,
        session: GameSession,
        progress: Progress,
        mouse_pos: tuple[int, int],
    ) -> None:
        self.hitboxes.clear()
        self.cand_hitboxes.clear()
        self.cell_hitboxes.clear()
        self.clue_hitboxes.clear()

        w, h = surf.get_size()
        lang = progress.lang
        n = session.n
        _draw_gradient_bg(surf)

        # ---- Top HUD bar ----
        hud_h = 56
        pygame.draw.rect(surf, theme.HUD_BG, (0, 0, w, hud_h))
        pygame.draw.line(surf, theme.HUD_BORDER, (0, hud_h), (w, hud_h), 2)

        f_hud = theme.get_font(16, "bold")
        f_hud_lg = theme.get_font(20, "extrabold")

        menu_r = pygame.Rect(14, 11, 88, 34)
        self.hitboxes["to_menu"] = menu_r
        _draw_button(surf, menu_r, t("menu", lang), theme.BTN_GREY, f_hud, hovered=menu_r.collidepoint(mouse_pos), text_color=theme.TEXT, radius=10)

        # Difficulty & Seed pill
        diff_lbl = t(f"diff_{session.puzzle.difficulty}", lang)
        if session.puzzle.is_daily:
            tag = f"{t('daily', lang)} ({session.puzzle.daily_date})"
        else:
            tag = f"{diff_lbl}  #{session.puzzle.seed}"
        tag_s = f_hud_lg.render(tag, True, theme.TEXT)
        surf.blit(tag_s, (114, 14))

        # Timer + Penalty
        time_str = format_time(session.total_time)
        t_lbl = f_hud_lg.render(f"{t('timer', lang)}: {time_str}", True, theme.ACCENT_BLUE)
        tx = max(360, w // 2 - 220)
        surf.blit(t_lbl, (tx, 14))
        if session.penalty_sec > 0:
            p_s = f_hud.render(t("penalty", lang, sec=session.penalty_sec), True, theme.BAD)
            surf.blit(p_s, (tx + t_lbl.get_width() + 8, 17))

        # Progress counter
        prog_s = f_hud.render(f"{session.solved_cells}/{session.total_cells}", True, theme.GOOD)
        surf.blit(prog_s, (tx + 175, 17))

        # Action buttons: Undo, Redo, Hint, Help, Lang, Music, SFX
        lang_r, mus_r, sfx_r = self._top_audio_rects(w, y=11)
        help_r = pygame.Rect(lang_r.x - 68, 11, 60, 34)
        hint_r = pygame.Rect(help_r.x - 94, 11, 86, 34)
        redo_r = pygame.Rect(hint_r.x - 84, 11, 76, 34)
        undo_r = pygame.Rect(redo_r.x - 84, 11, 76, 34)

        self.hitboxes["undo"] = undo_r
        self.hitboxes["redo"] = redo_r
        self.hitboxes["hint"] = hint_r
        self.hitboxes["help"] = help_r
        self.hitboxes["lang"] = lang_r
        self.hitboxes["music"] = mus_r
        self.hitboxes["sfx"] = sfx_r

        _draw_button(surf, undo_r, t("undo", lang), theme.BTN_BLUE, f_hud, hovered=undo_r.collidepoint(mouse_pos), disabled=not session.can_undo(), radius=10)
        _draw_button(surf, redo_r, t("redo", lang), theme.BTN_BLUE, f_hud, hovered=redo_r.collidepoint(mouse_pos), disabled=not session.can_redo(), radius=10)
        _draw_button(surf, hint_r, f"{t('hint', lang)} (H)", theme.BTN_YELLOW, f_hud, hovered=hint_r.collidepoint(mouse_pos), disabled=session.won, text_color=theme.TEXT, radius=10)
        _draw_button(surf, help_r, "F1", theme.BTN_PURPLE, f_hud, hovered=help_r.collidepoint(mouse_pos), radius=10)
        draw_audio_buttons(surf, mus_r, sfx_r, lang_r, progress.music_enabled, progress.sfx_enabled, lang, mouse_pos)

        # ---- Main Area ----
        bot_h = 48
        main_y = hud_h + 10
        main_h = h - main_y - bot_h - 10
        left_w = min(636, int(w * 0.50) - 20)
        right_x = 16 + left_w + 14
        right_w = w - right_x - 16

        # ---- Left Panel: Solution Grid ----
        grid_panel = pygame.Rect(16, main_y, left_w, main_h)
        _draw_card(surf, grid_panel, bg=theme.PANEL_BG, radius=16)

        cat_col_w = 24
        col_hdr_h = 26
        pad = 12
        avail_w = grid_panel.width - pad * 2 - cat_col_w
        avail_h = grid_panel.height - pad * 2 - col_hdr_h
        cell_gap = 6
        cell_w = (avail_w - (n - 1) * cell_gap) // n
        cell_h = (avail_h - (n - 1) * cell_gap) // n
        cell_sz = min(cell_w, cell_h, 132 if n == 4 else 100)

        tot_gw = n * cell_sz + (n - 1) * cell_gap
        tot_gh = n * cell_sz + (n - 1) * cell_gap
        gx0 = grid_panel.x + cat_col_w + (grid_panel.width - cat_col_w - tot_gw) // 2
        gy0 = grid_panel.y + col_hdr_h + (grid_panel.height - col_hdr_h - tot_gh) // 2

        f_hdr = theme.get_font(16, "extrabold")
        for c in range(n):
            cx = gx0 + c * (cell_sz + cell_gap) + cell_sz // 2
            lbl = f_hdr.render(str(c + 1), True, theme.TEXT_SOFT)
            surf.blit(lbl, lbl.get_rect(center=(cx, gy0 - 14)))

        hover_status: str | None = None
        hint_target = (session.active_hint.hint.row, session.active_hint.hint.col) if session.active_hint else None
        err_target = (session.error_banner.row, session.error_banner.col) if session.error_banner else None
        pulse = 0.5 + 0.5 * math.sin(self.anim_time * 7.0)

        for r in range(n):
            ry = gy0 + r * (cell_sz + cell_gap)
            # Subtle colored category pill on left edge of row
            pill = pygame.Rect(gx0 - 18, ry + 8, 10, cell_sz - 16)
            pygame.draw.rect(surf, theme.ROW_TINTS[r], pill, border_radius=5)
            pygame.draw.rect(surf, theme.PANEL_BORDER, pill, 1, border_radius=5)

            for c in range(n):
                rx = gx0 + c * (cell_sz + cell_gap)
                crect = pygame.Rect(rx, ry, cell_sz, cell_sz)
                self.cell_hitboxes.append((crect, r, c))

                placed_v = session.placed[r][c]
                is_rev = (r, c) in session.revealed_cells
                is_hint = hint_target == (r, c)
                is_err = err_target == (r, c)

                if is_err:
                    bg = (255, 226, 232)
                    bcol = theme.BAD
                    bw = 3
                elif is_hint:
                    bg = theme.CLUE_HINT_BG
                    bcol = theme.CLUE_HINT_BORDER
                    bw = 3
                elif placed_v is not None:
                    bg = theme.CELL_REVEAL_BG if is_rev else theme.CELL_SOLVED_BG
                    bcol = theme.ACCENT_BLUE if is_rev else theme.CELL_SOLVED_BORDER
                    bw = 2
                else:
                    bg = theme.ROW_TINTS[r]
                    bcol = theme.CELL_BORDER
                    bw = 2

                pygame.draw.rect(surf, bg, crect, border_radius=12)
                pygame.draw.rect(surf, bcol, crect, bw, border_radius=12)

                if placed_v is not None:
                    isz = int(cell_sz * 0.78)
                    ic = get_item_icon(r, placed_v, isz)
                    surf.blit(ic, ic.get_rect(center=crect.center))
                    if is_rev:
                        # Tiny lock/pin dot in top-right corner
                        pygame.draw.circle(surf, theme.ACCENT_BLUE, (crect.right - 9, crect.top + 9), 4)
                    if crect.collidepoint(mouse_pos):
                        hover_status = t(
                            "cell_solved_hover",
                            lang,
                            col=c + 1,
                            item=item_name(r, placed_v, lang),
                        )
                else:
                    # Candidate mini-grid: 2x2 for n=4, 3x2 for n=6
                    cols_sub = 2 if n == 4 else 3
                    rows_sub = 2
                    sub_pad = 5
                    sub_w = (cell_sz - sub_pad * 2) // cols_sub
                    sub_h = (cell_sz - sub_pad * 2) // rows_sub
                    msz = max(18, min(sub_w, sub_h) - 2)
                    cmask = session.candidates[r][c]

                    for v in range(n):
                        if not (cmask & (1 << v)):
                            continue
                        sc = v % cols_sub
                        sr = v // cols_sub
                        sx = crect.x + sub_pad + sc * sub_w
                        sy = crect.y + sub_pad + sr * sub_h
                        srect = pygame.Rect(sx, sy, sub_w, sub_h)
                        self.cand_hitboxes.append((srect, r, c, v))

                        hov = srect.collidepoint(mouse_pos)
                        is_hint_item = (
                            session.active_hint is not None
                            and session.active_hint.hint.row == r
                            and session.active_hint.hint.col == c
                            and session.active_hint.hint.item == v
                        )
                        if is_hint_item:
                            hl_c = theme.GOOD if session.active_hint.hint.action == "place" else theme.BAD
                            pygame.draw.rect(surf, hl_c, srect, max(2, int(2 + pulse * 1.5)), border_radius=6)
                        elif hov:
                            pygame.draw.rect(surf, theme.CELL_HOVER_BG, srect, border_radius=6)
                            pygame.draw.rect(surf, theme.ACCENT_BLUE, srect, 2, border_radius=6)
                            hover_status = t(
                                "cell_hover",
                                lang,
                                col=c + 1,
                                item=item_name(r, v, lang),
                            )
                        ic = get_item_icon(r, v, msz)
                        surf.blit(ic, ic.get_rect(center=srect.center))

        # ---- Right Panel: Horizontal & Vertical Clues ----
        f_sec = theme.get_font(17, "extrabold")
        h_clues = session.puzzle.horizontal_clues
        v_clues = session.puzzle.vertical_clues

        h_panel_h = int(main_h * 0.65)
        v_panel_y = main_y + h_panel_h + 12
        v_panel_h = main_h - h_panel_h - 12

        h_panel = pygame.Rect(right_x, main_y, right_w, h_panel_h)
        v_panel = pygame.Rect(right_x, v_panel_y, right_w, v_panel_h)
        _draw_card(surf, h_panel, bg=theme.PANEL_BG, radius=16)
        _draw_card(surf, v_panel, bg=theme.PANEL_BG, radius=16)

        surf.blit(f_sec.render(f"{t('horiz_clues', lang)} ({len(h_clues)})", True, theme.TEXT), (h_panel.x + 14, h_panel.y + 8))
        surf.blit(f_sec.render(f"{t('vert_clues', lang)} ({len(v_clues)})", True, theme.TEXT), (v_panel.x + 14, v_panel.y + 8))

        hint_clue_idx = session.active_hint.hint.clue_index if session.active_hint else None

        # Layout Horizontal Clues in 3 columns (dynamically sized to never overflow)
        if h_clues:
            cols_h = 3 if right_w >= 460 else 2
            rows_h = max(1, math.ceil(len(h_clues) / cols_h))
            inner_x = h_panel.x + 12
            inner_y = h_panel.y + 36
            inner_w = h_panel.width - 24
            inner_h = h_panel.height - 46
            gap_x, gap_y = 8, 8
            tw = (inner_w - (cols_h - 1) * gap_x) // cols_h
            th = min(60, (inner_h - (rows_h - 1) * gap_y) // rows_h)

            for pos, (cidx, clue) in enumerate(h_clues):
                cc = pos % cols_h
                cr = pos // cols_h
                rect = pygame.Rect(inner_x + cc * (tw + gap_x), inner_y + cr * (th + gap_y), tw, th)
                self.clue_hitboxes.append((rect, cidx))
                hov = rect.collidepoint(mouse_pos)
                draw_clue_tile(
                    surf,
                    rect,
                    clue,
                    used=session.clue_used[cidx],
                    hovered=hov,
                    highlighted=(hint_clue_idx == cidx),
                )
                if hov:
                    hover_status = describe_clue(clue, lang)
                    if session.clue_used[cidx]:
                        hover_status += t("clue_used_tip", lang)

        # Layout Vertical Clues in 1 row (up to 10 pills) or 2 rows if needed
        if v_clues:
            inner_x = v_panel.x + 12
            inner_y = v_panel.y + 36
            inner_w = v_panel.width - 24
            inner_h = v_panel.height - 46
            cols_v = len(v_clues) if len(v_clues) <= 10 else math.ceil(len(v_clues) / 2)
            rows_v = math.ceil(len(v_clues) / max(1, cols_v))
            gap_x, gap_y = 7, 7
            tw = min(66, (inner_w - (cols_v - 1) * gap_x) // max(1, cols_v))
            th = min(156, (inner_h - (rows_v - 1) * gap_y) // max(1, rows_v))
            tot_vw = cols_v * tw + (cols_v - 1) * gap_x
            vx0 = inner_x + (inner_w - tot_vw) // 2

            for pos, (cidx, clue) in enumerate(v_clues):
                cc = pos % cols_v
                cr = pos // cols_v
                rect = pygame.Rect(vx0 + cc * (tw + gap_x), inner_y + cr * (th + gap_y), tw, th)
                self.clue_hitboxes.append((rect, cidx))
                hov = rect.collidepoint(mouse_pos)
                draw_clue_tile(
                    surf,
                    rect,
                    clue,
                    used=session.clue_used[cidx],
                    hovered=hov,
                    highlighted=(hint_clue_idx == cidx),
                )
                if hov:
                    hover_status = describe_clue(clue, lang)
                    if session.clue_used[cidx]:
                        hover_status += t("clue_used_tip", lang)

        # ---- Bottom Status / Explanation Bar ----
        bar_rect = pygame.Rect(16, h - bot_h - 6, w - 32, bot_h - 2)
        if session.error_banner is not None:
            bar_bg, bar_bd, bar_tc = (255, 232, 236), theme.BAD, theme.BAD
            bar_msg = session.error_banner.message
        elif session.active_hint is not None and hover_status is None:
            bar_bg, bar_bd, bar_tc = theme.CLUE_HINT_BG, theme.CLUE_HINT_BORDER, theme.TEXT
            bar_msg = session.active_hint.message
        elif hover_status is not None:
            bar_bg, bar_bd, bar_tc = (242, 249, 255), theme.ACCENT_BLUE, theme.TEXT
            bar_msg = hover_status
        else:
            bar_bg, bar_bd, bar_tc = theme.HUD_BG, theme.PANEL_BORDER, theme.TEXT_SOFT
            bar_msg = t("status_default", lang)

        pygame.draw.rect(surf, bar_bg, bar_rect, border_radius=12)
        pygame.draw.rect(surf, bar_bd, bar_rect, 2, border_radius=12)
        f_st = theme.get_font(16, "bold")
        st_s = f_st.render(bar_msg, True, bar_tc)
        surf.blit(st_s, (bar_rect.x + 16, bar_rect.centery - st_s.get_height() // 2))

    def render_help_overlay(self, surf: pygame.Surface, lang: str, mouse_pos: tuple[int, int]) -> None:
        w, h = surf.get_size()
        dim = pygame.Surface((w, h), pygame.SRCALPHA)
        dim.fill((28, 38, 64, 150))
        surf.blit(dim, (0, 0))

        pw = min(1060, w - 64)
        ph = min(690, h - 56)
        panel = pygame.Rect((w - pw) // 2, (h - ph) // 2, pw, ph)
        _draw_card(surf, panel, bg=theme.PANEL_BG, radius=20)

        f_title = theme.get_font(28, "extrabold")
        f_body = theme.get_font(15, "medium")
        f_bold = theme.get_font(15, "bold")

        surf.blit(f_title.render(t("help_title", lang), True, theme.TEXT), (panel.x + 24, panel.y + 16))
        close_r = pygame.Rect(panel.right - 120, panel.y + 16, 98, 36)
        self.hitboxes["overlay_close"] = close_r
        _draw_button(surf, close_r, t("close", lang), theme.BTN_BLUE, f_bold, hovered=close_r.collidepoint(mouse_pos), radius=10)

        # Rule summary (wrapped to fit panel width cleanly)
        self._blit_wrapped(surf, t("help_rule", lang), f_body, theme.TEXT_SOFT, panel.x + 24, panel.y + 54, pw - 160, 19)

        # Sample clues for all 9 clue types
        samples_h = [
            Clue(ADJACENT, ((0, 0), (1, 0))),
            Clue(LEFT_OF, ((0, 1), (2, 1))),
            Clue(NEXT_NOT, ((0, 2), (1, 2), (3, 0))),
            Clue(BETWEEN, ((2, 0), (0, 3), (3, 1))),
            Clue(NOT_ADJACENT, ((1, 3), (3, 3))),
            Clue(NOT_BETWEEN, ((4, 0), (0, 4), (5, 0))),
        ]
        samples_v = [
            Clue(SAME_COL, ((0, 0), (2, 3))),
            Clue(DIFF_COL, ((1, 4), (3, 2))),
            Clue(SAME_COL_3, ((0, 5), (1, 5), (4, 2))),
        ]

        # Left column: 6 horizontal clue examples
        col1_x = panel.x + 24
        y = panel.y + 100
        row_h = 72
        for clue in samples_h:
            tr = pygame.Rect(col1_x, y, 166, 56)
            draw_clue_tile(surf, tr, clue)
            desc = t(f"help_{clue.kind}", lang)
            # Word-wrap into 2 lines if needed
            max_tw = pw // 2 - 190
            self._blit_wrapped(surf, desc, f_body, theme.TEXT, col1_x + 178, y + 8, max_tw, 20)
            y += row_h

        # Right column: 3 vertical clue examples + controls box
        col2_x = panel.x + pw // 2 + 22
        y2 = panel.y + 100
        for clue in samples_v:
            tr = pygame.Rect(col2_x, y2, 62, 118)
            draw_clue_tile(surf, tr, clue)
            desc = t(f"help_{clue.kind}", lang)
            self._blit_wrapped(surf, desc, f_body, theme.TEXT, col2_x + 76, y2 + 32, pw // 2 - 122, 22)
            y2 += 130

        # Controls box at bottom
        ctrl_r = pygame.Rect(panel.x + 24, panel.bottom - 76, pw - 48, 56)
        pygame.draw.rect(surf, (236, 244, 255), ctrl_r, border_radius=12)
        pygame.draw.rect(surf, theme.PANEL_BORDER, ctrl_r, 1, border_radius=12)
        self._blit_wrapped(surf, t("help_controls", lang), f_bold, theme.TEXT, ctrl_r.x + 14, ctrl_r.y + 8, ctrl_r.width - 28, 20)

    def render_settings_overlay(self, surf: pygame.Surface, progress: Progress, mouse_pos: tuple[int, int]) -> None:
        w, h = surf.get_size()
        lang = progress.lang
        dim = pygame.Surface((w, h), pygame.SRCALPHA)
        dim.fill((28, 38, 64, 150))
        surf.blit(dim, (0, 0))

        pw, ph = 560, 440
        panel = pygame.Rect((w - pw) // 2, (h - ph) // 2, pw, ph)
        _draw_card(surf, panel, bg=theme.PANEL_BG, radius=20)

        f_title = theme.get_font(28, "extrabold")
        f_lbl = theme.get_font(18, "bold")
        f_desc = theme.get_font(14, "medium")

        surf.blit(f_title.render(t("settings_title", lang), True, theme.TEXT), (panel.x + 24, panel.y + 18))

        rows = [
            ("set_lang", t("set_lang", lang), "", t("lang_hu", lang) if lang == "hu" else t("lang_en", lang), theme.BTN_BLUE),
            ("set_music", t("set_music", lang), "", t("on", lang) if progress.music_enabled else t("off", lang), theme.BTN_MINT if progress.music_enabled else theme.BTN_GREY),
            ("set_sfx", t("set_sfx", lang), "", t("on", lang) if progress.sfx_enabled else t("off", lang), theme.BTN_TEAL if progress.sfx_enabled else theme.BTN_GREY),
            ("set_auto_place", t("set_auto_place", lang), t("set_auto_place_desc", lang), t("on", lang) if progress.auto_place else t("off", lang), theme.BTN_MINT if progress.auto_place else theme.BTN_GREY),
            ("set_relaxed", t("set_relaxed", lang), t("set_relaxed_desc", lang), t("on", lang) if progress.relaxed else t("off", lang), theme.BTN_ORANGE if progress.relaxed else theme.BTN_GREY),
        ]

        y = panel.y + 76
        for key, label, desc, val, pal in rows:
            surf.blit(f_lbl.render(label, True, theme.TEXT), (panel.x + 26, y))
            if desc:
                surf.blit(f_desc.render(desc, True, theme.TEXT_SOFT), (panel.x + 26, y + 24))
            br = pygame.Rect(panel.right - 134, y + 2, 108, 36)
            self.hitboxes[key] = br
            tc = theme.TEXT if pal == theme.BTN_GREY else theme.WHITE
            _draw_button(surf, br, val, pal, f_lbl, hovered=br.collidepoint(mouse_pos), text_color=tc, radius=10)
            y += 60

        close_r = pygame.Rect(panel.centerx - 70, panel.bottom - 58, 140, 42)
        self.hitboxes["overlay_close"] = close_r
        _draw_button(surf, close_r, t("close", lang), theme.BTN_BLUE, f_lbl, hovered=close_r.collidepoint(mouse_pos), radius=12)

    def render_win_overlay(
        self,
        surf: pygame.Surface,
        session: GameSession,
        lang: str,
        mouse_pos: tuple[int, int],
    ) -> None:
        w, h = surf.get_size()
        dim = pygame.Surface((w, h), pygame.SRCALPHA)
        dim.fill((28, 40, 68, 145))
        surf.blit(dim, (0, 0))

        # Falling pastel confetti snowflakes
        colors = [theme.ACCENT_GOLD, theme.ACCENT_MINT, theme.ACCENT_CORAL, theme.ACCENT_BLUE, theme.ACCENT_PURPLE]
        for i in range(28):
            cx = int((i * 73 + self.anim_time * (28 + (i % 5) * 9)) % w)
            cy = int((i * 49 + self.anim_time * (55 + (i % 4) * 18)) % h)
            pygame.draw.circle(surf, colors[i % len(colors)], (cx, cy), 4 + (i % 3))

        pw, ph = 600, 430
        panel = pygame.Rect((w - pw) // 2, (h - ph) // 2, pw, ph)
        _draw_card(surf, panel, bg=theme.PANEL_BG, border=theme.ACCENT_GOLD, radius=22, border_w=4)

        # Celebratory bouncing detective penguins!
        bob1 = abs(math.sin(self.anim_time * 4.5)) * -14.0
        bob2 = abs(math.sin(self.anim_time * 4.5 + 1.1)) * -14.0
        draw_detective_mascot(surf, panel.x + 76, panel.y + 195, scale=0.82, bob=bob1, celebrating=True)
        draw_detective_mascot(surf, panel.right - 76, panel.y + 195, scale=0.82, bob=bob2, celebrating=True)

        f_title = theme.get_font(40, "extrabold")
        f_sub = theme.get_font(20, "bold")
        f_stat = theme.get_font(18, "bold")
        f_sm = theme.get_font(16, "medium")

        t1 = f_title.render(t("win_title", lang), True, theme.GOOD)
        surf.blit(t1, t1.get_rect(center=(panel.centerx, panel.y + 52)))
        t2 = f_sub.render(t("win_subtitle", lang), True, theme.TEXT)
        surf.blit(t2, t2.get_rect(center=(panel.centerx, panel.y + 94)))

        y = panel.y + 148
        if session.is_new_best:
            badge = f_stat.render(t("win_new_best", lang), True, theme.ACCENT_GOLD)
            surf.blit(badge, badge.get_rect(center=(panel.centerx, y)))
            y += 32
        if session.puzzle.is_daily and session.puzzle.daily_date:
            db = f_sm.render(t("win_daily_badge", lang, date=session.puzzle.daily_date), True, theme.ACCENT_BLUE)
            surf.blit(db, db.get_rect(center=(panel.centerx, y)))
            y += 28

        wt = f_sub.render(t("win_time", lang, time=format_time(session.total_time)), True, theme.ACCENT_BLUE)
        surf.blit(wt, wt.get_rect(center=(panel.centerx, y + 10)))
        wr = f_sm.render(
            t("win_raw_time", lang, raw=format_time(session.elapsed_sec), pen=session.penalty_sec),
            True,
            theme.TEXT_SOFT,
        )
        surf.blit(wr, wr.get_rect(center=(panel.centerx, y + 40)))
        ws = f_sm.render(
            t("win_stats", lang, mistakes=session.mistakes, hints=session.hints_used, seed=session.puzzle.seed),
            True,
            theme.TEXT_SOFT,
        )
        surf.blit(ws, ws.get_rect(center=(panel.centerx, y + 68)))

        # Buttons
        by = panel.bottom - 70
        b_new = pygame.Rect(panel.x + 30, by, 172, 46)
        b_rep = pygame.Rect(panel.centerx - 86, by, 172, 46)
        b_men = pygame.Rect(panel.right - 202, by, 172, 46)
        self.hitboxes["win_new"] = b_new
        self.hitboxes["win_replay"] = b_rep
        self.hitboxes["win_menu"] = b_men

        _draw_button(surf, b_new, t("play_again", lang), theme.BTN_MINT, f_stat, hovered=b_new.collidepoint(mouse_pos), radius=12)
        _draw_button(surf, b_rep, t("replay_seed", lang), theme.BTN_BLUE, f_stat, hovered=b_rep.collidepoint(mouse_pos), radius=12)
        _draw_button(surf, b_men, t("menu", lang), theme.BTN_GREY, f_stat, hovered=b_men.collidepoint(mouse_pos), text_color=theme.TEXT, radius=12)

    def render_confirm_overlay(
        self,
        surf: pygame.Surface,
        title_key: str,
        body_key: str,
        lang: str,
        mouse_pos: tuple[int, int],
    ) -> None:
        w, h = surf.get_size()
        dim = pygame.Surface((w, h), pygame.SRCALPHA)
        dim.fill((28, 38, 64, 150))
        surf.blit(dim, (0, 0))

        pw, ph = 420, 200
        panel = pygame.Rect((w - pw) // 2, (h - ph) // 2, pw, ph)
        _draw_card(surf, panel, bg=theme.PANEL_BG, radius=18)

        f_t = theme.get_font(24, "extrabold")
        f_b = theme.get_font(16, "medium")
        f_btn = theme.get_font(18, "bold")

        ts = f_t.render(t(title_key, lang), True, theme.TEXT)
        bs = f_b.render(t(body_key, lang), True, theme.TEXT_SOFT)
        surf.blit(ts, ts.get_rect(center=(panel.centerx, panel.y + 46)))
        surf.blit(bs, bs.get_rect(center=(panel.centerx, panel.y + 90)))

        yes_r = pygame.Rect(panel.centerx - 146, panel.bottom - 66, 134, 44)
        no_r = pygame.Rect(panel.centerx + 12, panel.bottom - 66, 134, 44)
        self.hitboxes["confirm_yes"] = yes_r
        self.hitboxes["confirm_no"] = no_r

        _draw_button(surf, yes_r, t("yes", lang), theme.BTN_PINK, f_btn, hovered=yes_r.collidepoint(mouse_pos), radius=12)
        _draw_button(surf, no_r, t("no", lang), theme.BTN_BLUE, f_btn, hovered=no_r.collidepoint(mouse_pos), radius=12)

    @staticmethod
    def _blit_wrapped(
        surf: pygame.Surface,
        text: str,
        font: pygame.font.Font,
        color: tuple[int, int, int],
        x: int,
        y: int,
        max_w: int,
        line_h: int,
    ) -> None:
        words = text.split()
        line = ""
        cy = y
        for word in words:
            trial = f"{line} {word}".strip()
            if font.size(trial)[0] <= max_w or not line:
                line = trial
            else:
                surf.blit(font.render(line, True, color), (x, cy))
                cy += line_h
                line = word
        if line:
            surf.blit(font.render(line, True, color), (x, cy))
