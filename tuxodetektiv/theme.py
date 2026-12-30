"""Pastel Antarctic-Detective Tuxo theme, fonts, and layout constants."""
from __future__ import annotations

import os
import pygame

WIDTH, HEIGHT = 1280, 800
MIN_WIDTH, MIN_HEIGHT = 1080, 700
FPS = 60

# Base pastel sky / parchment-ice palette
BG_TOP = (206, 232, 252)
BG_BOTTOM = (238, 246, 255)
BG_DECOR_FAR = (182, 214, 242)
BG_DECOR_NEAR = (160, 198, 234)

HUD_BG = (244, 249, 255)
HUD_BORDER = (186, 208, 234)

PANEL_BG = (248, 251, 255)
PANEL_CARD = (255, 255, 255)
PANEL_BORDER = (188, 208, 234)
PANEL_SHADOW = (168, 190, 218)

CELL_BG = (255, 255, 255)
CELL_SOLVED_BG = (240, 250, 246)
CELL_REVEAL_BG = (238, 245, 255)
CELL_HOVER_BG = (232, 244, 255)
CELL_BORDER = (184, 204, 230)
CELL_SOLVED_BORDER = (112, 196, 158)

# Subtle pastel tint per row category
ROW_TINTS = [
    (238, 248, 255),  # Penguins - ice blue
    (255, 245, 240),  # Fish - soft peach
    (246, 242, 255),  # Hats - soft lavender
    (238, 252, 248),  # Arctic - soft mint
    (255, 250, 236),  # Numbers - soft cream
    (254, 242, 248),  # Flags - soft rose
]

CLUE_BG = (255, 255, 255)
CLUE_HOVER_BG = (238, 247, 255)
CLUE_USED_BG = (232, 237, 246)
CLUE_HINT_BG = (255, 248, 214)
CLUE_HINT_BORDER = (234, 168, 36)

TEXT = (38, 48, 78)
TEXT_SOFT = (98, 114, 148)
TEXT_MUTED = (146, 160, 188)
TEXT_LIGHT = (246, 250, 255)
WHITE = (255, 255, 255)

ACCENT_BLUE = (72, 144, 232)
ACCENT_TEAL = (48, 174, 172)
ACCENT_MINT = (62, 188, 130)
ACCENT_GOLD = (232, 170, 48)
ACCENT_ORANGE = (236, 130, 62)
ACCENT_CORAL = (228, 84, 106)
ACCENT_PURPLE = (142, 110, 220)

GOOD = (44, 166, 110)
WARN = (222, 146, 38)
BAD = (220, 70, 94)

BTN_MINT = ((98, 208, 152), (46, 152, 104))
BTN_BLUE = ((108, 178, 252), (58, 124, 208))
BTN_PURPLE = ((172, 138, 250), (120, 88, 208))
BTN_ORANGE = ((252, 168, 104), (214, 114, 52))
BTN_PINK = ((250, 134, 164), (208, 82, 118))
BTN_TEAL = ((90, 202, 206), (44, 148, 154))
BTN_GREY = ((216, 224, 238), (164, 176, 202))
BTN_YELLOW = ((252, 212, 108), (210, 158, 42))

FONT_DIR = os.path.join(os.path.dirname(__file__), "assets", "fonts")
_FONT_CACHE: dict[tuple[str, int], pygame.font.Font] = {}


def get_font(size: int, weight: str = "medium") -> pygame.font.Font:
    """Return cached Baloo 2 font (medium, bold, extrabold)."""
    key = (weight, size)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    fname_map = {
        "medium": "Baloo2-Medium.ttf",
        "bold": "Baloo2-Bold.ttf",
        "extrabold": "Baloo2-ExtraBold.ttf",
    }
    fpath = os.path.join(FONT_DIR, fname_map.get(weight, "Baloo2-Medium.ttf"))
    if os.path.exists(fpath):
        font = pygame.font.Font(fpath, size)
    else:
        font = pygame.font.SysFont("dejavusans", size, bold=(weight != "medium"))
    _FONT_CACHE[key] = font
    return font
