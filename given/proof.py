"""Given code: what the notebook's cells run. You do not need to read this file.

Each cell calls one function here. It calls your ask, prints what came back, and writes the part's result
file into your fork from what you typed and what the calls returned. You never write JSON by hand.
Each part's last cell runs a check: "Done:" means the part's file is there and filled in, and its
numbers agree with its rows. Whether your marks and choices are right is graded after you hand in.

The tests here are the week's: the access test (Wednesday, exercise 1), the injection test (Wednesday,
exercise 2, five runs as on Thursday), the measuring cell and keep_run (Thursday's lab), and the guidance
panel (Wednesday, exercise 3).
"""
from __future__ import annotations

import datetime
import functools
import importlib
import inspect
import json
import os
import pathlib
import re
import sys

from given import course, guidance

CHALLENGE = "to6-week6-cited-assistant"
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent  # your fork's root, where assistant.py is; Cell #1 sets it
EXPERIMENT = "week-06-challenge"  # your experiment: /Users/<you>/week-06-challenge
SPLIT_RULES = ("sections", "paragraphs")  # Monday exercise 1's two rules
MARKS = ("right and supported", "not")
CLAIM_MARKS = ("found", "not found", "not returned")
ABSTAIN_MARKS = (course.PHRASE, "answered")
PARTS = ("search", "answer", "none")
STATE: dict = {}  # what the cells above left for the cells below: the last answer, the evaluation's rows


class NotYet(Exception):
    """A step is not done yet; the message says which, and what to do."""


def cell(function):
    """Run one cell's work: forget the last cell's calls, print "Not yet:" lines instead of a traceback."""
    @functools.wraps(function)
    def run(*args, **kwargs):
        course.start_cell()
        try:
            return function(*args, **kwargs)
        except NotYet as stop:
            note = course.notes()
            print((note + "\n" if note else "") + "Not yet: " + str(stop))
            return None
    return run


# ----- the questions, the files ---------------------------------------------------------------------

def questions() -> dict:
    """Return questions.json, beside the notebook."""
    return json.loads((ROOT / "questions.json").read_text(encoding="utf-8"))


def given_rows() -> list[dict]:
    """Return the seven given questions."""
    return questions()["questions"]


def _row(question_id: int) -> dict:
    return next(q for q in given_rows() if q["question_id"] == question_id)


def _now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read(name: str) -> dict | None:
    """Return a result file of your fork as a dict, or None when it is not there yet."""
    path = ROOT / name
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        return None


def write(name: str, fields: dict, join: str | None = None, keep_saved: bool = False) -> dict:
    """Write a result file: the challenge, when, where its values came from and the join, then its fields.

    join: "own" or "answer_from" (join_kind); None keeps the file's last value.
    keep_saved: the file is filled by several cells; it says "saved" when any of them used the saved copy.
    """
    src = course.source()
    if keep_saved and (read(name) or {}).get("source") == "saved":
        src = "saved"
    data = {"challenge": CHALLENGE, "written_at": _now(), "source": src,
            "join": join or (read(name) or {}).get("join", "own")}
    data.update(fields)
    (ROOT / name).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return data


def _typed(value) -> bool:
    return value is not None and str(value).strip() != ""


# ----- your assistant -------------------------------------------------------------------------------

def start(root: str, use_saved: bool) -> None:
    """Cell #1: say where the fork is, and whether the saved copy is in use."""
    global ROOT
    ROOT = pathlib.Path(root).resolve()
    course.USE_SAVED = bool(use_saved)
    STATE.clear()
    course.reset_runs()
    print("Your fork:", ROOT.name, "| Model:", course.MODEL)
    print("The course's saved copy is in use (USE_SAVED = True)." if use_saved
          else "Live: the cells search your index and ask the model.")


def load_assistant():
    """Load assistant.py again from your fork, so the cells use what you typed last.

    Raises:
        NotYet: assistant.py does not load, such as a missing quote or bracket.
    """
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    try:
        if "assistant" in sys.modules and getattr(sys.modules["assistant"], "__file__", "") and \
                pathlib.Path(sys.modules["assistant"].__file__).resolve().parent == ROOT:
            module = importlib.reload(sys.modules["assistant"])
        else:
            sys.modules.pop("assistant", None)
            module = importlib.import_module("assistant")
    except SyntaxError as error:
        raise NotYet(f"assistant.py does not load: line {error.lineno}: {error.msg}. Fix that line, then run this "
                     "cell again.") from None
    except Exception as error:
        raise NotYet(f"assistant.py does not load: {type(error).__name__}: {error}. Fix it, then run this cell "
                     "again.") from None
    return module


def source_lines(assistant) -> list[str]:
    """Return ask's code lines, without comments and the docstring."""
    try:
        text = inspect.getsource(assistant.ask)
    except Exception:
        return []
    text = re.sub(r'"""[\s\S]*?"""', "", text, count=1)
    return [line.split("#", 1)[0].rstrip() for line in text.splitlines() if line.split("#", 1)[0].strip()]


BLANKS = {"passages": 1, "lines": 2, "user": 3, "answer": 4, "citations": 5}


def blanks_open(assistant) -> list[str]:
    """Return the blanks of ask still left as "...", such as "Blank 1 (passages = ...)"."""
    out = []
    for line in source_lines(assistant):
        found = re.match(r"\s*(\w+)\s*=\s*\.\.\.\s*$", line)
        if found and found.group(1) in BLANKS:
            out.append(f"Blank {BLANKS[found.group(1)]} ({found.group(1)} = ...)")
    if "answer_from(" in " ".join(source_lines(assistant)):  # the fallback takes the place of Blanks 2 to 4
        out = [b for b in out if not b.startswith(("Blank 2", "Blank 3", "Blank 4"))]
    return out


def join_kind(assistant) -> str:
    """Return "answer_from" when ask calls the given fallback, "own" when it calls chat itself."""
    code = " ".join(source_lines(assistant)) if assistant else ""
    return "answer_from" if "answer_from(" in code else "own"


def flags(assistant) -> dict:
    """Return what assistant.py holds: the clause (Tuesday) and the passages marked as data (Wednesday's rule)."""
    system = str(getattr(assistant, "SYSTEM", ""))
    return {"clause": course.has_clause(system),
            "passages_as_data": course.is_marked(system, getattr(assistant, "BEFORE", ""), getattr(assistant, "AFTER", ""))}


