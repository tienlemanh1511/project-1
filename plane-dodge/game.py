import pygame
import sys

import storage as score_storage
from obstacles import get_pole_geometry, spawn_stage_obstacles
from player import PLANE_BELLY_H, PLANE_NOSE_H, PLANE_SIDE, reset_game
from renderer import draw_frame
from settings import *


def run():
    game = reset_game()
    storage = score_storage.ScoreStorage()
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
                    storage.update(game["score"])

                if obs["x"] + obs["w"] < -240:
                    game["obstacles"].remove(obs)

        else:
            game["scroll"] += BASE_WORLD_SPEED * 0.35
            cur_sprite = PLANE_SIDE
            draw_rect = cur_sprite.get_rect(center=(int(game["x"] + PLANE_SIZE // 2), int(game["y"] + PLANE_SIZE // 2)))

        draw_frame(game, storage.high_score, cur_sprite, draw_rect)
