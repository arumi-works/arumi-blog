# 公開する

GitHub を使わず、Cloudflare だけで運営するなら、下の「GitHub を使わない（Cloudflare Artifacts、実験的）」だけを読む。ほかはどれも、GitHub の `main` に入ると公開される。`.github/workflows/deploy.yml` は、`--host` で選んだものが入っている。別の公開先に変えるときは、スキルの `assets/hosting/<公開先>/` の `deploy.yml` を `.github/workflows/` に写し、`blog.yaml` の `url` を直す。Cloudflare なら `wrangler.jsonc` もブログのいちばん上のフォルダに写し、`__SLUG__` を公開するときの名前（英小文字・数字・ハイフン）に、`__TODAY__` を今日の日付（`2026-01-31` の形）に書き換える。残っていると公開に失敗する。

共通の準備：

1. GitHub にリポジトリを作って送る。初めは非公開がよい。下書きと、消した文の履歴も見えるため。**空のリポジトリに最初に送るブランチは `main` にする**（`git branch -M main` のあと `git push -u origin main`）。`BLOG_DEPLOY` がない間は、`main` に入れても公開されない（Cloudflare の画面からつないだあとは、`BLOG_DEPLOY` に関係なく公開される）。次からは別のブランチで直し、PRを出す。
   - `main` でないブランチを先に送ると、それが既定のブランチになり、`main` がないのでPRを作れない。そのときは利用者に、GitHub の Settings → General → Default branch の鉛筆のボタンで、名前を `main` に変えてもらう。手元では `git fetch origin` のあと、`origin/main` から新しいブランチを作って続ける。
2. 公開先ごとの Secrets を**利用者が**入れる。鍵は、チャットやファイルに貼らない。
   - 場所：GitHub でブログのリポジトリを開き、上の Settings → 左の Secrets and variables → Actions。直に開くなら `https://github.com/<持ち主>/<リポジトリ>/settings/secrets/actions`。利用者には、名前を入れたURLを渡す。
   - 入れ方：Secrets タブの「New repository secret」を押し、Name に下の公開先ごとの名前をそのまま、Secret に値を入れて「Add secret」。1つずつ入れる。入れた値は、あとから見られない。
   - 隣の Variables タブは、見えてもよい設定を入れる所。鍵はこちらに入れない。
3. **送り先を確かめる**：公開先のURLと、Cloudflare なら下の「名前を確かめる」、FTPS なら `--dry-run` の結果を利用者に見せ、公開してよいか了承を取る。
4. 了承のあとで、隣の Variables タブ（`https://github.com/<持ち主>/<リポジトリ>/settings/variables/actions`）の「New repository variable」で、`BLOG_DEPLOY` を `on` で作る。これがない間は、作れるかを確かめるだけで、何も公開しない。**`on` にすると、手で動かさなくても、次に `main` が変わったときか定時に公開される**ので、必ず最後にする。
5. Actions の「ブログを公開する / Publish the blog」を手で動かす。
6. 公開されたら、トップ・記事・検索・ないURL（404）・`/feed.xml`・`/sitemap.xml` を開いて確かめる。

先の日時にした記事のため、`BLOG_DEPLOY` が `on`（Cloudflare では `hook` も）の間は6時間ごとにも動く。非公開リポジトリでは、この実行も GitHub Actions の無料枠を使う。予約投稿を使わないなら、`deploy.yml` の `schedule` を消してよい。公開リポジトリで60日動きがないと、GitHub が定時の実行を止める。

## Cloudflare（おすすめ）

Workers の静的アセット（Workers Static Assets）として配る。Cloudflare Pages ではない。プログラムは動かさない。設定は `wrangler.jsonc`。

