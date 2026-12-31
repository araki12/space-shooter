"""Star Pilot のゲームルール。

ブラウザ(Pyodide)でも、ふつうの Python でも動きます。
画面表示やキー入力は知らず、「座標の計算」だけを担当します。
座標は x=右、y=上、z=手前(自機に近いほど大きい)です。
"""

import json
import math
import random
from dataclasses import asdict, dataclass

# ===== 遊び心地の調整: まずはここの数字を変えてみよう =====
PLAYER_SPEED = 7.0  # 自機の移動速度
PLAYER_MAX_HEALTH = 3  # 自機の耐久力
BULLET_SPEED = 19.0  # 弾の速度
FIRE_INTERVAL = 0.2  # 弾を撃てる間隔(秒)
ENEMY_SPEED = 4.0  # 敵が近づく速度
SPAWN_INTERVAL = 0.85  # 敵が出現する間隔(秒)
MIN_SPAWN_INTERVAL = 0.32  # スコアが増えても、これより短くはならない
SPAWN_SPEEDUP_PER_POINT = 0.002  # 1点ごとに出現間隔が短くなる量
SCORE_PER_ENEMY = 10

# ===== 世界の大きさ =====
FIELD_HALF_WIDTH = 7.0  # 自機が動ける範囲(中心から左右)
FIELD_HALF_HEIGHT = 4.0  # 自機が動ける範囲(中心から上下)
PLAYER_Z = 3.5
PLAYER_START_Y = -3.0
ENEMY_SPAWN_Z = -18.0
BULLET_DESPAWN_Z = -21.0  # 弾がこれより奥へ行ったら消す
ENEMY_DESPAWN_Z = PLAYER_Z + 2.0  # 自機を通り過ぎた敵を消す位置
MUZZLE_OFFSET_Y = 0.45  # 弾が出る位置(自機の少し上)
MUZZLE_OFFSET_Z = -0.3  # 弾が出る位置(自機の少し前)

# ===== 当たり判定の大きさ(xy方向とz方向) =====
ENEMY_HIT_XY = 0.8
ENEMY_HIT_Z = 0.65
PLAYER_HIT_XY = 0.9
PLAYER_HIT_Z = 0.7

FIRST_SPAWN_DELAY = 0.4
MAX_DELTA_TIME = 0.05  # 1フレームで進める時間の上限(重くなったとき飛ばないように)


@dataclass
class Body:
    """世界に存在するもの(自機・弾・敵)の位置。idは画面側が見分けるための番号。"""

    id: int
    x: float
    y: float
    z: float


def _clamp(value, low, high):
    return max(low, min(high, value))


def _axis(controls, positive_key, negative_key):
    """2つのキーを -1, 0, 1 の向きに変える(右キー=1、左キー=-1)。"""
    return int(bool(controls.get(positive_key))) - int(bool(controls.get(negative_key)))


def _is_touching(a, b, size_xy, size_z):
    return (
        abs(a.x - b.x) < size_xy
        and abs(a.y - b.y) < size_xy
        and abs(a.z - b.z) < size_z
    )


