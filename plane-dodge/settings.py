import math
import pygame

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
