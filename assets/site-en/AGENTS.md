# For AI agents working on this blog

This blog was made with [arumi-blog](https://github.com/arumi-works/arumi-blog). Conversations with earlier AI agents are not handed over. Everything you need to know is in this file and in `blogkit/guide/`.

Before you start, read the guide for what you were asked to do:

- Write or revise posts: `blogkit/guide/writing.md`
- Change the look or the settings: `blogkit/guide/customize.md`
- Publish, or change hosts: `blogkit/guide/hosting.md`
- Update the program, go back to an earlier state, or make a backup: `blogkit/guide/update-and-restore.md` ("this skill" in the text means the arumi-blog repository above; get it with `git clone`)

Rules:

- Posts are in `posts/<url-name>/index.md` (`index.html` for posts imported from WordPress), fixed pages in `pages/`, settings in `blog.yaml`, and the look in `theme/`. `dist/` and `preview/` are rebuilt every time, so do not edit them
- Do not edit `blogkit/` or `blog.py` for this site (the changes are lost when the program is updated)
- First run `python -m pip install -r requirements.txt` (Python 3.11.5 or later). After a change, run `python blog.py build`. If it stops, fix everything it lists. Do not loosen the checks to get through
- Whatever reaches `main` is published. Work on another branch, and ask the owner whether to publish
- Before publishing, run `python blog.py changes` to see what differs from `main`. If a URL disappears, tell the owner
- To undo something published, make a PR with `git revert`. Do not erase history with `git reset` or a forced push
- Everything in `static/` is public, even if nothing uses it. Keep images for drafts in the post's folder
- Never write passwords or API keys in files or posts. They go into GitHub Secrets
- Do not write experiences the owner has not had, or numbers and sources you have not checked. Leave what you do not know as `[CONFIRM: …]` (publishing stops while it is there)
- When you revise a published post, set `updated` at the top of the post to the time of the revision
- Do not change the URL of a published post. If you must, put the old URL under `redirects` in `blog.yaml`

## Decisions for this blog

Do not leave what you agree with the owner (tone, names, things not to write about) only in the conversation. Add it here.

- (none yet)
