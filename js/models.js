import * as THREE from "three";

// 形(geometry)と素材(material)は、全ての弾・敵で使い回します。
// 1つずつ作るより軽くなります。見た目を変えたいときは、このファイルを編集しましょう。
const bulletGeometry = new THREE.SphereGeometry(0.13, 10, 8);
const bulletMaterial = new THREE.MeshBasicMaterial({ color: 0x8cf5ff });

const enemyGeometry = new THREE.IcosahedronGeometry(0.68, 1);
const enemyMaterial = new THREE.MeshStandardMaterial({
  color: 0xff5478,
  emissive: 0x72152f,
  emissiveIntensity: 0.8,
  flatShading: true,
  metalness: 0.2,
  roughness: 0.6,
});

export function createPlayerShip() {
  const ship = new THREE.Group();
  const hullMaterial = new THREE.MeshStandardMaterial({
    color: 0x8be5ff,
    emissive: 0x0b5b9c,
    emissiveIntensity: 1.1,
    metalness: 0.35,
    roughness: 0.3,
  });

  const hull = new THREE.Mesh(new THREE.ConeGeometry(0.5, 1.45, 5), hullMaterial);
  hull.rotation.x = -Math.PI / 2; // 円錐の先を奥(-z)へ向ける
  ship.add(hull);

  // 左右の翼。side が -1 なら左、1 なら右
  for (const side of [-1, 1]) {
    const wing = new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.07, 0.65), hullMaterial);
    wing.position.set(side * 0.7, -0.08, 0.3);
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
    new THREE.MeshBasicMaterial({ color: 0x40bfff }),
  );
  engine.position.z = 0.72;
  engine.scale.set(0.75, 0.75, 1.8);
  ship.add(engine);

  return ship;
}

export function createBullet() {
  const bullet = new THREE.Mesh(bulletGeometry, bulletMaterial);
  bullet.scale.set(0.8, 0.8, 4.5); // 奥行き方向に細長くして弾らしく見せる
  return bullet;
}

export function createEnemy() {
  const enemy = new THREE.Mesh(enemyGeometry, enemyMaterial);
  // 回転は見た目だけの演出なので、Pythonではなくこちらで決める
  enemy.userData.spin = {
    x: (Math.random() - 0.5) * 4,
    y: 1 + Math.random(),
  };
  return enemy;
}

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
