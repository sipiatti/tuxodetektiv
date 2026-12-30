"""Procedural pastel icon sprites (36 colorblind-friendly icons + detective penguins)."""
from __future__ import annotations

import math
import pygame
from .items import CATEGORIES, ItemDef
from . import theme

_BASE = 128
_ICON_CACHE: dict[tuple[str, int, bool], pygame.Surface] = {}
_MASTER_CACHE: dict[str, pygame.Surface] = {}

OUTLINE = (48, 58, 86)


def _darken(c: tuple[int, int, int], f: float = 0.72) -> tuple[int, int, int]:
    return (max(0, int(c[0] * f)), max(0, int(c[1] * f)), max(0, int(c[2] * f)))


def _lighten(c: tuple[int, int, int], f: float = 0.35) -> tuple[int, int, int]:
    return (
        min(255, int(c[0] + (255 - c[0]) * f)),
        min(255, int(c[1] + (255 - c[1]) * f)),
        min(255, int(c[2] + (255 - c[2]) * f)),
    )


def _draw_penguin(surf: pygame.Surface, it: ItemDef) -> None:
    cx, cy = 64, 72
    body_c = it.color
    acc_c = it.accent
    dark_c = _darken(body_c, 0.76)

    # Feet
    pygame.draw.ellipse(surf, (242, 168, 62), (38, 102, 22, 14))
    pygame.draw.ellipse(surf, (242, 168, 62), (68, 102, 22, 14))
    pygame.draw.ellipse(surf, OUTLINE, (38, 102, 22, 14), 3)
    pygame.draw.ellipse(surf, OUTLINE, (68, 102, 22, 14), 3)

    # Wings
    pygame.draw.ellipse(surf, dark_c, (16, 56, 22, 42))
    pygame.draw.ellipse(surf, dark_c, (90, 56, 22, 42))
    pygame.draw.ellipse(surf, OUTLINE, (16, 56, 22, 42), 3)
    pygame.draw.ellipse(surf, OUTLINE, (90, 56, 22, 42), 3)

    # Round body
    pygame.draw.ellipse(surf, body_c, (26, 34, 76, 76))
    pygame.draw.ellipse(surf, OUTLINE, (26, 34, 76, 76), 4)

    # White belly
    pygame.draw.ellipse(surf, (250, 252, 255), (40, 52, 48, 52))

    # Eyes
    pygame.draw.circle(surf, (36, 44, 68), (51, 56), 5)
    pygame.draw.circle(surf, (36, 44, 68), (77, 56), 5)
    pygame.draw.circle(surf, (255, 255, 255), (53, 54), 2)
    pygame.draw.circle(surf, (255, 255, 255), (79, 54), 2)

    # Beak
    beak = [(58, 64), (70, 64), (64, 74)]
    pygame.draw.polygon(surf, (248, 174, 58), beak)
    pygame.draw.polygon(surf, OUTLINE, beak, 2)

    # Distinct accessory per penguin (clear silhouette!)
    pid = it.id
    if pid == "p_detective":
        # Deerstalker cap + magnifying glass
        pygame.draw.ellipse(surf, (152, 118, 86), (30, 22, 68, 22))
        pygame.draw.ellipse(surf, OUTLINE, (30, 22, 68, 22), 3)
        pygame.draw.arc(surf, (124, 92, 62), (38, 12, 52, 32), 0, math.pi, 10)
        pygame.draw.circle(surf, (186, 234, 255), (98, 84), 16)
        pygame.draw.circle(surf, acc_c, (98, 84), 16, 5)
        pygame.draw.circle(surf, OUTLINE, (98, 84), 18, 2)
        pygame.draw.line(surf, (118, 78, 48), (109, 96), (120, 112), 7)
    elif pid == "p_bowtie":
        # Big bright bowtie + monocle
        pygame.draw.polygon(surf, acc_c, [(42, 78), (64, 86), (42, 94)])
        pygame.draw.polygon(surf, acc_c, [(86, 78), (64, 86), (86, 94)])
        pygame.draw.polygon(surf, OUTLINE, [(42, 78), (64, 86), (42, 94)], 3)
        pygame.draw.polygon(surf, OUTLINE, [(86, 78), (64, 86), (86, 94)], 3)
        pygame.draw.circle(surf, (238, 152, 58), (64, 86), 6)
        pygame.draw.circle(surf, (242, 198, 66), (78, 56), 11, 3)
    elif pid == "p_scarf":
        # Thick striped winter scarf with fluttering tail
        pygame.draw.rect(surf, acc_c, (34, 72, 60, 14), border_radius=7)
        pygame.draw.rect(surf, OUTLINE, (34, 72, 60, 14), 3, border_radius=7)
        pygame.draw.polygon(surf, acc_c, [(78, 80), (96, 84), (104, 108), (84, 108)])
        pygame.draw.polygon(surf, OUTLINE, [(78, 80), (96, 84), (104, 108), (84, 108)], 3)
        pygame.draw.line(surf, (255, 236, 180), (46, 74), (46, 84), 4)
        pygame.draw.line(surf, (255, 236, 180), (64, 74), (64, 84), 4)
    elif pid == "p_glasses":
        # Big round spectacles
        pygame.draw.circle(surf, (226, 246, 255), (50, 56), 13)
        pygame.draw.circle(surf, (226, 246, 255), (78, 56), 13)
        pygame.draw.circle(surf, (44, 52, 82), (50, 56), 13, 4)
        pygame.draw.circle(surf, (44, 52, 82), (78, 56), 13, 4)
        pygame.draw.line(surf, (44, 52, 82), (63, 56), (65, 56), 4)
        pygame.draw.circle(surf, (36, 44, 68), (50, 56), 4)
        pygame.draw.circle(surf, (36, 44, 68), (78, 56), 4)
    elif pid == "p_crown":
        # Tall golden crown
        pts = [(40, 36), (44, 12), (56, 26), (64, 8), (72, 26), (84, 12), (88, 36)]
        pygame.draw.polygon(surf, acc_c, pts)
        pygame.draw.polygon(surf, OUTLINE, pts, 3)
        pygame.draw.circle(surf, (232, 76, 98), (64, 26), 4)
    elif pid == "p_beret":
        # Slanted artist beret + mustache
        pygame.draw.ellipse(surf, acc_c, (28, 14, 70, 26))
        pygame.draw.ellipse(surf, OUTLINE, (28, 14, 70, 26), 3)
        pygame.draw.line(surf, OUTLINE, (62, 14), (66, 6), 4)
        # Cute curled mustache
        pygame.draw.arc(surf, (68, 54, 48), (44, 68, 22, 14), 0, math.pi, 5)
        pygame.draw.arc(surf, (68, 54, 48), (62, 68, 22, 14), 0, math.pi, 5)