class Game:
    def __init__(self):
        # idは起動中ずっと重ならないよう、リセットしても戻さない。
        self.next_id = 1
        self.reset()

    def reset(self):
        self.player = Body(0, 0.0, PLAYER_START_Y, PLAYER_Z)
        self.health = PLAYER_MAX_HEALTH
        self.score = 0
        self.bullets = []
        self.enemies = []
        self.spawn_timer = FIRST_SPAWN_DELAY
        self.fire_timer = 0.0
        self.game_over = False

    def update(self, delta_time, controls):
        """delta_time秒ぶんだけゲームを進める。controlsは押されているキーの辞書。"""
        if self.game_over:
            return

        dt = _clamp(delta_time, 0.0, MAX_DELTA_TIME)
        self._move_player(dt, controls)
        self._shoot(dt, controls)
        self._spawn_enemies(dt)
        self._move_bullets_and_enemies(dt)
        self._hit_enemies_with_bullets()
        self._hit_player_with_enemies()
        self._remove_passed_bodies()

        if self.health <= 0:
            self.game_over = True

    def snapshot(self):
        """画面に描くために必要なデータだけを、辞書にして返す。"""
        return {
            "status": "game_over" if self.game_over else "playing",
            "score": self.score,
            "health": self.health,
            "player": asdict(self.player),
            "bullets": [asdict(bullet) for bullet in self.bullets],
            "enemies": [asdict(enemy) for enemy in self.enemies],
        }

    def _new_body(self, x, y, z):
        body = Body(self.next_id, x, y, z)
        self.next_id += 1
        return body

    def _move_player(self, dt, controls):
        dx = _axis(controls, "right", "left")
        dy = _axis(controls, "up", "down")

        # 斜め移動が速くならないよう、移動の長さを1にそろえる
        length = math.hypot(dx, dy)
        if length > 0:
            dx, dy = dx / length, dy / length

        self.player.x = _clamp(
            self.player.x + dx * PLAYER_SPEED * dt, -FIELD_HALF_WIDTH, FIELD_HALF_WIDTH
        )
        self.player.y = _clamp(
            self.player.y + dy * PLAYER_SPEED * dt, -FIELD_HALF_HEIGHT, FIELD_HALF_HEIGHT
        )

    def _shoot(self, dt, controls):
        self.fire_timer = max(0.0, self.fire_timer - dt)
        if controls.get("fire") and self.fire_timer == 0.0:
            bullet = self._new_body(
                self.player.x,
                self.player.y + MUZZLE_OFFSET_Y,
                self.player.z + MUZZLE_OFFSET_Z,
            )
            self.bullets.append(bullet)
            self.fire_timer = FIRE_INTERVAL

    def _spawn_enemies(self, dt):
        self.spawn_timer -= dt
        if self.spawn_timer > 0:
            return

        enemy = self._new_body(
            random.uniform(-FIELD_HALF_WIDTH, FIELD_HALF_WIDTH),
            random.uniform(-FIELD_HALF_HEIGHT, FIELD_HALF_HEIGHT),
            ENEMY_SPAWN_Z,
        )
        self.enemies.append(enemy)
        # スコアが高いほど、敵がたくさん出る
        interval = SPAWN_INTERVAL - self.score * SPAWN_SPEEDUP_PER_POINT
        self.spawn_timer = max(MIN_SPAWN_INTERVAL, interval)

    def _move_bullets_and_enemies(self, dt):
        for bullet in self.bullets:
            bullet.z -= BULLET_SPEED * dt  # 奥へ進む
        for enemy in self.enemies:
            enemy.z += ENEMY_SPEED * dt  # 手前へ近づく

    def _hit_enemies_with_bullets(self):
        for bullet in list(self.bullets):
            for enemy in self.enemies:
                if _is_touching(bullet, enemy, ENEMY_HIT_XY, ENEMY_HIT_Z):
                    self.bullets.remove(bullet)
                    self.enemies.remove(enemy)
                    self.score += SCORE_PER_ENEMY
                    break

    def _hit_player_with_enemies(self):
        for enemy in list(self.enemies):
            if _is_touching(enemy, self.player, PLAYER_HIT_XY, PLAYER_HIT_Z):
                self.enemies.remove(enemy)
                self.health -= 1
        self.health = max(0, self.health)

    def _remove_passed_bodies(self):
        self.bullets = [b for b in self.bullets if b.z > BULLET_DESPAWN_Z]
        # 避けきった敵は、ダメージなしで消える
        self.enemies = [e for e in self.enemies if e.z < ENEMY_DESPAWN_Z]


# ===== ここから下は JavaScript から呼ばれる入口 =====
# JavaScript と Python の間では、文字列(JSON)でデータをやり取りします。
# 1フレームにつき1回の呼び出しで済むので、扱いも速度も無理がありません。
_game = Game()


def get_config():
    """ゲーム開始前に1度だけ、画面側が知っておきたい設定を返す。"""
    return json.dumps(
        {
            "field": {"half_width": FIELD_HALF_WIDTH, "half_height": FIELD_HALF_HEIGHT},
            "player_z": PLAYER_Z,
            "max_health": PLAYER_MAX_HEALTH,
        }
    )


def restart():
    """ゲームを最初からやり直し、最初の状態を返す。"""
    _game.reset()
    return json.dumps(_game.snapshot())


def step(delta_time, controls_json):
    """1フレーム進めて、最新の状態を返す。"""
    _game.update(delta_time, json.loads(controls_json))
    return json.dumps(_game.snapshot())
