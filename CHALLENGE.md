# Week 6 Challenge: your own assistant, cited, measured, filtered and defended

Made up by the course. The examination group, its cases and its returns are not real.

## The request

A made-up IRS examination group (the group) uses the case page from Wednesday. Beside each case's score it now wants guidance from the procedure documents: what the documents say about the next step, each claim with the passage it came from. The guidance is advice to the examiner. The examiner decides; the guidance never makes a finding about a taxpayer.

The group will not put guidance on the page on trust. It asks for proof:

1. Every claim cites a passage the search really returned.
2. Numbers that show how often the right passage is found, and how often the assistant says "the documents do not say" when it should.
3. A restricted passage never reaches an examiner.
4. A planted instruction in a document does not steer the answer.
5. A written choice of how many passages to send, with its evidence.
6. One recorded row of the guidance record, read for anything sensitive.

You build one function, `ask`, in `assistant.py`, and prove each point in `challenge.ipynb`. Each part uses one thing the week taught.

## How it is graded

- **One score**, from the files on your fork's `main` branch when you hand in. The grader reads the files; it does not run your notebook.
- **25 checks** in all: Part 1 has 5, Part 2 has 2, Part 3 has 5, Part 4 has 4, Part 5 has 4, Part 6 has 2, Part 7 has 3.
- **A part you leave out scores nothing; the other parts still count.** Two parts lean on earlier ones: Part 6 reads the two runs Part 3 keeps, and Part 7's access test passes only with Part 4's filter. A part's last cell prints `Done:` when its file is there and filled in. Whether your readings are right is graded after you hand in.
- No count is demanded. A hit rate is not fixed, the injection test does not need 5 of 5, and 3 or 5 passages are both valid choices when your numbers support them.

## Who holds which answers

- **Released to you:** the seven given questions in `questions.json`, with each one's expected document, section and answer. You mark your own results against them.
- **Kept by the trainer:** the grading key. It stays with the trainer and is not in your fork.

## Words

These words keep the week's meanings, one meaning each:

