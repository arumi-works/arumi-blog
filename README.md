# arumi-blog

AIに頼んで、WordPressを使わないブログを作り、GitHubから公開・運営するためのスキルです。Claude Code や Codex など、Agent Skills の形（`SKILL.md`）を読めるAIで使えます。

An agent skill for building and running a static blog: Markdown in GitHub, plain files out, deployed to Cloudflare, shared hosting, or GitHub Pages. The generated site supports Japanese and English; the documentation is in Japanese.

**ブログは、使う人のものです。** できあがるのは、記事と設定と小さなプログラムだけの、独立したフォルダです。このスキルを消しても動き続けます。Claudeで作り、Codexで記事を書き、別のAIで見た目を直す、という使い方もできます。

## できること

- 記事・カテゴリー・月別の一覧、サイト内検索、RSS、サイトマップ、目次、関連記事、検索エンジン向けの情報
- 下書きと、先の日時を決めた公開
- 公開前の検査（書きかけの印、切れたリンク、ない画像など。見つかれば公開しない）
- 写真（jpg・png・webp）から、公開用のファイルを作るときに撮影場所などの情報を消す。元の写真には残るので、リポジトリの公開範囲に注意してください
- 広告のリンクがある記事に、断りを自動で出す
- WordPressからの取り込み（記事・固定ページ・画像。URLはできるだけそのまま）
- GitHubからの自動公開（下の表）

| 公開先 | 位置づけ |
| --- | --- |
| Cloudflare Workers（静的アセット。Pages ではありません） | 標準 |
| GitHub Pages | 試験中 |
| レンタルサーバー（暗号化したFTP） | 実験的 |

## 使い方

このフォルダを、AIのスキル置き場（Claude Code なら `~/.claude/skills/arumi-blog/`）に置いて、頼みます。

> 観葉植物の育て方のブログを作って。Cloudflareで公開したい。

AIなしでも動きます。

```
python scripts/new_site.py ~/my-blog --name "わたしのブログ" --url https://blog.example.net
cd ~/my-blog
python -m pip install -r requirements.txt
python blog.py preview
```

Python 3.11 以上が要ります。

## どこまで試したか

- 本物で動かした：GitHub Actions から Cloudflare への公開、公開したサイトでの検索と転送
- 手元でだけ試した（試験中）：WordPressからの取り込み、レンタルサーバーへの送信、GitHub Pages への公開

試験中のものは、控えを取り、試しの場所で確かめてから使ってください。

## 確かめる

```
python -m pip install -r assets/site/requirements.txt
python -m unittest discover tests
```

## ライセンス

[MIT](LICENSE)。作ったブログの記事や写真は、書いた人のものです。ブログに入る `blogkit/` と `theme/` などの仕組みはMITなので、`blogkit/LICENSE` を残してください。
