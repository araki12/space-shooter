# Star Pilot

Pythonでゲームのルールを書き、Three.jsで3D表示するブラウザ向け宇宙シューティングです。
「計算はPython、見た目はJavaScript」と役割を分けているので、3Dゲームの作りを少しずつ学べます。

## クイックスタート

追加インストールは不要です。Python 3 と、インターネット接続（初回にCDNからライブラリを読み込みます）があれば遊べます。

```bash
git clone https://github.com/araki12/space-shooter.git
cd space-shooter
python -m http.server 8000
```

ブラウザで <http://localhost:8000> を開き、「ゲーム開始」（または `Enter`）を押します。
終了は、ターミナルで `Ctrl+C` です。

> HTMLファイルを直接ダブルクリックして開くと動きません。必ず上のサーバー経由で開いてください。

## 遊び方

敵を撃ち落としてスコアを稼ぎましょう。敵にぶつかると耐久力（♥）が減り、0になるとゲームオーバーです。避けきった敵はダメージになりません。スコアが上がるほど敵が増えます。

| 操作 | キー |
|---|---|
| 移動 | `W` `A` `S` `D` / 矢印キー |
| 攻撃 | `Space` |
| 開始・再開・リトライ | `Enter`（画面のボタンでも可） |
| 一時停止 | `P` または `Esc`（別のタブに移ると自動で止まります） |

画面上部には、現在のスコア、ベストスコア、耐久力が表示されます。ベストスコアはブラウザに保存されます。キーボード専用で、スマホのタッチ操作には未対応です。

## 開発者向け情報

### フォルダ構成

```
index.html        ページの部品と、ライブラリ(Three.js / Pyodide)の読み込み
style.css         見た目(HUD、メッセージ、ダメージ時の点滅)
python/
  game.py         ゲームのルール(移動・弾・敵・当たり判定・スコア)
js/
  main.js         全体の流れ。「状態を進める → 描く」を毎フレーム繰り返す
  python.js       Pyodideを起動して game.py を読み込む
  renderer.js     Three.jsのシーン・カメラ。Pythonの状態を3Dに反映する
  models.js       自機・敵・弾・星のデザイン
  input.js        キーボード入力
  ui.js           スコアやメッセージの表示
tests/
  test_game.py    ゲームルールのテスト
```

### データの流れ

```
キー入力 (input.js)
   ↓ controls
Python: game.step(dt, controls)   ← python.js 経由
   ↓ state(位置・スコア・耐久力などのJSON)
Three.jsで描画 (renderer.js) と HUD更新 (ui.js)
```

JavaScriptとPythonの間では、1フレームに1回、JSON文字列でやり取りします。
Python側は画面のことを一切知らないので、ブラウザなしでテストできます。

### テスト

```bash
python -m unittest discover -s tests -v
```

### 読む順番のおすすめ

1. `python/game.py`: 先頭の定数と `Game.update()` で、ゲームのルールを一通り把握します。
2. `js/main.js`: 毎フレーム何が起きるか（`frame` 関数）を追います。
3. `js/renderer.js` と `js/models.js`: 3Dの物体がどう作られ、動くかを見ます。

### 最初に変えてみよう

`python/game.py` の先頭にある数字を変えて、ブラウザを再読み込みしてみてください。

- `PLAYER_SPEED` 自機の速さ / `PLAYER_MAX_HEALTH` 耐久力
- `FIRE_INTERVAL` 連射の速さ / `BULLET_SPEED` 弾の速さ
- `ENEMY_SPEED` 敵の速さ / `SPAWN_INTERVAL` 敵の出現間隔
- `FIELD_HALF_WIDTH` 動ける範囲の広さ（カメラも自動で合わせます）

### 挑戦してみよう

- 敵の色や形を変える（`js/models.js`）
- 動きが違う新しい敵を足す（`python/game.py` の `Game`）
- 一定スコアごとにレベルを上げる
- 効果音をつける
- スマホ向けのタッチ操作を作る

### うまく動かないとき

- 「読み込めませんでした」と出る: インターネット接続を確認して再読み込みしてください。
- 真っ白・何も出ない: ブラウザのコンソール（`F12`）にエラーが出ていないか確認してください。
- 古い表示のまま: `Ctrl+Shift+R` で再読み込みしてください。