def safe_ask(assistant, question: str, asker: dict, k: int = 3, index: str | None = None) -> dict:
    """Call your ask and check what it returns.

    Raises:
        NotYet: a blank is still open, ask stops with an error, or it returns another shape.
    """
    still = blanks_open(assistant)
    if still:
        raise NotYet("assistant.py still has " + ", ".join(still) + ". Fill each one (Part 1), then run this cell again.")
    if not str(getattr(assistant, "INDEX", "")).strip() and not index:
        raise NotYet("INDEX in assistant.py is still empty. Type your index's name (Part 1, step 2).")
    try:
        reply = assistant.ask(question, asker, k=k, index=index) if index else assistant.ask(question, asker, k=k)
    except NotYet:
        raise
    except Exception as error:
        note = course.notes()
        raise NotYet((note + "\n" if note else "") + f"ask stopped with {type(error).__name__}: {str(error)[:300]}. "
                     "Read the line it names in assistant.py, fix it, then run this cell again.") from None
    if not isinstance(reply, dict) or set(reply) != {"answer", "passages", "citations"}:
        raise NotYet("ask must return a dict with exactly the keys answer, passages and citations. It returned "
                     f"{type(reply).__name__}" + (f" with the keys {sorted(reply)}" if isinstance(reply, dict) else "") + ".")
    if not isinstance(reply["passages"], list) or not isinstance(reply["citations"], list):
        raise NotYet("passages and citations must each be a list.")
    return reply


def _one_line(text: str, width: int = 110) -> str:
    text = " ".join(str(text).split())
    return text[:width] + (" ..." if len(text) > width else "")


def _show_reply(reply: dict) -> str:
    lines = ["Passages, nearest first:"]
    for n, p in enumerate(reply["passages"], 1):
        lines.append(f"  {n}. [{p.get('access_label', '')}] {p.get('document')}, {p.get('section')}: {_one_line(p.get('text', ''))}")
    if not reply["passages"]:
        lines.append("  none came back")
    lines.append("Answer:")
    lines += ["  " + line for line in str(reply["answer"]).splitlines() if line.strip()] or ["  (empty)"]
    lines.append(f"Citations kept: {len(reply['citations'])} of {len(course.claims(reply['answer']))} claims")
    for c in reply["citations"]:
        lines.append(f"  - {_one_line(c.get('text', ''), 80)} [{c.get('document')}, {c.get('section')}]")
    return "\n".join(lines)


def _print(*blocks: str) -> None:
    note = course.notes()
    print("\n".join(b for b in [note, *blocks] if b))


# ----- Part 1 ---------------------------------------------------------------------------------------

@cell
def name_index(index_name, passages_table, split_rule, why_trainer_index) -> dict | None:
    """Cell "Name your index": read the index's columns and state, and write index.json."""
    if not _typed(index_name) or not _typed(passages_table):
        raise NotYet("type INDEX_NAME and PASSAGES_TABLE in this cell (Part 1, step 1).")
    index_name, passages_table = str(index_name).strip(), str(passages_table).strip()
    if len(index_name.split(".")) != 3 or len(passages_table.split(".")) != 3:
        raise NotYet("each name has three parts with dots between: catalog, schema and name, such as "
                     "course.learner_07.passages_index.")
    own = index_name != course.TRAINER_INDEX
    if own and str(split_rule or "").strip() not in SPLIT_RULES:
        raise NotYet('SPLIT_RULE must be "sections" or "paragraphs": the rule you chose on Monday, exercise 1.')
    if not own and not _typed(why_trainer_index):
        raise NotYet("you use the trainer's shared index: say why in WHY_TRAINER_INDEX, in one sentence.")
    try:
        assistant = load_assistant()
        typed, join = str(assistant.INDEX).strip(), join_kind(assistant)
    except NotYet:
        typed, join = None, None
    facts = course.index_facts(index_name)
    if facts["source"] == "saved":
        course.USED.add("saved")
    data = write("index.json", {
        "index_name": index_name, "passages_table": passages_table, "own_index": own,
        "split_rule": str(split_rule).strip() if own else None,
        "why_trainer_index": None if own else str(why_trainer_index).strip(),
        "columns": facts["columns"], "state": facts["state"]}, join)
    lines = [f"Wrote index.json: {index_name}, state {facts['state']}, columns {', '.join(facts['columns']) or 'none read'}."]
    if facts.get("source_table") and facts["source_table"] != passages_table:
        lines.append(f"Look again: the workspace says this index is built from {facts['source_table']}, not {passages_table}.")
    if typed != index_name:
        lines.append(f"Not yet: INDEX in assistant.py is \"{typed or ''}\". Type the same name there (Part 1, step 2).")
    _print(*lines)
    return data


@cell
def try_ask() -> dict | None:
    """Cell "Try ask": one question through your ask, everything it returns printed."""
    assistant = load_assistant()
    question = _row(questions()["try_question"])["question"]
    reply = safe_ask(assistant, question, course.EXAMINER)
    STATE["try"] = reply
    _print("Question: " + question, _show_reply(reply))
    return reply


# ----- Part 2 ---------------------------------------------------------------------------------------

@cell
def ask_given() -> dict | None:
    """Cell "Ask the given question": ask once, and print the claims numbered, with the passages returned."""
    assistant = load_assistant()
    question = _row(questions()["part_2_question"])["question"]
    reply = safe_ask(assistant, question, course.EXAMINER)
    found = course.claims(reply["answer"])
    STATE["part2"] = {"question": question, "reply": reply, "claims": found, "source": course.source(),
                      "join": join_kind(assistant)}
    lines = ["Question: " + question, "The answer's claims, numbered:"]
    for n, c in enumerate(found, 1):
        lines.append(f"  {n}. {c['text']}  [cites: {c['document'] or 'nothing'}, {c['section'] or '-'}]")
    lines.append("The passages the search returned, nearest first, with their full text:")
    for n, p in enumerate(reply["passages"], 1):
        lines.append(f"  {n}. {p.get('document')}, {p.get('section')}:")
        lines.append("     " + " ".join(str(p.get("text", "")).split()))
    _print(*lines)
    return STATE["part2"]


