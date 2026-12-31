"""ゲーム全体の進行と、当たり判定。

ブラウザ(Pyodide)でも、ふつうの Python でも動きます。
画面表示やキー入力は知らず、「座標の計算」だけを担当します。
座標は x=右、y=上、z=手前(自機に近いほど大きい)です。

流れ: update() が毎フレーム呼ばれ、上から順に
  タイマー → シールド/必殺技 → 自機の移動 → 武器 → ステージ進行 → 敵と弾の移動
  → 自機の攻撃が当たったか → 敵の攻撃が当たったか → 画面外を消す → 終了判定
を行います。
"""

import json
import math
import random

import settings
from enemies import ENEMY_TYPES
from entities import Beam, Body, Enemy, EnemyBullet, PlayerBullet
from ships import SHIPS, get_ship
from stages import STAGES


def _clamp(value, low, high):
    return max(low, min(high, value))


def _axis(controls, positive_key, negative_key):
    """2つのキーを -1, 0, 1 の向きに変える(右キー=1、左キー=-1)。"""
    return int(bool(controls.get(positive_key))) - int(bool(controls.get(negative_key)))


class Game:
    def __init__(self):
        # idは起動中ずっと重ならないよう、やり直しても戻さない。
        self.next_id = 1
        self.events = []
        self.start(SHIPS[0].id)

    # ===== 開始・ステージ切り替え =====
    def start(self, ship_id):
        """機体を選んで、最初から始める。"""
        self.ship = get_ship(ship_id)
        self.health = self.ship.max_health
        self.score = 0
        self.special = 0.0
        self.stage_index = 0
        self.status = "playing"
        self._begin_stage()

    def next_stage(self):
        """ステージクリア画面から、次のステージへ進む。"""
        if self.status != "stage_clear":
            return
        self.stage_index += 1
        self.health = min(self.ship.max_health, self.health + settings.STAGE_CLEAR_HEAL)
        self.status = "playing"
        self._begin_stage()

    def _begin_stage(self):
        self.stage = STAGES[self.stage_index]
        self.player = Body(0, 0.0, settings.PLAYER_START_Y, settings.PLAYER_Z)
        self.weapon = self.ship.weapon_class()
        self.bullets = []
        self.enemy_bullets = []
        self.enemies = []
        self.beam = None
        self.events = []

        self.stage_time = 0.0
        self.spawn_timer = settings.STAGE_INTRO_TIME
        self.boss = None
        self.boss_state = "none"  # none → warning → fight → defeated
        self.state_timer = 0.0

        self.shield_time = 0.0
        self.shield_cooldown = 0.0
        self.invulnerable = 0.0
        self.prev_shield = False
        self.prev_special = False

    # ===== 毎フレームの処理 =====
    def update(self, delta_time, controls):
        """delta_time秒ぶんだけゲームを進める。controlsは押されているキーの辞書。"""
        self.events = []
        if self.status != "playing":
            return

        dt = _clamp(delta_time, 0.0, settings.MAX_DELTA_TIME)
        self._update_timers(dt)
        self._use_shield_and_special(controls)
        self._move_player(dt, controls)
        self.weapon.update(self, dt, bool(controls.get("fire")))
        self._update_stage_flow(dt)
        self._move_enemies_and_bullets(dt)
        self._hit_enemies_with_player_attacks()
        self._hit_player_with_enemy_attacks()
        self._remove_out_of_range()
        self._check_stage_end()

    def _update_timers(self, dt):
        self.invulnerable = max(0.0, self.invulnerable - dt)
        self.shield_time = max(0.0, self.shield_time - dt)
        self.shield_cooldown = max(0.0, self.shield_cooldown - dt)
        if self.beam:
            self.beam.time_left -= dt
            if self.beam.time_left <= 0:
                self.beam = None

    def _use_shield_and_special(self, controls):
        # キーを「押した瞬間」だけ反応させる(押しっぱなしで連続発動しないように)
        shield_down = bool(controls.get("shield"))
        special_down = bool(controls.get("special"))

        if shield_down and not self.prev_shield and self.shield_cooldown <= 0:
            self.shield_time = settings.SHIELD_DURATION
            self.shield_cooldown = settings.SHIELD_COOLDOWN
            self._add_event("shield_on")

        if special_down and not self.prev_special and self.special >= settings.SPECIAL_MAX:
            self._fire_special()

        self.prev_shield = shield_down
        self.prev_special = special_down

    def _fire_special(self):
        """必殺技: 敵の弾を全部消し、敵に大ダメージ。ボスは一撃では倒せない。"""
        self.special = 0.0
        self.invulnerable = max(self.invulnerable, settings.SPECIAL_INVULNERABLE_TIME)
        self.enemy_bullets = []
        self._add_event("special")
        for enemy in list(self.enemies):
            if ENEMY_TYPES[enemy.kind].is_boss:
                self._damage_enemy(enemy, settings.SPECIAL_DAMAGE_TO_BOSS)
            else:
                self._damage_enemy(enemy, enemy.hp)
        self._sweep_dead()

    def _move_player(self, dt, controls):
        dx = _axis(controls, "right", "left")
        dy = _axis(controls, "up", "down")

        # 斜め移動が速くならないよう、移動の長さを1にそろえる
        length = math.hypot(dx, dy)
        if length > 0:
            dx, dy = dx / length, dy / length

        speed = self.ship.speed
        half_w, half_h = settings.FIELD_HALF_WIDTH, settings.FIELD_HALF_HEIGHT
        self.player.x = _clamp(self.player.x + dx * speed * dt, -half_w, half_w)
        self.player.y = _clamp(self.player.y + dy * speed * dt, -half_h, half_h)

    # ===== ステージの進行 =====
    def _update_stage_flow(self, dt):
        self.stage_time += dt

        if self.boss_state == "none":
            if self.stage_time >= self.stage.duration:
                self.boss_state = "warning"
                self.state_timer = settings.BOSS_WARNING_TIME
            else:
                self._spawn_regular_enemies(dt)
        elif self.boss_state == "warning":
            self.state_timer -= dt
            if self.state_timer <= 0:
                self.boss = self.spawn_enemy(self.stage.boss, 0.0, 0.0, settings.BOSS_SPAWN_Z)
                self.boss_state = "fight"
        elif self.boss_state == "defeated":
            self.state_timer -= dt

    def _spawn_regular_enemies(self, dt):
        self.spawn_timer -= dt
        if self.spawn_timer > 0:
            return

        self.spawn_enemy(
            self._pick_enemy_kind(),
            random.uniform(-settings.FIELD_HALF_WIDTH, settings.FIELD_HALF_WIDTH),
            random.uniform(-settings.FIELD_HALF_HEIGHT, settings.FIELD_HALF_HEIGHT),
        )
        # ステージが進むほど、敵がたくさん出る
        progress = self.stage_time / self.stage.duration
        self.spawn_timer = self.stage.spawn_interval * (1.0 - 0.3 * progress)

    def _pick_enemy_kind(self):
        weights = dict(self.stage.enemy_weights)
        shooters = sum(1 for enemy in self.enemies if enemy.kind == "shooter")
        if shooters >= settings.MAX_SHOOTERS_ON_SCREEN:
            weights.pop("shooter", None)
        return random.choices(list(weights), weights=list(weights.values()))[0]

    def spawn_enemy(self, kind, x, y, z=settings.ENEMY_SPAWN_Z):
        spec = ENEMY_TYPES[kind]
        enemy = Enemy(
            self._new_id(), x, y, z,
            kind=kind, hp=spec.hp, max_hp=spec.hp, radius=spec.radius, base_x=x,
        )
        self.enemies.append(enemy)
        return enemy

    # ===== 弾を出す(武器と敵が使う) =====
    def fire_player_bullet(self, x_offset=0.0, speed=24.0, damage=1, size=1.0, pierce=False):
        self.bullets.append(
            PlayerBullet(
                self._new_id(),
                self.player.x + x_offset,
                self.player.y + settings.MUZZLE_OFFSET_Y,
                self.player.z + settings.MUZZLE_OFFSET_Z,
                damage=damage, size=size, speed=speed, pierce=pierce,
            )
        )

    def start_beam(self, width, length, damage, duration):
        self.beam = Beam(
            self.player.x, self.player.y, self.player.z + settings.MUZZLE_OFFSET_Z,
            length=length, width=width, damage=damage,
            time_left=duration, duration=duration,
        )

    def fire_bullet(self, x, y, z, vx, vy, vz):
        self.enemy_bullets.append(EnemyBullet(self._new_id(), x, y, z, vx, vy, vz))

    def fire_aimed(self, shooter, speed, angle_offset=0.0):
        """shooterから自機に向けて弾を撃つ。angle_offsetで左右にずらせる。"""
        dx = self.player.x - shooter.x
        dy = self.player.y - shooter.y
        dz = self.player.z - shooter.z
        cos_a, sin_a = math.cos(angle_offset), math.sin(angle_offset)
        dx, dz = dx * cos_a - dz * sin_a, dx * sin_a + dz * cos_a
        length = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
        self.fire_bullet(
            shooter.x, shooter.y, shooter.z,
            dx / length * speed, dy / length * speed, dz / length * speed,
        )

    def fire_ring(self, shooter, count, speed):
        """全方向にゆっくり広がる弾の輪を撃つ。"""
        for i in range(count):
            angle = 2 * math.pi * i / count
            self.fire_bullet(
                shooter.x, shooter.y, shooter.z,
                math.cos(angle) * 1.6, math.sin(angle) * 1.6, speed,
            )

    # ===== 移動 =====
    def _move_enemies_and_bullets(self, dt):
        for bullet in self.bullets:
            bullet.z -= bullet.speed * dt  # 奥へ進む
        for bullet in self.enemy_bullets:
            bullet.x += bullet.vx * dt
            bullet.y += bullet.vy * dt
            bullet.z += bullet.vz * dt
        for enemy in list(self.enemies):
            enemy.age += dt
            ENEMY_TYPES[enemy.kind].update(enemy, dt, self)

    # ===== 自機の攻撃が敵に当たる =====
    def _hit_enemies_with_player_attacks(self):
        survivors = []
        for bullet in self.bullets:
            consumed = False
            for enemy in self.enemies:
                if enemy.hp <= 0 or enemy.id in bullet.hit_ids:
                    continue
                if self._bullet_touches_enemy(bullet, enemy):
                    self._damage_enemy(enemy, bullet.damage)
                    bullet.hit_ids.add(enemy.id)
                    if not bullet.pierce:
                        consumed = True
                        break
            if not consumed:
                survivors.append(bullet)
        self.bullets = survivors
        self._hit_with_beam()
        self._sweep_dead()

    @staticmethod
    def _bullet_touches_enemy(bullet, enemy):
        reach = enemy.radius + 0.12 * bullet.size
        return (
            abs(bullet.x - enemy.x) < reach
            and abs(bullet.y - enemy.y) < reach
            and abs(bullet.z - enemy.z) < enemy.radius * 0.6 + 0.5
        )

    def _hit_with_beam(self):
        beam = self.beam
        if beam is None:
            return
        # レーザーは撃っている間、自機についてくる
        beam.x, beam.y = self.player.x, self.player.y
        z_far = beam.z_start - beam.length

        for enemy in self.enemies:
            reach = beam.width / 2 + enemy.radius * 0.8
            if (
                enemy.hp > 0
                and enemy.id not in beam.hit_ids
                and abs(enemy.x - beam.x) < reach
                and abs(enemy.y - beam.y) < reach
                and z_far < enemy.z < beam.z_start
            ):
                beam.hit_ids.add(enemy.id)
                self._damage_enemy(enemy, beam.damage)

        self.enemy_bullets = [
            bullet for bullet in self.enemy_bullets
            if not (
                abs(bullet.x - beam.x) < beam.width / 2 + 0.3
                and abs(bullet.y - beam.y) < beam.width / 2 + 0.3
                and z_far < bullet.z < beam.z_start
            )
        ]

    def _damage_enemy(self, enemy, amount):
        if enemy.hp <= 0:
            return
        spec = ENEMY_TYPES[enemy.kind]
        enemy.hp -= amount
        if spec.is_boss:
            self._add_special(amount * settings.BOSS_SPECIAL_GAIN_PER_DAMAGE)
        if enemy.hp > 0:
            return

        enemy.hp = 0
        self.score += spec.score
        self._add_special(spec.special_gain)
        self._add_event("enemy_destroyed", enemy, size=enemy.radius, boss=spec.is_boss)
        if spec.is_boss:
            self._defeat_boss()

    def _defeat_boss(self):
        self.boss_state = "defeated"
        self.state_timer = settings.STAGE_CLEAR_DELAY
        self.score += settings.BOSS_CLEAR_BONUS * (self.stage_index + 1)
        self.enemy_bullets = []
        for enemy in list(self.enemies):  # 取り巻きも一緒に爆発する
            if enemy.hp > 0:
                self._damage_enemy(enemy, enemy.hp)

    def _add_special(self, amount):
        self.special = min(settings.SPECIAL_MAX, self.special + amount)

    def _sweep_dead(self):
        self.enemies = [enemy for enemy in self.enemies if enemy.hp > 0]

    # ===== 敵の攻撃が自機に当たる =====
    def _hit_player_with_enemy_attacks(self):
        remaining_bullets = []
        for bullet in self.enemy_bullets:
            if self._inside_shield(bullet):
                self._add_special(settings.SHIELD_BLOCK_SPECIAL_GAIN)
                self._add_event("shield_block", bullet)
            elif self._bullet_touches_player(bullet) and self._hurt_player():
                continue
            else:
                remaining_bullets.append(bullet)
        self.enemy_bullets = remaining_bullets

        for enemy in self.enemies:
            if enemy.hp <= 0 or ENEMY_TYPES[enemy.kind].is_boss:
                continue
            if self._inside_shield(enemy, extra=enemy.radius * 0.5):
                self._add_event("shield_block", enemy)
                self._damage_enemy(enemy, enemy.hp)  # シールドで体当たりして倒す
            elif self._enemy_touches_player(enemy) and self._hurt_player():
                enemy.hp = 0
                self._add_event("enemy_destroyed", enemy, size=enemy.radius, boss=False)
        self._sweep_dead()

    def _inside_shield(self, body, extra=0.0):
        if self.shield_time <= 0:
            return False
        reach = settings.SHIELD_RADIUS + extra
        return (
            math.hypot(body.x - self.player.x, body.y - self.player.y) < reach
            and abs(body.z - self.player.z) < reach
        )

    def _bullet_touches_player(self, bullet):
        size = settings.PLAYER_BULLET_HIT_SIZE
        return (
            abs(bullet.x - self.player.x) < size
            and abs(bullet.y - self.player.y) < size
            and abs(bullet.z - self.player.z) < settings.PLAYER_BULLET_HIT_Z
        )

    def _enemy_touches_player(self, enemy):
        reach = settings.PLAYER_BODY_HIT_SIZE + enemy.radius * 0.6
        return (
            abs(enemy.x - self.player.x) < reach
            and abs(enemy.y - self.player.y) < reach
            and abs(enemy.z - self.player.z) < 0.7
        )

    def _hurt_player(self):
        """ダメージを受けたらTrue。無敵やシールド中は受けない。"""
        if self.invulnerable > 0 or self.shield_time > 0:
            return False
        self.health -= 1
        self.invulnerable = settings.INVULNERABLE_TIME
        self._add_event("player_hit")
        return True

    # ===== 画面外の整理と終了判定 =====
    def _remove_out_of_range(self):
        self.bullets = [b for b in self.bullets if b.z > settings.BULLET_DESPAWN_Z]
        self.enemy_bullets = [
            b for b in self.enemy_bullets
            if -30.0 < b.z < settings.PLAYER_Z + 3.0 and abs(b.x) < 14.0 and abs(b.y) < 9.0
        ]
        # 避けきった敵・去っていった敵は、ダメージなしで消える
        self.enemies = [
            e for e in self.enemies
            if settings.ENEMY_FAR_DESPAWN_Z < e.z < settings.ENEMY_DESPAWN_Z
        ]

    def _check_stage_end(self):
        if self.health <= 0:
            self.health = 0
            self.status = "game_over"
        elif self.boss_state == "defeated" and self.state_timer <= 0:
            is_last = self.stage_index >= len(STAGES) - 1
            self.status = "game_clear" if is_last else "stage_clear"

    # ===== 画面に渡すデータ =====
    def _new_id(self):
        entity_id = self.next_id
        self.next_id += 1
        return entity_id

    def _add_event(self, kind, body=None, **extra):
        """画面側が演出(爆発など)に使う出来事を記録する。"""
        body = body or self.player
        self.events.append({"type": kind, "x": body.x, "y": body.y, "z": body.z, **extra})

    def _banner(self):
        if self.stage_time < settings.STAGE_INTRO_TIME:
            return {"title": f"STAGE {self.stage_index + 1}", "subtitle": self.stage.name}
        if self.boss_state == "warning":
            return {"title": "WARNING", "subtitle": "ボスが接近中！"}
        if self.boss_state == "defeated":
            return {"title": "BOSS DEFEATED!", "subtitle": ""}
        return None

    def snapshot(self):
        """画面に描くために必要なデータだけを、辞書にして返す。"""
        boss = self.boss if self.boss and self.boss.hp > 0 else None
        beam = self.beam
        return {
            "status": self.status,
            "score": self.score,
            "health": self.health,
            "max_health": self.ship.max_health,
            "special": self.special / settings.SPECIAL_MAX,
            "shield": {
                "active": self.shield_time > 0,
                "ready": 1.0 - self.shield_cooldown / settings.SHIELD_COOLDOWN,
            },
            "weapon": self.weapon.hud(),
            "ship": self.ship.id,
            "stage": {
                "number": self.stage_index + 1,
                "total": len(STAGES),
                "name": self.stage.name,
                "theme": self.stage.theme,
            },
            "banner": self._banner(),
            "boss": (
                {"name": ENEMY_TYPES[boss.kind].name, "hp": boss.hp, "max_hp": boss.max_hp}
                if boss else None
            ),
            "player": {
                "x": self.player.x, "y": self.player.y, "z": self.player.z,
                "invulnerable": self.invulnerable > 0,
            },
            "bullets": [
                {"id": b.id, "x": b.x, "y": b.y, "z": b.z, "size": b.size}
                for b in self.bullets
            ],
            "enemy_bullets": [
                {"id": b.id, "x": b.x, "y": b.y, "z": b.z} for b in self.enemy_bullets
            ],
            "enemies": [
                {"id": e.id, "kind": e.kind, "x": e.x, "y": e.y, "z": e.z, "hp": e.hp, "max_hp": e.max_hp}
                for e in self.enemies
            ],
            "beam": (
                {
                    "x": beam.x, "y": beam.y, "z_start": beam.z_start,
                    "length": beam.length, "width": beam.width,
                    "life": beam.time_left / beam.duration,
                }
                if beam else None
            ),
            "events": self.events,
        }


