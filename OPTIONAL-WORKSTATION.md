# Optional: the Workstation route

**Optional. No part of the Challenge needs it, and none of the 28 checks reads it.** Do it only after your files are pushed, or alongside, never instead of the notebook.

## What it is

The same `ask`, worked on from the Workstation (the course's Cloud Workstation): you sign in to Databricks with its command-line tool (the Databricks CLI), and you direct Codex yourself. The route is the outline's optional Workstation part: your `ask` behind the guidance panel of Wednesday's reference application (Wednesday, exercise 3, its Workstation step).

## What you get from it

- **The record.** Entire (the session-capture tool) records your Codex sessions with your code. The course collects the record to improve the course. It is not graded.
- **Extra credit, not yet settled.** The outline gives its optional Workstation part up to 5 extra-credit points, with the score capped at 100. Where those points are recorded is not settled yet, so this page promises none.

## Steps

1. **Open the Workstation** and a terminal in it. Clone your fork:

   ```bash
   git clone https://github.com/<your account>/Challenge-6-week-6-irs-bpa-to6
   cd Challenge-6-week-6-irs-bpa-to6
   ```

2. **Turn on session capture first, before Codex:**
   1. Run `entire version`. It prints a version. If it doesn't, ask the trainer to install Entire.
   2. Run `entire enable --agent codex`. Then `entire status` says Entire is enabled.
   3. Commit what it adds, then push, so your sessions travel with your code:

      ```bash
      git add .entire .codex
      git commit -m "Turn on session capture"
      git push
      ```

3. **Sign in with the Databricks CLI,** with the profile name `course`:

   ```bash
   databricks auth login --host <the workspace address the trainer gives> --profile course
   ```

   A browser page asks you to sign in. Then `databricks current-user me --profile course` prints your user name.
4. **Start Codex in the clone,** and direct it: put your `ask` from `assistant.py` behind the guidance panel of Wednesday's reference application, and draw case CS-2026-0005's page. You decide each step; read each change Codex proposes before you accept it.
   - **Do not run `challenge.ipynb` or the code in `given/` on the Workstation:** that code does not read the `course` profile. Paste your `ask` into Wednesday's application, as this step says.
   - **One difference to fix:** the reference application's `search` takes the question, the filters and `k`, while this Challenge's `search` takes the question, the index, the filters and `k`. Change the search line where you paste `ask`, and keep your access filter in it.
5. **Push from the Workstation.** Before you push from one place, pull what you pushed from the other: in Databricks, the branch name, then **Pull**; on the Workstation, `git pull`.

Work you do in Databricks itself is not recorded by Entire.

## What you may not do

- Change anything in Databricks that the course gave: its indexes, its tables, the class's endpoint or another learner's schema.
- Put a token in any file. The CLI keeps your sign-in outside the repository.
