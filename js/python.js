// PythonのゲームルールをブラウザのPyodideで動かし、JavaScriptから呼べる形にする担当。
// python/ フォルダの .py ファイルを全部、Pyodide の中に置いてから import する。
// 新しい .py ファイルを増やしたら、この一覧にも書き足すこと。
const PYTHON_FILES = [
  "settings.py",
  "entities.py",
  "weapons.py",
  "ships.py",
  "stages.py",
  "enemies.py",
  "game.py",
];

export async function loadGame() {
  // pyodide.js は index.html で読み込み済み。失敗していたらここで分かりやすく伝える
  if (typeof loadPyodide !== "function") {
    throw new Error("Pyodideを読み込めませんでした。インターネット接続を確認してください。");
  }
  const pyodide = await loadPyodide();

  for (const name of PYTHON_FILES) {
    const response = await fetch(new URL(`../python/${name}`, import.meta.url));
    if (!response.ok) {
      throw new Error(`${name}を読み込めませんでした (${response.status})`);
    }
    pyodide.FS.writeFile(name, await response.text());
  }
  const game = pyodide.pyimport("game");

  return {
    config: JSON.parse(game.get_config()),
    start: (shipId) => JSON.parse(game.start(shipId)),
    nextStage: () => JSON.parse(game.next_stage()),
    // 1フレーム分ゲームを進めて、最新の状態を返す
    update: (deltaTime, controls) => JSON.parse(game.step(deltaTime, JSON.stringify(controls))),
  };
}
