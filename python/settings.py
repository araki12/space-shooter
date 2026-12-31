"""ゲーム全体で使う数値(定数)。ここを変えると遊び心地が変わります。

座標は x=右、y=上、z=手前(自機に近いほど大きい)です。
機体ごとの数字は ships.py、敵は enemies.py、ステージは stages.py にあります。
"""

# ===== 世界の大きさ =====
FIELD_HALF_WIDTH = 7.0  # 自機が動ける範囲(中心から左右)
FIELD_HALF_HEIGHT = 4.0  # 自機が動ける範囲(中心から上下)
PLAYER_Z = 3.5
PLAYER_START_Y = -3.0
ENEMY_SPAWN_Z = -18.0  # 通常の敵が出てくる奥行き
BOSS_SPAWN_Z = -22.0
BOSS_HOVER_Z = -12.0  # ボスが止まって戦う奥行き
BULLET_DESPAWN_Z = -24.0  # 自機の弾がこれより奥へ行ったら消す
ENEMY_FAR_DESPAWN_Z = -23.0  # 奥へ去っていく敵を消す位置
ENEMY_DESPAWN_Z = PLAYER_Z + 2.0  # 自機を通り過ぎた敵を消す位置
MUZZLE_OFFSET_Y = 0.45  # 弾が出る位置(自機の少し上)
MUZZLE_OFFSET_Z = -0.3  # 弾が出る位置(自機の少し前)
MAX_DELTA_TIME = 0.05  # 1フレームで進める時間の上限(重くなったとき飛ばないように)

# ===== ダメージと無敵 =====
INVULNERABLE_TIME = 1.2  # ダメージを受けたあとの無敵時間(秒)
PLAYER_BULLET_HIT_SIZE = 0.55  # 敵の弾が当たる大きさ(xy方向)
PLAYER_BULLET_HIT_Z = 0.8
PLAYER_BODY_HIT_SIZE = 0.5  # 敵の体当たりが当たる大きさの基本値

# ===== シールド =====
SHIELD_DURATION = 0.5  # 張っていられる時間(秒)
SHIELD_COOLDOWN = 3.0  # 使ってから次に使えるまでの時間(秒)
SHIELD_RADIUS = 1.6  # シールドの半径
SHIELD_BLOCK_SPECIAL_GAIN = 3.0  # 弾を防ぐと、必殺技ゲージが少し溜まる

# ===== 必殺技 =====
SPECIAL_MAX = 100.0  # ゲージの最大値
SPECIAL_DAMAGE_TO_BOSS = 20  # ボスに与えるダメージ(ふつうの敵は一撃で倒せる)
SPECIAL_INVULNERABLE_TIME = 1.5  # 発動後の無敵時間(秒)
BOSS_SPECIAL_GAIN_PER_DAMAGE = 0.4  # ボスを攻撃したときに溜まる量

# ===== ステージの流れ =====
STAGE_INTRO_TIME = 2.5  # 「STAGE 1」を表示している時間(秒)
BOSS_WARNING_TIME = 3.0  # ボスが現れる前の「WARNING」の時間(秒)
STAGE_CLEAR_DELAY = 2.5  # ボスを倒してからクリア画面までの時間(秒)
BOSS_CLEAR_BONUS = 500  # ボス撃破ボーナス(ステージ番号をかけた点数)
STAGE_CLEAR_HEAL = 1  # ステージクリアで回復する耐久力
MAX_SHOOTERS_ON_SCREEN = 3  # 弾を撃つ敵の同時出現数の上限
