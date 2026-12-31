# 新しくする・元に戻す

記事、画像、設定、見た目、仕組みは、全部 GitHub のリポジトリにある。公開するファイルは毎回そこから作り直すので、リポジトリを前に戻せば、ブログも前に戻る。

GitHub ではなく Cloudflare Artifacts に置いているブログでは、下の `git fetch` を `python -m blogkit.artifacts fetch` に、PRとマージを `python -m blogkit.artifacts publish` に読み替える。「Revert」のボタンはないので、`git revert` を使う。Cloudflare の「Rollback」で戻るのは公開中のページだけで、原稿は戻らない。控えは、`fetch` のあとでブログのフォルダから `git bundle create` で取り、Cloudflare の外に置く。写真を KV に置いているブログ（`photos.json` がある）では、控えに写真が入らないので、写真のファイルも一緒に写す。

## 公開する前に、違いを見る

```
git fetch origin
python blog.py changes
```

`main` と手元の両方を作って比べ、増えるURL、中身が変わるURL、消えるURLを出す。**消えるURLがあれば、公開の前に利用者に見せる。** 移したものなら `blog.yaml` の `redirects` に前のURLを書く。0.3.0 からあとに作ったブログでは、PRを出すたびに、同じ一覧が GitHub の Actions の画面に出る。

## 仕組みを新しくする

1. このスキルを新しくする（`git pull` など）。
2. ブログに新しいブランチを作り、いまの状態をコミットする。
3. `python <このスキル>/scripts/new_site.py <ブログ> --upgrade` を動かす。入れ替わるのは `blogkit/`・`blog.py`・`requirements.txt` だけ。戻せない状態のときと、`blogkit/` か `blog.py` をこのブログ用に書き換えてあるときは、何も変えずに止まる。書き換えた分が消えてよいかは利用者に確かめ、よければ `--discard-edits` を付ける。`requirements.txt` は、ブログのほうが新しい部品をそのまま残す。
4. `python -m pip install -r requirements.txt` のあと、`python blog.py changes` を動かす。記事を触っていないので、消えるURLはないはず。中身が変わるURLがあれば、`python blog.py preview` で見て確かめる。
5. この更新だけのPRを出し、利用者の了承を取ってからマージする。記事の直しと混ぜない（あとで、更新だけを戻せるようにするため）。

手順書の写し（`blogkit/guide/`）も一緒に新しくなる。`theme/`、`.github/workflows/deploy.yml`、`.gitignore`、`AGENTS.md` は入れ替わらない。`AGENTS.md` に手順書の案内がないときは、そう表示されるので、足りない行を写す。新しい版のものが要るときは、スキルの `assets/` と見比べて、要る所だけを写す。

## 公開したあとで、元に戻す

おかしくなった変更を、打ち消す変更を入れて戻す。記録を消す操作（`git reset` や、強制の push）は使わない。

1. 原因になったPRを GitHub で開き、「Revert」を押すと、打ち消すPRができる。手元なら、新しいブランチで `git revert -m 1 <マージのコミット>`（マージでないコミットなら `-m 1` は付けない）。
2. `python -m pip install -r requirements.txt` のあと、`python blog.py build` が通り、`python blog.py changes` の中身が思ったとおりかを見る（0.3.0 より前の仕組みに戻したときは、`changes` は使えない）。
3. 利用者の了承を取ってマージすると、前の状態で公開される。

急ぐときは、Cloudflare の画面で先に前の版へ戻せる。

1. おかしい版がもう一度出るのを防ぐ。
   - GitHub Actions から公開しているブログ：GitHub の Variables で `BLOG_DEPLOY` を `off` にする。
   - Cloudflare の画面からつないだブログ：直すまで `main` に何も入れない（入れると公開される）。`BLOG_DEPLOY` が `hook` なら `off` にする。
2. Cloudflare の [Workers & Pages](https://dash.cloudflare.com/?to=/:account/workers-and-pages) でブログを開き、Deployments で前の版の「Rollback」を選ぶ。戻せるのは新しいほうから100版まで。30日より前の版は、消えていることがある。
3. 上の手順でリポジトリも直し、`BLOG_DEPLOY` を元の値に戻す。
   - GitHub Actions から公開しているブログ：`on`。
   - Cloudflare の画面からつないだブログ：`on` にはしない（両方から公開される）。予約投稿に使っていたときだけ `hook`。

## 消した記事を取り戻す

`git log --oneline -- posts/<URL名>` で、消したコミットを探す。`git restore --source=<そのコミット>^ -- posts/<URL名>` で、記事と画像が戻る。

## 控えを取る

GitHub のアカウントが使えなくなったときのために、別の場所にも置く。月に1回と、大きな変更の前がめやす。

```
git clone --mirror <リポジトリのURL> blog-backup.git
git -C blog-backup.git bundle create ../blog-2026-01.bundle --all
```

`.bundle` は、過去の変更も入った1つのファイル。ブログに戻すときは `git clone -b main blog-2026-01.bundle my-blog` とし、`python -m pip install -r requirements.txt` と `python blog.py build` が通ることを確かめる。取っただけの控えは、使えるかわからない。**一度は戻してみる。**

控えに入らないもの：GitHub の Secrets と Variables、ドメインと公開先の設定。鍵は書き出さず、なくしたら作り直す。

出典：[Cloudflare の版](https://developers.cloudflare.com/workers/versions-and-deployments/)、[前の版に戻す](https://developers.cloudflare.com/workers/versions-and-deployments/rollbacks/)
