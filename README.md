# マイチャート

TradingView風の自分用チャート。GitHubが30分ごとに株価を取ってきて、スマホでいつでも見られる。

## 仕組み

```
GitHub Actions(クラウドのPC) ── 30分ごとに fetch.py を実行
        │  Yahoo Finance から株価を取る
        ▼
   data/*.json  ＋  index.html
        │  GitHub Pages に公開
        ▼
   スマホのブラウザで https://<ユーザー名>.github.io/mychart/ を開く
```

| ファイル | 役割 |
|---|---|
| `index.html` | 画面(一覧とチャート)。チャート部品は TradingView 社の Lightweight Charts |
| `fetch.py` | 株価を取ってきて `data/` に保存する Python。銘柄はここの `SYMBOLS` で増減 |
| `.github/workflows/update.yml` | 「いつ・何を実行するか」の設定(30分ごと・手動実行) |
| `requirements.txt` | Python で使うライブラリ(yfinance) |
| `manifest.webmanifest`・`icons/` | ホーム画面に追加したときのアプリ名・アイコン・全画面表示の設定 |
| `sw.js` | 画面とデータを端末に保存して、2回目以降すぐ開けるようにする仕組み |

## 最初の設定(1回だけ)

1. **リポジトリを作る**
   GitHub で右上「＋」→「New repository」。名前は `mychart`、**Public** を選んで作成。
   (GitHub Pages を無料で使うには Public が必要。URLを知っている人は誰でも見られる)

2. **ファイルを送る**(ZIPを展開したフォルダで、ターミナルから)
   ```
   git init
   git add .
   git commit -m "最初の版"
   git branch -M main
   git remote add origin https://github.com/<ユーザー名>/mychart.git
   git push -u origin main
   ```
   ※ `.github` フォルダは隠しフォルダなので、ブラウザのアップロードだと抜けることがある。git で送るのが確実。

3. **公開の設定**
   リポジトリの「Settings」→ 左の「Pages」→「Source」を **GitHub Actions** にする。

4. **初回の実行**
   「Actions」タブ →「株価データ更新」→「Run workflow」。2〜3分で緑のチェックになる。

5. **スマホで開く**
   `https://<ユーザー名>.github.io/mychart/` を開き、共有メニューから「ホーム画面に追加」するとアプリのように使える。

## 使い方

- **一覧**: 価格・前日比・時間外価格・30日の推移。タップでチャートへ
- **時間足**: 15分・1時間(直近60日、時間外込み)/ 日・週・月(5年分)
- **時間外**: 15分・1時間で、プレ・アフターマーケットの足を薄い色で表示。ボタンで表示/非表示
- **インジケーター**: 出来高(チャート下部)、RSI(14、下の枠。点線は70と30)
- 15分・1時間の時刻は日本時間

## 銘柄を増やす

`fetch.py` の `SYMBOLS` に1行足して push する。日本株は `"code": "7203.T"` のように末尾に `.T`。

## 注意

- データは Yahoo Finance の無料データ(非公式)。たまに取れない日があり、その時は前回のデータを表示し続ける
- 自動実行は GitHub の混雑で数分〜十数分遅れることがある。リアルタイムではない
- リポジトリに60日間更新がないと、GitHub が自動実行を止めることがある(Actions タブから再開できる)
