"""ゲームのルールをまとめた、ブラウザ上で動くPythonモジュール。"""

import json
import random

PLAYER_SPEED = 7.0
BULLET_SPEED = 19.0
ENEMY_SPEED = 4.0
SPAWN_INTERVAL = 0.85
PLAYER_MAX_HEALTH = 3

PLAYER_Z = 3.5


def reset_game():
    """ゲーム状態を初期状態に戻す。"""
    global game
    game = {
        "player": {"x": 0.0, "y": -3.2, "health": PLAYER_MAX_HEALTH},
        "bullets": [],
        "enemies": [],
        "score": 0,
        "game_over": False,
        "spawn_timer": 0.4,
        "next_id": 1,
    }


def _new_id():
    global game
    entity_id = game["next_id"]
    game["next_id"] += 1
    return entity_id


def _snapshot():
    """JavaScriptに渡す画面用データだけを取り出す。"""
    return json.dumps(
        {
            "player": game["player"],
            "bullets": game["bullets"],
            "enemies": game["enemies"],
            "score": game["score"],
            "game_over": game["game_over"],
        }
    )


def update_game(delta_time, input_json):
    """入力と経過時間を受け取り、1フレーム分ゲームを進める。"""
    global game
    controls = json.loads(input_json)
    dt = max(0.0, min(float(delta_time), 0.05))

    if game["game_over"]:
        if controls.get("restart"):
            reset_game()
        return _snapshot()

    player = game["player"]
    x_direction = int(controls.get("right", False)) - int(controls.get("left", False))
    y_direction = int(controls.get("up", False)) - int(controls.get("down", False))

    if x_direction and y_direction:
        x_direction *= 0.7071
        y_direction *= 0.7071

    player["x"] += x_direction * PLAYER_SPEED * dt
    player["y"] += y_direction * PLAYER_SPEED * dt
    player["x"] = max(-controls.get("limit_x", 5.5), min(controls.get("limit_x", 5.5), player["x"]))
    player["y"] = max(-3.8, min(3.8, player["y"]))

    game["spawn_timer"] -= dt
    if game["spawn_timer"] <= 0:
        game["enemies"].append(
            {
                "id": _new_id(),
                "x": random.uniform(-controls.get("limit_x", 5.5), controls.get("limit_x", 5.5)),
                "y": random.uniform(-3.6, 3.6),
                "z": -18.0,
                "spin": random.uniform(-2.0, 2.0),
            }
        )
        game["spawn_timer"] = max(0.32, SPAWN_INTERVAL - game["score"] * 0.002)

    if controls.get("fire"):
        if not game["bullets"] or game.get("fire_cooldown", 0.0) <= 0:
            game["bullets"].append(
                {
                    "id": _new_id(),
                    "x": player["x"],
                    "y": player["y"] + 0.45,
                    "z": PLAYER_Z - 0.3,
                }
            )
            game["fire_cooldown"] = 0.2
    game["fire_cooldown"] = max(0.0, game.get("fire_cooldown", 0.0) - dt)

    for bullet in game["bullets"]:
        bullet["z"] -= BULLET_SPEED * dt

    for enemy in game["enemies"]:
        enemy["z"] += ENEMY_SPEED * dt

    hit_enemy_ids = set()
    remaining_bullets = []
    for bullet in game["bullets"]:
        hit_id = None
        for enemy in game["enemies"]:
            close_x = abs(bullet["x"] - enemy["x"]) < 0.8
            close_y = abs(bullet["y"] - enemy["y"]) < 0.8
            close_z = abs(bullet["z"] - enemy["z"]) < 0.65
            if enemy["id"] not in hit_enemy_ids and close_x and close_y and close_z:
                hit_id = enemy["id"]
                break

        if hit_id is not None:
            hit_enemy_ids.add(hit_id)
            game["score"] += 10
        elif bullet["z"] > -21:
            remaining_bullets.append(bullet)
    game["bullets"] = remaining_bullets

    remaining_enemies = []
    for enemy in game["enemies"]:
        if enemy["id"] in hit_enemy_ids:
            continue

        near_player = abs(enemy["z"] - PLAYER_Z) < 0.7
        close_player = abs(enemy["x"] - player["x"]) < 0.9 and abs(enemy["y"] - player["y"]) < 0.9
        escaped = enemy["z"] > PLAYER_Z + 1.5
        if (near_player and close_player) or escaped:
            player["health"] -= 1
        else:
            remaining_enemies.append(enemy)
    game["enemies"] = remaining_enemies

    if player["health"] <= 0:
        player["health"] = 0
        game["game_over"] = True

    return _snapshot()


reset_game()
