import * as THREE from "three";
import {
  createBullet,
  createEnemy,
  createPlayerShip,
  createStars,
  updateStars,
} from "./models.js";

const FIELD_OF_VIEW = 50;
const FIELD_MARGIN = 1.0; // 動ける範囲の外側に確保する余白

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

  const playerShip = createPlayerShip();
  playerShip.visible = false; // Pythonから最初の状態が届くまで隠す
  const stars = createStars();
  scene.add(playerShip, stars);

  const bulletMeshes = new Map(); // Pythonのid -> 3Dの物体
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
        mesh = createMesh();
        meshes.set(item.id, mesh);
        scene.add(mesh);
      }
      mesh.position.set(item.x, item.y, item.z);
      if (mesh.userData.spin) {
        mesh.rotation.x += mesh.userData.spin.x * deltaTime;
        mesh.rotation.y += mesh.userData.spin.y * deltaTime;
      }
    }

    for (const [id, mesh] of meshes) {
      if (!aliveIds.has(id)) {
        scene.remove(mesh);
        meshes.delete(id);
      }
    }
  }

  return {
    setField(newField, newPlayerZ) {
      field = newField;
      playerZ = newPlayerZ;
      fitCameraToField();
    },

    resize() {
      const width = window.innerWidth;
      const height = window.innerHeight;
      camera.aspect = width / height;
      camera.updateProjectionMatrix();
      renderer.setSize(width, height, false);
      fitCameraToField();
    },

    // state: Pythonから届いた最新の状態(まだ無ければnull)
    // deltaTime: 前のフレームからの経過秒。0を渡すと演出も止まる(一時停止中など)
    draw(state, deltaTime) {
      updateStars(stars, deltaTime);
      if (state) {
        playerShip.visible = true;
        playerShip.position.set(state.player.x, state.player.y, state.player.z);
        syncMeshes(state.bullets, bulletMeshes, createBullet, deltaTime);
        syncMeshes(state.enemies, enemyMeshes, createEnemy, deltaTime);
      }
      renderer.render(scene, camera);
    },
  };
}
