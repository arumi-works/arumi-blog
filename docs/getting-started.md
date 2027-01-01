# A guide for first-timers

This guide takes someone who is not an engineer from nothing to a published blog that they can keep adding posts to, by asking an AI to do the work. Go through it from top to bottom. You never have to edit a file yourself.

Only the first setup takes some effort.

- **Once, at the start**: connect the AI, GitHub, and Cloudflare
- **From then on**: ask the AI → check the result → press "Merge" (it is published automatically)

All you need is a browser. There is nothing to install, and a Chromebook works too.

arumi-blog can also be used with other hosts and other AIs, but this guide covers only the combination that takes the least work: Antigravity, GitHub, and Cloudflare.

## How it fits together

You will use three services. All of them cost nothing as long as you stay within the limits of their free plans.

| Service | What it does |
| --- | --- |
| [Google Antigravity](https://antigravity.google.com) | The AI. It builds the blog and writes the posts |
| [GitHub](https://github.com/signup) | Stores the posts and settings. You also use it to go back to an earlier state |
| [Cloudflare](https://dash.cloudflare.com/sign-up) | Puts the blog on the web |

With an address like `https://something.workers.dev`, you do not pay for a domain either. Only a domain of your own, like `example.com`, has a yearly fee.

What the AI does is not published right away. The AI only goes as far as proposing a change. Once the first publishing setup is done (step 3 below), you check the proposal and press a button called "Merge", and it is published automatically. GitHub calls such a proposal a PR (pull request).

**What has been tested**: with the free plan of Antigravity, all four jobs were completed: making a blog, publishing it, adding a post, and revising a post (one try in December 2026, in Japanese, using 37% of the free weekly allowance). In January 2027, parts 1 to 3 of this guide were completed in this exact order, up to publishing (in Japanese, with 64% of the free allowance left after making the blog). After that, changing the title of a post with a one-sentence request also worked (it used 7% of the allowance). The GitHub and Cloudflare accounts were already in use. The screens you see when you sign up for them and connect them for the first time have not been checked yet.

## 1. Get ready

### Make a place for the blog (GitHub)

1. Sign up for GitHub and open the [new repository page](https://github.com/new). A repository is a box that holds everything in your blog.
2. Under "Repository name", enter a name in lowercase letters and hyphens (for example, `my-plant-blog`).
3. Choose "Private", so that nobody can see your drafts. The blog itself can still be published.
4. **Turn on "Add README".** Without it, you will not be able to merge proposals later.
5. Press "Create repository".

![The new repository page on GitHub: enter a name, choose Private, turn on Add README, and press Create repository](guide/github-new.png)

### Decide the address of the blog (Cloudflare)

1. Sign up for Cloudflare and open [Workers & Pages](https://dash.cloudflare.com/?to=/:account/workers-and-pages).
2. Look at "Account details" on the right side of the page, and write down the `something.workers.dev` shown next to "Subdomain" (or "Your subdomain").
3. The address of your blog will be `https://(repository name).something.workers.dev`. Also check that nothing in the list on that page has the same name as your repository. **If something does, it would be overwritten, so choose a different name.**

### Connect the AI to GitHub

1. Log in to [Antigravity](https://antigravity.google.com) with a Google account. The first time, an introduction appears: clear the two checkboxes at the bottom and press "Get started". They are about giving your usage data to Google and about getting news by email. You can use Antigravity with both cleared.
2. On the left, next to "Projects", press the button with a folder and a plus sign.
3. Choose "Add Resource" → "GitHub". The first time, connect to GitHub with "Connect GitHub". If you can choose what to allow, allow only the repository you just made. If your GitHub name has a green check mark under "Plugins" → "GitHub" on the left, you are connected (the second picture below). Once you have checked, go back to step 2 and continue.
4. Tick that repository, press "Add", and create the project. **If the repository is not in the list, press "Missing a repository? Configure on GitHub" below it**, then on GitHub choose "Only select repositories" → "Select repositories", pick the blog's repository, and press "Save" (the fourth picture below). After that, come back to the list. It may not appear right away; if so, wait a few minutes and open the list again. The repository can stay private.

![The first screen of Antigravity: clear the two checkboxes and press Get started](guide/antigravity-start.png)

![GitHub is connected: Added appears at the top right, and your name has a green check mark under Accounts. The name is hidden in gray](guide/antigravity-github.png)

![The Create Project window in Antigravity: choose GitHub under Add Resource, tick the repository, and press Add](guide/antigravity.png)

![The Repository access page on GitHub: choose Only select repositories, pick the blog's repository under Select repositories, and press Save](guide/github-access.png)

The wording on these screens may change.

## 2. Have the AI build it

1. In Antigravity, press "New Conversation" at the top left.
2. Check that the name of your blog's repository is shown just above the input box. If it is a different name, press it and choose again. Leave "Repo default" next to it as it is.
3. In the text below, replace the part after each ":" with your own details. Paste it into the input box and send it. **In the URL, also replace `something` with the subdomain you wrote down.**

![The input box in Antigravity: the name of your blog's repository appears where this picture is grayed out](guide/antigravity-ask.png)

```
Please make a new blog in this repository.

Run git clone on https://github.com/arumi-works/arumi-blog outside this repository, and follow "Make a new blog" in its SKILL.md.
If there is no main branch, tell me before you start. Make a new branch from main, delete the existing README.md, and make the blog in the top folder of the repository.

- Blog name: Balcony Plant Notes
- One-line description: Growing plants on a small balcony
- Author name (public): Robin
- Host: Cloudflare
- Name to publish under (Worker): my-plant-blog
- URL: https://my-plant-blog.something.workers.dev
- About me (public): This is my third year of growing plants on a balcony
- Contact (public): none
- Analytics, ads, contact form: not used
- What the first post should say: How I killed my first pothos. I watered it too much. Now I wait until the soil is dry

The blog is in English, and my time zone is America/New_York.
If anything is missing, ask me about all of it at once before you start. Do not add experiences or numbers that I did not give you.
Write one first post, and delete the sample posts.
When python blog.py build passes, show me the full text of the post and the pages (or pictures of them if I cannot open them).
Once I say it is good, push it to GitHub and open a PR. Do not merge it.
```

Before it starts, the AI asks about things such as categories and colors, all at once. It usually offers its own ideas, so short replies in the order of the questions are enough, such as "go ahead with that", "yes, change it", or "up to you". Where you want something else, say so, such as "keep the color blue".

When the blog is ready, the AI shows you the full text of the post and the pages. To change something, just say so in plain words, such as "make the title shorter" or "use green as the main color". When you are happy with it, tell the AI that it is good.

**Never paste passwords or keys to the AI.** Nothing in this guide needs them.

### Merge the proposal

1. Open your repository on GitHub, go to "Pull requests" at the top, and open the proposal the AI made.
2. Wait until a green mark and "Ready to merge" appear near the top of the page. They mean that the automatic checks have passed.
3. Press "Merge pull request" next to them. If you are asked to confirm, press "Confirm merge".

![A proposal on GitHub: when Ready to merge appears near the top, press Merge pull request on the right](guide/merge.png)

Nothing is published yet. The AI may describe several ways to publish, but "3. Publish it" below is all you need.

## 3. Publish it

**Pressing "Deploy" in step 6 below puts the blog on the web right away.** First check that it contains nothing you do not want to show, such as your name or contact details.

1. Open [Workers & Pages](https://dash.cloudflare.com/?to=/:account/workers-and-pages) on Cloudflare.
2. Choose "Create application" → the item for Git repositories → "GitHub".
3. If a GitHub permission page appears, choose "Only select repositories" and allow only the repository of this blog. If you have connected Cloudflare to GitHub before, this page does not appear and you go straight to step 4.
4. Under "Select a repository", pick the repository of the blog and go on to the next screen.
5. Check that the project name is the same as the "Name to publish under" in your request. If it differs, publishing fails. Leave everything else as it is.
6. Press "Deploy" (it may say "Save and Deploy"). Then wait about a minute until the top row under "Deployments" is ready.
7. Open the address shown on the "Overview" tab at the top. If that tab says there is no active URL, turn on "Production" for `workers.dev` on the "Domains" tab. **Leave "Preview" off.** Take a look to be sure, and if it is on, turn it back off. While it is on, posts you have not merged yet may appear at an address anyone can open.

Look at the home page, a post, and the search. It is worth checking on a phone too. This is an example of a published blog.

![An example of a published blog: the home page on a computer and a post on a phone](screenshot-en.png)

## 4. Keep it going

From here on, you repeat the same thing: ask the AI → look → press Merge. About a minute after you press Merge, the change is published.

Each time you ask for something, press "New Conversation", check that the name above the input box is your blog's repository, and then ask. Rules such as "do not publish without asking" and "do not write about experiences the author never had" are stored in the repository, and the AI reads them. You do not need a long request.

### Add a post

One short sentence is enough. If there are experiences or facts you want in the post, add them.

```
Write one short post about harvesting the basil on my balcony
```

The AI shows you a draft and asks about anything it does not know. Answer, and when you are happy with it, say "open a PR". Then press Merge, in the same way as in "Merge the proposal".

### Add photos

1. Press "+" at the bottom left of the input box, choose "Files", and pick the photo.
2. Write something like "Write one short post with this photo", and send them together.

![The menu under "+" in the Antigravity input box: choose Files at the top](guide/antigravity-photo.png)

iPhone photos (HEIC) cannot be used, so convert them to JPEG first. Each photo can be up to 8 MB.

With only a sentence like the one in step 2 and one image, the AI went all the way through a draft, its questions, and a proposal (one try in December 2026, in Japanese, using 19% of the free weekly allowance).

### Revise a post

```
In "(title of the post)", make the part about watering shorter
```

The rest is the same as when you add a post. Revising with a request this short has not been tried yet.

### Go back

1. On GitHub, open "Pull requests" → "Closed" and open the proposal you want to undo.
2. Press "Revert" to make a proposal that undoes it.
3. Merge that proposal, and the earlier state is published.

## When you get stuck

| Problem | What to do |
| --- | --- |
| You forgot "Add README" (before asking the AI) | Open the repository, press the "README" link, and save it as it is with "Commit changes" |
| You forgot "Add README" (after the AI pushed its work) | The branch the AI made is now the only one. On GitHub, go to Settings → General → Default branch and use the pencil button to rename it to `main`. The first proposal is no longer needed, but **before "3. Publish it", be sure to check the post and the "About this blog" page** |
| You cannot find the subdomain | Use the temporary address `https://my-plant-blog.example.net` in your request. After publishing, correct it as in the next row. If you leave it empty, the checks will stop the blog |
| The published address differs from the one in your request | Ask the AI: "The published address is https://… Please correct url in blog.yaml and open a PR", then merge the proposal |
| There is no proposal under "Pull requests" | On the top page of the repository, press "Compare & pull request" → "Create pull request" |
| You cannot press "Revert" | Give the AI the address of the proposal and ask it to "open a PR that undoes this PR" |
| The AI says it cannot find the photo | Add the photo under the project's Settings → Resources with "Add Resource" → "Upload Files", and ask again. If that does not work either, open the repository on GitHub, go to "Add file" → "Upload files", add the photo, choose "Create a new branch", and save. Then tell the AI the name of that branch |
| A check has a red cross | Open "Checks" on the proposal page, paste the message next to the cross to the AI, and ask it to fix it. The published blog stays as it was |
| A proposal you have not merged has a red cross from Cloudflare (Workers Builds) | It does not affect the published blog. If the GitHub checks passed, you can merge as usual. On a blog made with arumi-blog v0.9.1 or earlier, it appears every time. Ask the AI to "open a PR that adds `"previews": {},` on the line after `"preview_urls"` in wrangler.jsonc". Once you merge it, later proposals will not get the cross |
| Publishing on Cloudflare failed | Check that the name is the same as the "Name to publish under". If it is, paste the last 20 lines or so of the log to the AI |
| You pressed Merge but nothing changed | Wait a minute or two and reload the page. If it still has not changed, check "Deployments" on Cloudflare for a failure |
| A post with a future date does not appear | With this way of publishing, it appears the next time you merge something after that date |
| The AI stopped partway, or the free allowance ran out | When the allowance is back, ask: "Look at the branches on GitHub and do only what is left" |
| You got a proposal from "dependabot" | It is about updating a component. There is no hurry. Ask the AI to check it before you merge it |

Before you paste a log or a screenshot, make sure that it does not show keys or email addresses.

If you still cannot go on, [open a blank issue](https://github.com/arumi-works/arumi-blog/issues/new/choose) and tell us where you got stuck. What you write there is public.

## Learn more

### Use Claude Code

If you have a paid plan such as Pro, you can use [Claude Code in the browser](https://claude.ai/code) instead of Antigravity. The requests are the same. Two things differ. It has not yet been tried in the order of this guide.

- Connecting: follow the steps to connect GitHub. Do not skip the page that installs the "Claude GitHub App", and choose the repository of your blog there
- Photos: attach them to your message and ask "Put this photo into the post"

### Other guides

- Use your own domain, or choose another host: [Publishing](../references/hosting.md)
- Change the look and the settings: [Settings and looks](../references/customize.md)
- Keep a backup, or update the program: [Update, and go back](../references/update-and-restore.md)
- Move from WordPress: [Move from WordPress](../references/migrate-wordpress.md)

These are written mainly for AIs to read. The same guides are in `blogkit/guide/` in your blog, so you can ask the AI something like "Read hosting.md. I want to publish on my own domain."
