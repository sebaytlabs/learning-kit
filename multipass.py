#!/usr/bin/env python3
"""Multi-Pass reading: plan a reading, run its timed passes, score it, and log twenty hours of practice.

Everything about the method itself (the passes, how a budget splits between them, the depths, the scorecard and its
targets, the fault finder, the practice stages) comes from a method file, not from this code:

  ~/.learning-kit/methods/multi-pass.json   your copy, read first (written by the workbook's build)
  methods/multi-pass.json                   the copy bundled with the app

So the app and the workbook can't drift apart: both are made from the same source. This module is the logic only
(no windows), so it can be tested; the page is MultiPassPage in learning_kit.py.

Your data, all in ~/.learning-kit/multipass/:
  profile.json    your normal reading speed
  queue.json      what you plan to read next
  log.json        one entry per reading: depth, budget, time used, scorecard, what to change next time
  practice-log.csv  the same log, for a spreadsheet (rewritten on every save)
  notes/          a Markdown file per text, with what you typed during each pass
"""
import re
import csv
import datetime as dt

from common import DATA, HERE, load_json, save_json, slug

METHOD = "multi-pass.json"
HOME = DATA / "multipass"
PROFILE, QUEUE, LOG, CSV, NOTES = (HOME / "profile.json", HOME / "queue.json", HOME / "log.json",
                                   HOME / "practice-log.csv", HOME / "notes")
OLD_BOOKS = DATA / "books.json"  # the retired Book Routine's list: its unfinished books seed the queue once


# ------------------------------------------------------------------ the method
def method_paths():
    return [DATA / "methods" / METHOD, HERE / "methods" / METHOD]


def load_method():
    """The method dict, or None when no method file can be read."""
    for p in method_paths():
        m = load_json(p, None)
        if isinstance(m, dict) and m.get("passes") and m.get("depths") and m.get("scorecard"):
            return m
    return None


def depth(m, name):
    return next(d for d in m["depths"] if d["name"] == name)


# ------------------------------------------------------------------ budget and plan
def normal_minutes(words, wpm):
    return words / wpm


def budget_minutes(m, words, wpm, depth_name):
    """Normal reading time ÷ the depth's divisor; books get at least the method's minimum."""
    b = normal_minutes(words, wpm) / depth(m, depth_name)["divisor"]
    if words >= m.get("book_words", 0):
        b = max(b, m["min_budget_minutes"])
    return b


def plan(m, words, wpm, depth_name, reset=True):
    """[(pass dict, seconds)] for this depth, in order. Shares split the budget; fixed-minute passes (the reset) are
    on top of it. Passes with no time at this depth (the read-through outside Mastery) are left out."""
    budget = budget_minutes(m, words, wpm, depth_name) * 60
    out = []
    for p in m["passes"]:
        sp = p["split"].get(depth_name)
        if not sp or (p.get("optional") and not reset):
            continue
        secs = budget * sp["share"] if "share" in sp else sp["minutes"] * 60
        out.append((p, max(30, int(round(secs / 30)) * 30)))  # half minutes; never under 30 seconds
    return out


def rebalance(m, steps, used):
    """Time for each remaining pass after an overrun. steps: plan(); used: seconds actually spent on the passes done
    so far (same order). An overrun is taken from the method's 'overrun_from' pass (the hunt), never from its
    'protected' pass (the lock-in). Returns the new seconds for every step, and the seconds still uncovered."""
    secs = [s for _, s in steps]
    over = sum(max(0, u - s) for u, s in zip(used, secs))
    names = [p["name"] for p, _ in steps]
    owed = over
    if m.get("overrun_from") in names:
        i = names.index(m["overrun_from"])
        if i >= len(used):  # the hunt hasn't started yet: it gives up the time
            take = min(int(round(owed)), secs[i] - 30)
            secs[i] -= take
            owed -= take
    return secs, owed


