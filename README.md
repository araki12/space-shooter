# Star Pilot

Pythonでゲームのルールを書き、Three.jsで3D表示するブラウザ向け宇宙シューティングです。
追加インストールなしで動かせます。初回起動時はインターネット接続が必要です。

## 起動方法

1. このフォルダーでターミナルを開きます。
2. 次のコマンドを実行します。

   ```bash
   python -m http.server 8000
   ```

3. ブラウザで <http://localhost:8000> を開きます。
4. 「Pythonを準備中...」が消えたら、矢印キーまたはWASDで移動し、スペースキーで攻撃します。

サーバーを止めるときは、ターミナルで `Ctrl+C` を押します。

## ファイルの役割

- `game.py`: 自機の移動、敵や弾の管理、当たり判定、スコアを担当します。
- `main.js`: Three.jsのシーンと3Dモデルを作り、Pythonのゲーム状態を画面に反映します。
- `index.html`: ページの部品とライブラリを読み込みます。
- `style.css`: 画面表示と操作説明を整えます。

PythonはPyodideを使ってブラウザ内で動きます。ゲームのルールはPythonですが、3D表示とキーボード入力の窓口はJavaScriptです。PythonとJavaScriptの間で受け渡すデータを少なくするため、Pythonは毎フレームの状態をJSON文字列で返します。

## 最初に変更してみる場所

`game.py` の次の値を変えると、遊び心地が変わります。

- `PLAYER_SPEED`: 自機の移動速度
- `BULLET_SPEED`: 弾の速度
- `ENEMY_SPEED`: 敵が近づく速度
- `SPAWN_INTERVAL`: 敵が出現する間隔
- `PLAYER_MAX_HEALTH`: 自機の耐久力

## 仕組みを追う順番

1. `main.js` がPyodideを読み込み、`game.py` を実行します。
2. JavaScriptがキー入力を集め、Pythonの `update_game()` に渡します。
3. Pythonがゲーム状態を更新してJSONを返します。
4. JavaScriptがその状態に合わせて3Dモデルを動かし、画面を描きます。

CDNからPyodideとThree.jsを読み込むため、オフラインでは動きません。また、HTMLをファイルとして直接開かず、上記のローカルサーバーを使ってください。
