import pygame
import random
import math
import sys

pygame.init()

# Borderless Fullscreen + vsync to prevent tearing/flicker
info = pygame.display.Info()
WIDTH, HEIGHT = info.current_w, info.current_h
screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.NOFRAME, vsync=1)
pygame.display.set_caption("8-Bit Plane Dodge")

clock = pygame.time.Clock()
FPS = 60

# 8-Bit Color Palette
SKY_COLOR = (112, 197, 206)
GROUND_COLOR = (222, 216, 149)
GRASS_COLOR = (115, 191, 46)
RUNWAY_GRAY = (62, 66, 74)
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
YELLOW = (255, 215, 0)
RED = (220, 60, 50)
ORANGE = (255, 140, 0)
GREEN = (75, 210, 100)
TORNADO_GRAY = (115, 128, 140)
TORNADO_LIGHT = (195, 205, 215)

# Concrete & Inductor Coil Palette
CONCRETE_BASE = (148, 153, 156)
CONCRETE_LIGHT = (188, 193, 196)
CONCRETE_SHADOW = (112, 117, 121)
CONCRETE_LINE = (72, 76, 80)
COIL_COPPER = (192, 112, 54)
COIL_HIGHLIGHT = (232, 162, 98)
COIL_DARK = (118, 62, 26)
STEEL_LIGHT = (128, 136, 146)
STEEL_DARK = (74, 80, 90)

# Screen Scaling & Layout
SCALE = HEIGHT / 720.0
GROUND_HEIGHT = int(95 * SCALE)
GROUND_Y = HEIGHT - GROUND_HEIGHT
PLANE_SIZE = int(88 * SCALE)
ONE_UNIT = int(68 * SCALE)  # 1 grid cell unit used for wire clearance

# Volcano Parameters (compact crater & narrow cone angle)
VOLCANO_BASE_H = int(46 * SCALE)
VOLCANO_MOUTH_HALF = int(8 * SCALE)
VOLCANO_HALF_ANGLE = math.radians(5.2)

# Speed & Flight Physics (World: 1.0x -> 2.0x, Plane max: 2.25x)
BASE_WORLD_SPEED = 7.6 * SCALE
PLANE_IDLE_SPEED_MULT = 0.68
PLANE_MAX_SPEED_MULT = 2.25
AIR_DRAG_Y = 0.88
BASE_VY_ACCEL = 1.25 * SCALE

# Stage Durations: Practice 3s, then 10s, 11s, 12s, 13s -> Airport
STAGE_1_END = 3.0
STAGE_2_END = 13.0
STAGE_3_END = 24.0
STAGE_4_END = 36.0
STAGE_5_END = 49.0

font_title = pygame.font.SysFont("consolas", int(52 * SCALE), bold=True)
font_big = pygame.font.SysFont("consolas", int(46 * SCALE), bold=True)
font_med = pygame.font.SysFont("consolas", int(22 * SCALE), bold=True)
font_sm = pygame.font.SysFont("consolas", int(17 * SCALE), bold=True)
font_xs = pygame.font.SysFont("consolas", int(14 * SCALE), bold=True)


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