# ------------------------------------------------------------------ scorecard
def score(m, result, last_gaps=None):
    """result: {"used": minutes, "budget": minutes, "explained": bool, "q_right": int, "q_total": int,
    "errors": int, "gaps": int, "seconds": float or None}. Returns [(scorecard row, met: True/False/None)], where None
    means not measured."""
    out = []
    for row in m["scorecard"]:
        k, kind = row["key"], row["kind"]
        if k == "time":
            met = result["used"] <= result["budget"] + 0.5
        elif k == "explained":
            met = result.get("explained")
        elif k == "questions":
            met = (100 * result["q_right"] / result["q_total"] >= row["value"]) if result.get("q_total") else None
        elif kind == "fewer_than_last":
            v = result.get(k)
            met = None if v is None else (True if last_gaps is None else v < last_gaps or v == 0)
        else:
            v = result.get(k)
            met = None if v is None else v <= row["value"]
        out.append((row, met))
    return out


def on_target(checks):
    """Every check met. A check not measured doesn't count as met: the scorecard is what decides your speed."""
    return all(met is True for _, met in checks)


def faults_for(m, checks):
    """The fault-finder rows for the checks that missed (each row once)."""
    by_symptom = {f["symptom"]: f for f in m["faults"]}
    out = []
    for row, met in checks:
        f = by_symptom.get(row.get("fault") or "")
        if met is False and f and f not in out:
            out.append(f)
    return out


# ------------------------------------------------------------------ practice: hours, stage, depth, checkpoints
def hours(log):
    return sum(e.get("used", 0) for e in log) / 60


def stage(m, h):
    for st in m["stages"]:
        if h < st["to_hours"]:
            return st
    return m["stages"][-1]


def recommend(m, log):
    """(depth name, reason) for the next reading, by the method's rules: each stage starts at the start depth; after
    'drop_after' on-target readings in a row, drop; a miss at the lower depth goes back up. A checkpoint that is due
    is read at the checkpoint depth."""
    due = checkpoint_due(m, log)
    if due:
        return m["checkpoint_depth"], f"Checkpoint at {due} hours: read at {m['checkpoint_depth']} and compare your " \
                                      f"map with an independent summary."
    st = stage(m, hours(log))["stage"]
    run = [e for e in log if e.get("stage") == st and e.get("depth") in (m["start_depth"], m["drop_to"])]
    if not run:
        return m["start_depth"], f"Stage {st} starts at {m['start_depth']}, half your normal time: the tested ratio."
    last = run[-1]
    if last["depth"] == m["drop_to"]:
        if last.get("on_target"):
            return m["drop_to"], f"Your last {m['drop_to']} reading met every target."
        return m["start_depth"], f"Your last {m['drop_to']} reading missed a target: back to {m['start_depth']}."
    streak = 0
    for e in reversed(run):
        if e["depth"] != m["start_depth"] or not e.get("on_target"):
            break
        streak += 1
    if streak >= m["drop_after"]:
        return m["drop_to"], f"{streak} {m['start_depth']} readings in a row met every target: drop to " \
                             f"{m['drop_to']}, a {depth(m, m['drop_to'])['fraction']} of your normal time."
    need = m["drop_after"] - streak
    return m["start_depth"], f"{need} more on-target {m['start_depth']} reading{'s' if need > 1 else ''} before " \
                             f"you drop to {m['drop_to']}."


def checkpoint_due(m, log):
    """The first checkpoint (in hours) you have passed without recording it, or None."""
    h = hours(log)
    done = {e.get("checkpoint", {}).get("at") for e in log if e.get("checkpoint")}
    for c in m["checkpoints"]:
        if h >= c and c not in done:
            return c
    return None


def next_checkpoint(m, log):
    """The checkpoint a checkpoint reading counts for: the first one not yet recorded."""
    done = {e.get("checkpoint", {}).get("at") for e in log if e.get("checkpoint")}
    return next((c for c in m["checkpoints"] if c not in done), m["checkpoints"][-1])


def last_gaps(log):
    for e in reversed(log):
        if e.get("gaps") is not None:
            return e["gaps"]
    return None


def last_change(log):
    for e in reversed(log):
        if e.get("change"):
            return e["change"], e.get("title", "")
    return None


# ------------------------------------------------------------------ storage
def load_profile():
    return load_json(PROFILE, {})


