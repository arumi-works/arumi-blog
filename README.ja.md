# arumi-blog

[English](README.md) | **日本語**

AIに頼んで、WordPressを使わないブログを作り、GitHubから公開・運営するためのスキルです。Claude Code や Codex など、Agent Skills の形（`SKILL.md`）を読めるAIで使えます。

[awesome-cloudflare](https://github.com/zhuima/awesome-cloudflare) に掲載されています。

**試してくれる人を2〜3人探しています。** [使い方](#使い方)を見てブログを1つ作り、つまずいた所を[「試した感想を送る」のフォーム](https://github.com/kshooto-cmyk/arumi-blog/issues/new/choose)で教えてください。途中でやめた場合も、エンジニアでない人も歓迎です。書いた内容は公開されるので、トークンやパスワード、メールアドレスは書かないでください。

[**見本のブログを見る**](https://arumi-blog-demo.arumi-contact.workers.dev/)

![このスキルで作ったブログ。パソコンのトップページと、スマホの記事ページ](docs/screenshot-ja.png)

見た目は `theme/` で作り替えられます。下は、AIに頼んで動きの多いテーマに作り替えた例です（記事も書き手も架空です。このテーマは、スキルには入っていません）。

![動きの多いテーマの例。スクロールするとクリームソーダの海が満ち、記事を開くと絵がつながって動く](docs/motion-sample.gif)

[**触ってみる**](https://arumi-blog-motion.arumi-contact.workers.dev/)

こちらは、雑誌のように作り替えた例です（記事も編集部も架空です。このテーマも、スキルには入っていません。写真は Unsplash）。

![雑誌のようなテーマの例。大きな題字に写真を重ねたトップページと、スマホの記事ページ](docs/yohaku-sample.jpg)

[**見てみる**](https://arumi-blog-yohaku.arumi-contact.workers.dev/)

Claude Code なら、1行で入ります。

```
git clone https://github.com/kshooto-cmyk/arumi-blog ~/.claude/skills/arumi-blog
```

**ブログは、使う人のものです。** できあがるのは、記事と設定と小さなプログラムだけの、独立したフォルダです。このスキルを消しても動き続けます。Claudeで作り、Codexで記事を書き、別のAIで見た目を直す、という使い方もできます。

## できること

- 記事・カテゴリー・月別の一覧、サイト内検索、RSS、サイトマップ、目次、関連記事、検索エンジン向けの情報
- 下書きと、予約投稿（標準では6時間ごとに公開の処理が動き、決めた日時を過ぎたあとの回で出る）
- 公開前の検査（書きかけの印、サイト内の切れたリンク、ない画像など。見つかれば公開しない。外のサイトへのリンクは調べない）
- 写真（jpg・png・webp）から、公開用のファイルを作るときに撮影場所などの情報を消す。元の写真には残るので、リポジトリの公開範囲に注意してください
- 設定した広告のドメインへのリンクか、商品の枠（`:::product`）があるページに、断りを自動で出す
- 公開前に、増える・変わる・消えるURLを一覧で見る。仕組みを新しくしても記事・設定・見た目には触らず、前の版に戻せる
- WordPressからの取り込み（記事・固定ページ・画像。URLはできるだけそのまま）
- GitHubからの自動公開（下の表）

| 公開先 | 位置づけ |
| --- | --- |
| Cloudflare Workers（静的アセット。Pages ではありません） | 標準 |
| GitHub Pages | 確認済み（GitHub Free では公開リポジトリだけ） |
| レンタルサーバー（暗号化したFTP） | 実験的 |

## 言語

ブログの画面、見本の記事と設定、プログラムのメッセージ、AI向けの手順書は、日本語と英語の両方があります。ブログを作るときに `--language` で選びます（省くと日本語）。プログラムの中の説明は日本語です。

ほかの言語で書くときは、`theme/strings.en.yaml` を写して訳します。プログラムのメッセージは英語で出ます。

## 使い方

上の1行で入れてから、AIに頼みます（Claude Code のほかでは、そのAIのスキル置き場にこのフォルダを置きます）。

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

- v0.1.0 を本物で動かした（2026年12月）：GitHub Actions から Cloudflare への公開と、公開したサイトでの表示、検索用のデータ、転送。検索の画面操作は、公開前の試作版で確かめた
- v0.2.0（英語への対応）から v0.3.2 は、手元で確かめた：テスト一式と、日本語と英語それぞれでのブログ作り。v0.3.0 では、v0.1.0 と v0.2.2 で作ったブログの更新、前の版への復旧、控えからの作り直しも確かめた
- v0.3.2 を、無料で使えるAI1つで試した（2026年12月29日）：Google Antigravity のブラウザ版の無料プラン（モデルの表示は Gemini Helium）と Chromebook のブラウザで、新しいブログを作る、最初の記事を書いて Cloudflare に公開する、記事を足す、記事を直す、の4つが最後まで通った。AIの作業は合わせて約12分で、1週間分の無料枠の37%を使った
  - 1つのAIで1回試しただけで、ほかの無料AIでも同じようにできるとは限らない。無料枠の量や条件も変わることがある
  - AIだけで全部できたわけではない。GitHub と Cloudflare の設定、PRのマージは人がした。途中で迷った3か所（`main` ブランチがない、トークンの権限、Secrets の場所）は、別のAI（Claude）の案内で進めた。この3か所は、そのあと手順書に書き足した
- WordPressからの取り込みは、練習用に立てた本物の WordPress 7.2（記事約130本。画像・動画・表・日本語のURLなど）で確かめた（2026年12月）。プラグインを多く入れた、長く使われているサイトではまだ試していない
- v0.4.0 の公開の設定で、GitHub Pages に本物のブログを公開した（2026年12月30日）：ページ、画像、日本語のURL、検索用のデータ、RSS、前のURLからの転送、404 を、公開先で確かめた。独自ドメインではまだ試していない
- Cloudflare の画面の「Rollback」で、公開中のブログを前の版に戻せることを確かめた（2026年12月30日）
- 手元でだけ試した（実験的）：レンタルサーバーへの送信

実験的なものは、控えを取り、試しの場所で確かめてから使ってください。

## 確かめる

```
python -m pip install -r assets/site/requirements.txt
python -m unittest discover tests
```

## 作った会社

作っているのは[合同会社アルミ](https://arumi.works/)です（福岡県北九州市）。

## ライセンス

[MIT](LICENSE)。作ったブログの記事や写真は、書いた人のものです。ブログに入る `blogkit/` と `theme/` などの仕組みはMITなので、`blogkit/LICENSE` を残してください。
