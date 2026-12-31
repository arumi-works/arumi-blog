# Update, and go back

Posts, images, settings, the look, and the program are all in the GitHub repository. The published files are rebuilt from it every time, so putting the repository back also puts the blog back.

If the blog is stored on Cloudflare Artifacts instead of GitHub, read `git fetch` below as `python -m blogkit.artifacts fetch`, and PRs and merges as `python -m blogkit.artifacts publish`. There is no "Revert" button, so use `git revert`. "Rollback" on Cloudflare only takes back the published pages, not the source. For a backup, run `fetch`, make a `git bundle create` in the blog's folder, and keep it somewhere outside Cloudflare. If the blog keeps its photos in KV (it has a `photos.json`), that backup does not include them, so copy the photo files too.

## See what would change before publishing

```
git fetch origin
python blog.py changes
```

This builds both `main` and your local copy, compares them, and lists new URLs, URLs with changed content, and URLs that disappear. **If any URL disappears, show the user before publishing.** If the page moved, put the old URL under `redirects` in `blog.yaml`. In blogs created with 0.3.0 or later, the same list appears on the GitHub Actions page for every PR.

## Update the program

1. Update this skill (for example with `git pull`).
2. In the blog, make a new branch and commit the current state.
3. Run `python <this skill>/scripts/new_site.py <blog> --upgrade`. Only `blogkit/`, `blog.py`, and `requirements.txt` are replaced. It stops without changing anything if there would be no way back, or if `blogkit/` or `blog.py` was edited for this blog. Ask the user whether those edits can go, and if so add `--discard-edits`. In `requirements.txt`, packages that are newer in the blog are kept as they are.
4. After `python -m pip install -r requirements.txt`, run `python blog.py changes`. No posts were touched, so no URL should disappear. If any content changes, check it with `python blog.py preview`.
5. Open a PR with this update alone, and merge it once the user agrees. Do not mix in changes to posts, so that the update can be undone by itself later.

The copies of the guides in `blogkit/guide/` are updated too. `theme/`, `.github/workflows/deploy.yml`, `.gitignore`, and `AGENTS.md` are not replaced. If `AGENTS.md` does not mention the guides, the script says so; copy the missing lines. If you need something from the new version, compare them with `assets/` in the skill and copy only those parts.

## Go back after publishing

Undo the bad change by adding a change that reverses it. Do not use anything that erases history (`git reset`, or a forced push).

1. Open the PR that caused the problem on GitHub and press "Revert" to get a PR that reverses it. Locally, use `git revert -m 1 <merge commit>` on a new branch (without `-m 1` if the commit is not a merge).
2. After `python -m pip install -r requirements.txt`, check that `python blog.py build` passes and that `python blog.py changes` lists what you expect (`changes` is not available after going back to a program older than 0.3.0).
3. Merge once the user agrees, and the earlier state is published.

When it is urgent, you can go back to an earlier version on the Cloudflare dashboard first.

1. Keep the bad version from being published again.
   - A blog published from GitHub Actions: set `BLOG_DEPLOY` to `off` under Variables on GitHub.
   - A blog connected on the Cloudflare dashboard: put nothing on `main` until the fix is ready (anything that goes in is published). If `BLOG_DEPLOY` is `hook`, set it to `off`.
2. Open the blog in [Workers & Pages](https://dash.cloudflare.com/?to=/:account/workers-and-pages) on Cloudflare, and choose "Rollback" on an earlier version under Deployments. Only the latest 100 versions can be restored, and versions older than 30 days may have been deleted.
3. Fix the repository with the steps above, then put `BLOG_DEPLOY` back to what it was.
   - A blog published from GitHub Actions: `on`.
   - A blog connected on the Cloudflare dashboard: never `on` (both would publish). Use `hook` only if you used it for scheduled posts.

## Bring back a deleted post

Find the commit that deleted it with `git log --oneline -- posts/<url-name>`. `git restore --source=<that commit>^ -- posts/<url-name>` brings back the post and its images.

## Keep a backup

Keep a copy somewhere else too, in case the GitHub account becomes unavailable. Once a month, and before any big change, is a good rule.

```
git clone --mirror <repository URL> blog-backup.git
git -C blog-backup.git bundle create ../blog-2026-01.bundle --all
```

The `.bundle` is a single file that includes past changes. To restore the blog, run `git clone -b main blog-2026-01.bundle my-blog`, then check that `python -m pip install -r requirements.txt` and `python blog.py build` pass. You cannot know that a backup works until you use it. **Restore it once to try.**

Not in the backup: Secrets and Variables on GitHub, and the settings of the domain and the host. Do not export keys; if they are lost, make new ones.

Sources: [versions on Cloudflare](https://developers.cloudflare.com/workers/versions-and-deployments/), [going back to an earlier version](https://developers.cloudflare.com/workers/versions-and-deployments/rollbacks/)