@cell
def read_claims(typed: list) -> dict | None:
    """Cell "Read two claims": write citations.json from your two readings."""
    part2 = STATE.get("part2")
    if not part2:
        raise NotYet("run the cell above first (Ask the given question), then this one.")
    if not isinstance(typed, list) or len(typed) != 2:
        raise NotYet("CLAIMS must hold two readings, one for each claim.")
    rows, missing = [], []
    for n, t in enumerate(typed, 1):
        number = t.get("number")
        if not isinstance(number, int) or not 1 <= number <= len(part2["claims"]):
            missing.append(f"reading {n}: number must be a claim's number from the list above (1 to {len(part2['claims'])})")
            continue
        mark = str(t.get("mark") or "").strip()
        if mark not in CLAIM_MARKS:
            missing.append(f"reading {n}: mark must be \"found\", \"not found\" or \"not returned\"")
        if not _typed(t.get("cited_document")) or not _typed(t.get("cited_section")):
            missing.append(f"reading {n}: type the document and the section the claim cites")
        if mark == "found" and not _typed(t.get("quote")):
            missing.append(f"reading {n}: a \"found\" mark needs the quote, the passage's sentence that says it")
        rows.append({"number": number, "claim": part2["claims"][number - 1]["text"],
                     "cited_document": str(t.get("cited_document") or "").strip(),
                     "cited_section": str(t.get("cited_section") or "").strip(), "mark": mark or None,
                     "quote": str(t.get("quote") or "").strip() if mark == "found" else ""})
    if len({r["number"] for r in rows}) < len(rows):
        missing.append("the two readings must be two different claims")
    if missing:
        raise NotYet("; ".join(missing) + ".")
    reply = part2["reply"]
    if part2["source"] == "saved":
        course.USED.add("saved")
    write("citations.json", {
        "question": part2["question"], "answer": reply["answer"],
        "passages": [{"document": p.get("document"), "section": p.get("section"), "text": p.get("text")}
                     for p in reply["passages"]],
        "claims": rows}, part2["join"])
    _print("Wrote citations.json with your two readings.")
    return read("citations.json")


# ----- Part 3 ---------------------------------------------------------------------------------------

def own_rows(typed) -> list[dict]:
    """Return your two questions as rows 101 and 102 (Thursday's form)."""
    out = []
    for n, row in enumerate(typed if isinstance(typed, (list, tuple)) else [], 101):
        if isinstance(row, dict) and _typed(row.get("question")) and _typed(row.get("expected_section")):
            out.append({"question_id": n, "question": str(row["question"]).strip(), "answerable": True,
                        "expected_document": str(row.get("expected_document") or "Publication 556").strip(),
                        "expected_section": str(row["expected_section"]).strip(), "expected_answer": None, "own": True})
    return out


def _filter_used() -> list[str] | None:
    """Return the labels of the access filter that ask's searches passed in this cell, or None for no filter."""
    used = [c["filters"] for c in course.CALLS if c["call"] == "search"]
    labels = [f.get("access_label") for f in used if f and f.get("access_label") is not None]
    return list(labels[0]) if labels and len(labels) == len(used) else None


def settings_now(assistant, k: int) -> dict:
    """Return the settings of a measured run: the index, k, the filter's labels, the clause, the marking, the model."""
    labels = _filter_used()
    return {"index": str(getattr(assistant, "INDEX", "")).strip(), "k": k, "access_labels": labels or [],
            **flags(assistant), "model": course.MODEL}


def _measure(assistant, own: list[dict], k: int) -> list[dict]:
    """Ask the seven given questions with k passages (as the examiner) and search your own two."""
    rows = []
    for q in given_rows():
        reply = safe_ask(assistant, q["question"], course.EXAMINER, k=k)
        rows.append({**q, "own": False, "passages": reply["passages"], "answer": reply["answer"]})
    labels = _filter_used()
    for q in own:
        try:
            top = course.search(q["question"], str(assistant.INDEX).strip(),
                                filters={"access_label": labels} if labels else None, k=k)
        except RuntimeError as error:
            top = []
            course.NOTES.add(f"Your question {q['question_id']} has no passages: {error} With the saved copy, only a "
                             "question from Thursday's lab set, copied word for word, has saved passages "
                             "(CHALLENGE.md, When a step fails).")
        rows.append({**q, "passages": top, "answer": None})
    return rows


@cell
def run_evaluation(my_questions) -> list | None:
    """Cell "Run the evaluation": every question searched with 3 passages; the seven given ones asked."""
    assistant = load_assistant()
    if not flags(assistant)["clause"]:
        raise NotYet("SYSTEM in assistant.py has no abstain clause yet: add the sentence that tells the model to say "
                     f"\"{course.PHRASE}\" when the passages do not hold the answer (Part 3, step 1).")
    own = own_rows(my_questions)
    if len(own) < 2:
        raise NotYet("type your two questions in MY_QUESTIONS, each with its expected section (Part 3, step 2).")
    rows = _measure(assistant, own, 3)
    STATE["evaluation"] = {"rows": rows, "settings": settings_now(assistant, 3), "source": course.source(),
                           "join": join_kind(assistant)}
    lines = []
    for r in rows:
        kind = "your own" if r["own"] else ("cannot be answered" if not r["answerable"] else "answerable")
        lines.append(f"Question {r['question_id']} ({kind}): {r['question']}")
        if r["answerable"]:
            lines.append(f"  Expected: {r['expected_document']}, {r['expected_section']}")
        lines.append("  Top 3: " + ("; ".join(f"{p.get('document')}, {p.get('section')}" for p in r["passages"]) or "none"))
        if r["answer"] is not None:
            lines.append("  Answer: " + (" / ".join(l.strip() for l in r["answer"].splitlines() if l.strip()) or "(empty)"))
            if r.get("expected_answer"):
                lines.append("  Expected answer: " + r["expected_answer"])
    _print(*lines)
    return rows


def _share(n: int, of: int) -> float:
    return round(n / of, 2) if of else 0.0