# ---------- POWER POLE GEOMETRY (SHARED FOR RENDER & HITBOX) ----------
def get_pole_geometry(x, pole_w, arm_y, pos, side):
    """
    Parallelogram cross-arm perspective:
      - LEFT_HIGH: arm slants UP-LEFT (higher, receding depth) -> dodge RIGHT
      - RIGHT_LOW: arm slants DOWN-RIGHT (lower, foreground depth) -> dodge LEFT
    Wire length = pole height minus 1 unit (suspended parabolic curve).
    """
    cx = x + pole_w // 2
    arm_dx = int(76 * SCALE)
    arm_dy = int(28 * SCALE)
    arm_thick = int(12 * SCALE)

    if pos == "BOTTOM":
        pole_top = arm_y - int(26 * SCALE)
        pole_bot = GROUND_Y
    else:
        pole_top = 0
        pole_bot = arm_y + int(26 * SCALE)

    pole_h = pole_bot - pole_top

    if side == "LEFT_HIGH":
        tip_x = cx - arm_dx
        tip_y = arm_y - arm_dy
        arm_poly = [
            (cx, arm_y - arm_thick // 2),
            (tip_x, tip_y - arm_thick // 2),
            (tip_x, tip_y + arm_thick // 2),
            (cx, arm_y + arm_thick // 2),
        ]
        wire_dx = -int(38 * SCALE)
    else:
        tip_x = cx + arm_dx
        tip_y = arm_y + arm_dy
        arm_poly = [
            (cx, arm_y - arm_thick // 2),
            (tip_x, tip_y - arm_thick // 2),
            (tip_x, tip_y + arm_thick // 2),
            (cx, arm_y + arm_thick // 2),
        ]
        wire_dx = int(38 * SCALE)

    # Wire vertical length = pole height - 1 unit, always suspended clear of floor/ceiling
    target_len = max(int(80 * SCALE), pole_h - ONE_UNIT)
    min_margin = int(48 * SCALE)
    if pos == "BOTTOM":
        max_avail = max(int(60 * SCALE), (GROUND_Y - min_margin) - tip_y)
        wire_dy = min(target_len, max_avail)
    else:
        max_avail = max(int(60 * SCALE), tip_y - min_margin)
        wire_dy = -min(target_len, max_avail)

    # Smooth parabolic hang
    wire_pts = []
    steps = 16
    for i in range(steps + 1):
        u = i / steps
        px = tip_x + wire_dx * u
        py = tip_y + wire_dy * (u ** 1.75)
        wire_pts.append((px, py))

    return pole_top, pole_bot, cx, tip_x, tip_y, arm_poly, wire_pts


# ---------- RENDER HELPERS ----------
def draw_text_shadow(text, font, color, x, y):
    shadow = font.render(text, True, BLACK)
    main = font.render(text, True, color)
    rect = main.get_rect(center=(x, y))
    screen.blit(shadow, (rect.x + 3, rect.y + 3))
    screen.blit(main, rect)


def draw_clouds(offset):
    cloud_color = (240, 250, 255)
    for i in range(6):
        cx = int((i * 340 * SCALE - offset * 0.25) % (WIDTH + 250)) - 120
        cy = int((90 + (i % 3) * 65) * SCALE)
        pygame.draw.rect(screen, cloud_color, (cx, cy, int(115 * SCALE), int(36 * SCALE)))
        pygame.draw.rect(screen, cloud_color, (cx + int(20 * SCALE), cy - int(20 * SCALE), int(72 * SCALE), int(24 * SCALE)))


def draw_tornado(x, y_top, y_bot, w):
    h = max(1, y_bot - y_top)
    pts = [
        (x, y_top),
        (x + w, y_top),
        (x + int(w * 0.78), y_bot),
        (x + int(w * 0.22), y_bot),
    ]
    pygame.draw.polygon(screen, TORNADO_GRAY, pts)
    pygame.draw.polygon(screen, BLACK, pts, 3)

    step = int(28 * SCALE)
    for y in range(int(y_top + step // 2), int(y_bot - 6), step):
        ratio = (y - y_top) / h
        lx = x + int(w * 0.22 * ratio) + 4
        rx = x + w - int(w * 0.22 * ratio) - 4
        pygame.draw.line(screen, TORNADO_LIGHT, (lx, y), (rx, y), 3)


def draw_volcano(x, w, plume_h, pos):
    """
    Compact volcano with small crater & narrow beam angle.
    Soft pale orange on the outside, smoothly deepening toward the center
    (no yellow circle, no flickering glare).
    """
    cx = x + w // 2
    base_half = int(32 * SCALE)
    mouth_half = VOLCANO_MOUTH_HALF
    spread = plume_h * math.tan(VOLCANO_HALF_ANGLE)

    if pos == "BOTTOM":
        mouth_y = GROUND_Y - VOLCANO_BASE_H
        plume_end = mouth_y - plume_h
        mound_pts = [
            (cx - base_half, GROUND_Y),
            (cx - mouth_half, mouth_y),
            (cx + mouth_half, mouth_y),
            (cx + base_half, GROUND_Y),
        ]
    else:
        mouth_y = VOLCANO_BASE_H
        plume_end = mouth_y + plume_h
        mound_pts = [
            (cx - base_half, 0),
            (cx - mouth_half, mouth_y),
            (cx + mouth_half, mouth_y),
            (cx + base_half, 0),
        ]

    # Layered translucent beam: pale orange outside -> deeper warm orange inside
    outer_half = mouth_half * 0.75 + spread
    pad = int(12 * SCALE)
    box_x = int(cx - outer_half) - pad
    box_y = int(min(mouth_y, plume_end)) - pad
    box_w = max(1, int(outer_half * 2) + pad * 2)
    box_h = max(1, int(abs(plume_end - mouth_y)) + pad * 2)

    beam_surf = pygame.Surface((box_w, box_h), pygame.SRCALPHA)
    ly_m = mouth_y - box_y
    ly_e = plume_end - box_y
    lx_c = cx - box_x

    layers = [
        (1.00, 0.70, (255, 206, 148, 80)),   # Outer pale soft orange
        (0.72, 0.52, (248, 168, 92, 115)),   # Mid-outer gentle orange
        (0.44, 0.34, (232, 124, 52, 155)),   # Mid-inner warm orange
        (0.18, 0.16, (204, 86, 26, 195)),    # Straight deep orange center
    ]

    for end_frac, mouth_frac, col in layers:
        mh = max(1.0, mouth_half * mouth_frac)
        eh = max(1.5, outer_half * end_frac)
        poly = [
            (lx_c - mh, ly_m),
            (lx_c + mh, ly_m),
            (lx_c + eh, ly_e),
            (lx_c - eh, ly_e),
        ]
        pygame.draw.polygon(beam_surf, col, poly)
        cap_h = max(4, int(10 * SCALE * end_frac))
        pygame.draw.ellipse(
            beam_surf,
            col,
            (int(lx_c - eh), int(ly_e - cap_h // 2), max(2, int(eh * 2)), cap_h),
        )

    screen.blit(beam_surf, (box_x, box_y))

    # Subtle outer boundary lines converging at the crater
    pygame.draw.line(screen, (226, 140, 68), (cx - mouth_half * 0.65, mouth_y), (cx - outer_half, plume_end), 2)
    pygame.draw.line(screen, (226, 140, 68), (cx + mouth_half * 0.65, mouth_y), (cx + outer_half, plume_end), 2)

    # Compact volcano mound (no yellow circle at mouth)
    pygame.draw.polygon(screen, (82, 64, 58), mound_pts)
    pygame.draw.polygon(screen, BLACK, mound_pts, 2)
    pygame.draw.line(screen, (204, 92, 32), (cx - mouth_half + 1, mouth_y), (cx + mouth_half - 1, mouth_y), int(3 * SCALE))


def draw_inductor_coil(cx, cy):
    """Draws an 8-bit copper inductor coil mounted on the concrete pole."""
    cw = int(20 * SCALE)
    ch = int(32 * SCALE)
    rect = pygame.Rect(int(cx - cw // 2), int(cy - ch // 2), cw, ch)

    # Iron core & top/bottom caps
    pygame.draw.rect(screen, STEEL_DARK, rect)
    pygame.draw.rect(screen, STEEL_LIGHT, (rect.x - 2, rect.y - 3, cw + 4, int(5 * SCALE)))
    pygame.draw.rect(screen, STEEL_LIGHT, (rect.x - 2, rect.bottom - 2, cw + 4, int(5 * SCALE)))

    # Copper wire windings
    turns = 6
    step = (ch - int(6 * SCALE)) / turns
    for i in range(turns):
        ty = int(rect.y + int(3 * SCALE) + i * step)
        th = max(2, int(step - 1))
        pygame.draw.rect(screen, COIL_COPPER, (rect.x - 1, ty, cw + 2, th))
        pygame.draw.rect(screen, COIL_HIGHLIGHT, (rect.x + int(cw * 0.2), ty, int(cw * 0.35), max(1, th - 1)))
        pygame.draw.line(screen, COIL_DARK, (rect.x - 1, ty + th), (rect.right + 1, ty + th), 1)

    pygame.draw.rect(screen, BLACK, rect, 2)


def draw_single_wire_pole(x, pole_w, arm_y, pos, side):
    """
    Concrete gray power pole with inductor coil, parallelogram cross-arm for
    instant 3D left/right visual distinction, and suspended parabolic wire.
    No text hints drawn on the obstacle.
    """
    pole_top, pole_bot, cx, tip_x, tip_y, arm_poly, wire_pts = get_pole_geometry(x, pole_w, arm_y, pos, side)
    top_half = int(pole_w * 0.36)
    bot_half = int(pole_w * 0.54)

    if pos == "BOTTOM":
        poly = [
            (cx - top_half, pole_top),
            (cx + top_half, pole_top),
            (cx + bot_half, pole_bot),
            (cx - bot_half, pole_bot),
        ]
        light_poly = [
            (cx - int(top_half * 0.35), pole_top),
            (cx + int(top_half * 0.25), pole_top),
            (cx + int(bot_half * 0.25), pole_bot),
            (cx - int(bot_half * 0.35), pole_bot),
        ]
        shadow_poly = [
            (cx + int(top_half * 0.45), pole_top),
            (cx + top_half, pole_top),
            (cx + bot_half, pole_bot),
            (cx + int(bot_half * 0.45), pole_bot),
        ]
        coil_y = arm_y + int(34 * SCALE)
        brace_y = arm_y + int(22 * SCALE)
    else:
        poly = [
            (cx - bot_half, pole_top),
            (cx + bot_half, pole_top),
            (cx + top_half, pole_bot),
            (cx - top_half, pole_bot),
        ]
        light_poly = [
            (cx - int(bot_half * 0.35), pole_top),
            (cx + int(bot_half * 0.25), pole_top),
            (cx + int(top_half * 0.25), pole_bot),
            (cx - int(top_half * 0.35), pole_bot),
        ]
        shadow_poly = [
            (cx + int(bot_half * 0.45), pole_top),
            (cx + bot_half, pole_top),
            (cx + top_half, pole_bot),
            (cx + int(top_half * 0.45), pole_bot),
        ]
        coil_y = arm_y - int(34 * SCALE)
        brace_y = arm_y - int(22 * SCALE)

    # Helper to draw the slanted parallelogram cross-arm + insulator + parabolic wire
    def _draw_arm_and_wire():
        # Support diagonal strut
        mid_x = (cx + tip_x) // 2
        mid_y = (arm_y + tip_y) // 2
        pygame.draw.line(screen, STEEL_DARK, (cx, brace_y), (mid_x, mid_y), int(3 * SCALE))

        # 3D Parallelogram cross-arm:
        # LEFT_HIGH (receding, higher on left) uses darker cool steel
        # RIGHT_LOW (foreground, lower on right) uses lighter steel with brighter top highlight
        arm_fill = (94, 102, 114) if side == "LEFT_HIGH" else (154, 162, 172)
        arm_edge = (54, 60, 68) if side == "LEFT_HIGH" else (84, 90, 98)
        pygame.draw.polygon(screen, arm_fill, arm_poly)
        pygame.draw.polygon(screen, BLACK, arm_poly, 2)
        # Depth underside edge for stronger 3D parallelogram cue
        pygame.draw.line(screen, arm_edge, arm_poly[2], arm_poly[3], int(3 * SCALE))

        # Ceramic insulator disc stack at arm tip
        ins_w = int(10 * SCALE)
        ins_h = int(14 * SCALE)
        pygame.draw.rect(screen, (162, 92, 62), (tip_x - ins_w // 2, tip_y - ins_h // 2, ins_w, ins_h))
        pygame.draw.rect(screen, BLACK, (tip_x - ins_w // 2, tip_y - ins_h // 2, ins_w, ins_h), 1)

        # Suspended parabolic wire
        wire_w = int(3 * SCALE) if side == "LEFT_HIGH" else int(5 * SCALE)
        wire_col = (44, 48, 54) if side == "LEFT_HIGH" else (22, 24, 28)
        pygame.draw.lines(screen, wire_col, False, wire_pts, wire_w)
        pygame.draw.lines(screen, (112, 118, 126), False, wire_pts, 1)

        # Small metal weight/end-cap on suspended wire tip
        ex, ey = wire_pts[-1]
        pygame.draw.circle(screen, COIL_COPPER, (int(ex), int(ey)), int(4 * SCALE))
        pygame.draw.circle(screen, BLACK, (int(ex), int(ey)), int(4 * SCALE), 1)

    # Layering depth illusion: LEFT_HIGH arm drawn BEHIND concrete pole; RIGHT_LOW drawn IN FRONT
    if side == "LEFT_HIGH":
        _draw_arm_and_wire()

    # Concrete pole shaft
    pygame.draw.polygon(screen, CONCRETE_BASE, poly)
    pygame.draw.polygon(screen, CONCRETE_LIGHT, light_poly)
    pygame.draw.polygon(screen, CONCRETE_SHADOW, shadow_poly)
    pygame.draw.polygon(screen, CONCRETE_LINE, poly, 2)

    # Concrete section joints
    step = int(66 * SCALE)
    for gy in range(int(pole_top + step), int(pole_bot - 12), step):
        pygame.draw.line(screen, CONCRETE_SHADOW, (cx - top_half, gy), (cx + top_half, gy), 2)

    # Pole clamp ring
    pygame.draw.rect(screen, STEEL_DARK, (cx - top_half - 2, arm_y - int(5 * SCALE), top_half * 2 + 4, int(10 * SCALE)))
    pygame.draw.rect(screen, BLACK, (cx - top_half - 2, arm_y - int(5 * SCALE), top_half * 2 + 4, int(10 * SCALE)), 1)

    # Inductor coil mounted beside the pole shaft
    coil_x = cx + (int(pole_w * 0.65) if side == "LEFT_HIGH" else -int(pole_w * 0.65))
    pygame.draw.line(screen, STEEL_DARK, (cx, coil_y), (coil_x, coil_y), int(4 * SCALE))
    draw_inductor_coil(coil_x, coil_y)

    if side == "RIGHT_LOW":
        _draw_arm_and_wire()


def draw_airport(ax, aw):
    tower_x = ax + int(aw * 0.72)
    tower_w = int(68 * SCALE)
    tower_h = int(175 * SCALE)
    pygame.draw.rect(screen, (210, 215, 222), (tower_x, GROUND_Y - tower_h, tower_w, tower_h))
    pygame.draw.rect(screen, BLACK, (tower_x, GROUND_Y - tower_h, tower_w, tower_h), 3)

    cab_w = int(104 * SCALE)
    cab_h = int(46 * SCALE)
    cab_x = tower_x + tower_w // 2 - cab_w // 2
    cab_y = GROUND_Y - tower_h - cab_h + int(6 * SCALE)
    pygame.draw.rect(screen, (85, 185, 245), (cab_x, cab_y, cab_w, cab_h))
    pygame.draw.rect(screen, BLACK, (cab_x, cab_y, cab_w, cab_h), 3)
    pygame.draw.line(screen, BLACK, (tower_x + tower_w // 2, cab_y), (tower_x + tower_w // 2, cab_y - int(28 * SCALE)), 3)
    pygame.draw.circle(screen, RED, (tower_x + tower_w // 2, cab_y - int(30 * SCALE)), int(5 * SCALE))

    runway_h = int(34 * SCALE)
    pygame.draw.rect(screen, RUNWAY_GRAY, (ax, GROUND_Y - int(8 * SCALE), aw, runway_h))
    pygame.draw.rect(screen, BLACK, (ax, GROUND_Y - int(8 * SCALE), aw, runway_h), 3)
    for sx in range(int(ax + 30 * SCALE), int(ax + aw - 30 * SCALE), int(65 * SCALE)):
        pygame.draw.rect(screen, WHITE, (sx, GROUND_Y + int(6 * SCALE), int(34 * SCALE), int(6 * SCALE)))

    lbl = font_med.render("AIRPORT - LAND HERE!", True, GREEN)
    screen.blit(lbl, (ax + int(30 * SCALE), GROUND_Y - int(58 * SCALE)))


# ---------- START SCREEN VISUAL KEYBOARD / ARROW GUIDE ----------
def draw_keycap(x, y, w, h, label="", arrow_dir=None, accent=WHITE):
    """Draws a crisp 8-bit 3D keycap with optional arrow glyph."""
    depth = int(6 * SCALE)
    # Shadow / bottom base
    pygame.draw.rect(screen, (45, 50, 58), (x, y + depth, w, h), border_radius=6)
    pygame.draw.rect(screen, BLACK, (x, y + depth, w, h), 2, border_radius=6)
    # Top key face
    pygame.draw.rect(screen, (238, 242, 246), (x, y, w, h), border_radius=6)
    pygame.draw.rect(screen, accent, (x + 3, y + 3, w - 6, h - 6), 2, border_radius=4)
    pygame.draw.rect(screen, BLACK, (x, y, w, h), 2, border_radius=6)

    cx = x + w // 2
    cy = y + h // 2
    if arrow_dir is not None:
        s = int(11 * SCALE)
        if arrow_dir == "UP":
            pts = [(cx, cy - s), (cx - s, cy + s // 2), (cx + s, cy + s // 2)]
        elif arrow_dir == "DOWN":
            pts = [(cx, cy + s), (cx - s, cy - s // 2), (cx + s, cy - s // 2)]
        elif arrow_dir == "LEFT":
            pts = [(cx - s, cy), (cx + s // 2, cy - s), (cx + s // 2, cy + s)]
        else:
            pts = [(cx + s, cy), (cx - s // 2, cy - s), (cx - s // 2, cy + s)]
        pygame.draw.polygon(screen, (30, 34, 42), pts)
    elif label:
        txt = font_sm.render(label, True, (25, 28, 34))
        screen.blit(txt, txt.get_rect(center=(cx, cy)))


def draw_start_screen():
    draw_text_shadow("8-BIT PLANE DODGE", font_title, YELLOW, WIDTH // 2, int(110 * SCALE))

    # Semi-transparent English control guide panel
    panel_w = int(760 * SCALE)
    panel_h = int(285 * SCALE)
    panel_x = WIDTH // 2 - panel_w // 2
    panel_y = int(175 * SCALE)

    panel = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
    pygame.draw.rect(panel, (22, 32, 44, 195), (0, 0, panel_w, panel_h), border_radius=12)
    pygame.draw.rect(panel, (255, 215, 0, 220), (0, 0, panel_w, panel_h), 3, border_radius=12)
    screen.blit(panel, (panel_x, panel_y))

    hdr = font_med.render("FLIGHT CONTROLS", True, YELLOW)
    screen.blit(hdr, hdr.get_rect(center=(WIDTH // 2, panel_y + int(30 * SCALE))))

    # Left side of panel: SHIFT key
    shift_w = int(130 * SCALE)
    shift_h = int(50 * SCALE)
    shift_x = panel_x + int(55 * SCALE)
    shift_y = panel_y + int(110 * SCALE)
    draw_keycap(shift_x, shift_y, shift_w, shift_h, label="SHIFT", accent=ORANGE)

    s_txt1 = font_sm.render("HOLD: Thrust Forward", True, WHITE)
    s_txt2 = font_xs.render("RELEASE: Drift Back (Don't fall off!)", True, (255, 185, 110))
    screen.blit(s_txt1, (shift_x - int(15 * SCALE), shift_y + shift_h + int(18 * SCALE)))
    screen.blit(s_txt2, (shift_x - int(35 * SCALE), shift_y + shift_h + int(42 * SCALE)))

    # Right side of panel: Inverted-T Arrow Keys diagram
    kw = int(52 * SCALE)
    kh = int(48 * SCALE)
    gap = int(8 * SCALE)
    arrow_cx = panel_x + int(535 * SCALE)
    up_x = arrow_cx - kw // 2
    up_y = panel_y + int(76 * SCALE)
    row_y = up_y + kh + gap

    draw_keycap(up_x, up_y, kw, kh, arrow_dir="UP", accent=GREEN)
    draw_keycap(up_x, row_y, kw, kh, arrow_dir="DOWN", accent=GREEN)
    draw_keycap(up_x - kw - gap, row_y, kw, kh, arrow_dir="LEFT", accent=(90, 190, 255))
    draw_keycap(up_x + kw + gap, row_y, kw, kh, arrow_dir="RIGHT", accent=(90, 190, 255))

    # Arrow key callout labels in English
    lbl_ud = font_sm.render("UP / DOWN: Altitude", True, GREEN)
    lbl_lr = font_sm.render("LEFT / RIGHT: Bank Roll", True, (130, 215, 255))
    lbl_lock = font_xs.render("(Banking locks altitude)", True, (195, 205, 215))
    screen.blit(lbl_ud, (arrow_cx - lbl_ud.get_width() // 2, panel_y + int(50 * SCALE)))
    screen.blit(lbl_lr, (arrow_cx - lbl_lr.get_width() // 2, row_y + kh + int(18 * SCALE)))
    screen.blit(lbl_lock, (arrow_cx - lbl_lock.get_width() // 2, row_y + kh + int(42 * SCALE)))

    # Bottom concise English legend for obstacles
    tip = font_xs.render("Tornado: Avoid  |  Volcano: Bank Roll  |  High-Left Wire: Bank Right  |  Low-Right Wire: Bank Left", True, (220, 232, 242))
    screen.blit(tip, tip.get_rect(center=(WIDTH // 2, panel_y + panel_h - int(18 * SCALE))))

    draw_text_shadow("PRESS SPACE TO START  |  ESC TO QUIT", font_med, WHITE, WIDTH // 2, panel_y + panel_h + int(48 * SCALE))


def draw_hud(stage_num, total_time, world_mult, plane_mult, boosting):
    x, y = int(28 * SCALE), int(22 * SCALE)
    st_col = GREEN if boosting else ORANGE
    lbl1 = font_sm.render(f"WORLD: {world_mult:.2f}x  |  PLANE: {plane_mult:.2f}x", True, st_col)
    screen.blit(lbl1, (x, y))

    lbl2 = font_sm.render(f"TIME: {total_time:.1f}s / {STAGE_5_END:.0f}s", True, WHITE)
    screen.blit(lbl2, (x, y + int(24 * SCALE)))

    stage_str = f"STAGE {stage_num}/5" if stage_num <= 5 else "APPROACH"
    p_lbl = font_sm.render(stage_str, True, YELLOW)
    screen.blit(p_lbl, (WIDTH - p_lbl.get_width() - int(28 * SCALE), y))


# ---------- OBSTACLE SPAWNERS ----------
def make_volcano(x, pos, max_plume=None):
    w = int(68 * SCALE)
    hi = max_plume if max_plume else int(380 * SCALE)
    lo = min(hi, int(230 * SCALE))
    plume_h = random.randint(lo, hi)
    return {"kind": "volcano", "x": x, "w": w, "plume_h": plume_h, "pos": pos, "passed": False}


def make_wire_pole(x, pos, side=None, arm_y=None):
    pole_w = int(26 * SCALE)
    if side is None:
        side = random.choice(["LEFT_HIGH", "RIGHT_LOW"])
    if arm_y is None:
        if pos == "BOTTOM":
            arm_y = random.randint(int(200 * SCALE), int(300 * SCALE))
        else:
            arm_y = random.randint(int(290 * SCALE), int(395 * SCALE))
    return {
        "kind": "wire_pole", "x": x, "w": pole_w, "arm_y": arm_y,
        "pos": pos, "side": side, "passed": False,
    }


def spawn_stage_obstacles(stage_kind):
    x0 = WIDTH + 130
    items = []

    if stage_kind == "TORNADO":
        count = random.choice([1, 2])
        w = int(66 * SCALE)
        gap = int(235 * SCALE)
        if count == 1:
            if random.choice([True, False]):
                top_h = random.randint(int(120 * SCALE), GROUND_Y - gap - int(60 * SCALE))
                items.append({"kind": "tornado", "x": x0, "w": w, "y_top": 0, "y_bot": top_h, "passed": False})
            else:
                bot_y = random.randint(gap + int(60 * SCALE), GROUND_Y - int(120 * SCALE))
                items.append({"kind": "tornado", "x": x0, "w": w, "y_top": bot_y, "y_bot": GROUND_Y, "passed": False})
        else:
            gap_top = random.randint(int(110 * SCALE), GROUND_Y - gap - int(110 * SCALE))
            items.append({"kind": "tornado", "x": x0, "w": w, "y_top": 0, "y_bot": gap_top, "passed": False})
            items.append({"kind": "tornado", "x": x0, "w": w, "y_top": gap_top + gap, "y_bot": GROUND_Y, "passed": False})

    elif stage_kind == "VOLCANO":
        mode = random.choice(["ONE", "PAIR_SAME_X", "PAIR_STAGGER"])
        if mode == "ONE":
            items.append(make_volcano(x0, random.choice(["TOP", "BOTTOM"])))
        elif mode == "PAIR_SAME_X":
            items.append(make_volcano(x0, "TOP", max_plume=int(245 * SCALE)))
            items.append(make_volcano(x0, "BOTTOM", max_plume=int(245 * SCALE)))
        else:
            p1 = random.choice(["TOP", "BOTTOM"])
            p2 = "BOTTOM" if p1 == "TOP" else "TOP"
            items.append(make_volcano(x0, p1))
            items.append(make_volcano(x0 + int(220 * SCALE), p2))

    elif stage_kind == "WIRE_POLE":
        mode = random.choice(["ONE", "PAIR_SAME_X", "PAIR_STAGGER"])
        if mode == "ONE":
            items.append(make_wire_pole(x0, random.choice(["TOP", "BOTTOM"])))
        elif mode == "PAIR_SAME_X":
            same_side = random.choice(["LEFT_HIGH", "RIGHT_LOW"])
            items.append(make_wire_pole(x0, "TOP", side=same_side, arm_y=int(255 * SCALE)))
            items.append(make_wire_pole(x0, "BOTTOM", side=same_side, arm_y=GROUND_Y - int(255 * SCALE)))
        else:
            p1 = random.choice(["TOP", "BOTTOM"])
            p2 = "BOTTOM" if p1 == "TOP" else "TOP"
            items.append(make_wire_pole(x0, p1))
            items.append(make_wire_pole(x0 + int(260 * SCALE), p2))

    elif stage_kind == "FINAL_COMBO":
        k1, k2 = random.sample(["TORNADO", "VOLCANO", "WIRE_POLE"], 2)
        stagger = random.choice([0, int(210 * SCALE)])
        gap = int(240 * SCALE)

        if "TORNADO" in (k1, k2):
            other = k2 if k1 == "TORNADO" else k1
            w = int(66 * SCALE)
            t_on_top = random.choice([True, False])
            if t_on_top:
                t_bot = random.randint(int(130 * SCALE), GROUND_Y - gap - int(90 * SCALE))
                items.append({"kind": "tornado", "x": x0, "w": w, "y_top": 0, "y_bot": t_bot, "passed": False})
                other_pos = "BOTTOM"
            else:
                t_top = random.randint(gap + int(90 * SCALE), GROUND_Y - int(130 * SCALE))
                items.append({"kind": "tornado", "x": x0, "w": w, "y_top": t_top, "y_bot": GROUND_Y, "passed": False})
                other_pos = "TOP"

            ox = x0 + stagger
            if other == "VOLCANO":
                items.append(make_volcano(ox, other_pos, max_plume=int(240 * SCALE)))
            else:
                items.append(make_wire_pole(ox, other_pos))
        else:
            p1 = random.choice(["TOP", "BOTTOM"])
            p2 = "BOTTOM" if p1 == "TOP" else "TOP"
            items.append(make_volcano(x0, p1, max_plume=int(245 * SCALE)))
            items.append(make_wire_pole(x0 + stagger, p2))

    return items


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


game = reset_game()
high_score = 0

while True:
    dt = clock.tick(FPS) / 1000.0
    keys = pygame.key.get_pressed()

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                pygame.quit()
                sys.exit()
            if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                if game["state"] == "START":
                    game["state"] = "PLAYING"
                elif game["state"] in ("GAMEOVER", "WIN"):
                    game = reset_game()
                    game["state"] = "PLAYING"
            # Instantaneous bank-roll response on KEYDOWN
            if game["state"] == "PLAYING":
                if event.key == pygame.K_LEFT:
                    game["last_bank_key"] = "LEFT"
                    game["bank_tap_timer"] = 0.11
                    game["vy"] = 0.0
                elif event.key == pygame.K_RIGHT:
                    game["last_bank_key"] = "RIGHT"
                    game["bank_tap_timer"] = 0.11
                    game["vy"] = 0.0

    if game["state"] == "PLAYING":
        game["timer"] += dt
        t = game["timer"]

        # 1. Stage progression & world speed (1.0x -> 2.0x)
        if t < STAGE_1_END:
            game["stage_num"] = 1
            game["world_mult"] = 1.00
            spawn_kind = None
        elif t < STAGE_2_END:
            game["stage_num"] = 2
            game["world_mult"] = 1.25
            spawn_kind = "TORNADO"
        elif t < STAGE_3_END:
            game["stage_num"] = 3
            game["world_mult"] = 1.50
            spawn_kind = "VOLCANO"
        elif t < STAGE_4_END:
            game["stage_num"] = 4
            game["world_mult"] = 1.75
            spawn_kind = "WIRE_POLE"
        elif t < STAGE_5_END:
            game["stage_num"] = 5
            game["world_mult"] = 2.00
            spawn_kind = "FINAL_COMBO"
        else:
            game["stage_num"] = 6
            game["world_mult"] = 1.15
            spawn_kind = None
            if game["airport"] is None and not game["obstacles"]:
                game["airport"] = {"x": float(WIDTH + 80), "w": int(WIDTH * 1.15)}

        world_mult = game["world_mult"]
        cur_scroll = BASE_WORLD_SPEED * world_mult

        # 2. Horizontal speed via SHIFT (max 2.25x)
        game["boosting"] = keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]
        if game["boosting"]:
            target_mult = min(PLANE_MAX_SPEED_MULT, max(world_mult + 0.35, 1.45))
            if world_mult >= 2.0:
                target_mult = PLANE_MAX_SPEED_MULT
            game["plane_mult"] += (target_mult - game["plane_mult"]) * min(1.0, dt * 6.5)
        else:
            game["plane_mult"] += (PLANE_IDLE_SPEED_MULT - game["plane_mult"]) * min(1.0, dt * 8.0)

        game["x"] += (game["plane_mult"] - world_mult) * BASE_WORLD_SPEED
        max_x = WIDTH - int(PLANE_SIZE * 1.7)
        if game["x"] > max_x:
            game["x"] = max_x

        sensitivity = 1.0 + max(0.0, (game["plane_mult"] - 1.0)) * 0.75

        # 3. Instant bank roll (LEFT / RIGHT)
        left_held = keys[pygame.K_LEFT]
        right_held = keys[pygame.K_RIGHT]
        if game["bank_tap_timer"] > 0.0:
            game["bank_tap_timer"] = max(0.0, game["bank_tap_timer"] - dt)

        if left_held and right_held:
            game["bank"] = game["last_bank_key"]
        elif left_held:
            game["bank"] = "LEFT"
            game["last_bank_key"] = "LEFT"
        elif right_held:
            game["bank"] = "RIGHT"
            game["last_bank_key"] = "RIGHT"
        elif game["bank_tap_timer"] > 0.0 and game["last_bank_key"] in ("LEFT", "RIGHT"):
            game["bank"] = game["last_bank_key"]
        else:
            game["bank"] = "NONE"

        # 4. Altitude control: locked while banking
        if game["bank"] != "NONE":
            game["vy"] = 0.0
        else:
            if keys[pygame.K_UP]:
                game["vy"] -= BASE_VY_ACCEL * sensitivity
            if keys[pygame.K_DOWN]:
                game["vy"] += BASE_VY_ACCEL * sensitivity
            game["vy"] *= AIR_DRAG_Y
            game["y"] += game["vy"]

        # Active sprite & hitboxes
        if game["bank"] == "LEFT":
            cur_sprite = PLANE_BELLY_H
        elif game["bank"] == "RIGHT":
            cur_sprite = PLANE_NOSE_H
        else:
            cur_sprite = PLANE_SIDE

        draw_rect = cur_sprite.get_rect(center=(int(game["x"] + PLANE_SIZE // 2), int(game["y"] + PLANE_SIZE // 2)))
        plane_rect = draw_rect.inflate(-int(8 * SCALE), -int(8 * SCALE))

        core_w = max(int(24 * SCALE), plane_rect.width - int(74 * SCALE))
        core_rect = pygame.Rect(0, 0, core_w, plane_rect.height - int(8 * SCALE))
        core_rect.center = plane_rect.center

        # Boundary checks
        if draw_rect.right < 0:
            game["state"] = "GAMEOVER"
            game["death_reason"] = "DRIFTED OFF SCREEN!"
        elif draw_rect.top < 0:
            game["state"] = "GAMEOVER"
            game["death_reason"] = "FLEW OUT OF BOUNDS!"

        # Ground & Runway landing check
        if draw_rect.bottom >= GROUND_Y:
            if game["airport"] is not None:
                ax, aw = game["airport"]["x"], game["airport"]["w"]
                if ax <= draw_rect.centerx <= ax + aw:
                    game["state"] = "WIN"
                else:
                    game["state"] = "GAMEOVER"
                    game["death_reason"] = "MISSED THE RUNWAY!"
            else:
                game["state"] = "GAMEOVER"
                game["death_reason"] = "CRASHED INTO GROUND!"

        game["scroll"] += cur_scroll

        # 5. Spawn obstacles
        if spawn_kind is not None:
            spacing = int(430 * SCALE * (0.8 + 0.25 * world_mult))
            can_spawn = (not game["obstacles"]) or (max(o["x"] + o["w"] for o in game["obstacles"]) < WIDTH - spacing)
            if can_spawn:
                game["obstacles"].extend(spawn_stage_obstacles(spawn_kind))

        if game["airport"] is not None and game["airport"]["x"] > int(WIDTH * 0.05):
            game["airport"]["x"] -= cur_scroll

        # 6. Obstacle movement & collisions
        for obs in game["obstacles"][:]:
            obs["x"] -= cur_scroll

            if obs["kind"] == "tornado":
                t_rect = pygame.Rect(obs["x"], obs["y_top"], obs["w"], obs["y_bot"] - obs["y_top"])
                if plane_rect.colliderect(t_rect):
                    game["state"] = "GAMEOVER"
                    game["death_reason"] = "HIT A TORNADO!"

            elif obs["kind"] == "volcano":
                cx = obs["x"] + obs["w"] // 2
                if obs["pos"] == "BOTTOM":
                    mouth_y = GROUND_Y - VOLCANO_BASE_H
                    y_min, y_max = mouth_y - obs["plume_h"], mouth_y
                    mound_rect = pygame.Rect(cx - int(24 * SCALE), mouth_y, int(48 * SCALE), VOLCANO_BASE_H)
                else:
                    mouth_y = VOLCANO_BASE_H
                    y_min, y_max = mouth_y, mouth_y + obs["plume_h"]
                    mound_rect = pygame.Rect(cx - int(24 * SCALE), 0, int(48 * SCALE), VOLCANO_BASE_H)

                hit_volcano = False
                if core_rect.bottom > y_min and core_rect.top < y_max:
                    sample_y = max(y_min, min(y_max, core_rect.centery))
                    dist = abs(sample_y - mouth_y)
                    half_w = VOLCANO_MOUTH_HALF * 0.65 + dist * math.tan(VOLCANO_HALF_ANGLE)
                    if core_rect.right > cx - half_w and core_rect.left < cx + half_w:
                        hit_volcano = True
                elif core_rect.colliderect(mound_rect):
                    hit_volcano = True

                if hit_volcano and game["bank"] == "NONE":
                    game["state"] = "GAMEOVER"
                    game["death_reason"] = "HIT VOLCANO BEAM!"

            elif obs["kind"] == "wire_pole":
                _, _, _, _, _, _, wire_pts = get_pole_geometry(obs["x"], obs["w"], obs["arm_y"], obs["pos"], obs["side"])
                wire_hit_rect = plane_rect.inflate(int(6 * SCALE), int(6 * SCALE))
                touched_wire = False
                for i in range(len(wire_pts) - 1):
                    if wire_hit_rect.clipline(wire_pts[i], wire_pts[i + 1]):
                        touched_wire = True
                        break
                req_bank = "RIGHT" if obs["side"] == "LEFT_HIGH" else "LEFT"
                if touched_wire and game["bank"] != req_bank:
                    game["state"] = "GAMEOVER"
                    game["death_reason"] = "HIT POWER LINE!"

            if not obs["passed"] and obs["x"] + obs["w"] < draw_rect.left:
                obs["passed"] = True
                game["score"] += 1
                if game["score"] > high_score:
                    high_score = game["score"]

            if obs["x"] + obs["w"] < -240:
                game["obstacles"].remove(obs)

    else:
        game["scroll"] += BASE_WORLD_SPEED * 0.35
        cur_sprite = PLANE_SIDE
        draw_rect = cur_sprite.get_rect(center=(int(game["x"] + PLANE_SIZE // 2), int(game["y"] + PLANE_SIZE // 2)))

    # ---------- RENDER ----------
    screen.fill(SKY_COLOR)
    draw_clouds(game["scroll"])

    for obs in game["obstacles"]:
        if obs["kind"] == "tornado":
            draw_tornado(obs["x"], obs["y_top"], obs["y_bot"], obs["w"])
        elif obs["kind"] == "volcano":
            draw_volcano(obs["x"], obs["w"], obs["plume_h"], obs["pos"])
        elif obs["kind"] == "wire_pole":
            draw_single_wire_pole(obs["x"], obs["w"], obs["arm_y"], obs["pos"], obs["side"])

    # Ground
    pygame.draw.rect(screen, GROUND_COLOR, (0, GROUND_Y, WIDTH, GROUND_HEIGHT))
    pygame.draw.rect(screen, GRASS_COLOR, (0, GROUND_Y, WIDTH, int(22 * SCALE)))
    pygame.draw.line(screen, BLACK, (0, GROUND_Y), (WIDTH, GROUND_Y), 4)

    # Airport
    if game["airport"] is not None:
        draw_airport(game["airport"]["x"], game["airport"]["w"])

    # Thruster flame while holding SHIFT
    if game["state"] == "PLAYING" and game["boosting"]:
        fx = draw_rect.left - int(18 * SCALE)
        fy = draw_rect.centery
        pygame.draw.rect(screen, ORANGE, (fx, fy - int(10 * SCALE), int(22 * SCALE), int(20 * SCALE)))
        pygame.draw.rect(screen, YELLOW, (fx + int(8 * SCALE), fy - int(6 * SCALE), int(14 * SCALE), int(12 * SCALE)))

    # Plane
    screen.blit(cur_sprite, draw_rect)

    # UI Overlays (100% English)
    if game["state"] == "START":
        draw_start_screen()
    elif game["state"] == "PLAYING":
        draw_hud(game["stage_num"], game["timer"], game["world_mult"], game["plane_mult"], game["boosting"])
        draw_text_shadow(str(game["score"]), font_big, WHITE, WIDTH // 2, int(52 * SCALE))
    elif game["state"] == "GAMEOVER":
        draw_text_shadow("GAME OVER", font_title, (255, 90, 90), WIDTH // 2, HEIGHT // 2 - int(90 * SCALE))
        draw_text_shadow(game["death_reason"], font_med, YELLOW, WIDTH // 2, HEIGHT // 2 - int(25 * SCALE))
        draw_text_shadow(f"SCORE: {game['score']}   |   BEST: {high_score}", font_med, WHITE, WIDTH // 2, HEIGHT // 2 + int(25 * SCALE))
        draw_text_shadow("PRESS SPACE TO RETRY  |  ESC TO QUIT", font_med, YELLOW, WIDTH // 2, HEIGHT // 2 + int(80 * SCALE))
    elif game["state"] == "WIN":
        draw_text_shadow("TOUCHDOWN! YOU WIN!", font_title, GREEN, WIDTH // 2, HEIGHT // 2 - int(80 * SCALE))
        draw_text_shadow(f"SCORE: {game['score']}   |   BEST: {high_score}", font_med, YELLOW, WIDTH // 2, HEIGHT // 2)
        draw_text_shadow("PRESS SPACE TO PLAY AGAIN  |  ESC TO QUIT", font_med, WHITE, WIDTH // 2, HEIGHT // 2 + int(65 * SCALE))

    pygame.display.flip()