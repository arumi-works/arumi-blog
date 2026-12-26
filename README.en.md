# arumi-blog

[日本語](README.md) | **English**

An Agent Skill for building, publishing, and maintaining standalone static blogs without WordPress. Posts are Markdown files in GitHub, and the published site is plain HTML. It works with any AI agent that reads the Agent Skills format (`SKILL.md`), such as Claude Code or Codex.

**The blog belongs to you.** What you get is a standalone folder: your posts, your settings, and a small Python program. It keeps working even if you delete this skill. You can switch AI agents at any time: build it with Claude, write posts with Codex, and restyle it with something else.

## What it does

- Posts, category and monthly archives, site search, RSS, a sitemap, tables of contents, related posts, and structured data for search engines
- Drafts and scheduled posts
- Checks before publishing. Leftover work-in-progress markers, broken links, or missing images stop the build, and nothing goes live
- Removes location and other metadata from photos (jpg, png, webp) in the published files. The originals in your repository still contain it, so be careful about who can see the repository
- Adds a disclosure automatically to posts that contain affiliate links
- Imports posts, pages, and images from WordPress, keeping the same URLs where possible
- Publishes automatically from GitHub:

| Destination | Status |
| --- | --- |
| Cloudflare Workers (static assets, not Cloudflare Pages) | Standard |
| GitHub Pages | In testing |
| Shared hosting over encrypted FTP (FTPS) | Experimental |

There are no comments, memberships, or shopping carts, and no admin screen.

## Language support

The skill was written in Japanese first. With `--language en`, the text around your posts (menus, search, dates, labels) is in English. These parts are still in Japanese:

- the agent's instructions (`SKILL.md` and `references/`) and the program's messages
- the sample posts, and the starter text in `blog.yaml`, `pages/`, and `AGENTS.md`

Ask your agent to translate the starter text when it sets up your blog.

## Getting started

Put this folder where your agent looks for skills (for Claude Code, `~/.claude/skills/arumi-blog/`), then ask:

> Build me an English blog about growing houseplants. I want to publish it on Cloudflare.

It also works without an AI:

```
python scripts/new_site.py ~/my-blog --name "My Blog" --url https://blog.example.net --language en --timezone America/New_York --no-samples
cd ~/my-blog
python -m pip install -r requirements.txt
python blog.py new first-post --title "My first post"
python blog.py preview
```

Requires Python 3.11 or later.

## What has been tested

- A pre-release build, for real (December 2026): publishing from GitHub Actions to Cloudflare, and search and redirects on the published site
- v0.1.0, locally only: the full test suite, plus pages and redirects on Cloudflare's local development server (Wrangler). Safety checks and other parts changed after the pre-release build, and v0.1.0 itself has not yet been published to Cloudflare for real
- Every version, locally only (in testing): importing from WordPress, uploading to shared hosting, and publishing to GitHub Pages

For anything still in testing, make a backup and try it somewhere safe first.

## Running the tests

```
python -m pip install -r assets/site/requirements.txt
python -m unittest discover tests
```

## License

[MIT](LICENSE), © 2026 arumi LLC (合同会社アルミ). The posts and photos on your blog are yours. The parts that ship with it, such as `blogkit/` and `theme/`, are MIT-licensed, so keep `blogkit/LICENSE` in place.
