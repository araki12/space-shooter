// 画面上の文字や表示(HUD・メッセージ・機体選択)の担当。
// HTMLの部品を書き換えるだけで、ゲームの計算はしない。
export function createUi() {
  const $ = (selector) => document.querySelector(selector);
  const scoreElement = $("#score");
  const bestElement = $("#best");
  const healthElement = $("#health");
  const messageElement = $("#message");
  const titleElement = $("#message-title");
  const detailElement = $("#message-detail");
  const actionButton = $("#action");
  const shipList = $("#ship-list");
  const damageFlash = $("#damage-flash");
  const stageLabel = $("#stage-label");
  const bossBar = $("#boss-bar");
  const bossName = $("#boss-name");
  const bossFill = $("#boss-fill");
  const banner = $("#banner");
  const bannerTitle = $("#banner-title");
  const bannerSubtitle = $("#banner-subtitle");
  const gauges = $("#gauges");
  const weaponGauge = $("#gauge-weapon");
  const shieldGauge = $("#gauge-shield");
  const specialGauge = $("#gauge-special");

  let shipCards = [];

  // ゲージの中身を、0〜1の割合で伸び縮みさせる
  function setGauge(gauge, ratio) {
    gauge.querySelector(".fill").style.transform = `scaleX(${Math.max(0, Math.min(1, ratio))})`;
  }

  return {
    showMessage({ title, detail = "", buttonLabel = "" }) {
      titleElement.textContent = title;
      detailElement.textContent = detail;
      actionButton.textContent = buttonLabel;
      actionButton.hidden = !buttonLabel;
      shipList.hidden = true;
      messageElement.classList.remove("wide");
      messageElement.hidden = false;
      actionButton.blur(); // フォーカスが残っていると、Spaceキーで押されてしまうため
    },

    hideMessage() {
      messageElement.hidden = true;
    },

    // 機体選択画面。ships は Python の設定、onPick(番号) はカードを押したときに呼ぶ
    showShipSelect(ships, onPick) {
      this.showMessage({
        title: "STAR PILOT",
        detail: "機体を選んでください (← → で選択 / Enter で出撃)",
        buttonLabel: "出撃 (Enter)",
      });
      shipList.replaceChildren(
        ...ships.map((ship, index) => {
          const card = document.createElement("button");
          card.type = "button";
          card.className = "ship-card";
          card.innerHTML = `
            <strong></strong>
            <span class="weapon"></span>
            <small></small>
            <span class="spec"></span>`;
          card.querySelector("strong").textContent = ship.name;
          card.querySelector(".weapon").textContent = ship.weapon;
          card.querySelector("small").textContent = ship.description;
          card.querySelector(".spec").textContent =
            `速さ ${"★".repeat(Math.round(ship.speed / 2))}　耐久 ${"♥".repeat(ship.max_health)}`;
          card.addEventListener("click", () => onPick(index));
          return card;
        }),
      );
      shipCards = [...shipList.children];
      shipList.hidden = false;
      messageElement.classList.add("wide");
    },

    selectShipCard(index) {
      shipCards.forEach((card, i) => card.classList.toggle("selected", i === index));
    },

    updateHud({ state, best }) {
      scoreElement.textContent = String(state.score);
      bestElement.textContent = String(Math.max(best, state.score));
      healthElement.textContent = "♥".repeat(state.health) + "♡".repeat(state.max_health - state.health);
      healthElement.setAttribute("aria-label", `耐久力 ${state.health} / ${state.max_health}`);

      stageLabel.hidden = false;
      stageLabel.textContent = `STAGE ${state.stage.number} / ${state.stage.total}　${state.stage.name}`;

      gauges.hidden = false;
      weaponGauge.hidden = !state.weapon;
      if (state.weapon) {
        weaponGauge.querySelector(".gauge-label").textContent = state.weapon.label;
        setGauge(weaponGauge, state.weapon.ratio);
      }
      setGauge(shieldGauge, state.shield.ready);
      shieldGauge.classList.toggle("active", state.shield.active);
      setGauge(specialGauge, state.special);
      specialGauge.classList.toggle("full", state.special >= 1);

      bossBar.hidden = !state.boss;
      if (state.boss) {
        bossName.textContent = state.boss.name;
        bossFill.style.transform = `scaleX(${state.boss.hp / state.boss.max_hp})`;
      }

      banner.hidden = !state.banner;
      if (state.banner) {
        bannerTitle.textContent = state.banner.title;
        bannerSubtitle.textContent = state.banner.subtitle;
        banner.classList.toggle("warning", state.banner.title === "WARNING");
      }
    },

    // 機体選択に戻るとき、プレイ用の表示を隠す
    hideHud() {
      for (const element of [stageLabel, bossBar, banner, gauges]) element.hidden = true;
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
