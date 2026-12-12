# ごはん予算ナビ 開発メモ（Claude向けのルール）

## 構成
- `index.html` は **生成物**。編集するのは `dev/src.html`（画面）と `dev/engine.js`（提案エンジン）で、`python3 dev/build.py` で作り直す
- `food_data.json` は `tools/meal_data_fetch.ipynb`（Google Colab）で作る。ノートブックは `dev/build_notebook.py` から生成
- すき家の栄養PDF読み取り：`dev/sukiya/parse_pdf.py`、Webの価格との結びつけ：`dev/sukiya/match.py`（ノートブックに同じコードが入っている）
- 動作確認：`node dev/test.js`（提案結果をコンソールに出す）

## 店舗（チェーン）を追加するときの決まり
- **店舗アイコンは必ず高画質の画像を使う**（SVGが最優先。なければ公式サイトの一番大きいPNG、目安256px以上）。低解像度のfaviconは使わない
- **アイコンはタイルの真ん中に置く**。`engine.js` の `prepare()` で `logo` と `logoFit {scale, x, y}` を設定し、公開ページでロゴを拡大＋中心線を重ねて、上下左右とも中心がずれていないことを確認してから完成とする
- 読み込めないときの代わりの文字マス（`short` と `color`）も必ず設定する
- 商品には `role`（主食・主菜など）を付け、`templates()` にそのチェーンの「普段頼む組み合わせの型」を追加する（例：マックはポテトのセットが標準）
- 価格・栄養・画像URLは公式サイトから取得。個人利用のみ