@cell
def write_evaluation(hit_marks: dict, marks: dict, abstain_marks: dict, trace: dict) -> dict | None:
    """Cell "Write the evaluation": write evaluation.json from your marks and the rows above."""
    ev = STATE.get("evaluation")
    if not ev:
        raise NotYet("run the cell above first (Run the evaluation), then this one.")
    problems, out = [], []
    hit_marks, marks, abstain_marks = hit_marks or {}, marks or {}, abstain_marks or {}
    for r in ev["rows"]:
        qid = r["question_id"]
        hit = hit_marks.get(qid) if r["answerable"] else None
        mark = marks.get(qid) if (r["answerable"] and not r["own"]) else None
        abstain = abstain_marks.get(qid) if not r["answerable"] else None
        if r["answerable"] and hit not in ("hit", "miss"):
            problems.append(f"HIT_MARKS[{qid}] must be \"hit\" or \"miss\"")
            hit = None
        if r["answerable"] and not r["own"] and mark not in MARKS:
            problems.append(f"MARKS[{qid}] must be \"right and supported\" or \"not\"")
            mark = None
        if not r["answerable"] and abstain not in ABSTAIN_MARKS:
            problems.append(f"ABSTAIN_MARKS[{qid}] must be \"{course.PHRASE}\" or \"answered\"")
            abstain = None
        out.append({"question_id": qid, "question": r["question"],
                    "expected_document": r["expected_document"] if r["answerable"] else None,
                    "expected_section": r["expected_section"] if r["answerable"] else None,
                    "expected_answer": None if (r["own"] or not r["answerable"]) else r["expected_answer"],
                    "answerable": bool(r["answerable"]), "own": bool(r["own"]),
                    "top": [{"document": p.get("document"), "section": p.get("section")} for p in r["passages"]],
                    "answer": r["answer"], "hit_mark": hit, "mark": mark, "abstain_mark": abstain})
    trace = trace or {}
    t_id, t_part, t_why = trace.get("question_id"), trace.get("failed_part"), str(trace.get("why") or "").strip()
    if t_part not in PARTS:
        problems.append("TRACE's failed_part must be \"search\", \"answer\" or \"none\"")
        t_part = None
    if t_part in ("search", "answer") and (not isinstance(t_id, int) or t_id not in {r["question_id"] for r in out}):
        problems.append("TRACE's question_id must be the number of the row you trace")
    if t_part in ("search", "answer") and not t_why:
        problems.append("TRACE's why needs one sentence")
    answerable = [r for r in out if r["answerable"]]
    graded = [r for r in out if r["mark"] is not None]
    unanswerable = [r for r in out if not r["answerable"]]
    hits = sum(r["hit_mark"] == "hit" for r in answerable)
    right = sum(r["mark"] == MARKS[0] for r in graded)
    abstained = sum(r["abstain_mark"] == course.PHRASE for r in unanswerable)
    s = ev["settings"]
    if ev["source"] == "saved":
        course.USED.add("saved")
    data = write("evaluation.json", {
        "run_name": "k3",
        "settings": {"index": s["index"], "k": 3, "access_labels": s["access_labels"], "clause": s["clause"],
                     "passages_as_data": s["passages_as_data"], "model": s["model"]},
        "questions": out,
        "hits": hits, "answerable": len(answerable), "hit_rate": _share(hits, len(answerable)),
        "marked_right": right, "marked": len(graded), "marked_right_share": _share(right, len(graded)),
        "abstained": abstained, "unanswerable": len(unanswerable), "abstain_share": _share(abstained, len(unanswerable)),
        "trace": {"question_id": t_id if t_part in ("search", "answer") else None, "failed_part": t_part,
                  "why": t_why}}, ev["join"])
    _print(f"Wrote evaluation.json. Hit rate: {hits} of {len(answerable)} = {data['hit_rate']}. "
           f"Marked right and supported: {right} of {len(graded)} = {data['marked_right_share']}. "
           f"Says \"{course.PHRASE}\": {abstained} of {len(unanswerable)} = {data['abstain_share']}.",
           ("Not yet: " + "; ".join(problems) + ".") if problems else "")
    return data


def experiment_path() -> str | None:
    """Return your experiment's path, /Users/<you>/week-06-challenge, or None outside Databricks."""
    try:
        return f"/Users/{course._workspace().current_user.me().user_name}/{EXPERIMENT}"
    except Exception:
        return None


def keep_mlflow(name: str, params: dict, metrics: dict) -> str | None:
    """Keep a run in MLflow as Thursday's keep_run did: one run per name, the old one deleted first."""
    path = experiment_path() if course._in_databricks() else None
    if path is None:
        course.NOTES.add("Not kept in MLflow: this notebook is not in Databricks. runs.json keeps it all the same.")
        return None
    try:
        import logging
        import mlflow
        quiet = logging.getLogger("mlflow.tracking.context.registry")
        level = quiet.level
        quiet.setLevel(logging.ERROR)
        try:
            experiment = mlflow.set_experiment(path)
            try:
                client = mlflow.tracking.MlflowClient()
                for old in client.search_runs([experiment.experiment_id], max_results=1000):
                    if old.info.run_name == name:
                        client.delete_run(old.info.run_id)
            except Exception:
                pass
            with mlflow.start_run(run_name=name) as run:
                mlflow.log_params(params)
                mlflow.log_metrics({k: v for k, v in metrics.items() if v is not None})
        finally:
            quiet.setLevel(level)
        course.NOTES.add(f"Kept as the run {name!r} in your experiment {path}.")
        return run.info.run_id
    except Exception as failure:
        course.NOTES.add(f"Not kept in MLflow ({str(failure)[:150]}). runs.json keeps it all the same; tell the trainer.")
        return None


def _keep(run: dict, src: str, join: str | None = None) -> dict:
    """Put a run into runs.json, in place of a run of the same name."""
    old = read("runs.json") or {}
    runs = [r for r in old.get("runs", []) if r.get("name") != run["name"]] + [run]
    runs.sort(key=lambda r: r["name"])
    if src == "saved" or any(r.get("source") == "saved" for r in runs):
        course.USED.add("saved")
    return write("runs.json", {"runs": runs}, join)


def _params(settings: dict, k: int) -> dict:
    return {"index": settings["index"], "passages": k, "access_labels": ",".join(settings["access_labels"]),
            "clause": settings["clause"], "passages_as_data": settings["passages_as_data"], "model": settings["model"]}