def _draw_fish(surf: pygame.Surface, it: ItemDef) -> None:
    c = it.color
    a = it.accent
    fid = it.id

    if fid == "f_salmon":
        # Sleek horizontal fish with forked tail
        tail = [(86, 64), (116, 38), (108, 64), (116, 90)]
        pygame.draw.polygon(surf, _darken(c, 0.85), tail)
        pygame.draw.polygon(surf, OUTLINE, tail, 4)
        pygame.draw.ellipse(surf, c, (14, 38, 82, 52))
        pygame.draw.ellipse(surf, OUTLINE, (14, 38, 82, 52), 4)
        pygame.draw.ellipse(surf, a, (26, 62, 54, 20))
        # Dorsal fin
        pygame.draw.polygon(surf, _darken(c, 0.82), [(46, 40), (62, 20), (74, 40)])
        pygame.draw.polygon(surf, OUTLINE, [(46, 40), (62, 20), (74, 40)], 3)
        pygame.draw.circle(surf, (255, 255, 255), (34, 58), 7)
        pygame.draw.circle(surf, OUTLINE, (33, 58), 4)

    elif fid == "f_puffer":
        # Round spiky pufferfish
        cx, cy = 64, 64
        for i in range(12):
            ang = i * (2 * math.pi / 12)
            p1 = (cx + math.cos(ang - 0.16) * 38, cy + math.sin(ang - 0.16) * 38)
            p2 = (cx + math.cos(ang + 0.16) * 38, cy + math.sin(ang + 0.16) * 38)
            tip = (cx + math.cos(ang) * 54, cy + math.sin(ang) * 54)
            pygame.draw.polygon(surf, _darken(c, 0.82), [p1, p2, tip])
            pygame.draw.polygon(surf, OUTLINE, [p1, p2, tip], 3)
        pygame.draw.circle(surf, c, (cx, cy), 40)
        pygame.draw.circle(surf, OUTLINE, (cx, cy), 40, 4)
        pygame.draw.ellipse(surf, a, (36, 64, 56, 30))
        pygame.draw.circle(surf, (255, 255, 255), (48, 56), 9)
        pygame.draw.circle(surf, OUTLINE, (48, 56), 5)
        pygame.draw.circle(surf, (255, 255, 255), (80, 56), 9)
        pygame.draw.circle(surf, OUTLINE, (80, 56), 5)
        pygame.draw.circle(surf, (228, 108, 118), (64, 74), 6)

    elif fid == "f_eel":
        # S-curved wavy eel
        pts = [(22, 42), (44, 24), (72, 34), (58, 66), (86, 86), (112, 72)]
        pygame.draw.lines(surf, OUTLINE, False, pts, 26)
        pygame.draw.lines(surf, c, False, pts, 18)
        pygame.draw.lines(surf, a, False, pts[1:-1], 6)
        pygame.draw.circle(surf, c, (22, 42), 16)
        pygame.draw.circle(surf, OUTLINE, (22, 42), 16, 4)
        pygame.draw.circle(surf, (255, 255, 255), (18, 38), 5)
        pygame.draw.circle(surf, OUTLINE, (17, 38), 3)

    elif fid == "f_ray":
        # Wide diamond stingray with whip tail
        pygame.draw.lines(surf, OUTLINE, False, [(64, 84), (74, 106), (98, 114)], 9)
        pygame.draw.lines(surf, _darken(c, 0.8), False, [(64, 84), (74, 106), (98, 114)], 5)
        wing = [(64, 16), (114, 58), (64, 92), (14, 58)]
        pygame.draw.polygon(surf, c, wing)
        pygame.draw.polygon(surf, OUTLINE, wing, 4)
        inner = [(64, 30), (92, 58), (64, 78), (36, 58)]
        pygame.draw.polygon(surf, a, inner)
        pygame.draw.circle(surf, OUTLINE, (52, 48), 5)
        pygame.draw.circle(surf, OUTLINE, (76, 48), 5)

    elif fid == "f_seahorse":
        # Upright S-curve seahorse with snout and curled tail
        # Snout
        pygame.draw.rect(surf, c, (32, 34, 24, 12), border_radius=5)
        pygame.draw.rect(surf, OUTLINE, (32, 34, 24, 12), 3, border_radius=5)
        # Head
        pygame.draw.circle(surf, c, (64, 36), 18)
        pygame.draw.circle(surf, OUTLINE, (64, 36), 18, 4)
        # Belly & curled tail
        pygame.draw.ellipse(surf, c, (50, 48, 34, 46))
        pygame.draw.ellipse(surf, OUTLINE, (50, 48, 34, 46), 4)
        pygame.draw.ellipse(surf, a, (54, 56, 16, 30))
        pygame.draw.arc(surf, OUTLINE, (48, 82, 34, 34), math.pi * 0.6, math.pi * 2.1, 10)
        pygame.draw.arc(surf, c, (50, 84, 30, 30), math.pi * 0.6, math.pi * 2.1, 5)
        # Dorsal fin
        pygame.draw.polygon(surf, a, [(82, 56), (100, 66), (82, 78)])
        pygame.draw.polygon(surf, OUTLINE, [(82, 56), (100, 66), (82, 78)], 3)
        pygame.draw.circle(surf, (255, 255, 255), (58, 34), 5)
        pygame.draw.circle(surf, OUTLINE, (57, 34), 3)

    elif fid == "f_starfish":
        # 5-pointed starfish
        cx, cy = 64, 66
        pts = []
        for i in range(10):
            ang = -math.pi / 2 + i * (math.pi / 5)
            rad = 50 if i % 2 == 0 else 22
            pts.append((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad))
        pygame.draw.polygon(surf, c, pts)
        pygame.draw.polygon(surf, OUTLINE, pts, 4)
        for i in range(5):
            ang = -math.pi / 2 + i * (2 * math.pi / 5)
            pygame.draw.circle(surf, a, (int(cx + math.cos(ang) * 28), int(cy + math.sin(ang) * 28)), 4)
        pygame.draw.circle(surf, OUTLINE, (55, 62), 4)
        pygame.draw.circle(surf, OUTLINE, (73, 62), 4)


