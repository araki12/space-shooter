import * as THREE from "three";
import { createEffects } from "./effects.js";
import {
  createBeam,
  createBullet,
  createEnemy,
  createEnemyBullet,
  createPlayerShip,
  createShield,
  createStars,
  updateStars,
} from "./models.js";

const FIELD_OF_VIEW = 50;
const FIELD_MARGIN = 1.0; // 動ける範囲の外側に確保する余白
const PREVIEW_POSITION = new THREE.Vector3(0, -1.5, 0); // 機体選択中の表示位置(Z以外)

// Three.jsの「シーン・カメラ・レンダラー」をまとめた担当。
// Pythonから受け取った状態を3Dの物体に反映して、画面に描く。
export function createRenderer(canvas) {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color("#050817");

  const camera = new THREE.PerspectiveCamera(FIELD_OF_VIEW, 1, 0.1, 100);
  camera.position.set(0, 0, 16);

  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

  scene.add(new THREE.AmbientLight(0x9ab8ff, 1.7));
  const blueLight = new THREE.PointLight(0x3d83ff, 35, 40);
  blueLight.position.set(-5, 5, 5);
  const pinkLight = new THREE.PointLight(0xff3f84, 18, 30);
  pinkLight.position.set(5, -4, -7);
  scene.add(blueLight, pinkLight);

  const stars = createStars();
  const effects = createEffects(scene);
  scene.add(stars);

  let playerShip = null;
  let shipId = null;
  let shieldMesh = null;
  let beamMesh = null;
  let themeName = null;
  const bulletMeshes = new Map(); // Pythonのid -> 3Dの物体
  const enemyBulletMeshes = new Map();
  const enemyMeshes = new Map();
  let field = null;
  let playerZ = 0;

  // 画面の縦横比が変わっても、自機の動ける範囲が必ず収まる位置にカメラを置く
  function fitCameraToField() {
    if (!field) return;
    const tan = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
    const distanceForHeight = (field.half_height + FIELD_MARGIN) / tan;
    const distanceForWidth = (field.half_width + FIELD_MARGIN) / (tan * camera.aspect);
    camera.position.z = playerZ + Math.max(distanceForHeight, distanceForWidth);
  }

  // Pythonの「物のリスト」と3Dの物体を一致させる。増えたら作り、消えたら取り除く
  function syncMeshes(items, meshes, createMesh, deltaTime) {
    const aliveIds = new Set();
    for (const item of items) {
      aliveIds.add(item.id);
      let mesh = meshes.get(item.id);
      if (!mesh) {
        mesh = createMesh(item);
        meshes.set(item.id, mesh);
        scene.add(mesh);
      }
      mesh.position.set(item.x, item.y, item.z);
      const spin = mesh.userData.spinTarget?.userData.spin;
      if (spin) {
        mesh.userData.spinTarget.rotation.x += spin.x * deltaTime;
        mesh.userData.spinTarget.rotation.y += spin.y * deltaTime;
      }
    }

    for (const [id, mesh] of meshes) {
      if (!aliveIds.has(id)) {
        scene.remove(mesh);
        meshes.delete(id);
      }
    }
  }

  function clearMeshes(meshes) {
    for (const mesh of meshes.values()) scene.remove(mesh);
    meshes.clear();
  }

  function setTheme(theme) {
    scene.background.set(theme.background);
    stars.material.color.set(theme.stars);
  }

  function drawBeam(beam) {
    if (!beam) {
      if (beamMesh) beamMesh.visible = false;
      return;
    }
    if (!beamMesh) {
      beamMesh = createBeam();
      scene.add(beamMesh);
    }
    beamMesh.visible = true;
    beamMesh.scale.set(beam.width * (0.4 + 0.6 * beam.life), beam.width * (0.4 + 0.6 * beam.life), beam.length);
    beamMesh.position.set(beam.x, beam.y, beam.z_start - beam.length / 2);
  }

  function drawShield(shield, player, shieldRadius) {
    if (!shieldMesh) {
      shieldMesh = createShield(shieldRadius);
      scene.add(shieldMesh);
    }
    shieldMesh.visible = shield.active;
    shieldMesh.position.set(player.x, player.y, player.z);
  }

  return {
    setField(newField, newPlayerZ, newShieldRadius) {
      field = newField;
      playerZ = newPlayerZ;
      this.shieldRadius = newShieldRadius;
      fitCameraToField();
    },

    setShip(newShipId) {
      if (newShipId === shipId) return;
      shipId = newShipId;
      if (playerShip) scene.remove(playerShip);
      playerShip = createPlayerShip(shipId);
      scene.add(playerShip);
    },

    resize() {
      const width = window.innerWidth;
      const height = window.innerHeight;
      camera.aspect = width / height;
      camera.updateProjectionMatrix();
      renderer.setSize(width, height, false);
      fitCameraToField();
    },

    // 爆発などの演出を始める。1回の更新につき1度だけ呼ぶこと(一時停止中に繰り返さないため)
    playEvents(events) {
      effects.play(events);
    },

    // 画面に残っている敵・弾・演出を全部消す(ステージ切り替えや機体選択に戻るとき)
    clearAll() {
      for (const meshes of [bulletMeshes, enemyBulletMeshes, enemyMeshes]) clearMeshes(meshes);
      effects.clear();
      if (beamMesh) beamMesh.visible = false;
      if (shieldMesh) shieldMesh.visible = false;
    },

    // state: Pythonから届いた最新の状態。nullなら機体選択中で、機体がゆっくり回る
    // deltaTime: 前のフレームからの経過秒。0を渡すと演出も止まる(一時停止中など)
    draw(state, deltaTime) {
      updateStars(stars, deltaTime);
      effects.update(deltaTime);

      if (!state) {
        if (playerShip) {
          playerShip.visible = true;
          playerShip.position.set(PREVIEW_POSITION.x, PREVIEW_POSITION.y, playerZ);
          playerShip.rotation.y += deltaTime;
        }
        renderer.render(scene, camera);
        return;
      }

      if (state.stage.theme.background !== themeName) {
        themeName = state.stage.theme.background;
        setTheme(state.stage.theme);
      }
      playerShip.rotation.y = 0;
      playerShip.visible = !state.player.invulnerable || Math.floor(performance.now() / 80) % 2 === 0; // 無敵中は点滅
      playerShip.position.set(state.player.x, state.player.y, state.player.z);

      syncMeshes(state.bullets, bulletMeshes, (b) => createBullet(b.size), deltaTime);
      syncMeshes(state.enemy_bullets, enemyBulletMeshes, createEnemyBullet, deltaTime);
      syncMeshes(state.enemies, enemyMeshes, (e) => createEnemy(e.kind), deltaTime);
      drawBeam(state.beam);
      drawShield(state.shield, state.player, this.shieldRadius);
      renderer.render(scene, camera);
    },
  };
}