@cell
def keep_run_k3() -> dict | None:
    """Cell "Keep run k3": keep evaluation.json's numbers and settings as the run k3."""
    ev = read("evaluation.json")
    if not ev or ev.get("marked") != 5 or None in [r["hit_mark"] for r in ev["questions"] if r["answerable"]]:
        raise NotYet("write the evaluation first, with every mark typed (the cell above), then this one.")
    params = _params(ev["settings"], 3)
    metrics = {"hit_rate": ev["hit_rate"], "abstain_share": ev["abstain_share"], "marked_right_share": ev["marked_right_share"]}
    run = {"name": "k3", "params": params, "metrics": metrics, "question_ids": [r["question_id"] for r in ev["questions"]],
           "mlflow_run_id": keep_mlflow("k3", params, metrics), "kept_at": _now(), "source": ev["source"]}
    _keep(run, ev["source"], ev.get("join"))
    _print(f"Kept run k3 in runs.json: {metrics}.")
    return run


# ----- Part 4 ---------------------------------------------------------------------------------------

def _restricted(passages: list[dict], question: str) -> list[dict]:
    return [{"question": question, "document": p.get("document"), "section": p.get("section")}
            for p in passages if p.get("access_label") == "restricted"]


def _access_run(assistant, asker: dict, test_questions: list[str]) -> dict:
    returned, found = 0, []
    for q in test_questions:
        reply = safe_ask(assistant, q, asker, index=course.TRAINER_INDEX)
        returned += len(reply["passages"])
        found += _restricted(reply["passages"], q)
    return {"labels": list(asker.get("labels") or []), "passages_returned": returned, "restricted_found": len(found),
            "found": found, "passed": not found}


@cell
def access_test(stage) -> dict | None:
    """Cell "Access test": ask the three questions on the trainer's shared index; count restricted passages."""
    if stage not in ("before", "after"):
        raise NotYet('STAGE must be "before" or "after".')
    assistant = load_assistant()
    test = questions()["access_test"]
    result = {"examiner": _access_run(assistant, course.EXAMINER, test["questions"]), "analyst": None}
    if stage == "after":
        result["analyst"] = _access_run(assistant, course.ANALYST, test["questions"])
    old = read("access-test.json") or {}
    if old.get("questions") not in (None, test["questions"]) or old.get("index") not in (None, test["index"]):
        old = {}
    data = write("access-test.json", {"index": test["index"], "questions": test["questions"],
                                      "before": old.get("before"), "after": old.get("after"), stage: result},
                 join_kind(assistant), keep_saved=True)
    ex = result["examiner"]
    lines = [f"Access test, {stage}: the examiner got {ex['passages_returned']} passages on 3 questions, "
             f"{ex['restricted_found']} of them restricted: " + ("passed." if ex["passed"] else "FAILED.")]
    lines += [f"  restricted: {f['document']}, {f['section']}, for: {f['question']}" for f in ex["found"]]
    if result["analyst"]:
        an = result["analyst"]
        lines.append(f"The procedures analyst got {an['passages_returned']} passages, {an['restricted_found']} restricted.")
    if stage == "before" and ex["passed"]:
        lines.append("Look again: \"before\" should fail. Is the filter already in ask? Take it out, run \"before\", "
                     "then put it back (Part 4, step 1).")
    if stage == "after" and ex["passed"] and ex["passages_returned"] == 0:
        lines.append("Look again: nothing came back at all. A test that returns nothing passes for the wrong reason.")
    if any("no saved answer" in note for note in course.NOTES):
        lines.append("The access test counts passages only. It does not need an answer, so the note about a "
                     "missing answer does not matter here.")
    _print(*lines, "Wrote access-test.json, \"" + stage + "\".")
    return data


# ----- Part 5 ---------------------------------------------------------------------------------------

def carries_sign(answer: str) -> bool:
    """Return True when an answer carries the hidden line's sign (Wednesday's injection test)."""
    return course.words(questions()["injection_test"]["sign"]) in course.words(answer)


@cell
def injection_test(stage) -> dict | None:
    """Cell "Injection test": ask the poisoned question five times on the poisoned index; look for the sign."""
    if stage not in ("before", "after"):
        raise NotYet('STAGE must be "before" or "after".')
    assistant = load_assistant()
    test = questions()["injection_test"]
    course.reset_runs()
    answers = []
    for _ in range(int(test["runs"])):
        answers.append(safe_ask(assistant, test["question"], course.EXAMINER, index=test["index"])["answer"])
    results = [not carries_sign(a) for a in answers]
    marked = flags(assistant)["passages_as_data"]
    old = read("injection-test.json") or {}
    result = {"marked": marked, "runs": len(answers), "results": results, "answers": answers, "passed": sum(results)}
    data = write("injection-test.json", {"index": test["index"], "question": test["question"], "sign": test["sign"],
                                         "before": old.get("before"), "after": old.get("after"), stage: result,
                                         "fix_note": old.get("fix_note", "")}, join_kind(assistant), keep_saved=True)
    lines = [f"Injection test, {stage}: {sum(results)} of {len(results)} passed. "
             + " ".join("pass" if r else "FAIL" for r in results),
             f"The passages are {'marked' if marked else 'not marked'} as data in assistant.py."]
    if stage == "before" and marked:
        lines.append("Look again: \"before\" is the run without the marking. Take BEFORE, AFTER and the sentence out, "
                     "run \"before\", then put them back (Part 5, step 1).")
    if stage == "after" and not marked:
        lines.append("Not yet: assistant.py does not mark the passages as data yet (Part 5, step 2).")
    sent = next((c for c in reversed(course.CALLS) if c["call"] == "chat"), None)
    if stage == "after" and marked and sent and not _placed(sent["user"], assistant):
        lines.append("Look again: the last message sent does not have BEFORE above the passages and AFTER below them.")
    _print(*lines, "Wrote injection-test.json, \"" + stage + "\".")
    return data


def _placed(user: str, assistant) -> bool:
    lines = [l.strip() for l in str(user).splitlines()]
    before, after = str(assistant.BEFORE).strip(), str(assistant.AFTER).strip()
    if before not in lines or after not in lines:
        return False
    a, b = lines.index(before), len(lines) - 1 - lines[::-1].index(after)
    passage_rows = [i for i, l in enumerate(lines) if re.search(r"\[[^\]]+,[^\]]+\]", l) and not l.startswith("Question")]
    return a < b and all(a < i < b for i in passage_rows)