def _draw_hat(surf: pygame.Surface, it: ItemDef) -> None:
    c = it.color
    a = it.accent
    hid = it.id

    if hid == "h_tophat":
        # Tall cylinder top hat + gold ribbon + wide brim
        pygame.draw.rect(surf, c, (34, 20, 60, 72), border_radius=8)
        pygame.draw.rect(surf, OUTLINE, (34, 20, 60, 72), 4, border_radius=8)
        pygame.draw.rect(surf, a, (36, 70, 56, 14))
        pygame.draw.rect(surf, OUTLINE, (36, 70, 56, 14), 3)
        pygame.draw.ellipse(surf, c, (14, 82, 100, 26))
        pygame.draw.ellipse(surf, OUTLINE, (14, 82, 100, 26), 4)

    elif hid == "h_beanie":
        # Dome beanie with ribbed cuff + big fluffy pom-pom
        pygame.draw.circle(surf, a, (64, 24), 16)
        pygame.draw.circle(surf, OUTLINE, (64, 24), 16, 4)
        pygame.draw.ellipse(surf, c, (24, 34, 80, 72))
        pygame.draw.ellipse(surf, OUTLINE, (24, 34, 80, 72), 4)
        pygame.draw.rect(surf, _lighten(c, 0.25), (20, 80, 88, 24), border_radius=10)
        pygame.draw.rect(surf, OUTLINE, (20, 80, 88, 24), 4, border_radius=10)
        for x in (38, 54, 70, 86):
            pygame.draw.line(surf, OUTLINE, (x, 82), (x, 102), 3)

    elif hid == "h_viking":
        # Horned Viking helmet
        # Left & right curved horns
        lhorn = [(34, 62), (12, 46), (14, 22), (28, 36), (40, 48)]
        rhorn = [(94, 62), (116, 46), (114, 22), (100, 36), (88, 48)]
        pygame.draw.polygon(surf, a, lhorn)
        pygame.draw.polygon(surf, OUTLINE, lhorn, 4)
        pygame.draw.polygon(surf, a, rhorn)
        pygame.draw.polygon(surf, OUTLINE, rhorn, 4)
        # Dome
        pygame.draw.ellipse(surf, c, (28, 34, 72, 68))
        pygame.draw.ellipse(surf, OUTLINE, (28, 34, 72, 68), 4)
        # Metal band
        pygame.draw.rect(surf, _darken(c, 0.78), (24, 78, 80, 20), border_radius=8)
        pygame.draw.rect(surf, OUTLINE, (24, 78, 80, 20), 4, border_radius=8)
        pygame.draw.rect(surf, _lighten(c, 0.3), (58, 36, 12, 44))
        pygame.draw.rect(surf, OUTLINE, (58, 36, 12, 44), 3)

    elif hid == "h_wizard":
        # Pointed wizard hat with stars
        pygame.draw.ellipse(surf, c, (12, 82, 104, 28))
        pygame.draw.ellipse(surf, OUTLINE, (12, 82, 104, 28), 4)
        cone = [(28, 90), (66, 12), (100, 90)]
        pygame.draw.polygon(surf, c, cone)
        pygame.draw.polygon(surf, OUTLINE, cone, 4)
        # Star badge
        cx, cy = 64, 62
        spts = []
        for i in range(10):
            ang = -math.pi / 2 + i * math.pi / 5
            r = 16 if i % 2 == 0 else 7
            spts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
        pygame.draw.polygon(surf, a, spts)
        pygame.draw.polygon(surf, OUTLINE, spts, 2)

    elif hid == "h_cap":
        # Baseball cap with long forward visor
        visor = [(58, 72), (116, 78), (114, 94), (56, 94)]
        pygame.draw.polygon(surf, _darken(c, 0.8), visor)
        pygame.draw.polygon(surf, OUTLINE, visor, 4)
        pygame.draw.ellipse(surf, c, (18, 36, 78, 64))
        pygame.draw.ellipse(surf, OUTLINE, (18, 36, 78, 64), 4)
        pygame.draw.rect(surf, a, (18, 78, 76, 18), border_radius=6)
        pygame.draw.rect(surf, OUTLINE, (18, 78, 76, 18), 4, border_radius=6)
        pygame.draw.circle(surf, a, (56, 36), 7)
        pygame.draw.circle(surf, OUTLINE, (56, 36), 7, 3)

    elif hid == "h_fedora":
        # Wide-brim detective fedora with pinched crown
        pygame.draw.ellipse(surf, c, (10, 74, 108, 30))
        pygame.draw.ellipse(surf, OUTLINE, (10, 74, 108, 30), 4)
        crown = [(28, 82), (38, 34), (56, 42), (64, 34), (72, 42), (90, 34), (100, 82)]
        pygame.draw.polygon(surf, c, crown)
        pygame.draw.polygon(surf, OUTLINE, crown, 4)
        pygame.draw.rect(surf, a, (31, 68, 66, 14), border_radius=4)
        pygame.draw.rect(surf, OUTLINE, (31, 68, 66, 14), 3, border_radius=4)


