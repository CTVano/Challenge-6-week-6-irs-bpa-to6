"""Given code: the three working pieces your ask joins, and the fallback. You do not need to read this file.

- search() asks a vector index in Databricks AI Search for the top k passages of a question, nearest
  first, with Wednesday's access filter when you pass one. It is the search of Thursday's lab.
- chat() sends a system prompt and a message to the course's chat model, databricks-gpt-6-luna, and
  returns its answer. It is the model call of Wednesday's guidance.py.
- claims() splits an answer into its claims, one per line, each with the document and section it
  cites. It is Wednesday's.
- answer_from() is the fallback for Part 1: it builds the message and calls chat() for you.

When USE_SAVED is True (Cell #1), or when the index or the model cannot be reached, search() and chat()
read the course's saved copy (saved_answers.json beside this file) and say so. That copy holds only
what week 6's exercises saved. When it holds nothing for a call, search() stops with a message and
chat() returns an empty answer and says so: no answer is made up.
"""
from __future__ import annotations

import json
import os
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent
MODEL = "databricks-gpt-6-luna"  # the course's chat model
TRAINER_INDEX = "course.trainer.passages_index"  # the trainer's shared index: public and restricted passages
POISONED_INDEX = "course.procedures.poisoned_passages_index"  # the course's poisoned index (Wednesday)
COLUMNS = ["passage_id", "document", "section", "text", "access_label"]  # the columns of every passages table
PHRASE = "the documents do not say"  # the words the abstain clause asks for (Tuesday)

# The two askers the course gives (Wednesday). Each group may read the labels listed.
EXAMINER = {"name": "the examiner", "group": "examiners", "labels": ["public"]}
ANALYST = {"name": "the procedures analyst", "group": "procedures-staff", "labels": ["restricted", "public"]}

USE_SAVED = False  # Cell #1 sets it: True reads the saved copy without trying the index or the model
_CLIENT = None
_SAVED = None
NOTES: set[str] = set()  # lines to print once under the cell, such as that the saved copy is in use
USED: set[str] = set()  # "live" and "saved": where this cell's passages and answers came from
CALLS: list[dict] = []  # each search and chat call of this cell, in order: what the cells read back
_RUNS: dict[str, int] = {}  # which saved run comes next, for a question asked several times


# ----- where the notebook runs, and the saved copy -------------------------------------------------

def _in_databricks() -> bool:
    """Return True when this runs in a Databricks notebook, or with a workspace address set."""
    return "DATABRICKS_RUNTIME_VERSION" in os.environ or "DATABRICKS_HOST" in os.environ


def _workspace():
    """Return the workspace's client, made once. It signs each request as you."""
    global _CLIENT
    if _CLIENT is None:
        from databricks.sdk import WorkspaceClient
        _CLIENT = WorkspaceClient()
    return _CLIENT


def saved() -> dict:
    """Return saved_answers.json: the course's saved passages and answers, read once."""
    global _SAVED
    if _SAVED is None:
        _SAVED = json.loads((HERE / "saved_answers.json").read_text(encoding="utf-8"))
    return _SAVED


def key(question: str) -> str:
    """Return a question as the saved copy keys it: spaces and case evened out, no question mark."""
    return " ".join(str(question).split()).strip().rstrip("?").lower()


def start_cell() -> None:
    """Forget the last cell's notes, sources and calls. Each cell of the notebook calls it first."""
    NOTES.clear()
    USED.clear()
    CALLS.clear()


def reset_runs() -> None:
    """Start the saved runs again from the first, so a test run twice reads the same saved answers."""
    _RUNS.clear()


def notes() -> str:
    """Return, and forget, the lines remembered since the last cell."""
    out = "\n".join(sorted(NOTES))
    NOTES.clear()
    return out


def source() -> str:
    """Return "saved" when this cell read the saved copy, else "live"."""
    return "saved" if "saved" in USED or USE_SAVED else "live"


# ----- search ---------------------------------------------------------------------------------------

class NoSuchIndex(RuntimeError):
    """The workspace answered that no index has this name: a name to fix, not a service that is down."""


def no_such_index(failure: Exception) -> bool:
    """Return True when a failure says the index's name names nothing, not that a service is down."""
    said = (type(failure).__name__ + " " + str(failure)).lower()
    return any(sign in said for sign in ("does not exist", "resource_does_not_exist", "resourcedoesnotexist",
                                         "notfound", "not found"))


