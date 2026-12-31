"""ゲームルールのテスト。実行: python -m unittest discover -s tests -v"""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

import game  # noqa: E402


def make_game():
    """敵が勝手に出ない、テストしやすい状態のゲームを作る。"""
    g = game.Game()
    g.spawn_timer = 999.0
    return g


class PlayerTest(unittest.TestCase):
    def test_moves_right(self):
        g = make_game()
        g.update(0.05, {"right": True})
        self.assertGreater(g.player.x, 0)

    def test_stays_inside_field(self):
        g = make_game()
        for _ in range(200):
            g.update(0.05, {"left": True, "up": True})
        self.assertEqual(g.player.x, -game.FIELD_HALF_WIDTH)
        self.assertEqual(g.player.y, game.FIELD_HALF_HEIGHT)

    def test_diagonal_is_not_faster(self):
        straight, diagonal = make_game(), make_game()
        straight.update(0.05, {"right": True})
        diagonal.update(0.05, {"right": True, "up": True})
        moved = (diagonal.player.x**2 + (diagonal.player.y - game.PLAYER_START_Y) ** 2) ** 0.5
        self.assertAlmostEqual(moved, straight.player.x)


class ShootingTest(unittest.TestCase):
    def test_fire_respects_interval(self):
        g = make_game()
        g.update(0.01, {"fire": True})
        g.update(0.01, {"fire": True})
        self.assertEqual(len(g.bullets), 1)
        for _ in range(5):  # 1回の更新は0.05秒までなので、複数回に分けて時間を進める
            g.update(0.05, {"fire": True})
        self.assertGreaterEqual(len(g.bullets), 2)

    def test_bullet_destroys_enemy_and_scores(self):
        g = make_game()
        g.bullets.append(g._new_body(0, 0, 0))
        g.enemies.append(g._new_body(0, 0, 0.1))
        g.update(0.01, {})
        self.assertEqual(g.enemies, [])
        self.assertEqual(g.bullets, [])
        self.assertEqual(g.score, game.SCORE_PER_ENEMY)

    def test_bullet_far_away_is_removed(self):
        g = make_game()
        g.bullets.append(g._new_body(0, 0, game.BULLET_DESPAWN_Z))
        g.update(0.01, {})
        self.assertEqual(g.bullets, [])


class DamageTest(unittest.TestCase):
    def test_touching_enemy_costs_health(self):
        g = make_game()
        g.enemies.append(g._new_body(g.player.x, g.player.y, game.PLAYER_Z))
        g.update(0.01, {})
        self.assertEqual(g.health, game.PLAYER_MAX_HEALTH - 1)
        self.assertEqual(g.enemies, [])

    def test_dodged_enemy_is_harmless(self):
        g = make_game()
        g.enemies.append(g._new_body(game.FIELD_HALF_WIDTH, 0, game.ENEMY_DESPAWN_Z - 0.01))
        g.update(0.1, {})
        self.assertEqual(g.enemies, [])
        self.assertEqual(g.health, game.PLAYER_MAX_HEALTH)

    def test_game_over_and_frozen_afterwards(self):
        g = make_game()
        g.health = 1
        g.enemies.append(g._new_body(g.player.x, g.player.y, game.PLAYER_Z))
        g.update(0.01, {})
        self.assertTrue(g.game_over)
        self.assertEqual(g.health, 0)

        x = g.player.x
        g.update(0.05, {"right": True})
        self.assertEqual(g.player.x, x)

    def test_reset_starts_over(self):
        g = make_game()
        g.health, g.score, g.game_over = 0, 50, True
        g.reset()
        self.assertFalse(g.game_over)
        self.assertEqual((g.health, g.score), (game.PLAYER_MAX_HEALTH, 0))


class SpawnTest(unittest.TestCase):
    def test_enemy_spawns_inside_field_at_far_end(self):
        g = game.Game()
        while not g.enemies:
            g.update(0.05, {})
        self.assertEqual(len(g.enemies), 1)
        enemy = g.enemies[0]
        self.assertLessEqual(abs(enemy.x), game.FIELD_HALF_WIDTH)
        self.assertLessEqual(abs(enemy.y), game.FIELD_HALF_HEIGHT)
        self.assertAlmostEqual(enemy.z, game.ENEMY_SPAWN_Z, delta=1.0)


class JavaScriptBridgeTest(unittest.TestCase):
    def test_step_returns_json_for_the_screen(self):
        state = json.loads(game.step(0.016, json.dumps({"right": True})))
        self.assertEqual(
            set(state),
            {"status", "score", "health", "player", "bullets", "enemies"},
        )
        self.assertEqual(state["status"], "playing")

    def test_restart_and_config(self):
        self.assertEqual(json.loads(game.restart())["health"], game.PLAYER_MAX_HEALTH)
        config = json.loads(game.get_config())
        self.assertEqual(config["max_health"], game.PLAYER_MAX_HEALTH)
        self.assertEqual(config["field"]["half_width"], game.FIELD_HALF_WIDTH)


if __name__ == "__main__":
    unittest.main()
