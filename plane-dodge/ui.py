import pygame

from settings import *

def draw_text_shadow(text, font, color, x, y):
    shadow = font.render(text, True, BLACK)
    main = font.render(text, True, color)
    rect = main.get_rect(center=(x, y))
    screen.blit(shadow, (rect.x + 3, rect.y + 3))
    screen.blit(main, rect)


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
