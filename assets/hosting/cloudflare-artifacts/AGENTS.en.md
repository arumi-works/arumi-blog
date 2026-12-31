## Stored on Cloudflare (GitHub is not used)

The source of this blog is on Cloudflare Artifacts. There is no GitHub, no PR, and no merge. Where this differs from the rules above, follow this.

- Before you start, run `python -m blogkit.artifacts fetch`, then make a new branch with `git switch -c <name> origin/main`
- Commit unfinished work and store it with `python -m blogkit.artifacts save`. This does not publish it
- If the blog has a `photos.json`, its photos are in Cloudflare KV and stay out of git. After adding, replacing, or deleting a photo file as usual, run `python -m blogkit.artifacts photos` and commit `photos.json` too. Never edit `photos.json` by hand
- Before publishing, run `python -m blogkit.artifacts publish`. Show the owner the list of changes and the pages made with `python blog.py preview`, and ask whether to publish
- Run `publish --ok <the number shown>` **only after the owner says to publish**. This takes the place of a merge: it goes into `main` and is published. Never send to `main` directly with `git push`
- To undo something, make a commit with `git revert`, show it with `publish` in the same way, and then publish it
- The owner logs in to Cloudflare. Never write keys in files or have them pasted into the chat

