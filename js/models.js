import * as THREE from "three";

// 3Dの見た目(形・色)を作る担当。見た目を変えたいときは、このファイルを編集しましょう。
// 形(geometry)と素材(material)は、使い回すと軽くなります。

// ===== 自機 =====
// 機体ごとの色と形の違い。ここに足せば新しい機体の見た目が作れる。
const SHIP_LOOKS = {
  falcon: { color: 0x8be5ff, glow: 0x0b5b9c, wingWidth: 1.1, hullWidth: 0.5 },
  blaster: { color: 0x9dff9d, glow: 0x14702a, wingWidth: 1.5, hullWidth: 0.62 },
  lancer: { color: 0xd9a8ff, glow: 0x59208f, wingWidth: 0.8, hullWidth: 0.38 },
};

export function createPlayerShip(shipId) {
  const look = SHIP_LOOKS[shipId] ?? SHIP_LOOKS.falcon;
  const ship = new THREE.Group();
  const hullMaterial = new THREE.MeshStandardMaterial({
    color: look.color,
    emissive: look.glow,
    emissiveIntensity: 1.1,
    metalness: 0.35,
    roughness: 0.3,
  });

  const hull = new THREE.Mesh(new THREE.ConeGeometry(look.hullWidth, 1.45, 5), hullMaterial);
  hull.rotation.x = -Math.PI / 2; // 円錐の先を奥(-z)へ向ける
  ship.add(hull);

  // 左右の翼。side が -1 なら左、1 なら右
  for (const side of [-1, 1]) {
    const wing = new THREE.Mesh(new THREE.BoxGeometry(look.wingWidth, 0.07, 0.65), hullMaterial);
    wing.position.set(side * (look.wingWidth * 0.64), -0.08, 0.3);
    wing.rotation.z = side * 0.18;
    ship.add(wing);
  }

  const cockpit = new THREE.Mesh(
    new THREE.SphereGeometry(0.24, 16, 12),
    new THREE.MeshBasicMaterial({ color: 0xd7fbff }),
  );
  cockpit.scale.set(0.75, 0.75, 1.5);
  cockpit.position.z = 0.12;
  ship.add(cockpit);

  const engine = new THREE.Mesh(
    new THREE.SphereGeometry(0.18, 12, 10),
    new THREE.MeshBasicMaterial({ color: look.color }),
  );
  engine.position.z = 0.72;
  engine.scale.set(0.75, 0.75, 1.8);
  ship.add(engine);

  return ship;
}

// ===== 自機の攻撃 =====
const bulletGeometry = new THREE.SphereGeometry(0.13, 10, 8);
const bulletMaterial = new THREE.MeshBasicMaterial({ color: 0x8cf5ff });

export function createBullet(size = 1) {
  const bullet = new THREE.Mesh(bulletGeometry, bulletMaterial);
  bullet.scale.set(0.8 * size, 0.8 * size, 4.5 * size); // 奥行き方向に細長くして弾らしく見せる
  return bullet;
}

const beamMaterial = new THREE.MeshBasicMaterial({
  color: 0xe2b8ff,
  transparent: true,
  opacity: 0.85,
  blending: THREE.AdditiveBlending,
  depthWrite: false,
});

// 1x1x1の箱を作り、描くたびに長さ・太さを伸び縮みさせる
export function createBeam() {
  return new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), beamMaterial);
}

const shieldMaterial = new THREE.MeshBasicMaterial({
  color: 0x6fd4ff,
  transparent: true,
  opacity: 0.35,
  blending: THREE.AdditiveBlending,
  depthWrite: false,
});

export function createShield(radius) {
  return new THREE.Mesh(new THREE.SphereGeometry(radius, 24, 16), shieldMaterial);
}

// ===== 敵 =====
function enemyMaterial(color, emissive) {
  return new THREE.MeshStandardMaterial({
    color,
    emissive,
    emissiveIntensity: 0.8,
    flatShading: true,
    metalness: 0.2,
    roughness: 0.6,
  });
}

// 敵の種類ごとの見た目。Pythonの敵の名前(kind)と同じキーにする。
// radius は Python 側の当たり判定の大きさと合わせる。
const ENEMY_LOOKS = {
  drone: { radius: 0.68, material: enemyMaterial(0xff5478, 0x72152f) },
  zigzag: { radius: 0.68, material: enemyMaterial(0xffb347, 0x7a3b00), flat: true },
  shooter: { radius: 0.85, material: enemyMaterial(0xb26bff, 0x3a1470) },
  guardian: { radius: 1.8, material: enemyMaterial(0x4f8bff, 0x102a78), ring: true },
  stalker: { radius: 2.0, material: enemyMaterial(0x3de0a2, 0x0a5a3c), ring: true },
  overlord: { radius: 2.4, material: enemyMaterial(0xff3d3d, 0x7a0b0b), ring: true },
};
const BOSS_KINDS = new Set(["guardian", "stalker", "overlord"]);

export function isBoss(kind) {
  return BOSS_KINDS.has(kind);
}

export function createEnemy(kind) {
  const look = ENEMY_LOOKS[kind] ?? ENEMY_LOOKS.drone;
  const group = new THREE.Group();
  const body = new THREE.Mesh(new THREE.IcosahedronGeometry(look.radius, 1), look.material);
  if (look.flat) body.scale.set(1.3, 0.6, 1.3); // ジグザグは平たい円盤型
  group.add(body);

  if (look.ring) {
    const ring = new THREE.Mesh(
      new THREE.TorusGeometry(look.radius * 1.5, 0.1, 8, 32),
      look.material,
    );
    ring.rotation.x = Math.PI / 2.4;
    group.add(ring);
  }

  // 回転は見た目だけの演出なので、Pythonではなくこちらで決める
  const spinSpeed = look.ring ? 0.4 : 1;
  body.userData.spin = { x: (Math.random() - 0.5) * 4 * spinSpeed, y: (1 + Math.random()) * spinSpeed };
  group.userData.spinTarget = body;
  return group;
}

const enemyBulletGeometry = new THREE.SphereGeometry(0.2, 10, 8);
const enemyBulletMaterial = new THREE.MeshBasicMaterial({ color: 0xff7a3d });

export function createEnemyBullet() {
  return new THREE.Mesh(enemyBulletGeometry, enemyBulletMaterial);
}

// ===== 背景の星 =====
const STAR_COUNT = 650;
const STAR_NEAR_Z = 16;
const STAR_FAR_Z = -58;
const STAR_SPEED = 8;

export function createStars() {
  const positions = new Float32Array(STAR_COUNT * 3);
  for (let i = 0; i < STAR_COUNT; i += 1) {
    positions[i * 3] = (Math.random() - 0.5) * 55;
    positions[i * 3 + 1] = (Math.random() - 0.5) * 36;
    positions[i * 3 + 2] = STAR_FAR_Z + Math.random() * (STAR_NEAR_Z - STAR_FAR_Z);
  }

  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.BufferAttribute(positions, 3));
  const material = new THREE.PointsMaterial({
    color: 0xb9d8ff,
    size: 0.075,
    transparent: true,
    opacity: 0.82,
  });
  return new THREE.Points(geometry, material);
}

// 星を手前に流して、前へ進んでいるように見せる
export function updateStars(stars, deltaTime) {
  const positions = stars.geometry.attributes.position.array;
  for (let i = 2; i < positions.length; i += 3) {
    positions[i] += STAR_SPEED * deltaTime;
    if (positions[i] > STAR_NEAR_Z) {
      positions[i] = STAR_FAR_Z;
    }
  }
  stars.geometry.attributes.position.needsUpdate = true;
}