def load_log():
    return load_json(LOG, [])


def load_queue():
    q = load_json(QUEUE, None)
    if q is None:  # first run: unfinished books from the old Book Routine
        old = load_json(OLD_BOOKS, {})
        q = [{"title": t, "added": b.get("added", "")} for t, b in old.items() if isinstance(b, dict)
             and "done" not in b]
        save_json(QUEUE, q)
    return q


def save_log(log):
    save_json(LOG, log)
    write_csv(log)


CSV_COLUMNS = ["date", "title", "words", "depth", "budget", "used", "explained", "questions", "errors", "gaps",
               "seconds", "on_target", "stage", "total_hours", "checkpoint", "change"]


def write_csv(log, path=CSV):
    path.parent.mkdir(parents=True, exist_ok=True)
    total = 0.0
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(CSV_COLUMNS)
        for e in log:
            total += e.get("used", 0) / 60
            cp = e.get("checkpoint")
            w.writerow([e.get("date", ""), e.get("title", ""), e.get("words", ""), e.get("depth", ""),
                        round(e.get("budget", 0)), round(e.get("used", 0)),
                        {True: "yes", False: "no"}.get(e.get("explained"), ""),
                        f"{e['q_right']}/{e['q_total']}" if e.get("q_total") else "", _blank(e.get("errors")),
                        _blank(e.get("gaps")), _blank(e.get("seconds")), "yes" if e.get("on_target") else "no",
                        e.get("stage", ""), round(total, 2),
                        f"{cp['at']} h: {cp['caught']}/{cp['of']}" if cp else "", e.get("change", "")])


def _blank(v):
    return "" if v is None else v


def append_note(title, heading, text, on=None):
    NOTES.mkdir(parents=True, exist_ok=True)
    path = NOTES / f"{slug(title)}.md"
    new = not path.exists()
    with open(path, "a", encoding="utf-8") as f:
        if new:
            f.write(f"# {title}\n")
        f.write(f"\n## {heading} ({(on or dt.date.today()).isoformat()})\n\n{text.strip()}\n")
    return path


def fmt(secs):
    secs = int(round(secs))
    m, s = divmod(abs(secs), 60)
    return f"{'-' if secs < 0 else ''}{m}:{s:02d}"


def hm(minutes):
    minutes = int(round(minutes))
    return f"{minutes // 60} h {minutes % 60:02d} min" if minutes >= 60 else f"{minutes} min"


if __name__ == "__main__":
    import learning_kit
    learning_kit.main("multipass")


# ---- the starting reading test: speed counts only with understanding
def split_sentences(paragraph):
    """A paragraph as its sentences, so a clicked sentence can be checked."""
    return [s for s in re.split(r"(?:(?<=[.!?])|(?<=[.!?][\"”’)]))\s+(?=[A-Z0-9\"“‘(])", paragraph.strip()) if s]


def test_paragraphs(b):
    return [p for p in b["paragraphs"] if not p.startswith("## ")]


def find_target(b, k):
    """(paragraph index, sentence index) of find-the-sentence item k."""
    f = b["find"][k]
    sents = split_sentences(test_paragraphs(b)[f["paragraph"] - 1])
    hits = [i for i, s in enumerate(sents) if s.startswith(f["starts"])]
    assert len(hits) == 1, (k, hits)
    return f["paragraph"] - 1, hits[0]


def test_result(b, seconds, marks, explained, find_secs):
    """marks: True/False per question, in order. The speed is saved only at pass_percent or better."""
    by = {}
    for q, ok in zip(b["questions"], marks):
        got, of = by.get(q["type"], (0, 0))
        by[q["type"]] = (got + bool(ok), of + 1)
    right = sum(bool(x) for x in marks)
    percent = 100 * right / len(b["questions"])
    return {"seconds": round(seconds), "words": b["words"], "wpm": round(b["words"] / (seconds / 60)),
            "right": right, "of": len(b["questions"]), "by_type": by, "explained": explained,
            "find_avg": round(sum(find_secs) / len(find_secs), 1) if find_secs else None,
            "passed": percent >= b["pass_percent"]}
