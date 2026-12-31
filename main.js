const message = document.querySelector("#message");
const messageTitle = document.querySelector("#message-title");
const messageDetail = document.querySelector("#message-detail");

let THREE;
try {
  THREE = await import("three");
} catch (error) {
  messageTitle.textContent = "3Dライブラリを読み込めませんでした";
  messageDetail.textContent = "インターネット接続を確認して、ページを再読み込みしてください";
  message.hidden = false;
  console.error(error);
  throw error;
}

const canvas = document.querySelector("#scene");
const restartButton = document.querySelector("#restart");
const scoreElement = document.querySelector("#score");
const healthElement = document.querySelector("#health");

const scene = new THREE.Scene();
scene.background = new THREE.Color("#050817");

const camera = new THREE.PerspectiveCamera(50, 1, 0.1, 100);
camera.position.set(0, 0, 16);
camera.lookAt(0, 0, 0);

const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;

scene.add(new THREE.AmbientLight(0x9ab8ff, 1.7));

const blueLight = new THREE.PointLight(0x3d83ff, 35, 40);
blueLight.position.set(-5, 5, 5);
scene.add(blueLight);

const pinkLight = new THREE.PointLight(0xff3f84, 18, 30);
pinkLight.position.set(5, -4, -7);
scene.add(pinkLight);

const player = createPlayer();
scene.add(player);

const stars = createStars();
scene.add(stars);

const bulletMeshes = new Map();
const enemyMeshes = new Map();
const keys = new Set();
let pyodide;
let updateGame;
let restartPressed = false;
let previousTime = 0;
let gameOverShown = false;

function createPlayer() {
  const ship = new THREE.Group();
  const hull = new THREE.Mesh(
    new THREE.ConeGeometry(0.58, 1.45, 5),
    new THREE.MeshStandardMaterial({
      color: 0x8be5ff,
      emissive: 0x0b5b9c,
      emissiveIntensity: 1.1,
      metalness: 0.35,
      roughness: 0.3,
    }),
  );
  hull.rotation.x = -Math.PI / 2;
  ship.add(hull);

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

function createStars() {
  const count = 650;
  const positions = new Float32Array(count * 3);
  for (let i = 0; i < count; i += 1) {
    positions[i * 3] = (Math.random() - 0.5) * 55;
    positions[i * 3 + 1] = (Math.random() - 0.5) * 36;
    positions[i * 3 + 2] = Math.random() * 75 - 58;
  }

  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.BufferAttribute(positions, 3));
  const material = new THREE.PointsMaterial({
    color: 0xb9d8ff,
    size: 0.075,
    transparent: true,
    opacity: 0.82,
    sizeAttenuation: true,
  });
  return new THREE.Points(geometry, material);
}

function makeBullet() {
  const bullet = new THREE.Mesh(
    new THREE.SphereGeometry(0.13, 10, 8),
    new THREE.MeshBasicMaterial({ color: 0x8cf5ff }),
  );
  bullet.scale.set(0.8, 0.8, 4.5);
  return bullet;
}

function makeEnemy() {
  const enemy = new THREE.Mesh(
    new THREE.IcosahedronGeometry(0.68, 1),
    new THREE.MeshStandardMaterial({
      color: 0xff5478,
      emissive: 0x72152f,
      emissiveIntensity: 0.8,
      flatShading: true,
      metalness: 0.2,
      roughness: 0.6,
    }),
  );
  return enemy;
}

function syncEntities(items, meshes, createMesh) {
  const activeIds = new Set();
  for (const item of items) {
    activeIds.add(item.id);
    let mesh = meshes.get(item.id);
    if (!mesh) {
      mesh = createMesh();
      meshes.set(item.id, mesh);
      scene.add(mesh);
    }
    mesh.position.set(item.x, item.y, item.z);
    if ("spin" in item) {
      mesh.rotation.x += item.spin * 0.01;
      mesh.rotation.y += 0.018;
    }
  }

  for (const [id, mesh] of meshes) {
    if (!activeIds.has(id)) {
      scene.remove(mesh);
      mesh.geometry.dispose();
      mesh.material.dispose();
      meshes.delete(id);
    }
  }
}

