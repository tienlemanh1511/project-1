import math
import random

import pygame

from settings import *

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
