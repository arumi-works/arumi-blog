## 置き場所は Cloudflare（GitHub は使わない）

このブログの原稿は Cloudflare Artifacts にある。GitHub も PR もマージもない。上と食い違うところは、こちらに従う。

- 始める前に `python -m blogkit.artifacts fetch` を動かし、`git switch -c <名前> origin/main` で新しいブランチを作る
- 途中のものは、コミットして `python -m blogkit.artifacts save` で預ける。公開はされない
- `photos.json` があるブログでは、画像は Cloudflare KV にあり、git には入らない。画像を足す・替える・消すときは、いつもどおりファイルを置いてから `python -m blogkit.artifacts photos` を動かし、`photos.json` もコミットする。`photos.json` は手で直さない
- 公開する前に `python -m blogkit.artifacts publish` を動かす。出た違いと、`python blog.py preview` で作った画面を運営者に見せ、公開してよいか聞く
- **運営者が「公開してよい」と言ったあとでだけ**、`publish --ok <出た番号>` を動かす。これがマージの代わりで、`main` に入り、公開される。`git push` で `main` に直に送らない
- 前に戻すときは、`git revert` で打ち消すコミットを作り、同じように `publish` で見せてから公開する
- Cloudflare には運営者がログインする。鍵をファイルに書かず、チャットに貼ってもらわない

