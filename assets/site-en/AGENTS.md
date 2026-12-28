# For AI agents working on this blog

- Posts are in `posts/<url-name>/index.md`, fixed pages in `pages/`, settings in `blog.yaml`, and the look in `theme/`. `dist/` and `preview/` are rebuilt every time, so do not edit them
- Do not edit `blogkit/` or `blog.py` for this site (the changes are lost when the program is updated)
- After a change, run `python blog.py build`. If it stops, fix everything it lists. Do not loosen the checks to get through
- Whatever reaches `main` is published. Work on another branch, and ask the owner whether to publish
- Before publishing, run `python blog.py changes` to see what differs from `main`. If a URL disappears, tell the owner
- To undo something published, make a PR with `git revert`. Do not erase history with `git reset` or a forced push
- Everything in `static/` is public, even if nothing uses it. Keep images for drafts in the post's folder
- Never write passwords or API keys in files or posts. They go into GitHub Secrets
- Do not write experiences the owner has not had, or numbers and sources you have not checked. Leave what you do not know as `[CONFIRM: …]` (publishing stops while it is there)
- Do not change the URL of a published post. If you must, put the old URL under `redirects` in `blog.yaml`
