"""世界に存在するもの(弾・敵など)の「データの形」だけを定義する。"""

from dataclasses import dataclass, field


@dataclass
class Body:
    """位置を持つもの全ての土台。idは画面側が見分けるための番号。"""

    id: int
    x: float
    y: float
    z: float


@dataclass
class PlayerBullet(Body):
    damage: int = 1
    size: float = 1.0
    speed: float = 24.0
    pierce: bool = False  # Trueなら敵を貫通する
    hit_ids: set = field(default_factory=set)  # 貫通弾が同じ敵に何度も当たらないための記録


@dataclass
class EnemyBullet(Body):
    vx: float = 0.0  # 1秒あたりの移動量
    vy: float = 0.0
    vz: float = 0.0


@dataclass
class Enemy(Body):
    kind: str = "drone"
    hp: int = 1
    max_hp: int = 1
    radius: float = 0.7  # 当たり判定の大きさ
    age: float = 0.0  # 出現してからの経過時間
    timer: float = 1.0  # 次の攻撃までの時間
    timer2: float = 0.0  # 2つ目の攻撃用のタイマー
    counter: int = 0  # 連続攻撃の回数などに使う
    base_x: float = 0.0  # 左右に動く敵の中心
    phase: int = 0  # 行動の段階(近づく→攻撃→去る など)


@dataclass
class Beam:
    """レーザー。短い時間だけ自機の前方に伸びる。"""

    x: float
    y: float
    z_start: float
    length: float
    width: float
    damage: int
    time_left: float
    duration: float
    hit_ids: set = field(default_factory=set)
