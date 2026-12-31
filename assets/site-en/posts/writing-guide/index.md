---
title: "How to write a post"
date: 2026-01-06 09:00
categories: [guide]
description: "Headings, photos, tables, and boxes: everything you can use in a post, shown for real."
---

This post shows everything you can use in a post. Open `posts/writing-guide/index.md` next to it to see how each part is written.

:::conclusion
The title is added for you. Start the text with a `##` heading.
:::

## Headings and lists

With three or more headings, a table of contents appears automatically.

- Start each list item with `-`
- Put `**` around words to make them **bold**

### Smaller headings

Use these to divide a long section.

## Photos

Put photos in the same folder as the post. The description in square brackets tells people who cannot see the photo, and search engines, what it shows.

![Three squares of different sizes on a blue background](sample.png "The text in quotation marks appears under the photo")

Location and other data in photos (jpg, png, webp, gif, avif) is removed when the public files are made. The originals still contain it, so be careful if you make the repository public.

## Tables

| Host | How it is sent |
| --- | --- |
| Cloudflare | Automatically from GitHub |
| Shared hosting | Automatically from GitHub, over encrypted FTP |
| GitHub Pages | Automatically from GitHub |

## Boxes

:::point
One thing you want the reader to remember.
:::

:::note
Something useful to know that the post would still make sense without.
:::

:::warning
Something that cannot be undone, or that could hurt someone.
:::
