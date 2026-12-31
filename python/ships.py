"""選べる機体。新しい機体は SHIPS に足すだけで、選択画面にも出ます(見た目は js/models.js)。"""

from dataclasses import dataclass

from weapons import ChargeWeapon, LaserWeapon, RapidWeapon


@dataclass(frozen=True)
class ShipSpec:
    id: str
    name: str
    description: str
    weapon_label: str
    speed: float
    max_health: int
    weapon_class: type


SHIPS = [
    ShipSpec(
        id="falcon",
        name="ファルコン",
        description="素早く動けるスピード型。弾幕で押し切ろう。",
        weapon_label="連射ショット",
        speed=8.0,
        max_health=3,
        weapon_class=RapidWeapon,
    ),
    ShipSpec(
        id="blaster",
        name="ブラスター",
        description="頑丈なパワー型。溜め撃ちは敵を貫通する。",
        weapon_label="チャージショット",
        speed=6.0,
        max_health=4,
        weapon_class=ChargeWeapon,
    ),
    ShipSpec(
        id="lancer",
        name="ランサー",
        description="狙いが決まれば強いテクニカル型。敵の弾も消せる。",
        weapon_label="レーザー(0.5秒クール)",
        speed=7.0,
        max_health=3,
        weapon_class=LaserWeapon,
    ),
]


def get_ship(ship_id):
    for ship in SHIPS:
        if ship.id == ship_id:
            return ship
    raise ValueError(f"unknown ship: {ship_id}")