function readControls() {
  const pressed = (...codes) => codes.some((code) => keys.has(code));
  const halfViewWidth = (camera.position.z - 3.5) * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * camera.aspect;
  return {
    left: pressed("ArrowLeft", "KeyA"),
    right: pressed("ArrowRight", "KeyD"),
    up: pressed("ArrowUp", "KeyW"),
    down: pressed("ArrowDown", "KeyS"),
    fire: pressed("Space"),
    restart: restartPressed,
    limit_x: Math.max(1.8, Math.min(6, halfViewWidth - 0.8)),
  };
}

function updateHud(state) {
  scoreElement.textContent = String(state.score);
  healthElement.textContent = state.player.health > 0
    ? `${"♥ ".repeat(state.player.health).trim()}`
    : "—";

  if (state.game_over && !gameOverShown) {
    gameOverShown = true;
    messageTitle.textContent = "ミッション失敗";
    messageDetail.textContent = `スコア: ${state.score}`;
    restartButton.hidden = false;
    message.hidden = false;
  }
}

function resize() {
  const width = window.innerWidth;
  const height = window.innerHeight;
  camera.aspect = width / height;
  camera.updateProjectionMatrix();
  renderer.setSize(width, height, false);
}

function updateStars(deltaTime) {
  const positions = stars.geometry.attributes.position.array;
  for (let i = 2; i < positions.length; i += 3) {
    positions[i] += 8 * deltaTime;
    if (positions[i] > 16) {
      positions[i] = -58;
    }
  }
  stars.geometry.attributes.position.needsUpdate = true;
}

function frame(time) {
  requestAnimationFrame(frame);
  if (!updateGame) {
    renderer.render(scene, camera);
    return;
  }

  const deltaTime = previousTime === 0 ? 0 : Math.min((time - previousTime) / 1000, 0.05);
  previousTime = time;
  updateStars(deltaTime);

  const state = JSON.parse(updateGame(deltaTime, JSON.stringify(readControls())));
  restartPressed = false;
  player.position.set(state.player.x, state.player.y, 3.5);
  syncEntities(state.bullets, bulletMeshes, makeBullet);
  syncEntities(state.enemies, enemyMeshes, makeEnemy);
  updateHud(state);

  if (!state.game_over && gameOverShown) {
    gameOverShown = false;
    message.hidden = true;
    restartButton.hidden = true;
  }

  renderer.render(scene, camera);
}

async function startPython() {
  try {
    pyodide = await loadPyodide({
      indexURL: "https://cdn.jsdelivr.net/pyodide/v314.0.0/full/",
    });
    const pythonSource = await fetch("./game.py").then((response) => {
      if (!response.ok) {
        throw new Error(`game.pyを読み込めませんでした (${response.status})`);
      }
      return response.text();
    });
    await pyodide.runPythonAsync(pythonSource);
    updateGame = pyodide.globals.get("update_game");
    message.hidden = true;
  } catch (error) {
    messageTitle.textContent = "ゲームを起動できませんでした";
    messageDetail.textContent = error.message;
    message.hidden = false;
    console.error(error);
  }
}

window.addEventListener("keydown", (event) => {
  if (["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", "Space"].includes(event.code)) {
    event.preventDefault();
  }
  keys.add(event.code);
  if (event.code === "Enter") {
    restartPressed = true;
  }
});

window.addEventListener("keyup", (event) => keys.delete(event.code));
window.addEventListener("blur", () => keys.clear());
window.addEventListener("resize", resize);
restartButton.addEventListener("click", () => {
  restartPressed = true;
});

resize();
requestAnimationFrame(frame);
startPython();
