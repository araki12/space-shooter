// PythonのゲームルールをブラウザのPyodideで動かし、JavaScriptから呼べる形にする担当。
const GAME_SOURCE_URL = new URL("../python/game.py", import.meta.url);

export async function loadGame() {
  // pyodide.js は index.html で読み込み済み。失敗していたらここで分かりやすく伝える
  if (typeof loadPyodide !== "function") {
    throw new Error("Pyodideを読み込めませんでした。インターネット接続を確認してください。");
  }
  const pyodide = await loadPyodide();

  const response = await fetch(GAME_SOURCE_URL);
  if (!response.ok) {
    throw new Error(`game.pyを読み込めませんでした (${response.status})`);
  }
  // game.pyをPyodide内のファイルとして置き、Pythonの普通のモジュールとして import する
  pyodide.FS.writeFile("game.py", await response.text());
  const game = pyodide.pyimport("game");

  return {
    config: JSON.parse(game.get_config()),
    restart: () => JSON.parse(game.restart()),
    // 1フレーム分ゲームを進めて、最新の状態を返す
    update: (deltaTime, controls) => JSON.parse(game.step(deltaTime, JSON.stringify(controls))),
  };
}