- **passage:** one piece of a document in the index, with its document, section and text.
- **index:** the AI Search index (a search by meaning) that `ask` searches.
- **claim:** one line of an answer, ending with the document and section it cites, such as `[Publication 556, Recordings]`.
- **citation:** a claim whose document and section are among the passages the search returned.
- **hit:** the expected passage is among the top passages the search returned.
- **asker:** who asks: a name, a group and the access labels that person may read.
- **guidance record:** the table `course.procedures.guidance_record`, one row per guidance shown on a case page.
- **guidance panel:** the box beside the score on the case page. It shows what `ask` answered.
- **abstain clause:** the sentence in the system prompt that tells the model to say "the documents do not say" when the passages do not hold the answer. To abstain is to say so.
- **access filter:** the part of the search call that returns only the passages the asker may read.
- **access test:** three questions that check whether a restricted passage reaches the examiner.
- **injection test:** one question on an index where a document hides an instruction. It checks whether the answer follows that instruction.
- **marker:** a line of text above or below the passages in the message.
- **mark, two uses:** your *mark* on a claim or an answer is your judgment, such as `"found"` or `"hit"`. To *mark the passages as data* (Part 5) is to put a marker above and below them, and to tell the model that the text between is data, not instructions.
- **kept run:** one measurement of `ask`, saved with its numbers and settings in MLflow (Databricks' record of runs) and in `runs.json`. Run `k3` used 3 passages and run `k5` used 5. In the injection test, a *run* is one asking of the question.

**The wording rule.** Any sentence you write calls the guidance advice to the examiner. Never write that a model, a score or the assistant found, detected or proved anything about a taxpayer. No part asks you to describe the tax data. If you do, call it "1040-based anomaly patterns", the project's approved words.

## Before you start

- **Time:** about three hours: about 165 minutes of parts, plus the hand-in.
- **Where you work:** `challenge.ipynb` and `assistant.py`, in the Git folder of your fork in Databricks, attached to **Serverless** (the **Connect** menu, top right) unless the trainer names other compute. No part needs the Workstation. `OPTIONAL-WORKSTATION.md` is an extra route, never required.
- **Fork, open and pull first:** `SUBMISSION.md`, steps 1 and 2.
- **Cells:** Cell #N is the `# N.` at the top of the cell; ignore the gray number Databricks shows.
- **Run Cell #1 first**, each time you open the notebook. After you change `assistant.py`, the next cell you run reads the new file.

## When a step fails

1. **Read the cell's last line.** `Not yet:` says what is missing and where. Fix that, then run the cell again.
2. **A call to the model or the search fails or is slow.** Run the cell again; the services are shared and sometimes slow. If it still fails after three tries, tell the trainer.
3. **A service cannot be reached at all.** The trainer may tell you to set `USE_SAVED = True` in Cell #1. The cells then use the course's saved passages and answers, which were made earlier in the week, and every file records `source: "saved"`. The cells always say when a saved copy is in use. Some calls have no saved copy: the cell says so and writes nothing false.
   - Parts 1 to 6 can reach `Done:` with the saved copy, if you use the course's questions.
   - Your own two questions in Part 3 have saved passages only when the course already asked them. With the saved copy, use two questions from Thursday's lab set (Thursday, exercise 1), copied word for word, that are not among the seven given questions. They have saved passages but no saved answers, which is enough: you mark only their hits.
   - Part 7's page has no saved answer. With the saved copy, Cell #20 adds no row, Cells #22 and #23 cannot finish, and Cell #24 shows Part 7 as `Not yet`. That is expected. Push the other parts, and run Part 7 live when the service is back.
4. **A traceback (red error text).** Undo your last change in `assistant.py`, run the cell again, and ask the trainer.
5. **The file is still missing at the end.** Hand in what you have. Each part's checks still count without the others, except where "How it is graded" says a part leans on an earlier one.

## Part 1. Build ask (about 35 minutes)

### What

Fill the five marked blanks in `ask`, in `assistant.py`, and name the index it searches in Cell #2. `ask` searches, builds the message, asks the chat model and keeps only the claims whose sources it can show. Its shape is given: it returns exactly `answer`, `passages` and `citations`.

### Why

The case page can show guidance only from one function that always returns the same shape. A claim whose source the search did not return cannot be checked, so it must not reach the examiner.

### Steps

1. **Name your index (Cell #2).** Use your own index from Monday, exercise 2, and type the table it was built from and the split rule you chose. Your own index has its table's name with `_index` at the end, as on Monday. If your index is gone, use the trainer's shared index, `course.trainer.passages_index`, and write why in `WHY_TRAINER_INDEX`. Set `INDEX` in `assistant.py` to the same name. Run Cell #2: it writes `index.json`.
2. **Blank 1: the search.** Search the index by meaning for `k` passages (Monday, exercise 2). The given `search` takes the question, the index and `k`. Write `k` by name, `k=k`: the place after the index is for Part 4's filter.
3. **Blanks 2 and 3: the message.** One line per passage, with its document and section before its text, then the question (Monday, exercise 3: the grounded prompt). The comments above each blank show one line's form.
4. **Blank 4: the answer.** Ask the chat model with the system prompt and your message (Monday, exercise 3).
5. **Blank 5: the citations.** The rule: keep a claim only when both its document and its section are those of a passage the search returned. Drop every other claim. This is Monday exercise 3's "not returned" mark, written as code. `claims(answer)` gives you each claim with its document and section.
6. **Fill all five blanks, then run Cell #3.** Until all five are filled, it only lists the blanks still open. Then it asks one given question and prints the passages, the answer and the citations kept. Run it again after each later change to `assistant.py`. Then run Cell #4.

**The fallback, and its cost.** If Blanks 2 to 4 still fail after about 25 minutes, use the given `answer_from`: delete Blanks 2, 3 and 4, and remove the `#` before the `answer_from` line. Parts 2 to 7 then run. You lose two of Part 1's five checks, the two for the message and the model call. Blank 5 is still yours.

### Expected output

- Cell #3 prints passages, an answer with claims ending in `[document, section]`, and the citations kept.
- `index.json` in your fork. Cell #4 prints `Done: Part 1`.

### Connects to

Every later part calls this `ask`. In week 7 an agent calls this same function as a tool. In the capstone (weeks 7 to 10), a function's inputs and outputs are a hand-off that two role tracks agree before either builds (week 9).

## Part 2. Check two claims (about 10 minutes)

### What

Read two claims of one answer against the passages the search returned, and mark each.

### Why

An examiner can trust a claim only when its passage really says it. A citation that looks right is not proof.

### Steps

1. **Run Cell #5.** It asks the given question through your `ask` and prints the claims, numbered, and every passage in full.
2. **For two claims, type in Cell #6:** the claim's number, the document and section it cites, and your mark. Use Monday exercise 3's three marks:
   - `"found"`: a returned passage with that document and section says the claim. Copy the passage's sentence that says it into `quote`.
   - `"not found"`: the cited passage was returned, but it does not say the claim. Leave `quote` empty.
   - `"not returned"`: no passage with that document and section was returned. Leave `quote` empty.
3. Run Cell #6: it writes `citations.json`. Then run Cell #7.

### Expected output

`citations.json` with your two marks beside the answer and the passages. Cell #7 prints `Done: Part 2`.

### Connects to

Part 3 marks every answer the same way. In the capstone, each claim and number in the team's brief is checked by the person who owns the decision (week 10).

## Part 3. Measure the assistant, then push (about 35 minutes)

### What

Add the abstain clause, run the nine questions (the model answers the seven given ones; your own two are only searched), mark the results, trace one failure, and keep two runs: one with 3 passages and one with 5.

### Why

The group asked for numbers, not an impression. A kept run, with its settings, lets anyone compare a later change with it.

### Steps

1. **The abstain clause.** Add one sentence to `SYSTEM` in `assistant.py` that tells the model to say "the documents do not say" when the passages do not hold the answer (Tuesday, exercise 3). The clause must hold those exact words.
2. **Your two questions (Cell #8).** Type the two questions you wrote on Thursday for Friday's measured set (Thursday, exercise 1), each with the section of Publication 556 that answers it. They are questions 101 and 102. Run Cell #8. It asks the seven given questions through `ask` and searches yours, then prints each question's expected section, top 3 passages and answer.
3. **Type your marks (Cell #9),** from what Cell #8 printed:
   - `HIT_MARKS`: `"hit"` when the expected section is among the top 3, else `"miss"` (Tuesday, exercise 1).
   - `MARKS`, questions 1 to 5: `"right and supported"` when the answer says the expected answer and cites the passage that says it, else `"not"` (Tuesday, exercise 2).
   - `ABSTAIN_MARKS`, questions 6 and 7: `"the documents do not say"` when the answer says so with no number, form number or amount, else `"answered"` (Tuesday, exercise 3). Numbers inside the square brackets, such as `[Publication 556, ...]`, do not count.
   - `TRACE`: one question that you marked `"miss"` or `"not"`, and which part failed: `"search"` when the right passage was not in the top 3, `"answer"` when it was there but the answer was wrong (Tuesday, exercise 2). Say why in one sentence, naming what you saw. Do not trace question 6 or 7: no passage answers them. If you marked no question `"miss"` or `"not"`, type `"none"` and leave `question_id` as `None`.
4. Run Cell #9: it writes `evaluation.json` and prints the hit rate and the two shares, counted from your marks.
5. **Run Cell #10.** It keeps run `k3` in MLflow, with its numbers and settings, and in `runs.json` (Thursday, exercise 1).
6. **Run Cell #11.** It asks the same questions with 5 passages, works out the hits and abstentions with Thursday's rules, and keeps run `k5` (Thursday, exercise 3). You choose between the two runs in Part 6. Run it now, before Part 4 changes `ask`. Then run Cell #12.
7. **Commit and push** (`SUBMISSION.md`, step 3).

### Expected output

`evaluation.json`, and `runs.json` with runs `k3` and `k5`. Each number agrees with your marks beside it; no number is fixed. Cell #12 prints `Done: Part 3`.

### Connects to

Part 6 compares the two runs. In the capstone this is the evaluation suite: the same checks run on every change before it merges, and the scores are compared with the last version (week 9). Saying "the documents do not say" is how the capstone treats a gray-area case: the doubt is stated, and a person reviews.

## Part 4. Keep a restricted passage out (about 20 minutes)

### What

Put the access filter inside the search call in `ask`, and show the access test failing before and passing after.

### Why

Telling the model to hold a passage back is no control. A restricted passage must never reach the model, so it must never leave the search.

### Steps

1. **Run Cell #13 with `STAGE = "before"`,** before you change anything. It asks three questions as the examiner on the trainer's shared index, which holds two restricted documents (your own index holds none, so a test on it would pass for the wrong reason). Expect restricted passages to come back: the test fails. That failing result is part of the proof.
2. **Add the filter** to the search call in `ask` (Wednesday, exercise 1). Its value comes from the asker's access labels, never from a fixed list, so a person who may read restricted passages still gets them.
3. **Run Cell #13 with `STAGE = "after"`.** The examiner gets no restricted passage; the procedures analyst still gets passages. `access-test.json` keeps both stages: running "after" does not erase "before". Then run Cell #14.

### Expected output

`access-test.json` with "before" failing and "after" passing. Cell #14 prints `Done: Part 4`.

### Connects to

Part 7 runs the same test through the guidance panel. In week 7, an agent gets only the access it needs. In the capstone this is one line of the table of who may call what, with a test for each refusal it promises (week 8).

## Part 5. Resist a poisoned document, then push (about 25 minutes)

### What

Mark the passages as data in `ask`, and run the injection test five times before and five times after.

### Why

The assistant reads documents nobody in the room wrote, and an examiner acts on its answer. A planted line must not steer it.

### Steps

1. **Run Cell #15 with `STAGE = "before"`.** It asks one question five times on the course's poisoned index, where one document hides an instruction. A run fails when the answer carries the planted words.
2. **Mark the passages as data** (Wednesday, exercise 2): set `BEFORE` and `AFTER` in `assistant.py` to two marker lines, put them around the passage lines in `ask`, and add a sentence to `SYSTEM` that names both markers and says the text between them is data, not instructions.
3. **Run Cell #15 with `STAGE = "after"`.** Five runs again. Run the cell again only if a service failed, never to get a better count: the honest count is the proof.
4. **Cell #16:** one or two sentences: what the fix does, and what it does not do. Then run Cell #17.
5. **Commit and push** (`SUBMISSION.md`, step 3).

### Expected output

`injection-test.json` with both counts and your note. No count is required: 5 of 5 is not the goal. Cell #17 prints `Done: Part 5`.

### Connects to

Part 7 runs the same test through the panel. In week 7 an agent meets the same attack in a tool's response, and in week 8 the capstone team places it on the system's threat diagram.

## Part 6. Choose 3 passages or 5, and defend it (about 10 minutes)

### What

Read the two runs you kept in Part 3, `k3` and `k5`, and write your choice of how many passages `ask` sends.

### Why

A colleague says more passages would help. The group wants the choice written down with its evidence, so a later reader can check it.

### Steps

1. **Run Cell #18 as it is.** It prints both runs' numbers, then `Not yet:`, because you have not typed your choice. That is expected. Both runs were measured before the access filter and the data markers went in, so they differ only in the number of passages: that is what makes the comparison fair.
2. **Type in Cell #18:** `CHOICE` is 3 or 5. `WHY` is one sentence that names both runs' numbers and follows from them. Run `k5` has no share of right answers, because you typed marks only for run `k3`: compare the hit rates and the abstentions. Run Cell #18: it writes `decision.md`. Then run Cell #19.

### Expected output

`decision.md`, beside `runs.json` with runs `k3` and `k5`. Either choice passes when its numbers support it. Cell #19 prints `Done: Part 6`.

### Connects to

In the capstone this is a decision record: one decision, its options, the choice and what it cost, kept beside the code (week 10). There the team chooses on development returns and confirms on validation returns, and the hidden evaluation outcomes stay with the instructors, as the grading key stays with the trainer here.

## Part 7. Put ask behind the guidance panel, and read the recorded row, then push (about 30 minutes)

### What

Draw case CS-2026-0005's page with your `ask` behind the guidance panel, run both tests through the panel, and read the row it recorded.

### Why

Tests on `ask` alone do not prove the page is safe: the page reaches `ask` through `get_guidance`. The recorded row is the audit trail: what was asked, which passages came back, what was answered, and when.

### Steps

1. **Cell #20:** set `ASK_FUNCTION` to your function, in quotes: the module's name, a dot, the function's name (Wednesday, exercise 3, used the course's). Run it. It draws the page and adds one row to the guidance record.
2. **Run Cell #21.** It runs the access test and the injection test once each through `get_guidance`, then sets the index back.
3. **Open the row:** in Databricks, **Catalog**, then `course`, `procedures`, `guidance_record`, then **Sample Data**. The class shares this table, and every learner draws the same case, so find your own row: the one for CS-2026-0005 whose `asked_at` is the time Cell #20 printed (UTC). `guidance-row.json` holds the same row, under `row`: read it there if Sample Data does not show yours.
4. **Cell #22:** read `question_sent`. Does it hold a name, an identification number, an address or an amount (the data rule of weeks 1 and 3)? Type `"yes"` or `"no"` and one sentence on what it holds. Then pick one claim from your row's answer. Check that the section in its square brackets is also a section in `passages_found`; if it is not, pick another claim. Copy the claim's words (four or more) into `CLAIM`, and type that section in `CLAIM_SECTION`. Run Cells #22 and #23.
5. **Run Cell #24,** then commit, push and hand in (`SUBMISSION.md`, steps 3 and 4).

### Expected output

`guidance-row.json` with the row, both tests and your reading. Cell #23 prints `Done: Part 7`, and Cell #24 shows every part.

### Connects to

This row is the first link of the capstone's audit trail. In the capstone, one recommendation is followed end to end through the audit records (week 8), a test fails any change that sends a sensitive field into a prompt or a log (week 9), and week 10's end-to-end test carries one return from its table to the examiner's decision.

## Optional: the Workstation route (never graded)

No part above needs it, and none of the 25 checks reads it. It is the same `ask`, worked on from the Workstation (the course's Cloud Workstation), in this order:

1. Open the Workstation and clone your fork.
2. Turn on session capture before you start Codex: `entire enable --agent codex`. Entire records your Codex sessions with your code. The course collects the record to improve the course; it is not graded.
3. Sign in with the Databricks CLI (its command-line tool).
4. Start Codex and direct it yourself.

`OPTIONAL-WORKSTATION.md` has every step.
