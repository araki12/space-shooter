// 画面上の文字や表示(HUD・メッセージ)の担当。HTMLの部品を書き換えるだけで、ゲームの計算はしない。
export function createUi() {
  const scoreElement = document.querySelector("#score");
  const bestElement = document.querySelector("#best");
  const healthElement = document.querySelector("#health");
  const messageElement = document.querySelector("#message");
  const titleElement = document.querySelector("#message-title");
  const detailElement = document.querySelector("#message-detail");
  const actionButton = document.querySelector("#action");
  const damageFlash = document.querySelector("#damage-flash");

  return {
    showMessage({ title, detail = "", buttonLabel = "" }) {
      titleElement.textContent = title;
      detailElement.textContent = detail;
      actionButton.textContent = buttonLabel;
      actionButton.hidden = !buttonLabel;
      messageElement.hidden = false;
      actionButton.blur(); // フォーカスが残っていると、Spaceキーで押されてしまうため
    },

    hideMessage() {
      messageElement.hidden = true;
    },

    updateHud({ score, best, health, maxHealth }) {
      scoreElement.textContent = String(score);
      bestElement.textContent = String(best);
      healthElement.textContent = "♥".repeat(health) + "♡".repeat(maxHealth - health);
      healthElement.setAttribute("aria-label", `耐久力 ${health} / ${maxHealth}`);
    },

    // ダメージを受けたことを、画面の赤い点滅で知らせる
    flashDamage() {
      damageFlash.classList.remove("active");
      void damageFlash.offsetWidth; // アニメーションを最初からやり直すためのおまじない
      damageFlash.classList.add("active");
    },

    onActionClick(handler) {
      actionButton.addEventListener("click", handler);
    },
  };
}
