"""機体ごとの武器。新しい武器を作るには、Weapon を真似してクラスを足します。

武器は game に「弾を出して」とお願いするだけで、画面や当たり判定のことは知りません。
"""

# ===== ファルコン: 連射 =====
RAPID_INTERVAL = 0.09
RAPID_SPEED = 24.0
RAPID_DAMAGE = 1

# ===== ブラスター: チャージ =====
CHARGE_TIME = 1.2  # 満タンまでの時間(秒)
CHARGE_MIN_FOR_BLAST = 0.35  # これ以上溜めると、チャージ弾になる(秒)
CHARGE_TAP_INTERVAL = 0.25  # チョン押しの通常弾の間隔(秒)
CHARGE_SPEED = 20.0

# ===== ランサー: レーザー =====
LASER_COOLDOWN = 0.5
LASER_DURATION = 0.2  # レーザーが見えている時間(秒)
LASER_DAMAGE = 4
LASER_WIDTH = 0.7
LASER_LENGTH = 30.0


class Weapon:
    """武器の共通の形。update() が毎フレーム呼ばれる。"""

    def update(self, game, dt, fire_held):
        raise NotImplementedError

    def hud(self):
        """画面に出すゲージの情報。ゲージが要らない武器は None。"""
        return None


class RapidWeapon(Weapon):
    """押している間、左右の銃口から交互に連射する。"""

    def __init__(self):
        self.cooldown = 0.0
        self.side = 1

    def update(self, game, dt, fire_held):
        self.cooldown = max(0.0, self.cooldown - dt)
        if fire_held and self.cooldown == 0.0:
            game.fire_player_bullet(
                x_offset=0.25 * self.side, speed=RAPID_SPEED, damage=RAPID_DAMAGE
            )
            self.side = -self.side
            self.cooldown = RAPID_INTERVAL


class ChargeWeapon(Weapon):
    """押している間チャージし、離すと撃つ。チョン押しなら通常弾。"""

    def __init__(self):
        self.charge = 0.0
        self.cooldown = 0.0

    def update(self, game, dt, fire_held):
        self.cooldown = max(0.0, self.cooldown - dt)

        if fire_held:
            if self.cooldown == 0.0:
                self.charge = min(CHARGE_TIME, self.charge + dt)
        elif self.charge > 0.0:
            self._release(game)

    def _release(self, game):
        ratio = self.charge / CHARGE_TIME
        if self.charge < CHARGE_MIN_FOR_BLAST:
            game.fire_player_bullet(speed=CHARGE_SPEED, damage=1)
        else:
            game.fire_player_bullet(
                speed=CHARGE_SPEED,
                damage=2 + round(6 * ratio),  # 溜めるほど強い(2〜8)
                size=1.0 + 1.5 * ratio,
                pierce=ratio >= 1.0,  # 満タンなら貫通する
            )
        self.charge = 0.0
        self.cooldown = CHARGE_TAP_INTERVAL

    def hud(self):
        return {"label": "CHARGE", "ratio": self.charge / CHARGE_TIME}


class LaserWeapon(Weapon):
    """0.5秒ごとに、前方へ長いレーザーを撃つ。敵を貫通し、敵の弾も消す。"""

    def __init__(self):
        self.cooldown = 0.0

    def update(self, game, dt, fire_held):
        self.cooldown = max(0.0, self.cooldown - dt)
        if fire_held and self.cooldown == 0.0:
            game.start_beam(
                width=LASER_WIDTH,
                length=LASER_LENGTH,
                damage=LASER_DAMAGE,
                duration=LASER_DURATION,
            )
            self.cooldown = LASER_COOLDOWN

    def hud(self):
        return {"label": "LASER", "ratio": 1.0 - self.cooldown / LASER_COOLDOWN}