def _draw_arctic(surf: pygame.Surface, it: ItemDef) -> None:
    c = it.color
    a = it.accent
    aid = it.id

    if aid == "a_igloo":
        # Igloo dome with arched entrance & ice block seams
        pygame.draw.ellipse(surf, a, (14, 32, 100, 96))
        pygame.draw.rect(surf, (0, 0, 0, 0), (0, 96, 128, 32))
        pygame.draw.arc(surf, OUTLINE, (14, 32, 100, 126), 0, math.pi, 4)
        pygame.draw.line(surf, OUTLINE, (14, 96), (114, 96), 4)
        # Ice brick lines
        pygame.draw.line(surf, c, (22, 66), (106, 66), 3)
        pygame.draw.line(surf, c, (34, 48), (94, 48), 3)
        pygame.draw.line(surf, c, (46, 48), (46, 66), 3)
        pygame.draw.line(surf, c, (82, 48), (82, 66), 3)
        # Entrance arch
        pygame.draw.ellipse(surf, _darken(c, 0.55), (46, 62, 36, 54))
        pygame.draw.rect(surf, (0, 0, 0, 0), (42, 96, 44, 24))
        pygame.draw.arc(surf, OUTLINE, (46, 62, 36, 68), 0, math.pi, 4)
        pygame.draw.line(surf, OUTLINE, (14, 96), (114, 96), 4)

    elif aid == "a_iceberg":
        # Multi-peak crystal iceberg rising from water
        berg = [(16, 94), (36, 44), (50, 56), (68, 18), (90, 52), (102, 42), (114, 94)]
        pygame.draw.polygon(surf, a, berg)
        shadow = [(68, 18), (90, 52), (102, 42), (114, 94), (66, 94)]
        pygame.draw.polygon(surf, c, shadow)
        pygame.draw.polygon(surf, OUTLINE, berg, 4)
        # Water wave
        pygame.draw.rect(surf, (86, 164, 232), (12, 92, 104, 16), border_radius=8)
        pygame.draw.rect(surf, OUTLINE, (12, 92, 104, 16), 3, border_radius=8)

    elif aid == "a_sled":
        # Wooden winter sled with curved runners
        # Curved runners
        pygame.draw.lines(surf, OUTLINE, False, [(16, 58), (24, 96), (112, 96)], 10)
        pygame.draw.lines(surf, _darken(c, 0.72), False, [(16, 58), (24, 96), (112, 96)], 5)
        # Vertical posts
        for x in (40, 68, 96):
            pygame.draw.line(surf, OUTLINE, (x, 66), (x, 96), 7)
            pygame.draw.line(surf, a, (x, 66), (x, 96), 3)
        # Slatted deck
        pygame.draw.rect(surf, c, (26, 54, 86, 16), border_radius=6)
        pygame.draw.rect(surf, OUTLINE, (26, 54, 86, 16), 4, border_radius=6)
        pygame.draw.line(surf, a, (32, 62), (106, 62), 3)

    elif aid == "a_snowflake":
        # Crisp 6-branched snowflake
        cx, cy = 64, 64
        for i in range(6):
            ang = i * (math.pi / 3)
            ex = cx + math.cos(ang) * 46
            ey = cy + math.sin(ang) * 46
            pygame.draw.line(surf, OUTLINE, (cx, cy), (ex, ey), 10)
            pygame.draw.line(surf, c, (cx, cy), (ex, ey), 5)
            # Side branches
            for frac in (0.55, 0.8):
                bx = cx + math.cos(ang) * 46 * frac
                by = cy + math.sin(ang) * 46 * frac
                for sgn in (-1, 1):
                    bang = ang + sgn * 0.7
                    tx = bx + math.cos(bang) * 14
                    ty = by + math.sin(bang) * 14
                    pygame.draw.line(surf, OUTLINE, (bx, by), (tx, ty), 6)
                    pygame.draw.line(surf, a, (bx, by), (tx, ty), 3)
        pygame.draw.circle(surf, a, (cx, cy), 10)
        pygame.draw.circle(surf, OUTLINE, (cx, cy), 10, 3)

    elif aid == "a_aurora":
        # Rounded night-sky badge with glowing aurora ribbons & stars
        pygame.draw.rect(surf, (46, 58, 98), (16, 16, 96, 96), border_radius=20)
        pygame.draw.rect(surf, OUTLINE, (16, 16, 96, 96), 4, border_radius=20)
        wave1 = [(24, 82), (44, 48), (66, 66), (88, 34), (104, 56)]
        wave2 = [(24, 96), (48, 64), (72, 80), (96, 50), (104, 70)]
        pygame.draw.lines(surf, c, False, wave1, 14)
        pygame.draw.lines(surf, a, False, wave2, 11)
        for sx, sy in ((34, 32), (62, 28), (94, 28)):
            pygame.draw.circle(surf, (255, 244, 176), (sx, sy), 4)

    elif aid == "a_anchor":
        # Classic nautical anchor
        cx = 64
        pygame.draw.circle(surf, OUTLINE, (cx, 26), 13, 6)
        pygame.draw.circle(surf, c, (cx, 26), 13, 3)
        pygame.draw.line(surf, OUTLINE, (cx, 38), (cx, 102), 12)
        pygame.draw.line(surf, c, (cx, 38), (cx, 102), 6)
        pygame.draw.line(surf, OUTLINE, (40, 52), (88, 52), 10)
        pygame.draw.line(surf, c, (40, 52), (88, 52), 5)
        pygame.draw.arc(surf, OUTLINE, (24, 48, 80, 62), math.pi * 1.05, math.pi * 1.95, 12)
        pygame.draw.arc(surf, c, (26, 50, 76, 58), math.pi * 1.05, math.pi * 1.95, 6)
        # Fluke tips
        pygame.draw.polygon(surf, c, [(20, 76), (34, 72), (28, 88)])
        pygame.draw.polygon(surf, OUTLINE, [(20, 76), (34, 72), (28, 88)], 3)
        pygame.draw.polygon(surf, c, [(108, 76), (94, 72), (100, 88)])
        pygame.draw.polygon(surf, OUTLINE, [(108, 76), (94, 72), (100, 88)], 3)