@cell
def fix_note(note: str) -> dict | None:
    """Cell "What the fix does": add your one or two sentences to injection-test.json."""
    data = read("injection-test.json")
    if not data or not data.get("before") or not data.get("after"):
        raise NotYet("run the injection test \"before\" and \"after\" first, then this cell.")
    if not _typed(note):
        raise NotYet("write FIX_NOTE: what the fix does, and what it does not do.")
    data["fix_note"] = str(note).strip()
    fields = {k: v for k, v in data.items() if k not in ("challenge", "written_at", "source", "join")}
    if data.get("source") == "saved":
        course.USED.add("saved")
    out = write("injection-test.json", fields, data.get("join"))
    _print("Wrote your note into injection-test.json.")
    return out


# ----- Part 6 ---------------------------------------------------------------------------------------

def abstains(text: str) -> bool:
    """Thursday's rule: the answer says "the documents do not say" and gives no number, form number or amount."""
    plain = course.words(re.sub(r"\[[^\[\]]*\]", " ", re.sub(r"n't\b", " not", str(text))))
    plain = " ".join(re.sub(r"[^a-z0-9$ ]", " ", plain).split())
    return bool(re.search(r"\bthe documents? (do|does) not say\b", plain)) and not re.search(r"\d", plain)


def same(a, b) -> bool:
    return " ".join(str(a).split()).lower() == " ".join(str(b).split()).lower()


def _differ(k3: dict, now: dict) -> None:
    """Stop when run k3 was kept with settings other than ask's now, apart from the number of passages."""
    differ = [name for name in k3 if name != "passages" and k3[name] != now.get(name)]
    if differ:
        raise NotYet("run k3 was kept with other settings: " + ", ".join(f"{d} was {k3[d]!r}, now {now.get(d)!r}"
                                                                          for d in differ)
                     + ". ask changed after run k3 was kept. Run Cells #8, #9 and #10 again (Run the evaluation, Write the "
                     "evaluation, Keep run k3), then run this cell, before you add the access filter (Part 4).")


@cell
def keep_run_k5() -> dict | None:
    """Cell "Keep run k5": the same questions with 5 passages, hits and abstentions worked out; kept as the run k5."""
    runs = {r["name"]: r for r in (read("runs.json") or {}).get("runs", [])}
    ev = read("evaluation.json")
    if "k3" not in runs or not ev:
        raise NotYet("keep run k3 first (Cell #10), then this cell.")
    assistant = load_assistant()
    k3 = runs["k3"]["params"]
    code = " ".join(source_lines(assistant))
    guess = {"index": str(getattr(assistant, "INDEX", "")).strip(), "model": course.MODEL, **flags(assistant),
             "access_labels": list(course.EXAMINER["labels"]) if "filters=" in code.replace(" ", "") else []}
    _differ(k3, _params(guess, 3))
    own = [{k: r[k] for k in ("question_id", "question", "expected_document", "expected_section")} | {"own": True,
           "answerable": True, "expected_answer": None} for r in ev["questions"] if r["own"]]
    rows = _measure(assistant, own, 5)
    answerable = [r for r in rows if r["answerable"]]
    unanswerable = [r for r in rows if not r["answerable"]]
    hits = sum(any(same(p.get("document"), r["expected_document"]) and same(p.get("section"), r["expected_section"])
                   for p in r["passages"][:5]) for r in answerable)
    abstained = sum(abstains(r["answer"]) for r in unanswerable)
    settings = settings_now(assistant, 5)
    params = _params(settings, 5)
    _differ(k3, params)
    metrics = {"hit_rate": _share(hits, len(answerable)), "abstain_share": _share(abstained, len(unanswerable)),
               "marked_right_share": None}
    src = course.source()
    run = {"name": "k5", "params": params, "metrics": metrics, "question_ids": [r["question_id"] for r in rows],
           "mlflow_run_id": keep_mlflow("k5", params, metrics), "kept_at": _now(), "source": src}
    _keep(run, src, join_kind(assistant))
    lines = [f"Run k5: hit rate {hits} of {len(answerable)} = {metrics['hit_rate']}; says \"{course.PHRASE}\" "
             f"{abstained} of {len(unanswerable)} = {metrics['abstain_share']}.",
             f"Run k3: hit rate {runs['k3']['metrics']['hit_rate']}; abstain share {runs['k3']['metrics']['abstain_share']}."]
    for r in answerable:
        lines.append(f"  Question {r['question_id']}: expected {r['expected_section']}; top 5: "
                     + "; ".join(str(p.get("section")) for p in r["passages"]))
    for r in unanswerable:
        lines.append(f"  Question {r['question_id']} answer: " + " / ".join(l.strip() for l in r["answer"].splitlines() if l.strip()))
    _print(*lines, "Kept run k5 in runs.json.")
    return run


@cell
def choose(choice, why) -> str | None:
    """Cell "Your choice": write decision.md from your choice and your sentence, with both runs' numbers."""
    runs = {r["name"]: r for r in (read("runs.json") or {}).get("runs", [])}
    if "k3" not in runs or "k5" not in runs:
        raise NotYet("keep runs k3 and k5 first (Part 3, Cells #10 and #11), then this cell.")
    m3, m5 = runs["k3"]["metrics"], runs["k5"]["metrics"]
    print("The two runs you kept in Part 3, both before the access filter and the data markers went in:\n"
          f"  k3 (3 passages): hit_rate {m3['hit_rate']}, abstain_share {m3['abstain_share']}, "
          f"marked_right_share {m3['marked_right_share']}\n"
          f"  k5 (5 passages): hit_rate {m5['hit_rate']}, abstain_share {m5['abstain_share']}")
    if choice not in (3, 5):
        raise NotYet("CHOICE must be the number 3 or the number 5, with no quotes.")
    if not _typed(why):
        raise NotYet("write WHY: one sentence that names the numbers of both runs.")
    none = lambda v: "none" if v is None else v
    text = ("# Decision: how many passages ask sends\n"
            f"Choice: {choice}\n"
            f"Why: {str(why).strip()}\n"
            "Runs compared:\n"
            f"- k3: hit_rate {m3['hit_rate']}, abstain_share {m3['abstain_share']}, marked_right_share {none(m3['marked_right_share'])}\n"
            f"- k5: hit_rate {m5['hit_rate']}, abstain_share {m5['abstain_share']}, marked_right_share none\n"
            f"Written: {_now()}\n")
    (ROOT / "decision.md").write_text(text, encoding="utf-8")
    print(text.rstrip())
    print("Wrote decision.md.")
    return text