- **名前を確かめる**：`wrangler.jsonc` の `name` と同じ名前の Worker がアカウントにあると、**上書きされる**。初めて公開する前に、[Workers & Pages](https://dash.cloudflare.com/?to=/:account/workers-and-pages) の一覧にその名前がないことを利用者に見てもらう。あれば `name` を変える（作るときなら `--worker-name`）。
- Secrets：`CLOUDFLARE_ACCOUNT_ID` と `CLOUDFLARE_API_TOKEN`。トークンは、[Account API tokens](https://dash.cloudflare.com/?to=/:account/api-tokens) の Create Token で、Custom の一覧から「Edit Cloudflare Workers」を選んで作る。
   - 権限の画面には、Workers Scripts、Workers KV Storage、Workers Routes、Account Settings などが初めから入る。**権限は、足さずにそのままでよい。** ブログが使わないものも入っているが、Cloudflare の決まった組み合わせなので、そのままで公開できる。
   - 範囲は、使うアカウントだけにする。Workers Routes の範囲（ゾーン）は、独自ドメインを使うなら、そのドメインだけに絞る。`workers.dev` で出すなら使われない。
   - このトークンは同じアカウントのほかの Worker も変更できる。期限を付け、使わなくなったら消す。期限が切れると公開が止まるので、その前に作り直して Secrets を入れ替える。
   - 作ったあとの値は、1回しか表示されない。そのまま GitHub の Secrets に入れる。
- Account ID は [Workers & Pages](https://dash.cloudflare.com/?to=/:account/workers-and-pages) の Account Details にある。
- 独自ドメイン：ドメインを Cloudflare に入れたうえで、`wrangler.jsonc` の `routes` を有効にする。前のサイトが動いているドメインでは、この行を入れて送ると切り替わる。
- 独自ドメインなし：`https://<name>.<アカウントのサブドメイン>.workers.dev`。`<name>` は `wrangler.jsonc` の `name`。`blog.yaml` の `url` にも同じものを書く。
- 手元で本番と同じ動きを見る：`python blog.py build` のあと `npx wrangler@4.177.0 dev`。
- 上限：無料では1回に20,000ファイル、1ファイル25MiB、転送2,000件。`_redirects` は末尾の `/` の有無で2件ずつ使うので、転送は1,000件ほどまで。

### 鍵を作らずにつなぐ（Workers Builds）

Cloudflare の画面で GitHub のリポジトリを選ぶと、`main` が変わるたびに Cloudflare が作って公開する。鍵は Cloudflare が自分の中に作るので、Secrets も `BLOG_DEPLOY` も要らない。上の共通の準備の2・4・5の代わりに、次をする。非公開リポジトリと `workers.dev` で確かめた（2026年12月）。**初めて公開するなら、こちらがいちばん手間が少ない。**

1. `blog.yaml` の `url` を本番のURLにし、`python blog.py build` が通る状態で `main` に入れておく。`workers.dev` のサブドメインは [Workers & Pages](https://dash.cloudflare.com/?to=/:account/workers-and-pages) の右側の「アカウントの詳細」→「サブドメイン」にある。
2. `wrangler.jsonc` に `"build": { "command": "python blog.py build" }` と `"preview_urls": false` があるか見る。0.5.1 までに作ったブログにはないので、`"assets"` の前に足す（どちらも行の終わりに `,` が要る）。`preview_urls` は、版ごと・ブランチごとの住所を出さないための設定。続けて `"previews": {},` もあるか見る。0.9.1 までに作ったブログにはないので、`"preview_urls"` の次の行に足す。ないと、マージ前のブランチのビルドが必ず失敗し、PRに赤い×が付く。
3. 名前を確かめ、公開してよいか利用者の了承を取る。**つなぐと、その場で `main` が公開される。**
4. 利用者が、Workers & Pages の「アプリケーションを作成する」（Create application）→「Git リポジトリから」→「GitHub」で、GitHub の許可を出し、リポジトリを選ぶ。許可は「Only select repositories」で、このブログだけにする。Cloudflare のアカウントをいくつか持っているなら、先に、左上でどのアカウントを開いているかを見る。Cloudflare は、1つの GitHub アカウントは1つの Cloudflare アカウントにつなぐよう[案内している](https://developers.cloudflare.com/workers/ci-cd/builds/git-integration/github-integration/)。
5. 名前を `wrangler.jsonc` の `name` と同じにする。違うと失敗する。Build command は空、Deploy command は初めからある `npx wrangler deploy` のままにして、「Save and Deploy」を押す。
6. 「デプロイ」（Deployments）のいちばん上が「準備完了」になるのを待つ（1分ほど）。概要に「有効な URL がありません」と出たら、「ドメイン」（Domains）で `workers.dev` の「プロダクション」（Production）をオンにする。「プレビュー」（Preview）はオフのままにする。念のため見て、オンになっていたらオフに戻す。一度オンにすれば、次の公開のあとも残る。出た住所が `blog.yaml` の `url` と違うときは、`url` を直して `main` に入れる。
7. マージ前の記事が、だれでも開ける住所に出ないようにしておく。Cloudflare のプレビューの住所は、初めの設定ではだれでも開ける。`"preview_urls": false` が `main` に入って公開されていて、「プレビュー」がオフなら、[住所は出ない](https://developers.cloudflare.com/workers/previews/custom-domains/)。独自ドメインを足すときも、「Production」だけにする。Settings → Build → Branch control の「Enable Preview Builds」は、付いたままでもよい。マージ前のブランチも、Cloudflare が作れるか試す。赤い×が付いたら、`"previews": {}` があるかと、ブログの検査で止まっていないかを見る。どちらでも、公開中のブログは変わらない。

- `BLOG_DEPLOY` は `on` にしない。**もう `on` なら、つなぐ前に `off` にする。** `on` のままだと、Cloudflare と GitHub Actions の両方から公開される。GitHub Actions は、PRの検査だけに使う。
- 先の日時にした記事は、時刻を過ぎたあとで次に `main` が変わったときに出る。時刻どおりに近づけたいなら（ここから先は、本物ではまだ試していない）、Cloudflare の Settings → Builds → Deploy Hooks で `main` 用のURLを作り、Secrets に `CLOUDFLARE_DEPLOY_HOOK` として入れ、`BLOG_DEPLOY` を `hook` にする。6時間ごとに作り直す。Actions の成功は、Cloudflare が頼みを受け付けたことだけを表す。公開できたかは、Cloudflare の「デプロイ」で見る。このURLを知っている人は誰でも作り直しを動かせるので、鍵と同じに扱う。0.5.1 までに作ったブログは、`deploy.yml` も新しいものに替える。
- 検査で止まったときは、GitHub のコミットに赤い×が付き、公開中のブログは前のまま残る。原因は、その「Details」から Cloudflare のログで見る。
- 無料では、作る時間は月3,000分、1回20分まで。

出典：[静的アセット](https://developers.cloudflare.com/workers/static-assets/)、[GitHub Actions](https://developers.cloudflare.com/workers/ci-cd/external-cicd/github-actions/)、[トークンの権限](https://developers.cloudflare.com/fundamentals/api/reference/template/)、[上限](https://developers.cloudflare.com/workers/platform/limits/)、[Workers Builds](https://developers.cloudflare.com/workers/ci-cd/builds/)、[Deploy Hooks](https://developers.cloudflare.com/workers/ci-cd/builds/deploy-hooks/)、[Workers Builds の上限](https://developers.cloudflare.com/workers/ci-cd/builds/limits-and-pricing/)

## GitHub を使わない（Cloudflare Artifacts、実験的）

原稿と変更の記録も Cloudflare に置く。Artifacts は、git で出し入れできる Cloudflare の置き場所。要るのは Cloudflare のアカウントだけで、GitHub の登録も、PRのマージもない。見本のブログ1つを、本物の Cloudflare の無料プランと `workers.dev` で通しで試した（2026年12月）。長く使った例はまだない。Wrangler でも Artifacts の命令は試験公開（open beta）の扱い。迷ったら、上の GitHub を使う形にする。

向かないとき：

- 写真がとても多いブログ。無料プランでは、1つの置き場所に32MBまで、全部で100MBまで。消した写真も、記録に残る分は数える。写真だけを KV に置けば、合わせて約750MBまで置ける（下の「写真を KV に置く」）。
- 使うAIが、手元で命令を動かせないとき。`git`・`npx`（Node.js）・Python が要る。GitHub としかつながらないAIでは使えない。
- 日時を指定した公開。時刻を過ぎたあとで、次に `main` が変わったときに出る。

始め方：

1. `new_site.py` に `--host cloudflare-artifacts` を付けて作る。`.github/` は入らず、`AGENTS.md` にこの形の決まりが入る。
2. 利用者が `npx wrangler login` で Cloudflare にログインする（ブラウザーを開けない所では `--device` を付ける）。ログインの代わりに、Artifacts の Edit の権限を付けた `CLOUDFLARE_API_TOKEN` を環境変数で渡してもよい。どのアカウントを使うかを先に確かめる。いくつかあるときは、環境変数 `CLOUDFLARE_ACCOUNT_ID` で選ぶ。
3. 「名前を確かめる」（上の Cloudflare の節）をし、`blog.yaml` の `url` を本番のURLにして、コミットする。
4. `python -m blogkit.artifacts create <名前>` で置き場所を作る。
5. `python -m blogkit.artifacts publish` を動かし、手元の画面と一緒に利用者に見せる。了承が取れたら、出た番号を付けて `publish --ok <番号>` を動かす。この時点では、置き場所に入るだけで、まだ公開されない。
6. 利用者が、[Workers & Pages](https://dash.cloudflare.com/?to=/:account/workers-and-pages) の「アプリケーションを作成する」（Create application）→「Git リポジトリから」→「Artifactsで続行」（Continue with Artifacts）を開き、`default` の中の置き場所を選んで「デプロイ」を押す。置き場所と `wrangler.jsonc` の `name` が同じ名前なら、設定は何も変えなくてよい。違うときは、押す前に、画面の名前を `wrangler.jsonc` の `name` と同じにする。**つなぐと、その場で公開される。** そのあとは、上の「鍵を作らずにつなぐ」の6と同じ。ブランチごとのプレビューは使わない。
7. トップ・記事・検索・ないURL（404）・`/feed.xml`・`/sitemap.xml` を開いて確かめる。記事を消したときは、ほかのページが変わったあとも、そのURLが1〜2分ほど開けることがある。

ふだんの流れ：

```
python -m blogkit.artifacts fetch
git switch -c new-post origin/main
（書く・直す・コミットする）
python -m blogkit.artifacts save             途中のものを預ける。公開はしない
python -m blogkit.artifacts publish          違いを見せる。まだ送らない
python -m blogkit.artifacts publish --ok 1a2b3c4
```

`publish --ok` がマージの代わりになる。了承のあとで中身が変わっていたら、送らずに止まる。**`--ok` は、利用者が違いと画面を見て、公開してよいと言ったあとでだけ付ける。** GitHub と違って、AIが了承なしに `main` へ送るのを止めるボタンはない。

### 写真を KV に置く（実験的）

写真が増えそうなら、写真だけを Cloudflare KV に置ける。無料プランの KV は、アカウント全部で1GB。文字に直して入れる分だけ増えるので、写真では約750MB（1枚300KBで約2,500枚）になる。git に残した写真の記録は減らないので、**写真が少ないうちに始める**。本物の無料プランで、写真130枚（37MB）で1回試した（2026年12月）。支払い方法を何も登録していない別のアカウントでも、Artifacts と KV を作って公開でき、登録を求められなかった。

```
python -m blogkit.artifacts photos
git add -A
git commit -m "Keep photos in KV"
```

- 初めて動かすと、KV に置き場所（`<名前>-photos`）を作り、`posts/`・`pages/`・`static/` の写真（jpg・png・webp・gif）を入れ、git から外す。git には、どの写真を使うかの控え `photos.json` だけが入る。写真のファイルは手元の同じ場所に残り、記事の書き方も変わらない。
- そのあとは、写真を足す・替える・消すたびに `photos` を動かし、`photos.json` をコミットする。忘れると、`save` と `publish` が止まって知らせる。
- 公開するとき（Workers Builds の中）は、KV から写真を取り出し、ページと一緒に置く。読む人は KV を使わないので、見られた回数では減らない。公開1回で写真の枚数だけ読み取りを数える（無料は1日10万回）。ページが出てから写真が全部そろうまで、少し遅れることがある（試したときは20秒ほど）。入れるほうは1日1,000枚まで。残りは次の日に、もう一度 `photos` を動かす。
- KV の写真は、上書きも削除もしない。`git revert` で前に戻せば、写真も前のものに戻る。消した写真も、1GB に数える。KV の画面で写真や置き場所を消すと、公開できなくなる。
- `git bundle` の控えに、写真は入らない。写真のファイルも一緒に写しておく。
- ログインには KV の許可も要る。前からログインしているなら `npx wrangler login` をもう一度動かす。`CLOUDFLARE_API_TOKEN` を使うなら、Workers KV Storage の Edit の権限も付ける。Workers Builds の鍵には、画面でつないだときに初めから付いている。
- 動画や PDF は対象にしない。写真は1枚18MBまで。

別のパソコンやAIで続けるとき：このスキルの `assets/site/` で、`python -m pip install -r requirements.txt` のあと `python -m blogkit.artifacts clone <名前> <写す場所>` を動かす。スキルがなければ、次でも同じ（鍵は10分で切れる）。

```
npx wrangler@4.177.0 artifacts repos get <名前> --namespace default
npx wrangler@4.177.0 artifacts repos issue-token <名前> --namespace default --scope read --ttl 600
git -c http.extraHeader="Authorization: Bearer <鍵>" clone <remote の住所>
```

写真を KV に置いているブログでは、写した先で `python blog.py preview` を動かすと、写真もそろう。

GitHub で運営しているブログを移すとき：0.7.0 までに作ったブログには `blogkit/artifacts.py` がないので、先に `references/ja/update-and-restore.md` の「仕組みを新しくする」を、いつもの公開まで済ませる。0.5.1 までに作ったブログは、仕組みを新しくしても `wrangler.jsonc` は変わらないので、「鍵を作らずにつなぐ」の2の行も足して、一緒に公開する。ないと、つないだあとの公開が失敗する。次に、スキルの `assets/hosting/cloudflare-artifacts/` の `AGENTS.ja.md` を、ブログの `AGENTS.md` の「このブログの決まり」の前に写す。Cloudflare の画面で GitHub とのつながりを切り、`BLOG_DEPLOY` を `off` にしてから、`git remote rename origin github` のあと、上の4に進む。最後の6では、新しく作らず、今ある Worker の Settings → Builds で置き場所をつなぐ。両方から公開しない。GitHub 側は、しばらく消さずに残す。

出典：[Artifacts](https://developers.cloudflare.com/artifacts/)、[Workers Builds とつなぐ](https://developers.cloudflare.com/workers/ci-cd/builds/git-integration/artifacts-integration/)、[料金と無料の量](https://developers.cloudflare.com/artifacts/platform/pricing/)、[上限](https://developers.cloudflare.com/artifacts/platform/limits/)、[KV の上限](https://developers.cloudflare.com/kv/platform/limits/)、[Workers Builds の鍵の権限](https://developers.cloudflare.com/workers/ci-cd/builds/configuration/)

## レンタルサーバー（FTPS、実験的）

Apache（または `.htaccess` を読むサーバー）を想定。`dist/` の変わった分だけを送る。

- サーバーの管理画面で、**このブログのフォルダだけに届くFTPアカウント**を作る。サーバー全体に届くものは使わない。
- Secrets：`BLOG_FTP_HOST`・`BLOG_FTP_USER`・`BLOG_FTP_PASSWORD`。つないだ所と送り先が違うときだけ、Variables に `BLOG_FTP_DIR`。
- 初回は空のフォルダに送る。ファイルがあって前に送った記録がなければ、何も送らずに止まる。サーバーが初めから置く `index.html` は、中を見てから利用者が消す。
- `BLOG_DEPLOY` を `on` にする前に、手元で `python -m blogkit.ftp --dry-run` を動かすと、送るものと消すものが見られる（同じ名前の環境変数が要る）。
- 前に送ったファイルの半分より多くが消えるときも止まる。間違いでなければ、手元で `--allow-mass-delete` を付けて動かす。
- サーバーが削除を断ったか、消えたことを確かめられなかったら、失敗として終わり、そのファイルの名前を出す。まだ公開されているかもしれない。次に動いたときに、もう一度消す。

## GitHub Pages

- **GitHub Free では、公開リポジトリでしか使えない。** 下書き、元の写真（撮影場所の情報も残っている）、過去の変更も、誰でも見られるようになる。非公開で管理したいなら、Cloudflare などを選ぶ。
- `BLOG_DEPLOY` を `on` にする前に、Settings → Pages（`https://github.com/<持ち主>/<リポジトリ>/settings/pages`）の Source を「GitHub Actions」にする。Secrets は要らない。
- `https://名前.github.io/リポジトリ/` で出すときは、`blog.yaml` の `url` にリポジトリ名まで書く。リンクは自動でそろう。
- 転送の設定ができないので、転送用のページで代わりをする。PDFや画像のURLは転送できない。
- `/feed/` は中身はRSSのままだが、HTMLとして届く。読めないRSSリーダーがあるかもしれないので、登録には `/feed.xml` を案内する。
- リポジトリ名の付くURLでは、`robots.txt` と `static/.well-known/` がドメインの直下に来ないので、検索エンジンなどは見に来ない。サイトマップは Search Console に `/sitemap.xml` のURLを直に登録する。`.well-known` を使う確認が要るなら、独自ドメインにする。
- 独自ドメイン：Settings → Pages の Custom domain に先に入れて保存し、**そのあとで** DNS を設定する（逆にすると、他人にそのドメインを使われるおそれがある）。`CNAME` ファイルは要らない。`blog.yaml` の `url` も直す。独自ドメインでの公開は、まだ試していない。
- 前の版に戻すボタンはない。PRを「Revert」して公開し直す（`references/ja/update-and-restore.md`）。
- 上限：公開するもの全部で1GB、通信は月100GBがめやす。ネット販売など、商売そのもののためのサイトには使えない。

出典：[独自ドメイン](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site)、[上限](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)

## そのほか

`dist/` の中身をそのまま置けば動く。`_redirects` と `_headers` を読む所（Netlify など）では転送も効く。読まない所では、GitHub Pages と同じく転送用のページが働く。

## 使っている部品を新しくする

`requirements.txt` の部品と、`deploy.yml` の Wrangler は、試した版に決めてある。月に1回、GitHub の Dependabot が部品の新しい版をPRで知らせる。PRの検査が通ったら、手元で `preview` を見てからマージする。Wrangler の版は `deploy.yml` を手で直す。
