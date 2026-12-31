"""ゲームルールのテスト。実行: python -m unittest discover -s tests -v"""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

import game  # noqa: E402
import settings  # noqa: E402
from stages import STAGES  # noqa: E402


def make_game(ship="falcon"):
    """敵が勝手に出ない、テストしやすい状態のゲームを作る。"""
    g = game.Game()
    g.start(ship)
    g.spawn_timer = 999.0
    g.stage_time = settings.STAGE_INTRO_TIME  # バナーを消す
    return g


def run(g, seconds, controls=None):
    for _ in range(round(seconds / 0.05)):
        g.update(0.05, controls or {})


def enemy_bullet_at_player(g):
    g.fire_bullet(g.player.x, g.player.y, g.player.z, 0, 0, 0)


class PlayerTest(unittest.TestCase):
    def test_stays_inside_field(self):
        g = make_game()
        run(g, 5, {"left": True, "up": True})
        self.assertEqual(g.player.x, -settings.FIELD_HALF_WIDTH)
        self.assertEqual(g.player.y, settings.FIELD_HALF_HEIGHT)

    def test_ships_have_different_speed(self):
        fast, slow = make_game("falcon"), make_game("blaster")
        run(fast, 0.5, {"right": True})
        run(slow, 0.5, {"right": True})
        self.assertGreater(fast.player.x, slow.player.x)


class WeaponTest(unittest.TestCase):
    def test_rapid_fire_shoots_many(self):
        g = make_game("falcon")
        run(g, 1.0, {"fire": True})
        self.assertGreaterEqual(len(g.bullets), 8)

    def test_charge_release_fires_stronger_shot(self):
        g = make_game("blaster")
        run(g, 1.3, {"fire": True})
        self.assertEqual(len(g.bullets), 0)
        run(g, 0.05)
        self.assertEqual(len(g.bullets), 1)
        self.assertTrue(g.bullets[0].pierce)
        self.assertGreater(g.bullets[0].damage, 4)

    def test_laser_cooldown(self):
        g = make_game("lancer")
        g.update(0.05, {"fire": True})
        self.assertIsNotNone(g.beam)
        run(g, 0.3, {"fire": True})
        self.assertIsNone(g.beam)  # 撃ち終わり、クールダウン中
        run(g, 0.3, {"fire": True})
        self.assertIsNotNone(g.beam)

    def test_laser_damages_enemy_once(self):
        g = make_game("lancer")
        enemy = g.spawn_enemy("shooter", g.player.x, g.player.y, -5.0)
        enemy.phase = 1
        enemy.timer = 99
        g.update(0.05, {"fire": True})
        self.assertNotIn(enemy, g.enemies)  # hp3 < damage4


class DefenseTest(unittest.TestCase):
    def test_enemy_bullet_hurts(self):
        g = make_game()
        enemy_bullet_at_player(g)
        g.update(0.05, {})
        self.assertEqual(g.health, g.ship.max_health - 1)
        self.assertGreater(g.invulnerable, 0)

    def test_shield_blocks_and_expires(self):
        g = make_game()
        g.update(0.05, {"shield": True})
        enemy_bullet_at_player(g)
        g.update(0.05, {"shield": True})
        self.assertEqual(g.health, g.ship.max_health)
        run(g, 0.6)
        self.assertEqual(g.shield_time, 0)

    def test_shield_cooldown(self):
        g = make_game()
        g.update(0.05, {"shield": True})
        run(g, 1.0)
        g.update(0.05, {"shield": True})  # クールダウン中
        self.assertEqual(g.shield_time, 0)
        run(g, 2.5)
        g.update(0.05, {"shield": True})
        self.assertGreater(g.shield_time, 0)

    def test_shield_needs_new_press(self):
        g = make_game()
        run(g, 4.0, {"shield": True})
        self.assertEqual(g.shield_time, 0)  # 押しっぱなしでは再発動しない

    def test_game_over(self):
        g = make_game()
        for _ in range(g.ship.max_health):
            g.invulnerable = 0
            enemy_bullet_at_player(g)
            g.update(0.05, {})
        self.assertEqual(g.status, "game_over")


class SpecialTest(unittest.TestCase):
    def test_needs_full_gauge(self):
        g = make_game()
        g.special = 50
        enemy_bullet_at_player(g)
        g.fire_bullet(5, 0, 0, 0, 0, 0)
        g.update(0.05, {"special": True})
        self.assertEqual(g.special, 50)

    def test_special_clears_screen(self):
        g = make_game()
        g.special = settings.SPECIAL_MAX
        g.spawn_enemy("drone", 0, 0, -10)
        g.fire_bullet(5, 0, 0, 0, 0, 0)
        g.update(0.05, {"special": True})
        self.assertEqual(g.enemies, [])
        self.assertEqual(g.enemy_bullets, [])
        self.assertLess(g.special, settings.SPECIAL_MAX)

    def test_kills_charge_gauge(self):
        g = make_game()
        enemy = g.spawn_enemy("drone", 0, 0, -5)
        g._damage_enemy(enemy, 1)
        self.assertGreater(g.special, 0)


class StageTest(unittest.TestCase):
    def test_boss_flow_and_stage_clear(self):
        g = make_game()
        g.stage_time = g.stage.duration
        g.update(0.05, {})
        self.assertEqual(g.boss_state, "warning")
        run(g, settings.BOSS_WARNING_TIME + 0.1)
        self.assertEqual(g.boss_state, "fight")
        self.assertIsNotNone(g.boss)
        g._damage_enemy(g.boss, g.boss.hp)
        self.assertEqual(g.boss_state, "defeated")
        run(g, settings.STAGE_CLEAR_DELAY + 0.1)
        self.assertEqual(g.status, "stage_clear")

    def test_next_stage_and_game_clear(self):
        g = make_game()
        g.health = 1
        g.status = "stage_clear"
        g.next_stage()
        self.assertEqual(g.stage_index, 1)
        self.assertEqual(g.health, 2)
        self.assertEqual(g.status, "playing")
        g.stage_index = len(STAGES) - 1
        g.boss_state, g.state_timer = "defeated", 0
        g.update(0.05, {})
        self.assertEqual(g.status, "game_clear")

    def test_every_boss_fires_bullets(self):
        for stage in STAGES:
            g = make_game()
            boss = g.spawn_enemy(stage.boss, 0, 0, settings.BOSS_HOVER_Z)
            run(g, 3.0)
            self.assertGreater(g.next_id, boss.id + 1, stage.boss)


class ApiTest(unittest.TestCase):
    def test_step_returns_json(self):
        game.start("lancer")
        state = json.loads(game.step(0.016, json.dumps({"fire": True})))
        for key in ("status", "player", "enemies", "enemy_bullets", "shield", "special", "stage", "events"):
            self.assertIn(key, state)
        self.assertEqual(state["ship"], "lancer")

    def test_config_lists_ships(self):
        ids = [s["id"] for s in json.loads(game.get_config())["ships"]]
        self.assertEqual(ids, ["falcon", "blaster", "lancer"])


if __name__ == "__main__":
    unittest.main()
