"""Given code for Part 7: the case page, get_guidance, the guidance panel and the guidance record (Wednesday's).

You do not need to read this file. It is Wednesday exercise 3's guidance.py, with three changes: the
search and the model call come from course.py, the function behind the panel is the one the page cell
names (none until you put yours there), and when no answer can be had the panel says so and shows no
stand-in answer.

- draw_page() draws one case's page: its score from the class's endpoint, trainer-case-selection, its
  explanation (the three features that moved the score most), and the guidance panel beside them.
- get_guidance() builds the question sent from the case's form type and the three features its
  explanation names, calls ask(question, asker) for the asker the course gives, the examiner, and adds
  the answer's row to the guidance record, course.procedures.guidance_record.
- answer_path() is get_guidance's answer path without the row: the tests through the panel use it.

In a Databricks notebook every call runs as you, through the workspace's own client, and the row is
added with the notebook's Spark session. Outside Databricks (the optional Workstation way) the calls use
the environment variables DATABRICKS_HOST, DATABRICKS_TOKEN and DATABRICKS_HTTP_PATH, as on Wednesday.
"""
from __future__ import annotations

import datetime
import html
import json
import os
import pathlib
import re
from typing import Any, Callable

from given import course
from given.course import claims

HERE = pathlib.Path(__file__).resolve().parent
RECORD = "course.procedures.guidance_record"  # the guidance record, one row per answer shown
SCORE_ENDPOINT = "trainer-case-selection"  # the class's endpoint, which serves week 5's model
NO_SCORE = "no score now"
NO_ANSWER = "the documents do not say"
EMPTY_ANSWER = "The model gave an empty answer. Run the page cell again."
PASSAGE_COLUMNS = ["document", "section", "text", "access_label"]  # what the record keeps of a passage
# The asker the course gives: the examiner, whose group may read the public documents only.
ASKER = dict(course.EXAMINER)

# The model's input fields, in order, as week 5's get_score sends them.
SCORE_COLUMNS = [
    "filing_status", "wages_amt", "taxable_interest_amt", "other_income_amt", "total_income", "agi_amt",
    "deduction_amt", "deduction_missing", "total_tax_amt", "withholding_amt", "tax_to_agi", "deduction_to_agi",
]
# A plain name for each input field, as week 5's explanation shows it.
PLAIN_NAMES = {
    "filing_status": "Filing status",
    "wages_amt": "Wages (line 1a)",
    "taxable_interest_amt": "Taxable interest (line 2b)",
    "other_income_amt": "Other income (line 8)",
    "total_income": "Total income (line 9)",
    "agi_amt": "Adjusted gross income (line 11a)",
    "deduction_amt": "Deduction (line 12e)",
    "total_tax_amt": "Total tax (line 24)",
    "withholding_amt": "Tax withheld (line 25)",
    "tax_to_agi": "Tax as a share of adjusted gross income",
    "deduction_to_agi": "Deduction as a share of adjusted gross income",
    "deduction_missing": "Deduction line left empty",
}


def _call(method: str, path: str, body: dict) -> dict:
    """Send one request to the workspace's REST API and return its JSON reply (Wednesday's).

    In Databricks the workspace's own client sends it, signed as you. Elsewhere it is sent to
    DATABRICKS_HOST with the token in DATABRICKS_TOKEN.
    """
    if "DATABRICKS_RUNTIME_VERSION" in os.environ:
        return course._workspace().api_client.do(method, path, body=body)
    host = os.environ.get("DATABRICKS_HOST", "").rstrip("/")
    token = os.environ.get("DATABRICKS_TOKEN", "")
    if not host or not token:
        raise RuntimeError("DATABRICKS_HOST or DATABRICKS_TOKEN is not set in the terminal that started this")
    import requests
    reply = requests.request(method, host + path, json=body, timeout=60,
                             headers={"Authorization": f"Bearer {token}"})
    if reply.status_code != 200:
        raise RuntimeError(f"the workspace answered {reply.status_code}: {reply.text[:200]}")
    return reply.json()


def load_cases(path: pathlib.Path = HERE / "data" / "cases.json") -> list[dict[str, Any]]:
    """Return the course's made-up cases, from data/cases.json beside this file."""
    return json.loads(path.read_text(encoding="utf-8"))


def find_case(case_id: str, cases: list[dict[str, Any]] | None = None) -> dict[str, Any] | None:
    """Return the case with this case number, or None when no case has it."""
    for case in cases if cases is not None else load_cases():
        if case["case_id"] == str(case_id).strip():
            return case
    return None


def top_features(case_id: str, count: int = 3, path: pathlib.Path = HERE / "data" / "pushes.json") -> list[dict[str, str]]:
    """Return the explanation: the features that moved this case's score most, the largest push first."""
    pushes = json.loads(path.read_text(encoding="utf-8"))["cases"].get(case_id, {})
    largest = sorted(pushes.items(), key=lambda item: abs(item[1]), reverse=True)[:count]
    return [{"feature": PLAIN_NAMES[name], "direction": "up" if push > 0 else "down"} for name, push in largest]


