# Publish

To run the blog on Cloudflare alone, without GitHub, read only "Without GitHub (Cloudflare Artifacts, experimental)" below. With every other host, whatever reaches `main` on GitHub is published. `.github/workflows/deploy.yml` holds the setup chosen with `--host`. To change hosts later, copy `deploy.yml` from `assets/hosting/<host>/` in this skill to `.github/workflows/`, and update `url` in `blog.yaml`. For Cloudflare, also copy `wrangler.jsonc` to the top folder of the blog, and replace `__SLUG__` with the name to publish under (lowercase letters, digits, and hyphens) and `__TODAY__` with today's date (like `2026-01-31`). Publishing fails if they are left in.

Steps for every host:

1. Create a GitHub repository and push the blog. Start with a private one, because drafts and the history of deleted text are visible too. **The first branch pushed to an empty repository must be `main`** (`git branch -M main`, then `git push -u origin main`). Nothing on `main` is published until `BLOG_DEPLOY` exists (once the blog is connected on the Cloudflare dashboard, it is published whatever `BLOG_DEPLOY` is). After that, work on another branch and open PRs.
   - If another branch is pushed first, it becomes the default branch, and no PR can be opened because there is no `main`. In that case, ask the user to rename it to `main` with the pencil button under Settings → General → Default branch on GitHub. Locally, run `git fetch origin` and continue on a new branch made from `origin/main`.
2. **The user** adds the Secrets for the host. Keys are never pasted into the chat or a file.
   - Where: open the blog's repository on GitHub, then Settings at the top → Secrets and variables on the left → Actions. The direct address is `https://github.com/<owner>/<repository>/settings/secrets/actions`. Give the user the URL with the names filled in.
   - How: on the Secrets tab, press "New repository secret", enter the name exactly as listed for the host below in Name and the value in Secret, then "Add secret". Add them one at a time. A saved value cannot be viewed again.
   - The Variables tab next to it is for settings that may be visible. Do not put keys there.
3. **Check the destination**: show the user the public URL and, for Cloudflare, the result of "Check the name" below, or, for FTPS, the output of `--dry-run`. Get their agreement to publish.
4. After they agree, press "New repository variable" on the Variables tab next to it (`https://github.com/<owner>/<repository>/settings/variables/actions`) and create `BLOG_DEPLOY` with the value `on`. Until it exists, the workflow only checks that the site builds and publishes nothing. **Once it is `on`, the next change to `main` or the next scheduled run publishes the blog even if nobody starts it**, so always do this last.
5. Run "ブログを公開する / Publish the blog" by hand under Actions.
6. Once it is live, open the home page, a post, search, a URL that does not exist (404), `/feed.xml`, and `/sitemap.xml` to check them.

While `BLOG_DEPLOY` is `on` (or `hook`, with Cloudflare), the workflow also runs every 6 hours, for scheduled posts. In a private repository, these runs also use the free allowance of GitHub Actions. If you do not schedule posts, you can remove `schedule` from `deploy.yml`. In a public repository with no activity for 60 days, GitHub stops scheduled runs.

## Cloudflare (recommended)

The blog is served as Workers Static Assets, not Cloudflare Pages. No code runs. The settings are in `wrangler.jsonc`.

