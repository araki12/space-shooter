// キーボード入力の担当。キーの種類(KeyA, Spaceなど)を、ゲーム用の操作名に変換する。
const MOVE_KEYS = {
  left: ["ArrowLeft", "KeyA"],
  right: ["ArrowRight", "KeyD"],
  up: ["ArrowUp", "KeyW"],
  down: ["ArrowDown", "KeyS"],
  fire: ["Space"],
};
const CONFIRM_KEYS = ["Enter"]; // 開始・再開・リトライ
const PAUSE_KEYS = ["KeyP", "Escape"];

const BLOCKED_BROWSER_KEYS = new Set([
  "ArrowUp",
  "ArrowDown",
  "ArrowLeft",
  "ArrowRight",
  "Space",
]); // ページのスクロールを防ぐ

export function createInput({ onConfirm, onPause, onBlur }) {
  const heldKeys = new Set();

  window.addEventListener("keydown", (event) => {
    if (BLOCKED_BROWSER_KEYS.has(event.code)) {
      event.preventDefault();
    }
    heldKeys.add(event.code);

    if (event.repeat) return; // 押しっぱなしで何度も反応しないようにする
    if (CONFIRM_KEYS.includes(event.code)) onConfirm();
    if (PAUSE_KEYS.includes(event.code)) onPause();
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
      for (const [action, codes] of Object.entries(MOVE_KEYS)) {
        controls[action] = codes.some((code) => heldKeys.has(code));
      }
      return controls;
    },
  };
}