def get_score(case: dict[str, Any]) -> Any:
    """Return the class's endpoint's score for a case, as week 5's get_score does, or "no score now"."""
    if course.USE_SAVED:
        return NO_SCORE
    body = {"dataframe_split": {"columns": SCORE_COLUMNS,
                                "data": [[case["features"][name] for name in SCORE_COLUMNS]]}}
    try:
        return _call("POST", f"/serving-endpoints/{SCORE_ENDPOINT}/invocations", body)["predictions"][0]
    except Exception:  # no permission, an endpoint asleep, or no workspace
        return NO_SCORE


def score_words(score: Any) -> str:
    """Return the score as the page shows it: the class's model answers yes or no for a case."""
    meaning = {"yes": "yes (it would select this return)", "no": "no (it would not select this return)"}
    return meaning.get(str(score).strip().lower(), str(score))


def _short_name(feature: str) -> str:
    """Return a feature's plain name without its form line, such as "Other income"."""
    return re.sub(r"\s*\(line [^)]*\)", "", feature).strip()


def question_for(case: dict[str, Any], features: list[dict[str, str]]) -> str:
    """Build the question sent: the case's form type and the three features its explanation names.

    No header field (the taxpayer's name, identification number or address) and no amount goes in:
    only the fields this use needs.
    """
    names = [_short_name(f["feature"]) for f in features]
    listed = ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else "".join(names)
    return (f"A {case.get('form_type', 'Form 1040')} return was selected for examination. The features that "
            f"moved its score most are {listed}. What do the procedure documents say about how the "
            f"examination works and which records the taxpayer may be asked for?")


def _now() -> str:
    """Return the time now in UTC, to the second, as the record's asked_at holds it."""
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


INSERT = (f"INSERT INTO {RECORD} (case_id, question_sent, passages_found, answer, asked_at) "
          "VALUES (:case_id, :question_sent, :passages_found, :answer, to_timestamp(:asked_at))")


def add_row(row: dict) -> None:
    """Add one row to the guidance record: the case, the question sent, the passages found, the answer, when.

    In Databricks the notebook's Spark session adds it, as you. Elsewhere the SQL warehouse named by
    DATABRICKS_HTTP_PATH adds it.
    """
    values = {"case_id": row["case_id"], "question_sent": row["question_sent"],
              "passages_found": json.dumps(row["passages_found"], ensure_ascii=False),
              "answer": row["answer"], "asked_at": row["asked_at"]}
    if "DATABRICKS_RUNTIME_VERSION" in os.environ:
        from databricks.sdk.runtime import spark
        spark.sql(INSERT, args=values)
        return
    http_path = os.environ.get("DATABRICKS_HTTP_PATH", "").strip()
    if not http_path:
        raise RuntimeError("DATABRICKS_HTTP_PATH is not set in the terminal that started this")
    body = {"warehouse_id": http_path.rstrip("/").split("/")[-1], "statement": INSERT, "wait_timeout": "30s",
            "parameters": [{"name": name, "value": value, "type": "STRING"} for name, value in values.items()]}
    reply = _call("POST", "/api/2.0/sql/statements", body)
    state = (reply.get("status") or {}).get("state")
    if state != "SUCCEEDED":
        raise RuntimeError(f"the SQL warehouse did not add the row: {state} {reply.get('status')}")


def answer_path(question: str, ask_function: Callable) -> dict:
    """get_guidance's answer path, without the row: ask(question, asker) for the examiner.

    Returns:
        {"answer": the answer as text, "passages_found": the passages, each with document, section, text
         and access_label}.
    """
    reply = ask_function(question, ASKER)
    passages = [{k: str(p.get(k, "")) for k in PASSAGE_COLUMNS} for p in reply["passages"]]
    return {"answer": str(reply["answer"]).strip(), "passages_found": passages}


def get_guidance(case: dict[str, Any], features: list[dict[str, str]], ask_function: Callable) -> dict:
    """Return the guidance for a case and add its row to the guidance record.

    Builds the question sent, calls ask(question, asker) for the asker the course gives, and adds one
    row to the record. When the answer comes back empty, or the search or the model cannot be reached
    and the course has no saved answer, it adds no row and its note says why.

    Returns:
        The row: case_id, question_sent, passages_found, answer and asked_at, with "source" ("model",
        "saved" or "none"), "recorded" (True once the row is in the record) and "note".
    """
    question = question_for(case, features)
    try:
        found = answer_path(question, ask_function)
    except Exception as failure:  # the index or the model cannot be reached, and nothing is saved
        return {"case_id": case["case_id"], "question_sent": question, "passages_found": [], "answer": "",
                "asked_at": "", "source": "none", "recorded": False,
                "note": (f"No guidance: {str(failure)[:200]} The course has no saved answer for the panel's question, "
                         "so the panel stays empty and no row is added. Run the page cell with USE_SAVED = False in "
                         "Databricks.")}
    saved = course.source() == "saved"
    row = {"case_id": case["case_id"], "question_sent": question, "passages_found": found["passages_found"],
           "answer": found["answer"], "asked_at": "" if saved else _now(), "source": "saved" if saved else "model",
           "recorded": False}
    if not row["answer"]:
        row["note"] = ("The course has no saved answer for the panel's question: no row was added. Run the page cell "
                       "with USE_SAVED = False in Databricks." if saved else EMPTY_ANSWER)
        return row
    if saved:
        row["note"] = "The course's saved copy is in use: no row was added to the record."
        return row
    try:
        add_row(row)
        row["recorded"] = True
        row["note"] = f"One row added to {RECORD} for {case['case_id']}, asked_at {row['asked_at']} (UTC)."
    except Exception as failure:  # no permission to add rows, or no SQL warehouse set
        row["note"] = f"No row was added to {RECORD} ({str(failure)[:200]}). Tell the trainer."
    return row