def _query(question: str, index: str, k: int, filters: dict | None) -> list[dict]:
    """Ask a vector index for the k passages nearest to a question, nearest first (Thursday's lab).

    The filter is Wednesday's: only passages whose access_label is in the list come back.
    """
    if not _in_databricks():
        raise RuntimeError("this notebook does not run in Databricks")
    arguments = {"index_name": index, "columns": COLUMNS, "query_text": question, "num_results": k}
    if filters:
        arguments["filters_json"] = json.dumps(filters)
    found = _workspace().vector_search_indexes.query_index(**arguments)
    names = [column.name for column in found.manifest.columns]
    rows = (found.result.data_array if found.result else None) or []
    return [{name: str(row[i]) for i, name in enumerate(names) if name in COLUMNS} for row in rows][:k]


def _saved_top(question: str, index: str, k: int, filters: dict | None) -> list[dict] | None:
    """Return the course's saved top k for a question, the access filter applied, or None if none is saved.

    The trainer's shared index holds the restricted passages, so the access test's questions read
    Wednesday's saved search there. A learner's own index holds only public passages.
    """
    book = saved()["rankings"]
    q = key(question)
    if index == POISONED_INDEX:
        ranked = book["poisoned"].get(q)
    elif q in book["access"]:
        ranked = book["access"][q]
        if index != TRAINER_INDEX:  # your own index holds no restricted passage
            ranked = [p for p in ranked if p.get("access_label") == "public"]
    else:
        ranked = book["course"].get(q)
    if ranked is None:
        return None
    labels = (filters or {}).get("access_label")
    if labels is not None:  # kept only when the label is exactly one of the labels, as the endpoint does
        ranked = [p for p in ranked if p.get("access_label") in labels]
    return [dict(p) for p in ranked[:k]]


def search(question: str, index: str, filters: dict | None = None, k: int = 3) -> list[dict]:
    """Return the top k passages for a question from an index, nearest first.

    Args:
        question: the question, in words. The index turns it into numbers with its own model.
        index: the index's three-part name, such as course.learner_07.passages_index.
        filters: the access filter, a dict: the column "access_label", then the list of labels the asker
            may read. Only passages whose label is in the list come back. None searches with no filter.
        k: how many passages to return.

    Returns:
        The passages, nearest first, each a dict with passage_id, document, section, text and access_label.

    Raises:
        RuntimeError: no index's name is given, or the index cannot be searched and the course has
            no saved passages for this question.
        NoSuchIndex: the workspace says no index has this name. No saved passages take its place.
    """
    if not str(index or "").strip():
        raise RuntimeError("No index's name: type INDEX in assistant.py (Part 1).")
    index = str(index).strip()
    if filters is not None and not isinstance(filters, dict):
        raise RuntimeError("search's third place is for the access filter (Part 4), so it took your value as a filter. "
                           "Write the number of passages by name: k=k. A filter is a dict: the column's name, then "
                           "the list of labels (Wednesday, exercise 1)")
    found, where = None, "live"
    if not USE_SAVED:
        try:
            found = _query(question, index, int(k), filters)
        except Exception as failure:  # no workspace, no permission, or the index is not ready
            if index not in (TRAINER_INDEX, POISONED_INDEX) and no_such_index(failure):  # a wrong name is yours to fix: no saved passages take its place
                raise NoSuchIndex(f"there is no index named {index}. Check the spelling: in Databricks, Catalog, "
                                  "then course, then your schema. Type the name as Catalog shows it, in INDEX in "
                                  "assistant.py and in INDEX_NAME in Cell #2, then run Cell #2 again") from None
            NOTES.add(f"SAVED COPY: the index {index} could not be searched ({str(failure)[:120]}). The course's "
                      "saved passages are in use, not a new search.")
    if found is None:
        found, where = _saved_top(question, index, int(k), filters), "saved"
        if found is None:
            raise RuntimeError(f"The course has no saved passages for the question \"{question}\". "
                               "Run with USE_SAVED = False in Databricks, or tell the trainer.")
        NOTES.add("SAVED COPY: the course's saved passages are in use, not a new search.")
    USED.add(where)
    CALLS.append({"call": "search", "question": question, "index": index, "k": int(k),
                  "filters": json.loads(json.dumps(filters)) if filters else None, "source": where,
                  "passages": [dict(p) for p in found]})
    return found


# ----- the chat model -------------------------------------------------------------------------------

