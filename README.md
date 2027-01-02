# arumi-blog

**English** | [日本語](README.ja.md) | [简体中文](README.zh-CN.md)

An Agent Skill for building, publishing, and maintaining standalone static blogs without WordPress. Posts are Markdown files in GitHub, and the published site is plain HTML. It works with any AI agent that reads the Agent Skills format (`SKILL.md`), such as Claude Code or Codex.

Listed in [awesome-cloudflare](https://github.com/zhuima/awesome-cloudflare).

**Looking for 2–3 people to try it.** Build one blog by following [the guide for first-timers](docs/getting-started.md), then [open a blank issue](https://github.com/arumi-works/arumi-blog/issues/new/choose) and tell us where you got stuck. Unfinished attempts and non-engineers are welcome. Issues are public, so leave out tokens, passwords, and email addresses.

**New to this?** [The guide for first-timers](docs/getting-started.md) goes step by step through making the accounts, what to ask the AI, publishing, and adding posts. All you need is a browser.

[**See a live demo**](https://arumi-blog-demo.arumi-contact.workers.dev/) (in Japanese)

![A blog made with the skill: the home page on a computer and a post on a phone](docs/screenshot-en.png)

You can rework the whole look in `theme/`. Here is an example: a theme full of motion, made by asking an AI (in Japanese; the posts and the author are fictional, and this theme is not included in the skill).

![An example of a theme full of motion: scrolling fills the page with cream soda, and a picture carries over into its post when you open it](docs/motion-sample.gif)

[**Try it**](https://arumi-blog-motion.arumi-contact.workers.dev/)

And here is one that looks like a magazine (in Japanese; the posts and the editors are fictional, and this theme is not included in the skill either; photos from Unsplash).

![An example of a magazine-style theme: a home page with photos under a huge title, and a post on a phone](docs/yohaku-sample.jpg)

[**Take a look**](https://arumi-blog-yohaku.arumi-contact.workers.dev/)

It can make a company website too. This example uses categories for case studies, services, company information, and a journal (in Japanese; the company and its work are fictional, and this theme is not included in the skill either). There is no built-in contact form, so use an email link or an external form.

![An example of a company website: a home page with a large headline and a 3D illustration, and the same page on a phone](docs/company-sample.jpg)

[**See the company site**](https://arumi-company-demo.arumi-contact.workers.dev/)

Install it for Claude Code with one command:

```
git clone https://github.com/arumi-works/arumi-blog ~/.claude/skills/arumi-blog
```

**The blog belongs to you.** What you get is a standalone folder: your posts, your settings, and a small Python program. It keeps working even if you delete this skill. You can switch AI agents at any time: build it with Claude, write posts with Codex, and restyle it with something else.

## What it does

- Posts, category and monthly archives, site search, RSS, a sitemap, tables of contents, related posts, and structured data for search engines
- Drafts and scheduled posts (publishing runs every 6 hours by default, so a post goes out on the first run after its time)
- Checks before publishing. Leftover work-in-progress markers, broken links within the site, or missing images stop the build, and nothing goes live. Links to other sites are not checked
- Removes location and other metadata from photos (jpg, png, webp, gif, avif) in the published files, and stops if it cannot (heic, tiff, or a damaged file). Videos, PDFs, and SVGs are published as they are. The originals in your repository still contain it, so be careful about who can see the repository
- Adds a disclosure automatically to pages with a product box (`:::product`) or links to the affiliate domains you list
- See which URLs would be added, changed, or removed before you publish. Updating the program leaves posts, settings, and the look alone, and can be undone
- Can be handed over to another AI: the rules and guides for AI agents are kept in the blog's own repository, so work can go on without the earlier conversations
- Imports posts, pages, and images from WordPress, keeping the same URLs where possible
- Publishes automatically from GitHub:

| Destination | Status |
| --- | --- |
| Cloudflare Workers (static assets, not Cloudflare Pages) | Standard |
| GitHub Pages | Tested (public repositories only on GitHub Free) |
| Shared hosting over encrypted FTP (FTPS) | Experimental |
| Without GitHub, with the source on Cloudflare too (Cloudflare Artifacts) | Experimental |

When you publish to Cloudflare with the standard setup, both pages and images are [served as static files](https://developers.cloudflare.com/workers/static-assets/billing-and-limitations/), so even a flood of bots does not use up the Workers free allowance (100,000 requests a day), as of January 2027.

There are no comments, memberships, or shopping carts, and no admin screen.

## Languages

The blog, its sample posts and settings, the program's messages, and the agent's instructions all come in English and Japanese. Choose with `--language` when you create the blog. Comments inside the program are in Japanese.

Simplified Chinese (`zh-CN`) covers the text on the blog's pages, fonts for Chinese, and this README. The sample posts and settings, the messages, and the instructions are then in English.

To blog in another language, copy and translate one file, `theme/strings.en.yaml`. The program's messages are then in English.

## Getting started

If you are not an engineer, start with [the guide for first-timers](docs/getting-started.md).

After installing it with the command at the top, ask your agent (for agents other than Claude Code, put the folder where that agent looks for skills):

> Build me an English blog about growing houseplants. I want to publish it on Cloudflare.

It also works without an AI:

```
python scripts/new_site.py ~/my-blog --name "My Blog" --url https://blog.example.net --language en --timezone America/New_York
cd ~/my-blog
python -m pip install -r requirements.txt
python blog.py preview
```

Requires Python 3.11.5 or later.

## What has been tested

- v0.1.0, for real (December 2026): publishing from GitHub Actions to Cloudflare, then pages, search data, and redirects on the published site. Using the search box was checked on a pre-release build
- v0.2.0 (English support) to v0.3.2, locally: the full test suite, and building a blog in each language. For v0.3.0, also updating blogs made with v0.1.0 and v0.2.2, going back to the earlier version, and rebuilding from a backup
- v0.3.2, with one AI on a free plan (December 29, 2026): using the free plan of Google Antigravity in the browser (the model was shown as Gemini Helium) on a Chromebook, all four jobs were completed: making a new blog, writing the first post and publishing it on Cloudflare, adding a post, and revising a post. The AI worked for about 12 minutes in total and used 37% of the free weekly allowance
  - This was one try with one AI. Other free AIs may not do the same, and free allowances and their terms can change
  - The AI did not do everything. A person set up GitHub and Cloudflare and merged the PRs. Three points that were unclear along the way (no `main` branch, the token's permissions, and where Secrets are) were solved with guidance from another AI (Claude). They have since been added to the guides
- Importing from WordPress, with a real WordPress 7.2 set up for practice (December 2026): about 130 posts with images, video, tables, and Japanese URLs. Not yet tried on a long-running site with many plugins
- The v0.4.0 publishing setup, with a real blog on GitHub Pages (December 30, 2026): pages, images, a Japanese URL, search data, RSS, redirects from old URLs, and the 404 page were checked on the published site. Not yet tried with a custom domain
- Going back to an earlier version of a published blog with "Rollback" on the Cloudflare dashboard (December 30, 2026)
- Publishing without making a key (picking the GitHub repository on the Cloudflare dashboard), on the real Cloudflare (December 31, 2026, v0.6.0): a sample blog was published from a private repository, a new post appeared automatically, and the published blog stayed as it was when a check stopped the build. Not yet tried with a custom domain or with the setup for scheduled posts
- Handing over to another AI, with one blog on GitHub Pages (December 30, 2026, v0.5.0): Google Antigravity on its free plan took over a blog made by Claude, updated the program, and added a post. GitHub Copilot on its free plan then took over, revised that post, and opened a PR. No AI was given the earlier conversations. No URLs changed, and the writing style the previous AI had recorded was kept
  - Copilot did not set the time of the revision (`updated`). From v0.5.1, running `changes` before publishing points this out
  - This was one try with one blog. A person connected the AIs to GitHub and merged the PRs
- Running without GitHub (the source on Cloudflare Artifacts), on the real Cloudflare with the free plan (December 31, 2026, v0.8.0): a sample blog was published, a new post appeared in about 50 seconds, the work was continued from a second copy, and a change was undone. This was one try with one blog, so it stays experimental. Not yet tried with a custom domain or by moving a blog that runs on GitHub
- In that setup, keeping only the photos in Cloudflare KV, on the free plan (December 31, 2026, v0.9.0, experimental): one blog with 130 photos (37 MB) was published, the work was continued from a second copy, and a replaced photo was taken back to the earlier one. On another account with no payment method on file, Artifacts and KV could be set up and a blog with photos was published too. There is no long-running example yet
- Locally only (experimental): uploading to shared hosting

For anything experimental, make a backup and try it somewhere safe first.

## Running the tests

```
python -m pip install -r assets/site/requirements.txt
python -m unittest discover tests
```

## Who makes this

arumi-blog is made by [arumi LLC (合同会社アルミ)](https://arumi.works/), a small company in Kitakyushu, Japan.

## License

[MIT](LICENSE), © 2026 arumi LLC (合同会社アルミ). The posts and photos on your blog are yours. The parts that ship with it, such as `blogkit/` and `theme/`, are MIT-licensed, so keep `blogkit/LICENSE` in place.
