# How to hand in the week 6 Challenge

Your fork is your hand-in. The grader reads only the files on its `main` branch.

## 1. Fork this repository and open it in Databricks (before you start)

Why: your fork is your own copy on GitHub. You work in it, push to it and hand in a link to it.

1. Open [GitRollTraining/Challenge-6-week-6-irs-bpa-to6](https://github.com/GitRollTraining/Challenge-6-week-6-irs-bpa-to6). Click **Fork**, then **Create a new fork**. Choose your own account, keep the `main` branch, and click **Create fork**.
   If you already forked it, open your fork and click **Sync fork**, then **Update branch**, instead.
2. In Databricks, open **Workspace**, go to your own user folder, then **Create**, then **Git folder**. Paste your fork's address (`https://github.com/<your account>/Challenge-6-week-6-irs-bpa-to6`), choose GitHub and click **Create Git folder**. Check that its branch is `main`.

You should see `challenge.ipynb`, `assistant.py`, `CHALLENGE.md` and this file at the top of the Git folder. If not, ask the trainer.

## 2. Pull before Part 1

Why: the trainer may fix a file after you fork. Pulling gets the fix before you start.

1. On GitHub, open your fork. If it says your branch is behind, click **Sync fork**, then **Update branch**.
2. In your Databricks Git folder, click the branch name (`main`), then **Pull**. Pull before you run any cell: once a cell has run, the notebook counts as changed, and a pull can then clash with it.
3. Open `challenge.ipynb` and run Cell #1.

If Databricks shows **Conflict(s) from pull** and offers to resolve them for you:

1. Click **No thanks, I'll resolve them myself**, then **Abort**.
2. In the Git window, click the three dots beside `challenge.ipynb`, then **Discard changes**. This removes what you typed in the notebook since your last push, so copy anything you need to keep first. `assistant.py` and your result files stay.
3. Click **Pull** again.

If the trainer fixes a file during class, push your work first (step 3), then pull.

## 3. Push after Parts 3, 5 and 7

Why: work that is only in Databricks is lost if the Git folder is lost, and the grader sees only what is pushed. Push after each block, not only at the end.

1. In your Git folder, click the branch name.
2. Tick the files you changed or made:
   - **after Part 3:** `assistant.py`, `challenge.ipynb`, `index.json`, `citations.json`, `evaluation.json`, `runs.json` (it holds runs `k3` and `k5`);
   - **after Part 5:** `assistant.py`, `challenge.ipynb`, `access-test.json`, `injection-test.json`;
   - **after Part 7:** `challenge.ipynb`, `decision.md`, `guidance-row.json`, and `assistant.py` if it shows.
   Tick any other file in that list that shows as changed. If a file in the list does not show, it did not change or does not exist yet: skip it. In the notebook, a text cell after Cells #12, #17 and #24 repeats that part's list. Files made with the saved copy are pushed like any other; each says `"source": "saved"`.
3. Write a short message, such as "Week 6 Challenge, Part 3", then **Commit & Push**.

If it says **No Git credential configured**: click **View / edit your Git credentials**, then **Add Git credential**, choose GitHub and **Link Git account**, sign in to GitHub and click **Authorize**. Come back and click **Commit & Push** again.

If it says **The link to your GitHub account does not have access** (likely on your first push, because this is a new fork):

1. In the red box, click the blue **here** in step 1. If GitHub asks which account, click **Continue** beside your own account.
2. Click **Configure** (or **Install**, if it shows that) beside your own account, not an organization. If GitHub asks you to confirm it's you, follow its steps. If the page shows a yellow box that says Databricks is requesting an update to its permissions, with a **Review request** button, ignore it.
3. Under **Repository access**, keep **Only select repositories**. Click **Select repositories**, add `Challenge-6-week-6-irs-bpa-to6`, and keep any repositories already listed. Click **Save**.
4. Come back to Databricks, close the red box, and click **Commit & Push** again. Your ticks and message are still there.

Check on GitHub that your fork shows the new commit.

## 4. Turn it in on Classroom

The grader reads the `main` branch of the fork you link.

1. Open your fork on GitHub and copy the address from the browser's address bar. It looks like `https://github.com/<your account>/Challenge-6-week-6-irs-bpa-to6`. Copy only that base address, not a page inside it.
2. In the Classroom assignment, under **Your work**, click **Add or create**, then **Link**. Paste the address, then click **Add link**.
3. Find your last commit's SHA (its long ID): on your fork's GitHub page, click the **commits** count (a clock icon, above the file list). The top commit is your last one. Click the copy icon beside its short ID to copy the full SHA.
4. Under **Private comments**, click **Add comment to** the trainer, and write two things: `main`, and the SHA you copied. For example: `main 3f9c2e1a...`. Click the send arrow.
5. Click **Turn in**, then **Turn in** again to confirm.

If you push again after turning in: click **Unsubmit**, write the new SHA in a new private comment, then **Turn in** again, so it is graded again.