# ===== ここから下は JavaScript から呼ばれる入口 =====
# JavaScript と Python の間では、文字列(JSON)でデータをやり取りします。
# 1フレームにつき1回の呼び出しで済むので、扱いも速度も無理がありません。
_game = Game()


def get_config():
    """ゲーム開始前に1度だけ、画面側が知っておきたい設定を返す。"""
    return json.dumps(
        {
            "field": {
                "half_width": settings.FIELD_HALF_WIDTH,
                "half_height": settings.FIELD_HALF_HEIGHT,
            },
            "player_z": settings.PLAYER_Z,
            "shield_radius": settings.SHIELD_RADIUS,
            "ships": [
                {
                    "id": ship.id,
                    "name": ship.name,
                    "description": ship.description,
                    "weapon": ship.weapon_label,
                    "speed": ship.speed,
                    "max_health": ship.max_health,
                }
                for ship in SHIPS
            ],
        }
    )


def start(ship_id):
    """機体を選んで最初から始め、最初の状態を返す。"""
    _game.start(ship_id)
    return json.dumps(_game.snapshot())


def next_stage():
    """次のステージへ進み、最初の状態を返す。"""
    _game.next_stage()
    return json.dumps(_game.snapshot())


def step(delta_time, controls_json):
    """1フレーム進めて、最新の状態を返す。"""
    _game.update(delta_time, json.loads(controls_json))
    return json.dumps(_game.snapshot())