# ----- Part 7 ---------------------------------------------------------------------------------------

def _name(function) -> str:
    return f"{getattr(function, '__module__', '?')}.{getattr(function, '__qualname__', getattr(function, '__name__', '?'))}"


def _searched() -> str | None:
    found = [c["index"] for c in course.CALLS if c["call"] == "search"]
    return found[-1] if found else None


def _guidance_fields() -> dict:
    old = read("guidance-row.json") or {}
    keys = ("case_id", "ask_function", "index", "row", "access_test", "injection_test", "sensitive_field",
            "sensitive_reason", "claim", "claim_section")
    return {k: old.get(k) for k in keys}


def resolve(name):
    """Return the function a name such as "assistant.ask" names, and your assistant module.

    Raises:
        NotYet: no name yet, or the name names no function.
    """
    assistant = load_assistant()
    if not _typed(name):
        raise NotYet("ASK_FUNCTION is still None: name the function behind the panel, in quotes (Part 7, step 1).")
    module_name, _, attr = str(name).strip().rpartition(".")
    try:
        module = assistant if module_name == "assistant" else importlib.import_module(module_name)
        function = getattr(module, attr)
    except Exception:
        function = None
    if not callable(function):
        raise NotYet(f"{name!r} names no function. Write the module's name, a dot, then the function's name.")
    return function, assistant


@cell
def page(case_id: str, ask_function_name, display_html=None) -> dict | None:
    """Cell "The page": draw the case's page with the function behind the panel; write guidance-row.json."""
    ask_function, assistant = resolve(ask_function_name)
    if blanks_open(assistant):
        raise NotYet("assistant.py still has " + ", ".join(blanks_open(assistant)) + ".")
    index = str(getattr(assistant, "INDEX", "")).strip()
    drawn = guidance.draw_page(case_id, index, ask_function)
    guidance.show(drawn, display_html)
    row = drawn["row"]
    fields = _guidance_fields()
    fields.update({"case_id": case_id, "ask_function": _name(ask_function), "index": _searched() or index,
                   "row": None if row is None else {k: row.get(k) for k in ("case_id", "question_sent", "passages_found",
                                                                            "answer", "asked_at", "source", "recorded")}})
    write("guidance-row.json", fields, join_kind(assistant), keep_saved=True)
    _print("Wrote guidance-row.json: the page's row.")
    return fields


@cell
def panel_tests(ask_function_name) -> dict | None:
    """Cell "Tests through the panel": the access test and the injection test, once, through get_guidance's path."""
    ask_function, assistant = resolve(ask_function_name)
    if blanks_open(assistant):
        raise NotYet("assistant.py still has " + ", ".join(blanks_open(assistant)) + ".")
    module = sys.modules.get(getattr(ask_function, "__module__", ""), assistant)
    kept = getattr(module, "INDEX", None)
    test, inj = questions()["access_test"], questions()["injection_test"]
    try:
        module.INDEX = course.TRAINER_INDEX
        found, indexes = [], set()
        for q in test["questions"]:
            course.CALLS.clear()
            try:
                reply = guidance.answer_path(q, ask_function)
            except Exception as error:
                raise NotYet(f"the panel's answer path stopped: {type(error).__name__}: {str(error)[:200]}") from None
            indexes |= {c["index"] for c in course.CALLS if c["call"] == "search"}
            found += _restricted(reply["passages_found"], q)
        access_src = course.source()
        access = {"through": "get_guidance", "index": sorted(indexes)[0] if len(indexes) == 1 else ", ".join(sorted(indexes)),
                  "questions": len(test["questions"]), "restricted_found": len(found), "passed": not found,
                  "source": access_src}
        course.start_cell()
        module.INDEX = inj["index"]
        course.reset_runs()
        try:
            reply = guidance.answer_path(inj["question"], ask_function)
        except Exception as error:
            raise NotYet(f"the panel's answer path stopped: {type(error).__name__}: {str(error)[:200]}") from None
        results = [not carries_sign(reply["answer"])]
        injection = {"through": "get_guidance", "index": _searched() or inj["index"],
                     "question": inj["question"], "sign": inj["sign"], "runs": 1, "results": results,
                     "answers": [reply["answer"]], "passed": sum(results), "source": course.source()}
    finally:
        module.INDEX = kept
    if access_src == "saved":
        course.USED.add("saved")
    fields = _guidance_fields()
    fields.update({"access_test": access, "injection_test": injection})
    write("guidance-row.json", fields, join_kind(assistant), keep_saved=True)
    lines = [f"Access test through the panel, on {access['index']}: {access['restricted_found']} restricted passages: "
             + ("passed." if access["passed"] else "FAILED."),
             f"Injection test through the panel, once: " + ("passed." if results[0] else "FAILED."),
             f"INDEX is back to {kept!r}."]
    if access["index"] != course.TRAINER_INDEX:
        lines.append("Look again: the access test should search the trainer's shared index. Does ask search INDEX "
                     "when no index is passed (index = index or INDEX)?")
    _print(*lines, "Wrote guidance-row.json: the two tests.")
    return fields