def panel_html(row: dict | None, off_reason: str = "") -> str:
    """Return the guidance panel's markup: each claim with its document and section, or why it is empty."""
    parts = ['<section style="border:1px solid #888;padding:0.6rem 1rem;min-width:22rem;max-width:34rem">',
             "<h2 style=\"margin-top:0\">Guidance</h2>"]
    if row is None or not row.get("answer"):
        reason = off_reason or (row or {}).get("note") or "No guidance yet."
        parts.append(f"<p style=\"color:#666\">{html.escape(reason)}</p>")
    elif NO_ANSWER in row["answer"].lower() and len(claims(row["answer"])) <= 1:
        parts.append(f"<p>{html.escape(NO_ANSWER.capitalize())}.</p>")
    else:
        parts.append("<p style=\"color:#666\">Advice from the procedure documents. Check each claim in its "
                     "source; the examiner decides.</p><ul>")
        for claim in claims(row["answer"]):
            source = f"{claim['document']}, {claim['section']}" if claim["section"] else "no source named"
            parts.append(f"<li>{html.escape(claim['text'])}<br><small>Source: {html.escape(source)}</small></li>")
        parts.append("</ul>")
    parts.append("</section>")
    return "".join(parts)


def page_html(case: dict[str, Any], score: Any, features: list[dict[str, str]], panel: str) -> str:
    """Return one case's page: its score and explanation on the left, the guidance panel beside them."""
    pushes = "".join(f"<li>{html.escape(f['feature'])}: pushed the score {f['direction']}</li>" for f in features)
    left = (f"<div><h1>{html.escape(case['case_id'])}</h1><p style=\"color:#666\">Simulated data for training. "
            f"Every case is fictional.</p><p><b>Form type:</b> {html.escape(str(case.get('form_type', '')))}</p>"
            f"<p><b>Selection model's answer:</b> {html.escape(score_words(score))}</p>"
            f"<h3>Why this score</h3><ul>{pushes}</ul></div>")
    return f"<div style=\"display:flex;gap:2rem;font-family:sans-serif\">{left}{panel}</div>"


def draw_page(case_id: str, index: str | None, ask_function: Callable | None) -> dict:
    """Draw one case's page and return what it drew.

    Args:
        case_id: the case number, such as "CS-2026-0005".
        index: the index's name, INDEX in assistant.py: the panel stays off without one.
        ask_function: the function behind the panel.

    Returns:
        {"html": the page's markup, "text": the page as plain lines, "row": the guidance row or None,
         "notes": what the page says about where its values came from}.
    """
    case = find_case(case_id)
    if case is None:
        raise ValueError(f"No case has the number {case_id}. Case numbers look like CS-2026-0005.")
    features = top_features(case["case_id"])
    notes, row, off = [], None, ""
    score = get_score(case)
    if score == NO_SCORE:
        notes.append("No score from the class's endpoint" + (" (saved mode: it was not called)." if course.USE_SAVED
                                                               else ". If it is waking up, run the cell again in a minute."))
    if not callable(ask_function):
        off = "The panel is off: no function behind it yet (ASK_FUNCTION in the page cell)."
    elif not str(index or "").strip():
        off = "The panel is off: no index's name yet (INDEX in assistant.py)."
    else:
        row = get_guidance(case, features, ask_function)
        notes.append(row.pop("note", ""))
        if not row.get("answer"):
            off = notes[-1]
    page = page_html(case, score, features, panel_html(row, off))
    text = [f"{case['case_id']}  Selection model's answer: {score_words(score)}"] + [f"  {f['feature']}: pushed the score {f['direction']}"
                                                              for f in features]
    if row and row.get("answer"):
        text += ["Guidance:"] + [f"  - {c['text']} [{c['document']}, {c['section']}]" for c in claims(row["answer"])]
    else:
        text.append("Guidance: " + (off or "none"))
    return {"html": page, "text": "\n".join(text), "row": row, "notes": [n for n in notes if n]}


def show(page: dict, display_html: Callable | None = None) -> None:
    """Print the page's notes, then draw the page: in Databricks with displayHTML, elsewhere as text."""
    for note in page["notes"]:
        print(note)
    if display_html is not None:
        display_html(page["html"])
    print(page["text"])