- **Check the name**: if the account already has a Worker with the same `name` as in `wrangler.jsonc`, **it will be overwritten**. Before the first publish, have the user confirm that the name is not in the list at [Workers & Pages](https://dash.cloudflare.com/?to=/:account/workers-and-pages). If it is, change `name` (or use `--worker-name` when creating the blog).
- Secrets: `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_API_TOKEN`. For the token, choose Create Token under [Account API tokens](https://dash.cloudflare.com/?to=/:account/api-tokens) and pick "Edit Cloudflare Workers" from the Custom list.
   - The permissions screen is already filled in with Workers Scripts, Workers KV Storage, Workers Routes, Account Settings, and others. **Leave the permissions as they are and add nothing.** The blog does not use all of them, but this is Cloudflare's standard set, and it is enough to publish.
   - Limit the token to the account you use. If you use your own domain, limit Workers Routes (its zones) to that domain. With `workers.dev`, it is not used.
   - This token can also change other Workers in the account. Set an expiry date, and delete it when it is no longer needed. Publishing stops when it expires, so make a new one before then and replace the Secret.
   - The value is shown only once. Put it straight into GitHub Secrets.
- The Account ID is under Account Details in [Workers & Pages](https://dash.cloudflare.com/?to=/:account/workers-and-pages).
- With your own domain: add the domain to Cloudflare, then enable `routes` in `wrangler.jsonc`. If the old site is running on that domain, publishing with this line switches it over.
- Without your own domain: `https://<name>.<account subdomain>.workers.dev`, where `<name>` is `name` in `wrangler.jsonc`. Write the same address in `url` in `blog.yaml`.
- To see locally what the live site will do: run `python blog.py build`, then `npx wrangler@4.177.0 dev`.
- Limits: on the free plan, 20,000 files per version, 25 MiB per file, and 2,000 redirects. `_redirects` uses two lines per redirect, with and without the final `/`, so about 1,000 redirects fit.

### Connect without making a key (Workers Builds)

When the user picks the GitHub repository on the Cloudflare dashboard, Cloudflare builds and publishes the blog each time `main` changes. Cloudflare makes and keeps its own key, so neither Secrets nor `BLOG_DEPLOY` is needed. Do the following instead of steps 2, 4, and 5 above. Checked with a private repository and `workers.dev` (December 2026). **For a first blog, this takes the least work.**

1. Set `url` in `blog.yaml` to the public address, and have a version on `main` that passes `python blog.py build`. The `workers.dev` subdomain is under "Account details" → "Subdomain" (or "Your subdomain") on the right side of [Workers & Pages](https://dash.cloudflare.com/?to=/:account/workers-and-pages).
2. Check that `wrangler.jsonc` has `"build": { "command": "python blog.py build" }` and `"preview_urls": false`. Blogs made with 0.5.1 or earlier do not, so add them before `"assets"` (each line must end with `,`). `preview_urls` keeps single versions and branches from getting their own addresses. Check for `"previews": {},` as well. Blogs made with 0.9.1 or earlier do not have it, so add it on the line after `"preview_urls"`. Without it, builds of branches that are not merged yet always fail and put a red cross on the PR.
3. Check the name, and get the user's agreement to publish. **Connecting publishes `main` right away.**
4. The user opens "Create application" → the item for Git repositories → "GitHub" in Workers & Pages, gives permission on GitHub, and picks the repository. Under "Only select repositories", allow this blog only. If they have more than one Cloudflare account, first check at the top left which one is open. Cloudflare [advises](https://developers.cloudflare.com/workers/ci-cd/builds/git-integration/github-integration/) connecting a GitHub account to only one Cloudflare account.
5. Make the name the same as `name` in `wrangler.jsonc`; otherwise it fails. Leave Build command empty and Deploy command as it is (`npx wrangler deploy`), then press "Save and Deploy".
6. Wait until the top row under Deployments is ready (about a minute). If the overview says there is no active URL, turn on "Production" for `workers.dev` under Domains. Leave "Preview" off. Take a look to be sure, and if it is on, turn it back off. Once it is on, it stays on after later publishes. If the address shown differs from `url` in `blog.yaml`, correct `url` and put the change on `main`.
7. Keep posts that are not merged yet from appearing at an address anyone can open. Preview addresses on Cloudflare are public by default. When `"preview_urls": false` is on `main` and published, and "Preview" is off, [no address is given out](https://developers.cloudflare.com/workers/previews/custom-domains/). When adding a custom domain, enable it for "Production" only. "Enable Preview Builds" under Settings → Build → Branch control can stay on. Cloudflare then also test-builds branches that are not merged yet. If a red cross appears, check that `"previews": {}` is there and that the blog's own checks pass. Either way, the published blog does not change.

- Do not set `BLOG_DEPLOY` to `on`. **If it is already `on`, set it to `off` before connecting.** Otherwise both Cloudflare and GitHub Actions publish the blog. GitHub Actions is used only to check PRs.
- A post with a future date appears the next time `main` changes after that time. To publish closer to the set time (this part has not been tried for real yet), make a URL for `main` under Settings → Builds → Deploy Hooks on Cloudflare, save it in Secrets as `CLOUDFLARE_DEPLOY_HOOK`, and set `BLOG_DEPLOY` to `hook`. The blog is then rebuilt every 6 hours. Success in Actions only means that Cloudflare accepted the request. Check Deployments on Cloudflare to see whether it was published. Anyone who knows this URL can start a build, so treat it like a key. For blogs made with 0.5.1 or earlier, also replace `deploy.yml` with the new one.
- When a check stops the build, the commit on GitHub gets a red cross and the published blog stays as it was. Follow "Details" to see the cause in the Cloudflare log.
- On the free plan, builds can use 3,000 minutes a month and 20 minutes each.

Sources: [static assets](https://developers.cloudflare.com/workers/static-assets/), [GitHub Actions](https://developers.cloudflare.com/workers/ci-cd/external-cicd/github-actions/), [token permissions](https://developers.cloudflare.com/fundamentals/api/reference/template/), [limits](https://developers.cloudflare.com/workers/platform/limits/), [Workers Builds](https://developers.cloudflare.com/workers/ci-cd/builds/), [Deploy Hooks](https://developers.cloudflare.com/workers/ci-cd/builds/deploy-hooks/), [Workers Builds limits](https://developers.cloudflare.com/workers/ci-cd/builds/limits-and-pricing/)

## Without GitHub (Cloudflare Artifacts, experimental)

The source and its history are kept on Cloudflare too. Artifacts is storage on Cloudflare that works with git. All you need is a Cloudflare account: no GitHub account and no PRs to merge. One sample blog was run from start to finish on the real Cloudflare, on the free plan with `workers.dev` (December 2026). There is no long-running example yet. Wrangler also marks its Artifacts commands as open beta. If in doubt, use GitHub as described above.

It does not suit:

- Blogs with a very large number of photos. The free plan holds 32 MB per repository and 100 MB in total. Deleted photos still count while they are in the history. With only the photos in KV, there is room for about 750 MB of them (see "Keep photos in KV" below).
- AI agents that cannot run commands. It needs `git`, `npx` (Node.js), and Python. An agent that only connects to GitHub cannot use it.
- Scheduled posts. They appear the next time `main` changes after their time has passed.

To start:

1. Create the blog with `--host cloudflare-artifacts`. It has no `.github/`, and `AGENTS.md` includes the rules for this setup.
2. The user logs in to Cloudflare with `npx wrangler login` (add `--device` where no browser can open). Instead of logging in, a `CLOUDFLARE_API_TOKEN` with the Artifacts Edit permission can be passed as an environment variable. Check first which account to use. If there are several, choose one with the `CLOUDFLARE_ACCOUNT_ID` environment variable.
3. Do "Check the name" (in the Cloudflare section above), set `url` in `blog.yaml` to the public URL, and commit.
4. Make the repository with `python -m blogkit.artifacts create <name>`.
5. Run `python -m blogkit.artifacts publish` and show the result to the user together with the local pages. Once they agree, run `publish --ok <number>` with the number shown. At this point the blog is only stored, not yet public.
6. On [Workers & Pages](https://dash.cloudflare.com/?to=/:account/workers-and-pages), the user presses "Create application", opens the item for Git repositories, chooses "Continue with Artifacts", picks the repository in `default`, and presses "Deploy". If the repository has the same name as `name` in `wrangler.jsonc`, no setting needs to change. Otherwise, set the name on that screen to match `name` before pressing it. **Connecting publishes the blog right away.** After that, follow step 6 of "Connect without making a key" above. Do not use previews for branches.
7. Open the home page, a post, search, a URL that does not exist (404), `/feed.xml`, and `/sitemap.xml` to check them. After a post is removed, its URL may still open for a minute or two, even when the other pages have changed.

Day to day:

```
python -m blogkit.artifacts fetch
git switch -c new-post origin/main
(write, fix, commit)
python -m blogkit.artifacts save             store unfinished work; does not publish
python -m blogkit.artifacts publish          show what would change; sends nothing
python -m blogkit.artifacts publish --ok 1a2b3c4
```

`publish --ok` takes the place of a merge. If anything changed after the approval, it stops and sends nothing. **Add `--ok` only after the user has seen the changes and the pages and said to publish.** Unlike GitHub, there is no button that keeps an agent from sending to `main` without approval.

### Keep photos in KV (experimental)

If the blog will have many photos, the photos alone can be kept in Cloudflare KV. KV on the free plan holds 1 GB for the whole account. Photos are stored as text, which makes them larger, so that is about 750 MB of photos (about 2,500 at 300 KB each). Photos already in the git history still take up space there, so **start while there are few photos**. This was tried once on the real free plan with 130 photos (37 MB, December 2026). On another account with no payment method on file, Artifacts and KV could be set up and the blog was published, and nothing asked for one.

```
python -m blogkit.artifacts photos
git add -A
git commit -m "Keep photos in KV"
```

- The first run makes a place in KV (`<name>-photos`), stores the photos (jpg, png, webp, gif) in `posts/`, `pages/`, and `static/`, and takes them out of git. Git keeps only `photos.json`, the list of photos in use. The files stay where they are on your computer, and posts are written the same way.
- After that, run `photos` and commit `photos.json` every time you add, replace, or delete a photo. If you forget, `save` and `publish` stop and say so.
- When publishing (inside Workers Builds), the photos are taken out of KV and placed with the pages. Readers never use KV, so page views do not use up the allowance. Each publish counts one read per photo (100,000 a day on the free plan). Some photos may appear a little after the page itself (about 20 seconds in the trial). Up to 1,000 photos can be stored a day; run `photos` again the next day for the rest.
- Photos in KV are never overwritten or deleted. If you go back with `git revert`, the photos go back too. Deleted photos still count toward the 1 GB. Deleting photos or the namespace on the KV dashboard makes publishing fail.
- A `git bundle` backup does not include the photos. Copy the photo files along with it.
- The login needs the KV permission too. If you logged in earlier, run `npx wrangler login` again. With `CLOUDFLARE_API_TOKEN`, add the Workers KV Storage Edit permission. The key that Workers Builds makes when you connect on the dashboard already has it.
- Videos and PDFs are not covered. Each photo can be up to 18 MB.

To continue on another computer or with another AI, run `python -m pip install -r requirements.txt` and then `python -m blogkit.artifacts clone <name> <folder>` in `assets/site/` of this skill. Without the skill, this does the same (the key expires in 10 minutes):

```
npx wrangler@4.177.0 artifacts repos get <name> --namespace default
npx wrangler@4.177.0 artifacts repos issue-token <name> --namespace default --scope read --ttl 600
git -c http.extraHeader="Authorization: Bearer <key>" clone <the remote address>
```

If the blog keeps its photos in KV, run `python blog.py preview` in the copy to bring in the photos.

To move a blog that runs on GitHub: a blog made with 0.7.0 or earlier has no `blogkit/artifacts.py`, so first do "Update the program" in `references/update-and-restore.md` and publish that as usual. For a blog made with 0.5.1 or earlier, updating the program does not change `wrangler.jsonc`, so also add the lines in step 2 of "Connect without making a key" and publish them together. Without them, publishing fails after you connect. Next, copy `AGENTS.en.md` from `assets/hosting/cloudflare-artifacts/` in this skill into the blog's `AGENTS.md`, before "Decisions for this blog". Disconnect GitHub on the Cloudflare dashboard and set `BLOG_DEPLOY` to `off`. Then run `git remote rename origin github` and go on from step 4 above. In step 6, do not create a new application: connect the repository under Settings → Builds of the existing Worker. Do not publish from both. Keep the GitHub repository for a while.

Sources: [Artifacts](https://developers.cloudflare.com/artifacts/), [connecting to Workers Builds](https://developers.cloudflare.com/workers/ci-cd/builds/git-integration/artifacts-integration/), [pricing and free allowance](https://developers.cloudflare.com/artifacts/platform/pricing/), [limits](https://developers.cloudflare.com/artifacts/platform/limits/), [KV limits](https://developers.cloudflare.com/kv/platform/limits/), [permissions of the Workers Builds key](https://developers.cloudflare.com/workers/ci-cd/builds/configuration/)

## Shared hosting (FTPS, experimental)

This assumes Apache, or a server that reads `.htaccess`. Only the changed parts of `dist/` are sent.

- In the host's control panel, create **an FTP account that can reach only this blog's folder**. Do not use one that can reach the whole server.
- Secrets: `BLOG_FTP_HOST`, `BLOG_FTP_USER`, and `BLOG_FTP_PASSWORD`. Add the variable `BLOG_FTP_DIR` only if the blog's folder is not where the account lands.
- Send to an empty folder the first time. If the folder has files but no record of an earlier upload, the program stops without sending anything. If the host put an `index.html` there, the user should look at it and delete it.
- Before you turn `BLOG_DEPLOY` `on`, run `python -m blogkit.ftp --dry-run` locally to see what would be sent and deleted (it needs environment variables with the same names).
- It also stops if more than half of the files sent before would be deleted. If that is right, run it locally with `--allow-mass-delete`.
- If the server refuses a deletion, or the deletion cannot be confirmed, the run ends as a failure and names the file. The file may still be public. The next run tries to delete it again.

## GitHub Pages

- **On GitHub Free, it only works with a public repository.** Drafts, original photos (with their location data), and past changes are then visible to everyone. To keep them private, choose Cloudflare or another host.
- Before setting `BLOG_DEPLOY` to `on`, set Source to "GitHub Actions" under Settings → Pages (`https://github.com/<owner>/<repository>/settings/pages`). No Secrets are needed.
- To publish at `https://name.github.io/repository/`, include the repository name in `url` in `blog.yaml`. Links adjust by themselves.
- There is no way to set redirects, so pages that forward the visitor are used instead. URLs of PDFs and images cannot be redirected.
- `/feed/` still contains the RSS feed, but it is served as HTML. Some feed readers may not accept that, so give readers `/feed.xml`.
- With the repository name in the URL, `robots.txt` and `static/.well-known/` are not at the top of the domain, so search engines and other services do not look for them. Submit the `/sitemap.xml` URL directly in Search Console. If you need a check that uses `.well-known`, use your own domain.
- Your own domain: enter and save it as the Custom domain under Settings → Pages first, and set up DNS **after that** (in the other order, someone else could take over the domain). No `CNAME` file is needed. Change `url` in `blog.yaml` too. Publishing on your own domain has not been tried yet.
- There is no button for going back to an earlier version. Revert the PR and publish again (`references/update-and-restore.md`).
- Limits: 1 GB for the whole published site, and about 100 GB of traffic a month. It is not for sites that are themselves a business, such as online stores.

Sources: [custom domains](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site), [limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)

## Anywhere else

Put the contents of `dist/` on the server as they are. Hosts that read `_redirects` and `_headers` (such as Netlify) also apply the redirects. On others, forwarding pages do the job, as on GitHub Pages.

## Update the dependencies

The packages in `requirements.txt` and the version of Wrangler in `deploy.yml` are fixed to ones that were tested. Once a month, GitHub's Dependabot opens a PR with new versions of the packages. When its checks pass, look at `preview` locally before merging. Change the Wrangler version in `deploy.yml` by hand.