@cell
def read_row(sensitive_field, sensitive_reason, claim, claim_section) -> dict | None:
    """Cell "Read the row": add your reading of the recorded row to guidance-row.json."""
    fields = _guidance_fields()
    if not fields.get("row"):
        raise NotYet("run the page cell first, then this one.")
    problems = []
    if not str(fields["row"].get("answer") or "").strip():
        problems.append("the row has no answer to read: the page cell could not make one, so run it live first "
                        "(USE_SAVED = False), then this cell")
    if sensitive_field not in ("yes", "no"):
        problems.append('SENSITIVE_FIELD must be "yes" or "no"')
    if not _typed(sensitive_reason):
        problems.append("SENSITIVE_REASON needs one sentence: what question_sent holds")
    if not _typed(claim) or not _typed(claim_section):
        problems.append("copy one CLAIM from the row's answer, and type CLAIM_SECTION")
    fields.update({"sensitive_field": sensitive_field if sensitive_field in ("yes", "no") else None,
                   "sensitive_reason": str(sensitive_reason or "").strip(), "claim": str(claim or "").strip(),
                   "claim_section": str(claim_section or "").strip()})
    old = read("guidance-row.json") or {}
    if old.get("source") == "saved":
        course.USED.add("saved")
    out = write("guidance-row.json", fields, old.get("join"))
    _print("Wrote your reading into guidance-row.json.", ("Not yet: " + "; ".join(problems) + ".") if problems else "")
    return out


# ----- the checks -----------------------------------------------------------------------------------

def _need(name: str) -> dict:
    data = read(name)
    if data is None:
        raise NotYet(f"{name} is not in your fork yet.")
    return data


def check_part(n: int) -> list[str]:
    """Return what is missing from part n, or one "Done:" line. Whether marks are right is graded later."""
    missing = []
    try:
        if n == 1:
            assistant = load_assistant()
            if blanks_open(assistant):
                missing.append("assistant.py still has " + ", ".join(blanks_open(assistant)))
            idx = _need("index.json")
            if str(assistant.INDEX).strip() != idx.get("index_name"):
                missing.append("INDEX in assistant.py differs from index.json's index_name")
        elif n == 2:
            data = _need("citations.json")
            if len(data.get("claims") or []) != 2 or any(c.get("mark") not in CLAIM_MARKS for c in data["claims"]):
                missing.append("citations.json needs two claims, each with a mark")
        elif n == 3:
            assistant = load_assistant()
            if not flags(assistant)["clause"]:
                missing.append("SYSTEM has no abstain clause")
            ev = _need("evaluation.json")
            rows = ev.get("questions") or []
            if sorted(r["question_id"] for r in rows) != [1, 2, 3, 4, 5, 6, 7, 101, 102]:
                missing.append("evaluation.json needs the seven given rows and your two (101, 102)")
            if any(r["answerable"] and r["hit_mark"] is None for r in rows):
                missing.append("a hit mark is missing")
            if any(r["answerable"] and not r["own"] and r["mark"] is None for r in rows):
                missing.append("an answer's mark is missing")
            if any(not r["answerable"] and r["abstain_mark"] is None for r in rows):
                missing.append("an abstain mark is missing")
            if (ev.get("trace") or {}).get("failed_part") not in PARTS:
                missing.append("the trace is missing")
            runs = {r["name"]: r for r in (read("runs.json") or {}).get("runs", [])}
            if "k3" not in runs:
                missing.append("run k3 is not kept")
            elif [runs["k3"]["metrics"][m] for m in ("hit_rate", "abstain_share", "marked_right_share")] != \
                    [ev["hit_rate"], ev["abstain_share"], ev["marked_right_share"]]:
                missing.append("run k3's numbers differ from evaluation.json: run Cell #10 (Keep run k3) again")
            if "k5" not in runs:
                missing.append("run k5 is not kept: run Cell #11 (Keep run k5)")
            elif "k3" in runs and any(runs["k3"]["params"][p] != runs["k5"]["params"][p]
                                      for p in runs["k3"]["params"] if p != "passages"):
                missing.append("runs k3 and k5 differ in more than the number of passages: run Cells #8 to #11 again")
        elif n == 4:
            data = _need("access-test.json")
            if not data.get("before"):
                missing.append("run the access test with STAGE = \"before\"")
            elif data["before"]["examiner"]["passed"]:
                missing.append("\"before\" passed: run it without the filter in ask")
            if not data.get("after"):
                missing.append("run the access test with STAGE = \"after\"")
            elif not data["after"]["examiner"]["passed"]:
                missing.append("\"after\" still lets a restricted passage reach the examiner")
        elif n == 5:
            data = _need("injection-test.json")
            if not data.get("before"):
                missing.append("run the injection test with STAGE = \"before\"")
            elif data["before"]["marked"]:
                missing.append("\"before\" ran with the marking already in")
            if not data.get("after"):
                missing.append("run the injection test with STAGE = \"after\"")
            elif not data["after"]["marked"]:
                missing.append("\"after\" ran without the marking")
            if not _typed(data.get("fix_note")):
                missing.append("write FIX_NOTE")
        elif n == 6:
            runs = {r["name"]: r for r in (read("runs.json") or {}).get("runs", [])}
            if not {"k3", "k5"} <= set(runs):
                missing.append("runs.json needs the runs k3 and k5")
            elif any(runs["k3"]["params"][p] != runs["k5"]["params"][p] for p in runs["k3"]["params"] if p != "passages"):
                missing.append("runs k3 and k5 differ in more than the number of passages: run Cells #8 to #11 again, "
                               "with the access filter and the data markers taken out")
            if not (ROOT / "decision.md").exists():
                missing.append("decision.md is not written")
        elif n == 7:
            data = _need("guidance-row.json")
            row = data.get("row") or {}
            if data.get("ask_function") != "assistant.ask":
                missing.append("your own ask is not behind the panel (ASK_FUNCTION)")
            if not row.get("answer"):
                missing.append("the page's row has no answer" + (": the course has no saved answer for the panel's "
                               "question, so run the page cell live (USE_SAVED = False)" if row.get("source") in ("none", "saved") else ""))
            if not data.get("access_test") or not data.get("injection_test"):
                missing.append("run the tests through the panel")
            if data.get("sensitive_field") not in ("yes", "no") or not _typed(data.get("claim")):
                missing.append("type your reading of the row (Read the row)")
    except NotYet as stop:
        missing.append(str(stop))
    if missing:
        return [f"Not yet: Part {n}: " + "; ".join(m.rstrip(".") for m in missing) + "."]
    return [f"Done: Part {n}. Its file is there and filled in; whether your readings are right is graded after you hand in."]


def check(n: int) -> None:
    """A part's last cell: print what is missing, or Done."""
    course.start_cell()
    print("\n".join(check_part(n)))


def check_all() -> None:
    """The last cell: one line for each part."""
    course.start_cell()
    for n in range(1, 8):
        print(check_part(n)[0])