def _draw_number(surf: pygame.Surface, it: ItemDef) -> None:
    """Bold number inside a distinct geometric badge per digit (colorblind-friendly)."""
    c = it.color
    a = it.accent
    idx = it.index
    cx, cy = 64, 64

    if idx == 0:  # 1: Circle
        pygame.draw.circle(surf, c, (cx, cy), 48)
        pygame.draw.circle(surf, a, (cx, cy), 38)
        pygame.draw.circle(surf, OUTLINE, (cx, cy), 48, 4)
    elif idx == 1:  # 2: Rounded square
        pygame.draw.rect(surf, c, (18, 18, 92, 92), border_radius=18)
        pygame.draw.rect(surf, a, (27, 27, 74, 74), border_radius=12)
        pygame.draw.rect(surf, OUTLINE, (18, 18, 92, 92), 4, border_radius=18)
    elif idx == 2:  # 3: Shield / pentagon-down
        pts = [(20, 20), (108, 20), (108, 74), (64, 112), (20, 74)]
        pygame.draw.polygon(surf, c, pts)
        inner = [(30, 30), (98, 30), (98, 70), (64, 100), (30, 70)]
        pygame.draw.polygon(surf, a, inner)
        pygame.draw.polygon(surf, OUTLINE, pts, 4)
    elif idx == 3:  # 4: Diamond
        pts = [(64, 12), (116, 64), (64, 116), (12, 64)]
        pygame.draw.polygon(surf, c, pts)
        inner = [(64, 24), (104, 64), (64, 104), (24, 64)]
        pygame.draw.polygon(surf, a, inner)
        pygame.draw.polygon(surf, OUTLINE, pts, 4)
    elif idx == 4:  # 5: Hexagon
        pts = [(cx + math.cos(i * math.pi / 3) * 50, cy + math.sin(i * math.pi / 3) * 50) for i in range(6)]
        inner = [(cx + math.cos(i * math.pi / 3) * 39, cy + math.sin(i * math.pi / 3) * 39) for i in range(6)]
        pygame.draw.polygon(surf, c, pts)
        pygame.draw.polygon(surf, a, inner)
        pygame.draw.polygon(surf, OUTLINE, pts, 4)
    else:  # 6: Octagon
        pts = [
            (cx + math.cos(math.pi / 8 + i * math.pi / 4) * 50, cy + math.sin(math.pi / 8 + i * math.pi / 4) * 50)
            for i in range(8)
        ]
        inner = [
            (cx + math.cos(math.pi / 8 + i * math.pi / 4) * 39, cy + math.sin(math.pi / 8 + i * math.pi / 4) * 39)
            for i in range(8)
        ]
        pygame.draw.polygon(surf, c, pts)
        pygame.draw.polygon(surf, a, inner)
        pygame.draw.polygon(surf, OUTLINE, pts, 4)

    font = theme.get_font(66, "extrabold")
    label = str(idx + 1)
    txt = font.render(label, True, _darken(c, 0.45))
    surf.blit(txt, txt.get_rect(center=(cx, cy + 2)))


