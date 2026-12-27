# 設定と見た目

## blog.yaml

サイトごとの違いは全部ここ。各行の説明はファイルの中にある。`#` で始まる色の値は、必ず `"` で囲む。

## 見た目（theme/）

| ファイル | 中身 |
| --- | --- |
| `style.css` | 全体の見た目。まず頭の変数（色、書体、幅）を変える |
| `base.html` | 全ページの枠。上の案内と下の案内 |
| `home.html`・`list.html`・`post.html`・`page.html`・`search.html`・`404.html` | 各ページ |
| `parts.html` | 記事の一覧、日付とカテゴリー、ページ送り |
| `head-extra.html` | アクセス解析や確認用のタグ |
| `site.js` | 検索と、スマホで目次を閉じる動き |
| `strings.ja.yaml`・`strings.en.yaml` | 画面の文言。別の言葉は、写して訳し、`blog.yaml` の `language` に書く |

プログラムのメッセージは、`language` が `ja` なら日本語、ほかの言語なら英語で出る。

テンプレートは Jinja2。サイト内のリンクは必ず `{{ "/about/" | url }}`、SNSなどに渡す丸ごとのURLは `| absolute` を通す。直に書くと、下の階層で公開したときに切れる。

`static/` に置いたファイルは、記事から使っていなくても**全部公開される**。書体や画像を置くと、同じ名前でサイトの一番上に出る（`static/font.woff2` → `/font.woff2`）。書体は、配ってよい利用条件かを確かめる。`static/icon.svg` は、そのブログの印に替える。

見た目を変えたら、パソコンとスマホの幅で、長い題名、画像のない記事、表のある記事を見る。文字と背景の差、キーボードだけで動かせることも保つ。

## 仕組み（blogkit/）

サイトごとに書き換えない。足りない機能は、まず `theme/` でできないかを考える。新しい版は `new_site.py <ブログ> --upgrade` で入る。入れたら、`python -m pip install -r requirements.txt` で部品をそろえてから `python blog.py preview` を動かす。`theme/` は変わらないので、版の間でテンプレートに渡すものが変わったときは、`preview` の結果を見て直す。
