# X 月別出現数カウンター

X(旧Twitter)で指定した単語(既定は「少子化」)を含む投稿数を月別に集計し、GitHub Pages でグラフ表示します。

## しくみ

X API はブラウザから直接呼べない(CORS非対応)うえ、トークンをページに置くと誰でも見られてしまいます。そのため次の2段構成にしています。

1. **GitHub Actions**: Secret に保存したトークンで X API を呼び、`data/monthly.json` と `data/monthly.csv` をコミット
2. **GitHub Pages**: `index.html` が JSON を読んでグラフと表を表示

## セットアップ

1. このフォルダの中身を新しい GitHub リポジトリに push する(`.github` フォルダも忘れずに)
2. **Settings → Secrets and variables → Actions → New repository secret**
   - Name: `X_BEARER_TOKEN` / Value: X Developer Console で取得した Bearer Token
3. **Settings → Pages** で Source を「Deploy from a branch」、Branch を `main` / `/(root)` にする
4. **Actions タブ → 「月別件数を更新」→ Run workflow** で初回実行
5. 数分後に `https://<ユーザー名>.github.io/<リポジトリ名>/` を開く

以後は毎月2日に自動更新されます。

## 設定の変え方

- 手動実行時に「検索語」「集計開始日」を入力できます
- 定期実行の既定値を変えたい場合は **Settings → Secrets and variables → Actions → Variables** に `QUERY`、`START_DATE` を登録してください
- リツイートを除く例: `少子化 -is:retweet`

## 注意

- X API は従量課金です(全期間カウントは1リクエスト$0.01、数年分で数十リクエスト程度)
- 月の区切りは UTC 基準です
- リポジトリを公開にすると、集計結果も公開されます(トークンは Secret なので公開されません)
