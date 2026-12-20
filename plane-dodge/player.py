import pygame

from settings import BLACK, HEIGHT, PLANE_SIZE, RED, WIDTH, YELLOW

def build_sprite(pattern, colors, w_scale=1.55, size=PLANE_SIZE):
    h = len(pattern)
    w = len(pattern[0])
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    for y, row in enumerate(pattern):
        for x, ch in enumerate(row):
            if ch in colors:
                surf.set_at((x, y), colors[ch])
    return pygame.transform.scale(surf, (int(size * w_scale), size))


PLANE_COLORS = {
    "K": BLACK,
    "W": (235, 240, 245),
    "S": (170, 182, 195),
    "R": RED,
    "B": (90, 190, 255),
    "Y": YELLOW,
}

# 1. Level flight (side view)
PLANE_SIDE = build_sprite([
    "   KK            ",
    "  KRRK           ",
    "  KRRK     KKKK  ",
    "  KWWKKKKKKWBBKK ",
    "KKWWWWWWWWWWWWBYK",
    "KRRRRRRRRRWWWWWWK",
    "  KSSSSSSSKKKSSK ",
    "    KRRK    KKKK ",
    "     KK          ",
], PLANE_COLORS)

# 2. Banking LEFT (horizontal, belly visible, full wings & tail)
PLANE_BELLY_H = build_sprite([
    "        KKKK        ",
    "  KK   KRRRRK       ",
    " KRRK  KRRRRK       ",
    " KRRKKKKSSSSKKKK    ",
    "KWWSSSSSSSSSSSSSWK  ",
    "KWWSSSSSSSSSSSSSWYK ",
    "KWWSSSSSSSSSSSSSWK  ",
    " KRRKKKKSSSSKKKK    ",
    " KRRK  KRRRRK       ",
    "  KK   KRRRRK       ",
    "        KKKK        ",
], PLANE_COLORS)

# 3. Banking RIGHT (horizontal, cockpit/top visible, full wings & tail)
PLANE_NOSE_H = build_sprite([
    "        KKKK        ",
    "  KK   KRRRRK       ",
    " KRRK  KRRRRK       ",
    " KRRKKKKWWWWKKKK    ",
    "KWWWWWWWWWWBBBBWWK  ",
    "KWWWWWWWWWWBBBBWYK  ",
    "KWWWWWWWWWWBBBBWWK  ",
    " KRRKKKKWWWWKKKK    ",
    " KRRK  KRRRRK       ",
    "  KK   KRRRRK       ",
    "        KKKK        ",
], PLANE_COLORS)


def reset_game():
    return {
        "x": float(WIDTH // 3),
        "y": float(HEIGHT // 2 - PLANE_SIZE // 2),
        "vy": 0.0,
        "plane_mult": 1.0,
        "boosting": False,
        "bank": "NONE",
        "last_bank_key": "NONE",
        "bank_tap_timer": 0.0,
        "obstacles": [],
        "airport": None,
        "score": 0,
        "state": "START",
        "death_reason": "",
        "scroll": 0.0,
        "timer": 0.0,
        "stage_num": 1,
        "world_mult": 1.0,
    }