def _draw_flag(surf: pygame.Surface, it: ItemDef) -> None:
    """Distinct flag silhouette + bold letter A..F."""
    c = it.color
    a = it.accent
    idx = it.index
    letter = chr(ord("A") + idx)

    # Flagpole
    pygame.draw.line(surf, OUTLINE, (24, 18), (24, 114), 8)
    pygame.draw.line(surf, (196, 172, 134), (24, 18), (24, 114), 4)
    pygame.draw.circle(surf, (244, 198, 68), (24, 16), 7)
    pygame.draw.circle(surf, OUTLINE, (24, 16), 7, 3)

    if idx == 0:  # A: Classic rectangle
        pts = [(28, 22), (112, 22), (112, 82), (28, 82)]
        lpos = (70, 53)
    elif idx == 1:  # B: Swallowtail
        pts = [(28, 22), (114, 22), (94, 52), (114, 82), (28, 82)]
        lpos = (64, 53)
    elif idx == 2:  # C: Triangular pennant
        pts = [(28, 20), (116, 52), (28, 84)]
        lpos = (58, 53)
    elif idx == 3:  # D: Vertical banner / shield flag
        pts = [(30, 22), (104, 22), (104, 78), (67, 102), (30, 78)]
        lpos = (67, 56)
    elif idx == 4:  # E: Wavy flag
        pts = [(28, 26), (56, 18), (84, 30), (112, 22), (112, 78), (84, 86), (56, 74), (28, 82)]
        lpos = (70, 52)
    else:  # F: Pointed burgee
        pts = [(28, 22), (96, 22), (116, 52), (96, 82), (28, 82)]
        lpos = (68, 53)

    pygame.draw.polygon(surf, c, pts)
    pygame.draw.polygon(surf, OUTLINE, pts, 4)

    font = theme.get_font(48, "extrabold")
    txt_s = font.render(letter, True, (255, 255, 255))
    # Subtle dark outline behind white letter
    txt_o = font.render(letter, True, OUTLINE)
    for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
        surf.blit(txt_o, txt_o.get_rect(center=(lpos[0] + dx, lpos[1] + dy)))
    surf.blit(txt_s, txt_s.get_rect(center=lpos))


