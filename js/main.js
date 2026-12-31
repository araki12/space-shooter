import { createInput } from "./input.js";
import { loadGame } from "./python.js";
import { createRenderer } from "./renderer.js";
import { createUi } from "./ui.js";

// 全体の流れ(ゲームの状態遷移)をつなぐ担当。
//   loading → select → playing ⇄ paused
//                         ↓
//        stage_clear → playing(次のステージ) …
//        game_clear / game_over → select
const BEST_SCORE_KEY = "star-pilot-best-score";

const ui = createUi();
const renderer = createRenderer(document.querySelector("#scene"));
const input = createInput({
  onConfirm: handleConfirm,
  onPause: togglePause,
  onNavigate: moveShipSelection,
  onBlur: pauseIfPlaying,
});

let game = null; // Python のゲーム(読み込み後に入る)
let phase = "loading";
let state = null; // Python から届いた最新の状態(機体選択中はnull)
let selectedShip = 0;
let previousStatus = "playing";
let bestScore = loadBestScore();
let lastTime = 0;

function loadBestScore() {
  try {
    return Number(localStorage.getItem(BEST_SCORE_KEY)) || 0;
  } catch {
    return 0; // 保存が使えないブラウザ設定でも遊べるようにする
  }
}

function saveBestScore(score) {
  try {
    localStorage.setItem(BEST_SCORE_KEY, String(score));
  } catch {
    // 保存できなくてもゲームは続けられる
  }
}

// ===== 機体選択 =====
function showSelect() {
  phase = "select";
  state = null;
  renderer.clearAll();
  ui.hideHud();
  ui.showShipSelect(game.config.ships, pickShip);
  pickShip(selectedShip);
}

function pickShip(index) {
  selectedShip = index;
  ui.selectShipCard(index);
  renderer.setShip(game.config.ships[index].id);
}

function moveShipSelection(direction) {
  if (phase !== "select") return;
  const count = game.config.ships.length;
  pickShip((selectedShip + direction + count) % count);
}

// ===== ゲームの進行 =====
function applyState(newState) {
  state = newState;
  renderer.playEvents(state.events);
  if (state.events.some((event) => event.type === "player_hit")) ui.flashDamage();
  ui.updateHud({ state, best: bestScore });
}

function startGame() {
  const ship = game.config.ships[selectedShip];
  renderer.clearAll();
  renderer.setShip(ship.id);
  phase = "playing";
  previousStatus = "playing";
  ui.hideMessage();
  applyState(game.start(ship.id));
}

function startNextStage() {
  renderer.clearAll();
  phase = "playing";
  previousStatus = "playing";
  ui.hideMessage();
  applyState(game.nextStage());
}

function recordScore() {
  const isNewBest = state.score > bestScore;
  if (isNewBest) {
    bestScore = state.score;
    saveBestScore(bestScore);
  }
  return `スコア ${state.score}${isNewBest ? "（ベスト更新！）" : `　ベスト ${bestScore}`}`;
}

// Python側の status が変わった瞬間に、メッセージを出して画面を切り替える
function handleStatusChange() {
  if (state.status === previousStatus) return;
  previousStatus = state.status;

  if (state.status === "game_over") {
    phase = "game_over";
    ui.showMessage({
      title: "ミッション失敗",
      detail: recordScore(),
      buttonLabel: "機体選択へ (Enter)",
    });
  } else if (state.status === "stage_clear") {
    phase = "stage_clear";
    ui.showMessage({
      title: `STAGE ${state.stage.number} CLEAR!`,
      detail: `スコア ${state.score}　耐久力が1回復した`,
      buttonLabel: "次のステージへ (Enter)",
    });
  } else if (state.status === "game_clear") {
    phase = "game_clear";
    ui.showMessage({
      title: "ALL CLEAR!",
      detail: recordScore(),
      buttonLabel: "機体選択へ (Enter)",
    });
  }
}

function pauseGame() {
  phase = "paused";
  ui.showMessage({ title: "一時停止", buttonLabel: "再開 (Enter / P)" });
}

function resumeGame() {
  phase = "playing";
  ui.hideMessage();
}

function pauseIfPlaying() {
  if (phase === "playing") pauseGame();
}

function togglePause() {
  if (phase === "playing") pauseGame();
  else if (phase === "paused") resumeGame();
}

function handleConfirm() {
  if (phase === "select") startGame();
  else if (phase === "paused") resumeGame();
  else if (phase === "stage_clear") startNextStage();
  else if (phase === "game_over" || phase === "game_clear") showSelect();
}

// 1秒に約60回呼ばれる。「状態を進める → 描く」の繰り返しがゲームの基本形。
function frame(time) {
  requestAnimationFrame(frame);
  const deltaTime = Math.min((time - lastTime) / 1000, 0.05);
  lastTime = time;

  if (phase === "playing") {
    applyState(game.update(deltaTime, input.getControls()));
    handleStatusChange();
  }
  renderer.draw(state, phase === "paused" ? 0 : deltaTime);
}

async function boot() {
  try {
    game = await loadGame();
    renderer.setField(game.config.field, game.config.player_z, game.config.shield_radius);
    showSelect();
  } catch (error) {
    console.error(error);
    phase = "error";
    ui.showMessage({ title: "ゲームを起動できませんでした", detail: error.message });
  }
}

ui.onActionClick(handleConfirm);
window.addEventListener("resize", () => renderer.resize());
renderer.resize();
requestAnimationFrame(frame);
boot();
