import { createInput } from "./input.js";
import { loadGame } from "./python.js";
import { createRenderer } from "./renderer.js";
import { createUi } from "./ui.js";

// 全体の流れ(ゲームの状態遷移)をつなぐ担当。
//   loading → ready → playing ⇄ paused
//                       ↓
//                   game_over → playing …
const BEST_SCORE_KEY = "star-pilot-best-score";

const ui = createUi();
const renderer = createRenderer(document.querySelector("#scene"));
const input = createInput({
  onConfirm: handleConfirm,
  onPause: togglePause,
  onBlur: pauseIfPlaying,
});

let game = null; // Python のゲーム(読み込み後に入る)
let phase = "loading";
let state = null; // Python から届いた最新の状態
let previousHealth = 0;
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

function refreshHud() {
  ui.updateHud({
    score: state.score,
    best: Math.max(bestScore, state.score),
    health: state.health,
    maxHealth: game.config.max_health,
  });
}

function startGame() {
  state = game.restart();
  previousHealth = state.health;
  phase = "playing";
  ui.hideMessage();
  refreshHud();
}

function endGame() {
  phase = "game_over";
  const isNewBest = state.score > bestScore;
  if (isNewBest) {
    bestScore = state.score;
    saveBestScore(bestScore);
  }
  ui.showMessage({
    title: "ミッション失敗",
    detail: `スコア ${state.score}${isNewBest ? "（ベスト更新！）" : `　ベスト ${bestScore}`}`,
    buttonLabel: "もう一度プレイ (Enter)",
  });
  refreshHud();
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
  if (phase === "ready" || phase === "game_over") startGame();
  else if (phase === "paused") resumeGame();
}

function updatePlaying(deltaTime) {
  state = game.update(deltaTime, input.getControls());
  if (state.health < previousHealth) ui.flashDamage();
  previousHealth = state.health;
  refreshHud();
  if (state.status === "game_over") endGame();
}

// 1秒に約60回呼ばれる。「状態を進める → 描く」の繰り返しがゲームの基本形。
function frame(time) {
  requestAnimationFrame(frame);
  const deltaTime = Math.min((time - lastTime) / 1000, 0.05);
  lastTime = time;

  if (phase === "playing") updatePlaying(deltaTime);
  renderer.draw(state, phase === "paused" ? 0 : deltaTime);
}

async function boot() {
  try {
    game = await loadGame();
    renderer.setField(game.config.field, game.config.player_z);
    state = game.restart();
    previousHealth = state.health;
    refreshHud();
    phase = "ready";
    ui.showMessage({
      title: "STAR PILOT",
      detail: "敵を撃ち落とし、ぶつからないように飛ぼう",
      buttonLabel: "ゲーム開始 (Enter)",
    });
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
