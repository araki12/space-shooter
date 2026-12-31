// キーボード入力の担当。キーの種類(KeyA, Spaceなど)を、ゲーム用の操作名に変換する。
const ACTION_KEYS = {
  left: ["ArrowLeft", "KeyA"],
  right: ["ArrowRight", "KeyD"],
  up: ["ArrowUp", "KeyW"],
  down: ["ArrowDown", "KeyS"],
  fire: ["Space"],
  shield: ["ShiftLeft", "ShiftRight", "KeyX"],
  special: ["KeyZ", "KeyE"],
};
const CONFIRM_KEYS = ["Enter"]; // 開始・再開・次へ
const PAUSE_KEYS = ["KeyP", "Escape"];

const BLOCKED_BROWSER_KEYS = new Set([
  "ArrowUp",
  "ArrowDown",
  "ArrowLeft",
  "ArrowRight",
  "Space",
]); // ページのスクロールを防ぐ

export function createInput({ onConfirm, onPause, onNavigate, onBlur }) {
  const heldKeys = new Set();

  window.addEventListener("keydown", (event) => {
    if (BLOCKED_BROWSER_KEYS.has(event.code)) {
      event.preventDefault();
    }
    heldKeys.add(event.code);

    if (event.repeat) return; // 押しっぱなしで何度も反応しないようにする
    if (CONFIRM_KEYS.includes(event.code)) onConfirm();
    if (PAUSE_KEYS.includes(event.code)) onPause();
    // 機体選択画面で左右キーが使えるように、押した向きを伝える
    if (ACTION_KEYS.left.includes(event.code)) onNavigate(-1);
    if (ACTION_KEYS.right.includes(event.code)) onNavigate(1);
  });

  window.addEventListener("keyup", (event) => heldKeys.delete(event.code));

  // 別のタブやウィンドウに移ったとき、キーが押されたままになるのを防ぐ
  window.addEventListener("blur", () => {
    heldKeys.clear();
    onBlur();
  });

  return {
    // 押されている操作を { left: true, fire: false, ... } の形で返す
    getControls() {
      const controls = {};
      for (const [action, codes] of Object.entries(ACTION_KEYS)) {
        controls[action] = codes.some((code) => heldKeys.has(code));
      }
      return controls;
    },
  };
}