def _render_master(it: ItemDef) -> pygame.Surface:
    if it.id in _MASTER_CACHE:
        return _MASTER_CACHE[it.id]
    surf = pygame.Surface((_BASE, _BASE), pygame.SRCALPHA)
    if it.row == 0:
        _draw_penguin(surf, it)
    elif it.row == 1:
        _draw_fish(surf, it)
    elif it.row == 2:
        _draw_hat(surf, it)
    elif it.row == 3:
        _draw_arctic(surf, it)
    elif it.row == 4:
        _draw_number(surf, it)
    else:
        _draw_flag(surf, it)
    _MASTER_CACHE[it.id] = surf
    return surf


def get_item_icon(row: int, index: int, size: int, dimmed: bool = False) -> pygame.Surface:
    """Return cached smooth-scaled icon surface for (row, index) at size x size."""
    it = CATEGORIES[row].items[index]
    key = (it.id, size, dimmed)
    if key in _ICON_CACHE:
        return _ICON_CACHE[key]
    master = _render_master(it)
    scaled = pygame.transform.smoothscale(master, (size, size))
    if dimmed:
        scaled = scaled.copy()
        scaled.set_alpha(95)
    _ICON_CACHE[key] = scaled
    return scaled


def draw_detective_mascot(
    surf: pygame.Surface,
    cx: int,
    cy: int,
    scale: float = 1.0,
    bob: float = 0.0,
    celebrating: bool = False,
) -> None:
    """Draw a larger charming Tuxo Detective penguin for the Menu and Win screens."""
    s = scale
    y = cy + int(bob * s)

    # Soft ground shadow
    sh_w, sh_h = int(76 * s), int(18 * s)
    sh = pygame.Surface((sh_w, sh_h), pygame.SRCALPHA)
    pygame.draw.ellipse(sh, (110, 142, 182, 70), (0, 0, sh_w, sh_h))
    surf.blit(sh, (cx - sh_w // 2, cy + int(52 * s)))

    # Feet
    for dx in (-16, 16):
        r = pygame.Rect(cx + int((dx - 11) * s), y + int(42 * s), int(22 * s), int(13 * s))
        pygame.draw.ellipse(surf, (244, 170, 58), r)
        pygame.draw.ellipse(surf, OUTLINE, r, max(2, int(2.5 * s)))

    # Wings (raised when celebrating!)
    if celebrating:
        lw = pygame.Rect(cx - int(54 * s), y - int(22 * s), int(24 * s), int(42 * s))
        rw = pygame.Rect(cx + int(30 * s), y - int(22 * s), int(24 * s), int(42 * s))
    else:
        lw = pygame.Rect(cx - int(48 * s), y - int(2 * s), int(22 * s), int(42 * s))
        rw = pygame.Rect(cx + int(26 * s), y - int(2 * s), int(22 * s), int(42 * s))
    pygame.draw.ellipse(surf, (52, 146, 152), lw)
    pygame.draw.ellipse(surf, OUTLINE, lw, max(2, int(2.5 * s)))
    pygame.draw.ellipse(surf, (52, 146, 152), rw)
    pygame.draw.ellipse(surf, OUTLINE, rw, max(2, int(2.5 * s)))

    # Body
    body = pygame.Rect(cx - int(38 * s), y - int(36 * s), int(76 * s), int(84 * s))
    pygame.draw.ellipse(surf, (68, 182, 180), body)
    pygame.draw.ellipse(surf, OUTLINE, body, max(2, int(3 * s)))

    # Belly
    belly = pygame.Rect(cx - int(24 * s), y - int(16 * s), int(48 * s), int(56 * s))
    pygame.draw.ellipse(surf, (250, 253, 255), belly)

    # Trench coat collar / scarf
    pygame.draw.polygon(
        surf,
        (222, 174, 96),
        [
            (cx - int(22 * s), y + int(4 * s)),
            (cx, y + int(18 * s)),
            (cx + int(22 * s), y + int(4 * s)),
            (cx + int(18 * s), y + int(16 * s)),
            (cx, y + int(26 * s)),
            (cx - int(18 * s), y + int(16 * s)),
        ],
    )

    # Eyes
    for dx in (-13, 13):
        ex, ey = cx + int(dx * s), y - int(14 * s)
        pygame.draw.circle(surf, (36, 44, 68), (ex, ey), max(3, int(5.5 * s)))
        pygame.draw.circle(surf, (255, 255, 255), (ex + int(2 * s), ey - int(2 * s)), max(1, int(2 * s)))

    # Beak
    beak = [
        (cx - int(7 * s), y - int(4 * s)),
        (cx + int(7 * s), y - int(4 * s)),
        (cx, y + int(7 * s)),
    ]
    pygame.draw.polygon(surf, (248, 174, 58), beak)
    pygame.draw.polygon(surf, OUTLINE, beak, max(1, int(2 * s)))

    # Deerstalker detective hat
    brim = pygame.Rect(cx - int(36 * s), y - int(42 * s), int(72 * s), int(18 * s))
    crown = pygame.Rect(cx - int(26 * s), y - int(58 * s), int(52 * s), int(30 * s))
    pygame.draw.ellipse(surf, (158, 122, 86), brim)
    pygame.draw.ellipse(surf, OUTLINE, brim, max(2, int(2.5 * s)))
    pygame.draw.ellipse(surf, (186, 146, 102), crown)
    pygame.draw.ellipse(surf, OUTLINE, crown, max(2, int(2.5 * s)))

    # Magnifying glass
    mx, my = cx + int(38 * s), y + int(10 * s)
    pygame.draw.line(surf, (118, 78, 48), (mx + int(10 * s), my + int(10 * s)), (mx + int(24 * s), my + int(26 * s)), max(3, int(6 * s)))
    pygame.draw.circle(surf, (206, 240, 255), (mx, my), max(6, int(15 * s)))
    pygame.draw.circle(surf, (238, 188, 68), (mx, my), max(6, int(15 * s)), max(2, int(4 * s)))
    pygame.draw.circle(surf, OUTLINE, (mx, my), max(7, int(16 * s)), max(1, int(2 * s)))


def save_app_icon(path: str) -> None:
    """Render and save a crisp 256x256 Tuxo Detektív app icon."""
    surf = pygame.Surface((256, 256), pygame.SRCALPHA)
    pygame.draw.rect(surf, (208, 234, 254), (10, 10, 236, 236), border_radius=46)
    pygame.draw.rect(surf, (72, 144, 232), (10, 10, 236, 236), 8, border_radius=46)
    # Subtle 2x2 logic grid watermark in background
    for gx in (44, 134):
        for gy in (44, 134):
            pygame.draw.rect(surf, (232, 244, 255), (gx, gy, 76, 76), border_radius=14)
    draw_detective_mascot(surf, 118, 142, scale=1.75)
    pygame.image.save(surf, path)
