import math

import pygame

from obstacles import get_pole_geometry
from settings import *
from ui import draw_hud, draw_start_screen, draw_text_shadow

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


def draw_frame(game, high_score, cur_sprite, draw_rect):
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