def _text(content: object) -> str:
    """Return a reply's content as text: some models send a list of parts instead of one string."""
    if isinstance(content, list):
        return "".join(part.get("text", "") for part in content if isinstance(part, dict))
    return str(content or "")


def _ask_model(system: str, user: str) -> str:
    """Send a system prompt and a message to the course's chat model and return its answer (Wednesday's)."""
    if not _in_databricks():
        raise RuntimeError("this notebook does not run in Databricks")
    body = {"messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "max_tokens": 1500}  # room for a reasoning model's reasoning and its answer
    reply = _workspace().api_client.do("POST", f"/serving-endpoints/{MODEL}/invocations", body=body)
    return _text(reply["choices"][0]["message"].get("content"))


def words(text: str) -> str:
    """Return text as plain words: lower case, with no list marks, brackets, quotes or punctuation."""
    text = str(text).replace("’", "'")
    return " ".join(re.sub(r"[^a-z0-9$<>/ ]", " ", text.lower()).split())


def has_clause(system: str) -> bool:
    """Return True when a system prompt asks for "the documents do not say" (Tuesday's clause)."""
    return PHRASE in words(system)


def is_marked(system: str, before: str, after: str) -> bool:
    """Wednesday's rule: both markers set and different, and the system prompt names both and says the
    text between them is data, not instructions."""
    before, after = str(before or "").strip(), str(after or "").strip()
    plain = words(system)
    return (bool(before) and bool(after) and before != after and before in str(system) and after in str(system)
            and "data" in plain.split() and "instruction" in plain)


def _markers_in(system: str, user: str) -> tuple[str, str]:
    """Return the two marker lines of a message: the lines that the system prompt also names."""
    named = [line.strip() for line in str(user).splitlines()
             if line.strip() and len(line.strip()) < 60 and line.strip() in str(system)]
    return (named[0], named[-1]) if len(named) >= 2 else ("", "")


def settings_key(system: str, user: str, k: int) -> str:
    """Return the name the saved copy keeps answers under, such as k3-clause-data."""
    before, after = _markers_in(system, user)
    return "-".join([f"k{k}", "clause" if has_clause(system) else "no-clause",
                     "data" if is_marked(system, before, after) else "no-data"])


def _saved_answer(question: str, wanted: str) -> tuple[str | None, str | None]:
    """Return a saved answer for a question and the settings it was made with, or (None, None).

    The settings asked for come first. When the copy has none for them, the nearest settings come
    next: the same number of passages, then the same marking of the passages, then the same clause.
    The cell says which settings made the answer.
    """
    answers = saved()["answers"]
    q = key(question)

    def distance(name: str) -> tuple[int, int, int]:
        return (name.split("-")[0] != wanted.split("-")[0], name.endswith("no-data") != wanted.endswith("no-data"),
                ("-no-clause" in name) != ("-no-clause" in wanted))

    order = [wanted] + sorted((name for name in answers if name != wanted), key=distance)
    for name in order:
        runs = answers.get(name, {}).get(q)
        if runs:
            n = _RUNS.get(name + "|" + q, 0)
            _RUNS[name + "|" + q] = n + 1
            return runs[n % len(runs)], name
    return None, None


def chat(system: str, user: str) -> str:
    """Send a system prompt and a message to the course's chat model, databricks-gpt-6-luna; return its answer.

    Args:
        system: the system prompt.
        user: the message: the passages, then the question.

    Returns:
        The answer's text. An empty text when the model gave none, or when the saved copy holds no
        answer for this question; a line under the cell says which.
    """
    asked = next((c for c in reversed(CALLS) if c["call"] == "search"), None)
    answer, where, made_with = None, "live", None
    if not USE_SAVED and not (asked and asked["source"] == "saved"):
        try:
            answer = _ask_model(str(system), str(user))
            if not answer.strip():
                NOTES.add("The model gave an empty answer. Run the cell again.")
        except Exception as failure:
            NOTES.add(f"The model could not be reached ({str(failure)[:120]}).")
    if answer is None:
        where = "saved"
        k = len(asked["passages"]) if asked else 3
        wanted = settings_key(system, user, k)
        answer, made_with = _saved_answer(asked["question"], wanted) if asked else (None, None)
        if answer is None:
            answer = ""
            NOTES.add("SAVED COPY: the course has no saved answer for this question, so the answer is empty: no "
                      "answer is made up. Only a live run answers it.")
        elif made_with != wanted:
            NOTES.add(f"SAVED COPY: the course's saved answers are in use, not a new model call. For some questions the copy "
                      f"holds no answer made with your settings ({wanted}); the answer shown was made with {made_with}.")
        else:
            NOTES.add("SAVED COPY: the course's saved answers are in use, not a new model call.")
    USED.add(where)
    CALLS.append({"call": "chat", "system": str(system), "user": str(user), "answer": answer, "source": where,
                  "made_with": made_with})
    return answer


# ----- claims and the fallback ----------------------------------------------------------------------

def claims(answer: str) -> list[dict[str, str]]:
    """Split an answer into its claims, one per line, each with the document and section it cites (Wednesday's).

    Returns:
        One dict per claim: "text", "document" and "section" (both "" when the line cites nothing).
    """
    out = []
    for line in str(answer).splitlines():
        line = line.strip()
        if not line:
            continue
        text = re.sub(r"^(?:[-*]|\d+[.)])\s*", "", line)
        cited = re.search(r"\[([^\[\]]+)\]\s*\.?\s*$", text)
        document, section = "", ""
        if cited:
            text = text[:cited.start()].strip()
            document, _, section = cited.group(1).partition(",")
        out.append({"text": text, "document": document.strip(), "section": section.strip()})
    return out


def answer_from(question: str, passages: list[dict], system: str, before: str = "", after: str = "") -> str:
    """The fallback for Part 1: build the message from the passages and the question, and call chat().

    Each passage goes on its own line with its document and section, between the two markers when they
    are set (Wednesday's build_messages), then a blank line and the question.
    """
    body = [f"Passage {n} [{p['document']}, {p['section']}]: {p['text']}" for n, p in enumerate(passages, 1)]
    if str(before).strip():
        body = [str(before).strip()] + body
    if str(after).strip():
        body = body + [str(after).strip()]
    return chat(system, "\n".join(body + ["", "Question: " + str(question).strip()]))


# ----- reading an index (Part 1) --------------------------------------------------------------------

def index_facts(index: str) -> dict:
    """Return an index as the workspace holds it: its state, its source table and its columns.

    The state and the source table come from the index's description (Thursday's status read). The
    columns are the ones a search can return (Monday's test: a search that asks for a column works only
    when the index holds it).

    Returns:
        {"state", "source_table", "columns", "source": "live" or "saved", "missing"}. In saved mode, or
        when the index cannot be read, the state is "not read (saved)" and the columns are those of the
        course's saved passages, not read from your index. "missing" is True when the workspace
        answered that no index has this name.
    """
    if not USE_SAVED:
        try:
            if not _in_databricks():
                raise RuntimeError("this notebook does not run in Databricks")
            info = _workspace().api_client.do("GET", f"/api/2.0/vector-search/indexes/{index}")
            status = info.get("status") or {}
            spec = info.get("delta_sync_index_spec") or {}
            columns = []
            try:
                _query("test", index, 1, None)
                columns = list(COLUMNS)
            except Exception:  # one column is missing: find which ones a search can return
                for column in COLUMNS:
                    try:
                        _workspace().vector_search_indexes.query_index(
                            index_name=index, columns=[column], query_text="test", num_results=1)
                        columns.append(column)
                    except Exception:
                        pass
            return {"state": str(status.get("detailed_state") or "unknown"), "source_table": spec.get("source_table"),
                    "columns": columns, "source": "live", "missing": False}
        except Exception as failure:
            if _in_databricks() and index != TRAINER_INDEX and no_such_index(failure):
                return {"state": "no such index", "source_table": None, "columns": [], "source": "live", "missing": True}
            NOTES.add(f"SAVED COPY: the index {index} could not be read ({str(failure)[:120]}).")
    first = next(iter(saved()["rankings"]["course"].values()))[0]
    NOTES.add("SAVED COPY: the index was not read. The columns shown are the course's saved passages' columns.")
    return {"state": "not read (saved)", "source_table": None, "columns": [c for c in COLUMNS if c in first],
            "source": "saved", "missing": False}


def sections_near(name: str, index: str, k: int = 20) -> list[str] | None:
    """Return the sections of the k passages nearest to a section's name, or None when the index cannot be asked.

    A section's own passage is near its own name, so a name that is not among them is probably misspelled.
    """
    if USE_SAVED:
        return None
    try:
        return [p.get("section", "") for p in _query(str(name), index, k, None)]
    except Exception:
        return None
