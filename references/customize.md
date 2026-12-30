# Settings and looks

## blog.yaml

Everything that differs between sites goes here. Each line is explained in the file. Always put `"` around color values that start with `#`.

## Looks (theme/)

| File | What it holds |
| --- | --- |
| `style.css` | The overall look. Start with the variables at the top (colors, fonts, widths) |
| `base.html` | The frame of every page, with the top and bottom navigation |
| `home.html`, `list.html`, `post.html`, `page.html`, `search.html`, `404.html` | The individual pages |
| `parts.html` | Post lists, dates and categories, paging |
| `head-extra.html` | Tags for analytics or site verification |
| `site.js` | Search, and closing the table of contents on phones |
| `strings.ja.yaml`, `strings.en.yaml`, `strings.zh-CN.yaml` | Text on the pages. For another language, copy and translate one, then set `language` in `blog.yaml` |

The program's own messages are in Japanese when `language` is `ja`, and in English for every other language. With `zh-CN`, change the font in `:root:lang(zh-CN)` in `style.css`. `--upgrade` does not add to `theme/`, so to use Chinese in a blog made before v0.7.0, copy `strings.zh-CN.yaml` and the `:lang(zh-CN)` lines of `style.css` from this skill's `assets/site/theme/`.

Templates use Jinja2. Always write links within the site as `{{ "/about/" | url }}`, and use `| absolute` for full URLs given to social media and the like. Links written directly break when the blog is published in a subfolder. `all_posts` holds every published post, newest first, for things like a calendar or a list of a series.

Load `style.css` and `site.js` from `theme/`, and any CSS or JS in `static/`, with `<link>` or `<script src>`. When the site is built, their names get a mark made from the contents (`style.<mark>.css`). Shared hosting receives files one at a time, and this keeps new styles from being applied to old pages during the upload. Files loaded with `@import` in CSS, or from inside JS, do not get a mark.

Files in `static/` are **all public**, even if no post uses them. A font or image placed there appears at the top of the site under the same name (`static/font.woff2` → `/font.woff2`). Check that a font's license allows you to distribute it. Replace `static/icon.svg` with the blog's own icon.

After changing the look, check a long title, a post without an image, and a post with a table, at desktop and phone widths. Keep enough contrast between text and background, and make sure everything works with the keyboard alone.

## The program (blogkit/)

Do not edit it for one site. If something is missing, first see whether `theme/` can do it. Install a new version with `new_site.py <blog> --upgrade`, following `update-and-restore.md`. `theme/` is not changed, so if a new version passes different things to the templates, fix them by looking at the `preview` result.
