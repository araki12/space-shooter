"""敵の種類と、それぞれの動き・攻撃。新しい敵は「update関数」を書いて ENEMY_TYPES に足します。

update関数は (enemy, dt, game) を受け取り、enemyの位置を動かしたり、
game.fire_aimed() などで弾を撃ったりします。
"""

import math
from dataclasses import dataclass
from typing import Callable

import settings


@dataclass(frozen=True)
class EnemyType:
    name: str
    hp: int
    radius: float  # 当たり判定の大きさ
    score: int
    special_gain: float  # 倒したときに溜まる必殺技ゲージ
    update: Callable
    is_boss: bool = False


def _clamp_x(x):
    return max(-settings.FIELD_HALF_WIDTH, min(settings.FIELD_HALF_WIDTH, x))


def _hp_ratio(enemy):
    return enemy.hp / enemy.max_hp


# ===== ふつうの敵 =====
def update_drone(enemy, dt, game):
    """まっすぐ近づいてくるだけ。"""
    enemy.z += 4.0 * dt


def update_zigzag(enemy, dt, game):
    """左右にゆれながら近づく。"""
    enemy.z += 4.5 * dt
    enemy.x = _clamp_x(enemy.base_x + math.sin(enemy.age * 2.5) * 2.5)


SHOOTER_HOVER_Z = -8.0
SHOOTER_STAY_TIME = 7.0
SHOOTER_FIRE_INTERVAL = 1.6
SHOOTER_BULLET_SPEED = 9.0


def update_shooter(enemy, dt, game):
    """途中で止まり、自機を狙って撃ち、しばらくすると去っていく。"""
    if enemy.phase == 0:  # 近づく
        enemy.z += 5.0 * dt
        if enemy.z >= SHOOTER_HOVER_Z:
            enemy.phase = 1
    elif enemy.phase == 1:  # 撃つ
        enemy.timer2 += dt
        enemy.x = _clamp_x(enemy.base_x + math.sin(enemy.timer2 * 1.2) * 2.0)
        enemy.timer -= dt
        if enemy.timer <= 0:
            game.fire_aimed(enemy, SHOOTER_BULLET_SPEED)
            enemy.timer = SHOOTER_FIRE_INTERVAL
        if enemy.timer2 >= SHOOTER_STAY_TIME:
            enemy.phase = 2
    else:  # 去る
        enemy.z -= 6.0 * dt


# ===== ボスが使う攻撃パターン =====
def _arrive(boss, dt):
    """戦う位置まで近づく。着いたらTrue。"""
    boss.z = min(settings.BOSS_HOVER_Z, boss.z + 4.0 * dt)
    return boss.z >= settings.BOSS_HOVER_Z


def _fan(boss, game, count, speed, spread=0.22):
    """自機を狙って、扇形にcount発撃つ。"""
    for i in range(count):
        game.fire_aimed(boss, speed, (i - (count - 1) / 2) * spread)


def _burst(boss, game, speed, pause):
    """自機狙いを3連射し、次の連射まで pause 秒あける。"""
    game.fire_aimed(boss, speed)
    boss.counter += 1
    if boss.counter >= 3:
        boss.counter = 0
        boss.timer = pause
    else:
        boss.timer = 0.15


def _ring(boss, game, count=10, speed=5.0):
    """ゆっくり広がる弾の輪。隙間にもぐりこんでかわす。"""
    game.fire_ring(boss, count, speed)


# ===== ボス =====
def update_guardian(boss, dt, game):
    """ステージ1: 左右に動き、扇形に弾を撃つ。体力が半分以下で激しくなる。"""
    if not _arrive(boss, dt):
        return
    boss.x = math.sin(boss.age * 0.7) * 4.5
    boss.y = math.sin(boss.age * 0.5) * 0.8
    boss.timer -= dt
    if boss.timer > 0:
        return

    angry = _hp_ratio(boss) <= 0.5
    _fan(boss, game, 5 if angry else 3, 9.0 if angry else 8.0)
    boss.timer = 1.0 if angry else 1.5


def update_stalker(boss, dt, game):
    """ステージ2: 速く動いて自機を狙い撃つ。体力が半分以下で弾の輪も撃つ。"""
    if not _arrive(boss, dt):
        return
    boss.x = math.sin(boss.age * 1.1) * 5.5
    boss.y = math.sin(boss.age * 0.8)
    angry = _hp_ratio(boss) <= 0.5

    boss.timer -= dt
    if boss.timer <= 0:
        _burst(boss, game, 10.0, 1.3 if angry else 1.9)

    if angry:
        boss.timer2 -= dt
        if boss.timer2 <= 0:
            _ring(boss, game)
            boss.timer2 = 4.0


def update_overlord(boss, dt, game):
    """ステージ3: 体力が減るごとに3段階で攻撃が変わる。"""
    if not _arrive(boss, dt):
        return
    boss.x = math.sin(boss.age * 0.6) * 3.5
    boss.y = math.sin(boss.age * 0.9) * 0.6
    ratio = _hp_ratio(boss)
    boss.timer -= dt
    boss.timer2 -= dt

    if ratio > 2 / 3:  # 第1段階: 扇形
        if boss.timer <= 0:
            _fan(boss, game, 5, 8.0)
            boss.timer = 1.4
    elif ratio > 1 / 3:  # 第2段階: 3連射 + 弾の輪
        if boss.timer <= 0:
            _burst(boss, game, 10.0, 1.6)
        if boss.timer2 <= 0:
            _ring(boss, game)
            boss.timer2 = 5.0
    else:  # 最終段階: 広い扇形 + ドローンを呼ぶ
        if boss.timer <= 0:
            _fan(boss, game, 7, 9.0, spread=0.2)
            boss.timer = 1.1
        if boss.timer2 <= 0:
            game.spawn_enemy("drone", boss.x - 1.5, boss.y, boss.z)
            game.spawn_enemy("drone", boss.x + 1.5, boss.y, boss.z)
            boss.timer2 = 4.0


ENEMY_TYPES = {
    "drone": EnemyType("ドローン", hp=1, radius=0.7, score=10, special_gain=3.0, update=update_drone),
    "zigzag": EnemyType("ジグザグ", hp=1, radius=0.7, score=20, special_gain=4.0, update=update_zigzag),
    "shooter": EnemyType("シューター", hp=3, radius=0.85, score=30, special_gain=6.0, update=update_shooter),
    "guardian": EnemyType("ガーディアン", hp=80, radius=1.8, score=0, special_gain=0.0, update=update_guardian, is_boss=True),
    "stalker": EnemyType("ストーカー", hp=140, radius=2.0, score=0, special_gain=0.0, update=update_stalker, is_boss=True),
    "overlord": EnemyType("オーバーロード", hp=220, radius=2.4, score=0, special_gain=0.0, update=update_overlord, is_boss=True),
}
