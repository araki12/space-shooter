"""ステージの設定。数字や敵の割合を変えると、ステージの難しさが変わります。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Stage:
    name: str
    duration: float  # ボスが現れるまでの時間(秒)
    spawn_interval: float  # 敵が出てくる間隔(秒)。ステージが進むと少しずつ短くなる
    enemy_weights: dict  # 敵の種類ごとの出やすさ(数字が大きいほど出やすい)
    boss: str  # enemies.py の ENEMY_TYPES のキー
    theme: dict  # 背景と星の色(画面側が使う)


STAGES = [
    Stage(
        name="宇宙の入り口",
        duration=30.0,
        spawn_interval=1.0,
        enemy_weights={"drone": 5, "zigzag": 2},
        boss="guardian",
        theme={"background": "#050817", "stars": "#b9d8ff"},
    ),
    Stage(
        name="小惑星帯",
        duration=40.0,
        spawn_interval=0.9,
        enemy_weights={"drone": 4, "zigzag": 3, "shooter": 2},
        boss="stalker",
        theme={"background": "#12091f", "stars": "#e0c2ff"},
    ),
    Stage(
        name="敵の母艦",
        duration=50.0,
        spawn_interval=0.8,
        enemy_weights={"drone": 3, "zigzag": 3, "shooter": 3},
        boss="overlord",
        theme={"background": "#1c0809", "stars": "#ffc9b8"},
    ),
]
