# Write or fix a post

## Add a post

`python blog.py new my-post --title "Title"` creates `posts/my-post/index.md`. The folder name becomes the URL (`/my-post/`).

Posts imported from WordPress are `index.html`, and imported pages are `pages/<name>.html`. The block between the `---` lines is the same, but the text below it is HTML, so Markdown and `:::` boxes do not work there. Edit them as they are.

```
---
title: "Title"
date: 2026-02-01 09:00          # in the timezone set in blog.yaml. A future time holds the post until then
updated: 2026-02-10 09:00       # only when the content was revised
categories: [guide]             # from blog.yaml. The first one sets the color of the post
description: "Shown in lists and search results. Taken from the start of the text if empty"
image: photo.jpg                # for lists and social media. The first image in the text if empty
draft: true                     # only while the post is held back. true or false; empty stops the build
url: /2025/03/old-post/         # only to keep an old URL
---
```

`url` can contain characters such as 、 ・ and ？. Spaces, and ASCII symbols other than `-` `.` `_` `~`, are not allowed.

Start the text with `##` (the title is added for you). Put photos and PDFs in the same folder and refer to them by file name.

- Photo: `![what the photo shows](photo.jpg "caption under the photo")`
- Box: start with `:::conclusion`, `:::point`, `:::note`, or `:::warning`, and end with `:::`
- Product: as below. The link is marked as an ad, and a disclosure appears at the top of the post

```
:::product
name: Product name
desc: One line about it
spec: Size or price
link: https://…
:::
```

A link counts as an ad if it is in `:::product` or its domain is in `affiliate.domains` in `blog.yaml`. If you put an ad link in ordinary text, add its domain to `domains`.

## Fixed pages

`about.md` in `pages/` becomes `/about/`. `title`, `description`, `image`, `draft`, and `url` work as in posts. There are three more settings.

- `order: 2`: the position in the menu at the top
- `menu: false`: keep it out of the menu
- `noindex: true`: ask search engines not to list it, and leave it out of the sitemap (for example, the "message sent" page of a contact form). Anyone who knows the URL can still open it

## Steps

1. **Decide**: whose problem does the post solve, and which one? What experience or numbers does only the author know? Is there already a similar post in `posts/`? Ask once, in one message, for what is missing.
2. **Write**: the answer first, then reasons and steps. Use the author's own words without changing their meaning.
3. **Check**: compare each number, date, name, and price with its source page. Remove what you cannot confirm, or mark it `[CONFIRM: …]`. Link to related earlier posts.
4. **Show**: `python blog.py preview`.
5. **Submit**: remove `draft`, get `python blog.py build` to pass, and open a PR from a branch. The user decides whether to publish.

When you revise a published post, set `updated`. If you corrected a mistake, leave a line in the post saying what changed.

## Why the build stops

Work-in-progress markers, unknown categories, missing images, images without a description, links that do not open, HTML outside the allowed set (`script`, `style=`, `onclick`, and so on), embeds from sites not in `embeds`, leftover Markdown marks, and two pages with the same URL. Unknown settings, settings written twice, an empty `draft`, missing video or audio, `date` on a fixed page, redirect loops, and redirects to nowhere also stop it. Every problem is listed with its post, so fix them together.

A post with `draft: true` does not stop the build even if its date or text is unfinished. A scheduled post with a valid date does not stop it because of mistakes in the text (both show up in `preview`). If the block between the `---` lines cannot be read at all, the build stops even for a draft.
