# 公開する

どれも、GitHub の `main` に入ると公開される。`.github/workflows/deploy.yml` は、`--host` で選んだものが入っている。別の公開先に変えるときは、スキルの `assets/hosting/<公開先>/` から写し、`blog.yaml` の `url` を直す。

共通の準備：

1. GitHub にリポジトリを作って送る。初めは非公開がよい。下書きと、消した文の履歴も見えるため。
2. 公開先ごとの Secrets を、Settings → Secrets and variables → Actions に**利用者が**入れる。
3. **送り先を確かめる**：公開先のURLと、Cloudflare なら下の「名前を確かめる」、FTPS なら `--dry-run` の結果を利用者に見せ、公開してよいか了承を取る。
4. 了承のあとで、同じ画面の Variables に `BLOG_DEPLOY` を `on` で作る。これがない間は、作れるかを確かめるだけで、何も公開しない。**`on` にすると、手で動かさなくても、次に `main` が変わったときか定時に公開される**ので、必ず最後にする。
5. Actions の「ブログを公開する / Publish the blog」を手で動かす。
6. 公開されたら、トップ・記事・検索・ないURL（404）・`/feed.xml`・`/sitemap.xml` を開いて確かめる。

先の日時にした記事のため、6時間ごとにも動く。公開リポジトリで60日動きがないと、GitHub が定時の実行を止める。

## Cloudflare（おすすめ）

Workers の静的アセット（Workers Static Assets）として配る。Cloudflare Pages ではない。プログラムは動かさない。設定は `wrangler.jsonc`。

- **名前を確かめる**：`wrangler.jsonc` の `name` と同じ名前の Worker がアカウントにあると、**上書きされる**。初めて公開する前に、[Workers & Pages](https://dash.cloudflare.com/?to=/:account/workers-and-pages) の一覧にその名前がないことを利用者に見てもらう。あれば `name` を変える（作るときなら `--worker-name`）。
- Secrets：`CLOUDFLARE_ACCOUNT_ID` と `CLOUDFLARE_API_TOKEN`。[Account API tokens](https://dash.cloudflare.com/?to=/:account/api-tokens) の Create Token で、Custom の一覧から「Edit Cloudflare Workers」を選び、使うアカウントとドメインだけに絞る。このトークンは同じアカウントのほかの Worker も変更できるので、期限を付け、使わなくなったら消す。Account ID は [Workers & Pages](https://dash.cloudflare.com/?to=/:account/workers-and-pages) の Account Details にある。
- 独自ドメイン：ドメインを Cloudflare に入れたうえで、`wrangler.jsonc` の `routes` を有効にする。前のサイトが動いているドメインでは、この行を入れて送ると切り替わる。
- 独自ドメインなし：`https://<name>.<アカウントのサブドメイン>.workers.dev`。`<name>` は `wrangler.jsonc` の `name`。`blog.yaml` の `url` にも同じものを書く。
- 手元で本番と同じ動きを見る：`python blog.py build` のあと `npx wrangler@4.177.0 dev`。
- 上限：無料では1回に20,000ファイル、1ファイル25MiB、転送2,000件。`_redirects` は末尾の `/` の有無で2件ずつ使うので、転送は1,000件ほどまで。

出典：[静的アセット](https://developers.cloudflare.com/workers/static-assets/)、[GitHub Actions](https://developers.cloudflare.com/workers/ci-cd/external-cicd/github-actions/)、[上限](https://developers.cloudflare.com/workers/platform/limits/)

## レンタルサーバー（FTPS、実験的）

Apache（または `.htaccess` を読むサーバー）を想定。`dist/` の変わった分だけを送る。

- サーバーの管理画面で、**このブログのフォルダだけに届くFTPアカウント**を作る。サーバー全体に届くものは使わない。
- Secrets：`BLOG_FTP_HOST`・`BLOG_FTP_USER`・`BLOG_FTP_PASSWORD`。つないだ所と送り先が違うときだけ、Variables に `BLOG_FTP_DIR`。
- 初回は空のフォルダに送る。ファイルがあって前に送った記録がなければ、何も送らずに止まる。サーバーが初めから置く `index.html` は、中を見てから利用者が消す。
- `BLOG_DEPLOY` を `on` にする前に、手元で `python -m blogkit.ftp --dry-run` を動かすと、送るものと消すものが見られる（同じ名前の環境変数が要る）。
- 前に送ったファイルの半分より多くが消えるときも止まる。間違いでなければ、手元で `--allow-mass-delete` を付けて動かす。
- サーバーが削除を断ったか、消えたことを確かめられなかったら、失敗として終わり、そのファイルの名前を出す。まだ公開されているかもしれない。次に動いたときに、もう一度消す。

## GitHub Pages（試験中）

- **GitHub Free では、公開リポジトリでしか使えない。** 下書き、元の写真（撮影場所の情報も残っている）、過去の変更も、誰でも見られるようになる。非公開で管理したいなら、Cloudflare などを選ぶ。
- Settings → Pages の Source を「GitHub Actions」にする。Secrets は要らない。
- `https://名前.github.io/リポジトリ/` で出すときは、`blog.yaml` の `url` にリポジトリ名まで書く。リンクは自動でそろう。
- 転送の設定ができないので、転送用のページで代わりをする。PDFや画像のURLは転送できない。

## そのほか

`dist/` の中身をそのまま置けば動く。`_redirects` と `_headers` を読む所（Netlify など）では転送も効く。読まない所では、GitHub Pages と同じく転送用のページが働く。

## 使っている部品を新しくする

`requirements.txt` の部品と、`deploy.yml` の Wrangler は、試した版に決めてある。月に1回、GitHub の Dependabot が部品の新しい版をPRで知らせる。PRの検査が通ったら、手元で `preview` を見てからマージする。Wrangler の版は `deploy.yml` を手で直す。
