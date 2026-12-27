---
title: "From draft to published"
date: 2026-01-07 09:00
categories: [guide]
description: "Make a draft, look at it on your computer, and publish it. The three steps you repeat every time."
---

This is how a post goes out.

## Make a draft

```
python blog.py new my-first-post --title "My first post"
```

The post is not published while it has the line `draft: true`.

## Look at it on your computer

```
python blog.py preview
```

Drafts and scheduled posts are shown too, with a label.

## Publish it

Delete the `draft` line and merge the post into `main`. If `date` is in the future, the post goes out with the first automatic update after that time.

Publishing stops while the text still has work-in-progress markers or links that do not open.
