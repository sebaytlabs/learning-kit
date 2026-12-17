#!/usr/bin/env python3
"""Learning Kit: one window for reading a book and remembering it.

  python3 learning_kit.py

Pages: Home, Multi-Pass Reading, Flashcards, Quiz, Speed Reader, Typing. Every page opens on a start screen that says
what it's for and how to use it; nothing starts until you press a button. Press F1 on any page for help.
"""
import datetime as dt
import json
import random
import sys
import time
import tkinter as tk
import tkinter.simpledialog  # noqa: F401  (New card file / New deck)
from pathlib import Path
from tkinter import filedialog, messagebox

import cards
import colemak
import multipass
import quiz
import reader
from appkit import BG, DIM, FG, FONT, LINE, PANEL, App, Page, handle_cli, open_path
from common import DATA, HERE, load_json, save_json, slug

ACCENT = "#3b5bdb"
GOOD, BAD = "#2f9e44", "#e03131"
MY_CARDS, MY_DECKS = DATA / "my-cards", DATA / "my-decks"
ABOUT = ("Learning Kit\n\nSmall tools for reading nonfiction fast and still remembering it.\n"
         "Free and open source (MIT), by Sebayt Labs.\n\nYour books, notes, cards and scores are kept in:\n"
         f"{DATA}")


# ------------------------------------------------------------------ Home
class Home(Page):
    HELP = "Pick a tool on the left, or press Open on one of the cards here. Each tool explains itself when it opens."
    HINT = "Start with Multi-Pass Reading if you have something to read."

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.title("Read a book. Remember it.",
                   "Five small tools. Start with Multi-Pass Reading; Flashcards and Quiz keep what you read.")
        grid = self.grid = tk.Frame(self.body, bg=BG)
        grid.pack(fill="both", expand=True)
        tools = [
            ("multipass", "Multi-Pass Reading", "Nonfiction in a third to a half of your usual time: timed "
                                                "passes, then a scorecard."),
            ("cards", "Flashcards", "Facts you want to keep. Cards you know come back less often; "
                                    "cards you miss come back tomorrow."),
            ("quiz", "Quiz", "Multiple-choice questions on a book, with the reason after every answer."),
            ("reader", "Speed Reader", "Words flash one at a time in the same spot. For light, easy reading."),
            ("typing", "Typing", "Learn the Colemak keyboard layout on the keyboard you already have."),
        ]
        for i, (key, name, what) in enumerate(tools):
            c = tk.Frame(grid, bg=PANEL, highlightthickness=1, highlightbackground=LINE)
            c.grid(row=i // 2, column=i % 2, sticky="nsew", padx=6, pady=6)
            tk.Label(c, text=name, bg=PANEL, fg=FG, font=(FONT, 14, "bold"), anchor="w").pack(fill="x", padx=16,
                                                                                            pady=(12, 2))
            tk.Label(c, text=what, bg=PANEL, fg=DIM, font=(FONT, 11), anchor="w", justify="left",
                     wraplength=360).pack(fill="x", padx=16)
            self.button(c, f"Open {name}", lambda k=key: app.show(k)).pack(anchor="w", padx=16, pady=12)
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)


# ------------------------------------------------------------------ Multi-Pass
class MultiPassPage(Page):
    HELP = ("Multi-Pass Reading\n\n1. Set your normal reading speed once (the workbook's Unit 0 measures it).\n"
            "2. Add what you plan to read to the queue, then press Start next to it.\n"
            "3. Give its length and pick a depth. The budget is your normal time ÷ 2 (Mastery), ÷ 3 (Working) or "
            "÷ 6 (Gist), split between the passes.\n"
            "4. Do the passes one at a time, each with a timer. Type as you go: it goes into the text's notes file.\n"
            "5. Score it with the six checks. The page tells you what to change, and your scores set the depth of "
            "your next reading.\n\n"
            "If a pass runs over, the time comes out of the hunt, never the lock-in. Every reading is logged toward "
            "twenty hours of practice, with checkpoints at 5, 10 and 20 hours.")
    HINT = "Add something to read at the bottom, then press Start."

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.job = None
        self.bottom = None
        self.m = multipass.load_method()
        self.profile = multipass.load_profile()
        self.queue = multipass.load_queue()
        self.log = multipass.load_log()
        self.home()

    def hidden(self):
        pass  # a reading keeps its timer while you look at another page

    def stop_timer(self):
        if self.job:
            self.after_cancel(self.job)
            self.job = None

    def clear(self):
        super().clear()
        if self.bottom:
            self.bottom.destroy()
            self.bottom = None

    # ---- home: progress, queue, recent readings
    def home(self):
        self.stop_timer()
        self.unbind_keys()
        self.clear()
        self.start_btns = []
        m = self.m
        if not m:
            self.title("Multi-Pass Reading", "The method file is missing, so there's nothing to run.")
            self.text("Looked for:\n" + "\n".join(f"  {p}" for p in multipass.method_paths()), 11, DIM)
            return
        self.title("Multi-Pass Reading", m["about"])
        if not self.log:  # after the first reading the page needs the room; F1 still shows how it works
            self.steps(["Add what you plan to read (bottom of this page), then press Start next to it.",
                        "Give its length and pick a depth: the budget comes from your own reading speed.",
                        "Do the passes one at a time, each with a timer. Type as you go.",
                        "Score it with the six checks. Your scores set the depth of your next reading."])
        h = multipass.hours(self.log)
        st = multipass.stage(m, h)
        rec, why = multipass.recommend(m, self.log)
        self.text(f"Practice: {h:.1f} of {m['practice_hours']} hours  ·  Stage {st['stage']}: {st['read'].lower()}",
                  12, bold=True, pady=(0, 2))
        self.text(f"Next reading: {rec}. {why}", 11, DIM, pady=(0, 2))
        ch = multipass.last_change(self.log)
        if ch:
            self.text(f"The one thing you said you'd change: {ch[0]}", 11, self.app.accent, pady=(0, 2))
        r = self.row(pady=(4, 8))
        wpm = self.profile.get("wpm")
        tk.Label(r, text=f"Your normal reading speed: {wpm} words a minute" if wpm else
                 "Set your normal reading speed first (the workbook's Unit 0 measures it).",
                 bg=BG, fg=FG if wpm else BAD, font=(FONT, 11)).pack(side="left")
        self.button(r, "Change" if wpm else "Set it", self.set_speed, primary=not wpm).pack(side="left", padx=8)
        if self.queue:
            self.text("Up next", 13, bold=True, pady=(4, 2))
        shown = 2
        for item in self.queue[:shown]:
            c = self.card(pady=3)
            tk.Label(c, text=item["title"], bg=PANEL, fg=FG, font=(FONT, 12, "bold")).pack(side="left", padx=14,
                                                                                           pady=8)
            b = self.button(c, "Start", lambda t=item["title"]: self.plan(t))
            b.pack(side="right", padx=(4, 10), pady=5)
            self.start_btns.append((item["title"], b))
            self.button(c, "Remove", lambda t=item["title"]: self.unqueue(t), primary=False).pack(side="right")
        if len(self.queue) > shown:
            self.text(f"…and {len(self.queue) - shown} more in the queue.", 10, DIM)
        if not self.queue:
            self.text("Your queue is empty. Keep ten things in it, so a session never starts with choosing.", 11,
                      DIM)
        if self.log:
            self.text("Recent", 12, bold=True, pady=(8, 2))
            for e in self.log[-2:][::-1]:
                mark = "on target" if e.get("on_target") else "missed a target"
                self.text(f"{e['date']}   {e['title']}  ·  {e['depth']}  ·  {multipass.hm(e['used'])} of "
                          f"{multipass.hm(e['budget'])}  ·  {mark}", 10, GOOD if e.get("on_target") else DIM,
                          pady=0)
        bottom = self.bottom = tk.Frame(self, bg=BG)
        bottom.pack(side="bottom", fill="x", padx=28, pady=14, before=self.body)  # always gets its room
        tk.Label(bottom, text="Title", bg=BG, fg=FG, font=(FONT, 11)).pack(side="left")
        self.entry = tk.Entry(bottom, font=(FONT, 12), relief="solid", bd=1)
        self.entry.pack(side="left", fill="x", expand=True, padx=8, ipady=5)
        self.entry.bind("<Return>", lambda e: self.enqueue())
        self.button(bottom, "Add to queue", self.enqueue).pack(side="left")
        self.button(bottom, "Practice log", self.open_log, primary=False).pack(side="left", padx=(8, 0))
        self.button(bottom, "Notes", lambda: (multipass.NOTES.mkdir(parents=True, exist_ok=True),
                                              open_path(multipass.NOTES)), primary=False).pack(side="left", padx=8)

    def set_speed(self):
        v = tk.simpledialog.askinteger(
            "Your reading speed", "Your normal reading speed, in words a minute.\n\nThe workbook's Unit 0 measures "
            "it: words in the article ÷ minutes it took.", parent=self, minvalue=50, maxvalue=1500,
            initialvalue=self.profile.get("wpm", 250))
        if v:
            self.profile["wpm"] = v
            save_json(multipass.PROFILE, self.profile)
            self.home()

    def enqueue(self):
        t = self.entry.get().strip()
        if not t:
            self.app.say("Type a title first.")
            return
        if any(i["title"] == t for i in self.queue):
            self.app.say(f"'{t}' is already in your queue.")
            return
        self.queue.append({"title": t, "added": dt.date.today().isoformat()})
        save_json(multipass.QUEUE, self.queue)
        self.app.say(f"Added '{t}'.")
        self.home()

    def unqueue(self, t):
        self.queue = [i for i in self.queue if i["title"] != t]
        save_json(multipass.QUEUE, self.queue)
        self.home()

    def open_log(self):
        multipass.write_csv(self.log)
        open_path(multipass.CSV)

    # ---- plan: length, depth, aim -> budget and pass times
    def plan(self, title):
        if not self.profile.get("wpm"):
            self.set_speed()
            if not self.profile.get("wpm"):
                return
        m = self.m
        self.clear()
        self.title(f"Plan: {title}", "Set the length and the depth. The budget is your normal reading time divided "
                                     "by the depth's number.")
        rec, why = multipass.recommend(m, self.log)
        v = self.v = {"title": tk.StringVar(value=title), "pages": tk.StringVar(), "wpp": tk.StringVar(
            value=str(self.profile.get("wpp", m["words_per_page"]))), "words": tk.StringVar(),
            "depth": tk.StringVar(value=rec), "aim": tk.StringVar(), "reset": tk.BooleanVar(value=True),
            "checkpoint": tk.BooleanVar(value=bool(multipass.checkpoint_due(m, self.log)))}

        def field(r, label, var, width):
            tk.Label(r, text=label, bg=BG, fg=FG, font=(FONT, 11)).pack(side="left")
            e = tk.Entry(r, textvariable=var, width=width, font=(FONT, 12), relief="solid", bd=1)
            e.pack(side="left", padx=(6, 14), ipady=3)
            return e
        r = self.row()
        first = field(r, "Pages", v["pages"], 6)
        field(r, "× words a page", v["wpp"], 6)
        field(r, "or total words (an article)", v["words"], 8)
        r = self.row()
        tk.Label(r, text="Depth", bg=BG, fg=FG, font=(FONT, 11)).pack(side="left", padx=(0, 6))
        for d in m["depths"]:
            tk.Radiobutton(r, text=f"{d['name']} (÷ {d['divisor']})" + ("  recommended" if d["name"] == rec else ""),
                           variable=v["depth"], value=d["name"], bg=BG, fg=FG, selectcolor=PANEL,
                           activebackground=BG, font=(FONT, 11)).pack(side="left", padx=4)
        self.text(why, 10, DIM, pady=(0, 4))
        r = self.row()
        field(r, "Aim", v["aim"], 60)
        self.text("One sentence that ends \"...so that I can ___.\"", 10, DIM, pady=(0, 4))
        r = self.row(pady=2)
        tk.Checkbutton(r, text="Include the optional 2-minute reset", variable=v["reset"], bg=BG, fg=FG,
                       selectcolor=PANEL, activebackground=BG, font=(FONT, 11)).pack(side="left")
        tk.Checkbutton(r, text="This is a checkpoint reading", variable=v["checkpoint"], bg=BG, fg=FG,
                       selectcolor=PANEL, activebackground=BG, font=(FONT, 11)).pack(side="left", padx=14)
        self.preview = self.text("", 11, pady=(8, 4))
        r = self.row(pady=10)
        self.button(r, "Back", self.home, primary=False).pack(side="left")
        self.go = self.button(r, "Start pass 0  →", self.begin)
        self.go.pack(side="right")
        for var in v.values():
            var.trace_add("write", lambda *a: self.update_plan())
        self.update_plan()
        first.focus_set()

    def words(self):
        try:
            w = int(self.v["words"].get().replace(",", "") or 0)
            if w > 0:
                return w
            return int(self.v["pages"].get()) * int(self.v["wpp"].get())
        except ValueError:
            return 0

    def update_plan(self):
        w, wpm, d = self.words(), self.profile["wpm"], self.v["depth"].get()
        if w <= 0:
            self.preview.config(text="Enter the pages (and words a page), or the total words.", fg=DIM)
            self.go.config(state="disabled")
            return
        steps = multipass.plan(self.m, w, wpm, d, self.v["reset"].get())
        budget = multipass.budget_minutes(self.m, w, wpm, d)
        lines = [f"Normal reading: {multipass.hm(multipass.normal_minutes(w, wpm))}  ·  {d} budget: "
                 f"{multipass.hm(budget)}", ""]
        lines += [f"{p['label']:<14}{multipass.fmt(s):>7}" + ("   (on top of the budget)" if p.get("optional") else "")
                  for p, s in steps]
        self.preview.config(text="\n".join(lines), fg=FG, font=("Monospace", 11))
        self.go.config(state="normal")

    # ---- the passes
    def begin(self):
        v = self.v
        self.r = {"title": v["title"].get().strip() or "Untitled", "words": self.words(), "depth": v["depth"].get(),
                  "aim": v["aim"].get().strip(), "checkpoint": v["checkpoint"].get()}
        if v["wpp"].get().isdigit():
            self.profile["wpp"] = int(v["wpp"].get())
            save_json(multipass.PROFILE, self.profile)
        self.r["budget"] = multipass.budget_minutes(self.m, self.r["words"], self.profile["wpm"], self.r["depth"])
        self.steps_ = multipass.plan(self.m, self.r["words"], self.profile["wpm"], self.r["depth"], v["reset"].get())
        self.secs = [s for _, s in self.steps_]
        self.used, self.notes, self.i = [], [], 0
        if self.r["aim"]:
            self.notes.append(f"**Aim** ({self.r['depth']}, budget {multipass.hm(self.r['budget'])})\n\n"
                              f"{self.r['aim']}")
        self.show_pass()

    def show_pass(self):
        self.stop_timer()
        self.clear()
        p, n = self.steps_[self.i][0], len(self.steps_)
        spent = sum(self.used)
        self.text(f"{self.r['title']}  ·  {self.r['depth']}  ·  pass {self.i + 1} of {n}  ·  "
                  f"{multipass.fmt(spent)} used of {multipass.hm(self.r['budget'])}", 11, DIM)
        bar = tk.Frame(self.body, bg=LINE, height=6)
        bar.pack(fill="x", pady=(0, 10))
        tk.Frame(bar, bg=self.app.accent, height=6).place(relwidth=(self.i + 1) / n, relheight=1)
        top = tk.Frame(self.body, bg=BG)
        top.pack(fill="x")
        left = tk.Frame(top, bg=BG)
        left.pack(side="left", fill="x", expand=True)
        tk.Label(left, text=f"Pass {p['label']}" if p["num"] else p["label"], bg=BG, fg=FG,
                 font=(FONT, 22, "bold"), anchor="w").pack(fill="x")
        tk.Label(left, text=p["job"], bg=BG, fg=DIM, font=(FONT, 12), anchor="w", justify="left",
                 wraplength=620).pack(fill="x", pady=(0, 4))
        for s in p["how"]:
            tk.Label(left, text="•  " + s, bg=BG, fg=FG, font=(FONT, 12), anchor="w", justify="left",
                     wraplength=620).pack(fill="x", pady=1)
        tk.Label(left, text=f"Taught in the workbook: {self.m['units'][str(p['unit'])]}", bg=BG, fg=DIM,
                 font=(FONT, 10), anchor="w").pack(fill="x", pady=(4, 0))
        self.clock = tk.Label(top, bg=BG, fg=FG, font=(FONT, 30, "bold"))
        self.clock.pack(side="right", anchor="n", padx=10)
        self.text("Your notes for this pass (saved when you move on):", 10, DIM, pady=(8, 2))
        self.box = tk.Text(self.body, font=(FONT, 12), wrap="word", relief="solid", bd=1, height=5, padx=8, pady=6)
        self.box.pack(fill="both", expand=True)
        self.box.focus_set()
        r = self.step_row = self.row(pady=10)
        self.button(r, "Stop and go back", self.stop_reading, primary=False).pack(side="left")
        last = self.i + 1 == n
        self.button(r, "Finish and score  →" if last else "Next pass  →", self.next_pass).pack(side="right")
        if p.get("optional"):
            self.button(r, "Skip it", lambda: self.next_pass(skipped=True), primary=False).pack(side="right",
                                                                                               padx=8)
        self.started, self.beeped = time.monotonic(), False
        self.app.say(f"{multipass.fmt(self.secs[self.i])} for this pass. It beeps at zero and keeps counting.")
        self.tick()

    def tick(self):
        left = self.secs[self.i] - (time.monotonic() - self.started)
        self.clock.config(text=("+" if left < 0 else "") + multipass.fmt(abs(left)), fg=BAD if left < 0 else FG)
        if -1 < left <= 0 and not getattr(self, "beeped", False):
            self.bell()
            self.beeped = True
        self.job = self.after(250, self.tick)

    def keep_note(self):
        text = self.box.get("1.0", "end").strip()
        if text:
            self.notes.append(f"**{self.steps_[self.i][0]['label']}**\n\n{text}")

    def next_pass(self, skipped=False):
        self.stop_timer()
        self.beeped = False
        self.keep_note()
        self.used.append(0 if skipped else time.monotonic() - self.started)
        self.i += 1
        if self.i < len(self.steps_):
            self.secs, owed = multipass.rebalance(self.m, self.steps_, self.used)  # always from the original plan
            self.show_pass()
            cut = sum(s for _, s in self.steps_) - sum(self.secs)
            if cut > 0 and self.steps_[self.i][0]["name"] == self.m["overrun_from"]:
                self.app.say(f"An earlier pass ran over, so the hunt is {multipass.fmt(cut)} shorter. "
                             f"The lock-in keeps its full time.")
            return
        self.score_form()

    def stop_reading(self):
        """Leave a reading halfway: what you typed is kept in the text's notes; nothing is logged."""
        self.keep_note()
        if self.notes:
            multipass.append_note(self.r["title"], "Stopped early", "\n\n".join(self.notes))
            self.app.say("What you typed is saved in the text's notes. Nothing was logged.")
        self.home()

    # ---- scorecard
    def score_form(self):
        self.clear()
        optional = {k for k, (p, _) in enumerate(self.steps_) if p.get("optional")}
        used_min = sum(u for k, u in enumerate(self.used) if k not in optional) / 60
        self.r["used"] = used_min
        self.app.say("Score each check against the text. Leave a box empty if you didn't measure it.")
        self.title("Score it", f"Time used: {multipass.hm(used_min)} of a {multipass.hm(self.r['budget'])} budget. "
                               f"Score against the text, not by how it felt.")
        f = self.f = {"explained": tk.StringVar(value=""), "q_right": tk.StringVar(), "q_total": tk.StringVar(),
                      "errors": tk.StringVar(), "gaps": tk.StringVar(), "seconds": tk.StringVar(),
                      "cp_caught": tk.StringVar(), "cp_of": tk.StringVar()}

        def entry(r, var, width=5):
            tk.Entry(r, textvariable=var, width=width, font=(FONT, 12), relief="solid", bd=1).pack(
                side="left", padx=6, ipady=3)
        rows = {row["key"]: row for row in self.m["scorecard"]}
        r = self.row()
        tk.Label(r, text=rows["explained"]["check"] + "?", bg=BG, fg=FG, font=(FONT, 11)).pack(side="left")
        for val, lab in (("yes", "Yes"), ("no", "No")):
            tk.Radiobutton(r, text=lab, variable=f["explained"], value=val, bg=BG, fg=FG, selectcolor=PANEL,
                           activebackground=BG, font=(FONT, 11)).pack(side="left", padx=6)
        r = self.row()
        tk.Label(r, text=rows["questions"]["check"] + ":  right", bg=BG, fg=FG, font=(FONT, 11)).pack(side="left")
        entry(r, f["q_right"])
        tk.Label(r, text="of", bg=BG, fg=FG, font=(FONT, 11)).pack(side="left")
        entry(r, f["q_total"])
        for key in ("errors", "gaps"):
            r = self.row()
            tk.Label(r, text=rows[key]["check"], bg=BG, fg=FG, font=(FONT, 11)).pack(side="left")
            entry(r, f[key])
        r = self.row()
        tk.Label(r, text=rows["seconds"]["check"], bg=BG, fg=FG, font=(FONT, 11)).pack(side="left")
        entry(r, f["seconds"], 6)
        self.pulls, self.pull_start = [], None
        self.pull_btn = self.button(r, "Time a pull", self.pull, primary=False)
        self.pull_btn.pack(side="left", padx=6)
        self.pull_info = tk.Label(r, text="", bg=BG, fg=DIM, font=(FONT, 10))
        self.pull_info.pack(side="left")
        if self.r["checkpoint"]:
            r = self.row()
            tk.Label(r, text="Checkpoint: main points of the independent summary your map caught", bg=BG, fg=FG,
                     font=(FONT, 11)).pack(side="left")
            entry(r, f["cp_caught"])
            tk.Label(r, text="of", bg=BG, fg=FG, font=(FONT, 11)).pack(side="left")
            entry(r, f["cp_of"])
        self.text("Leave a box empty if you didn't measure it; it then counts as not met.", 10, DIM, pady=(6, 0))
        r = self.row(pady=12)
        self.button(r, "Score it  →", self.results).pack(side="right")

    def pull(self):
        """Stopwatch for 'pull an exact sentence': press to start, press again with your finger on the sentence."""
        if self.pull_start is None:
            self.pull_start = time.monotonic()
            self.pull_btn.config(text="Found it")
            self.pull_info.config(text=f"pull {len(self.pulls) + 1} of 3: find the sentence…")
            return
        self.pulls.append(time.monotonic() - self.pull_start)
        self.pull_start = None
        avg = sum(self.pulls) / len(self.pulls)
        self.f["seconds"].set(f"{avg:.0f}")
        done = len(self.pulls) >= 3
        self.pull_btn.config(text="Again" if done else "Time a pull")
        self.pull_info.config(text=", ".join(f"{s:.0f}" for s in self.pulls) + f" s  ·  average {avg:.0f}")
        if done:
            self.pulls = self.pulls[-2:]

    def results(self):
        f = self.f

        def num(k, kind=int):
            try:
                return kind(f[k].get().strip())
            except ValueError:
                return None
        ex = f["explained"].get()
        res = {"used": self.r["used"], "budget": self.r["budget"], "explained": {"yes": True, "no": False}.get(ex),
               "q_right": num("q_right"), "q_total": num("q_total"), "errors": num("errors"), "gaps": num("gaps"),
               "seconds": num("seconds", float)}
        if res["q_total"] is None or res["q_right"] is None:
            res["q_total"] = res["q_right"] = None
        checks = multipass.score(self.m, res, multipass.last_gaps(self.log))
        h = multipass.hours(self.log)
        entry = {"date": dt.date.today().isoformat(), "title": self.r["title"], "words": self.r["words"],
                 "depth": self.r["depth"], "aim": self.r["aim"], "stage": multipass.stage(self.m, h)["stage"],
                 **{k: res[k] for k in ("budget", "used", "explained", "q_right", "q_total", "errors", "gaps",
                                        "seconds")},
                 "checks": {row["key"]: met for row, met in checks}, "on_target": multipass.on_target(checks)}
        if self.r["checkpoint"] and num("cp_of"):
            entry["checkpoint"] = {"at": multipass.next_checkpoint(self.m, self.log), "caught": num("cp_caught") or 0,
                                   "of": num("cp_of")}
        self.log.append(entry)
        multipass.save_log(self.log)
        self.queue = [i for i in self.queue if i["title"] != self.r["title"]]
        save_json(multipass.QUEUE, self.queue)
        lines = [f"{'met' if met else 'MISSED' if met is False else 'not measured'}: {row['check']} "
                 f"(target {row['target']})" for row, met in checks]
        self.note_path = multipass.append_note(self.r["title"], f"{self.r['depth']} reading",
                                               "\n\n".join(self.notes + ["**Scorecard**\n\n" + "\n".join(
                                                   f"- {line}" for line in lines)]))
        self.entry_ = entry
        self.show_results(checks)

    def show_results(self, checks):
        self.clear()
        ok = multipass.on_target(checks)
        self.app.say("Saved to your practice log.")
        self.title("On target." if ok else "Not on target yet.",
                   "Every check met." if ok else "Change one thing next time. Only one, so you can tell what worked.")
        for row, met in checks:
            mark, color = {True: ("✓", GOOD), False: ("✗", BAD), None: ("–", DIM)}[met]
            self.text(f"{mark}  {row['check']}  (target: {row['target']})", 11, color, pady=0)
        faults = multipass.faults_for(self.m, checks)
        if faults:
            self.text("Fault finder", 12, bold=True, pady=(10, 2))
            for flt in faults[:3]:
                self.text(f"{flt['symptom']}. Likely cause: {flt['cause'][0].lower()}{flt['cause'][1:]}. "
                          f"Next time: {flt['change'][0].lower()}{flt['change'][1:]}.", 10, pady=(0, 3))
        r = self.row(pady=(10, 2))
        tk.Label(r, text="The one thing I'll change next time", bg=BG, fg=FG, font=(FONT, 11)).pack(side="left")
        self.change = tk.StringVar(value=faults[0]["change"] if faults else "")
        tk.Entry(r, textvariable=self.change, font=(FONT, 12), relief="solid", bd=1).pack(
            side="left", fill="x", expand=True, padx=8, ipady=3)
        rec, why = multipass.recommend(self.m, self.log)
        self.text(f"Next reading: {rec}. {why}", 11, DIM, pady=(6, 0))
        self.text("Now use it within the day: tell someone what it argues, or write five lines on how you'll apply "
                  "it.", 11, pady=(4, 0))
        r = self.row(pady=12)
        self.button(r, "Save and go back", self.save_change).pack(side="left")
        self.button(r, "Open the notes", lambda: open_path(self.note_path), primary=False).pack(side="left", padx=8)

    def save_change(self):
        self.entry_["change"] = self.change.get().strip()
        multipass.save_log(self.log)
        self.home()

    def unbind_keys(self):
        pass


# ------------------------------------------------------------------ Flashcards
def card_files():
    MY_CARDS.mkdir(parents=True, exist_ok=True)
    return sorted(MY_CARDS.glob("*.txt")) + sorted((HERE / "cards").glob("*.txt"))


class CardsPage(Page):
    HELP = ("Flashcards\n\n1. Make a card file with 'New card file' (or use the example).\n"
            "2. Add cards: type a question and its answer and press Add card.\n"
            "3. Press Review. Say the answer to yourself, press Space to see it, then 1 if you missed it or 2 if you "
            "had it.\n\nCards you know come back after 1, 2, 4, 8, 16, then 32 days. Missed cards come back "
            "tomorrow and once more today.")
    HINT = "Pick a card file, then press Review."

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.home()

    def home(self):
        self.unbind_keys()
        self.clear()
        self.title("Flashcards", "Keep facts for good with a few minutes a day. Only the cards that are due show up.")
        self.steps(["Pick a card file below, or make a new one.",
                    "Add cards: a question and its answer.",
                    "Press Review. Answer in your head, press Space, then 1 = missed it, 2 = had it.",
                    "Come back tomorrow. Cards you know show up less and less often."])
        today = dt.date.today()
        self.review_btns = []
        for f in card_files():
            cs = cards.parse(f.read_text(encoding="utf-8"))
            prog = load_json(self.state_file(f), {})
            due = len(cards.due(cs, prog, today))
            r = self.card()
            tk.Label(r, text=f.stem.replace("-", " ").capitalize(), bg=PANEL, fg=FG, font=(FONT, 12, "bold")).pack(
                side="left", padx=14, pady=10)
            tk.Label(r, text=f"{len(cs)} cards  ·  {due} due today", bg=PANEL, fg=GOOD if due else DIM,
                     font=(FONT, 11)).pack(side="left")
            b = self.button(r, "Review", lambda f=f: self.review(f), state="normal" if due else "disabled")
            b.pack(side="right", padx=(4, 10), pady=6)
            self.review_btns.append((f, b))
            self.button(r, "Add cards", lambda f=f: self.adder(f), primary=False).pack(side="right", padx=4)
            self.button(r, "Edit file", lambda f=f: open_path(f), primary=False).pack(side="right", padx=4)
        self.button(self.row(pady=10), "+  New card file", self.new_file, primary=False).pack(side="left")

    def hidden(self):
        self.unbind_keys()
        self.home()

    def state_file(self, f):
        return DATA / "cards" / f"{f.stem}-{cards.key(str(f.resolve()))}.json"

    def new_file(self):
        name = tk.simpledialog.askstring("New card file", "What are these cards about?", parent=self)
        if not name:
            return
        f = MY_CARDS / (slug(name) + ".txt")
        if not f.exists():
            f.write_text(f"# {name}\n# One card per line:  question :: answer\n", encoding="utf-8")
        self.adder(f)

    def adder(self, f):
        self.clear()
        self.title(f"Add cards: {f.stem.replace('-', ' ')}",
                   "Type a question and its answer. Press Enter in the answer box to add it and start the next one.")
        q, a = tk.StringVar(), tk.StringVar()
        for label, var in (("Question", q), ("Answer", a)):
            r = self.row()
            tk.Label(r, text=label, bg=BG, fg=FG, font=(FONT, 12), width=10, anchor="w").pack(side="left")
            e = tk.Entry(r, textvariable=var, font=(FONT, 13), relief="solid", bd=1)
            e.pack(side="left", fill="x", expand=True, ipady=5)
            if label == "Question":
                first = e
            else:
                e.bind("<Return>", lambda ev: add())
        added = self.text("", 11, GOOD)

        def add():
            if not (q.get().strip() and a.get().strip()):
                self.app.say("Both a question and an answer, please.")
                return
            with open(f, "a", encoding="utf-8") as fh:
                fh.write(f"{q.get().strip().replace('::', ':')} :: {a.get().strip()}\n")
            added.config(text=f"Added: {q.get().strip()}")
            q.set("")
            a.set("")
            first.focus_set()
        r = self.row(pady=12)
        self.button(r, "Add card", add).pack(side="left")
        self.button(r, "Done", self.home, primary=False).pack(side="left", padx=8)
        first.focus_set()

    def review(self, f):
        self.file = f
        self.cards = cards.parse(f.read_text(encoding="utf-8"))
        self.progress = load_json(self.state_file(f), {})
        self.queue = cards.due(self.cards, self.progress, dt.date.today())
        random.shuffle(self.queue)
        self.retry, self.count, self.missed = set(), 0, 0
        self.app.bind("<space>", lambda e: self.reveal())
        self.app.bind("1", lambda e: self.answer(False))
        self.app.bind("2", lambda e: self.answer(True))
        self.show_card()

    def unbind_keys(self):
        for k in ("<space>", "1", "2"):
            self.app.unbind(k)

    def show_card(self):
        self.clear()
        self.revealed = False
        if not self.queue:
            self.unbind_keys()
            self.title("All caught up.", f"Reviewed {self.count}, missed {self.missed}. Come back tomorrow.")
            self.button(self.row(), "Back to card files", self.home).pack(side="left")
            return
        self.text(f"{len(self.queue)} left today  ·  {self.file.stem.replace('-', ' ')}", 11, DIM)
        c = self.card(pady=20)
        tk.Label(c, text=self.queue[0][0], bg=PANEL, fg=FG, font=(FONT, 20, "bold"), wraplength=700).pack(pady=(40, 10))
        self.ans = tk.Label(c, text="", bg=PANEL, fg=ACCENT, font=(FONT, 17), wraplength=700)
        self.ans.pack(pady=(0, 40))
        self.r = self.row(pady=10)
        self.button(self.r, "Show answer  (Space)", self.reveal).pack()
        self.button(self.row(pady=20), "Stop for today", self.home, primary=False).pack(side="left")
        self.app.say("Say the answer to yourself first, then press Space.")

    def reveal(self):
        if self.revealed or not self.queue:
            return
        self.revealed = True
        self.ans.config(text=self.queue[0][1])
        for w in self.r.winfo_children():
            w.destroy()
        tk.Button(self.r, text="1   Missed it", command=lambda: self.answer(False), bg=BAD, fg="white", relief="flat",
                  font=(FONT, 12, "bold"), padx=18, pady=8).pack(side="left", padx=8)
        tk.Button(self.r, text="2   Had it", command=lambda: self.answer(True), bg=GOOD, fg="white", relief="flat",
                  font=(FONT, 12, "bold"), padx=18, pady=8).pack(side="left", padx=8)
        self.app.say("Be honest: 1 if you missed it, 2 if you had it.")

    def answer(self, got):
        if not self.revealed:
            return
        q, a = self.queue.pop(0)
        if q not in self.retry:
            cards.grade(self.progress, q, got, dt.date.today())
            save_json(self.state_file(self.file), self.progress)
            self.count += 1
            self.missed += not got
        if not got:
            self.retry.add(q)
            self.queue.append((q, a))
        self.show_card()


# ------------------------------------------------------------------ Quiz
def deck_files():
    MY_DECKS.mkdir(parents=True, exist_ok=True)
    return sorted(MY_DECKS.glob("*.json")) + sorted((HERE / "decks").glob("*.json"))


DECK_TEMPLATE = {"title": "My book", "questions": [
    {"q": "Write the question here?", "options": ["The right answer", "A wrong answer", "Another wrong answer"],
     "answer": 0, "why": "Why it's right, and the page it's on."}]}


class QuizPage(Page):
    HELP = ("Quiz\n\n1. Pick a deck and press Start.\n2. Click an answer (or press 1-4), then Check.\n"
            "3. You see the right answer and why. Press Next.\n4. At the end, 'Missed questions' drills only the ones "
            "you got wrong.\n\nMake your own deck with 'New deck': it opens a file you fill in. Answers are "
            "shuffled every time, so you can't learn the positions.")
    HINT = "Pick a deck and press Start."

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.home()

    def home(self):
        self.app.unbind("<Key>")
        self.clear()
        self.title("Quiz", "Test yourself on a book. Every answer shows why it's right.")
        self.steps(["Pick a deck below and press Start.",
                    "Choose an answer, press Check, read why.",
                    "At the end, drill just the ones you missed."])
        hist = load_json(quiz.HISTORY, {})
        self.start_btns = []
        seen = set()
        for f in deck_files():
            try:
                title, qs = quiz.load_deck(f)
            except (ValueError, OSError) as e:
                self.text(f"{f.name}: can't read it ({e})", 11, BAD)
                continue
            if title in seen:  # a bundled deck you also have your own copy of: yours wins
                continue
            seen.add(title)
            h = hist.get(title, {})
            last = h.get("last")
            r = self.card()
            tk.Label(r, text=title, bg=PANEL, fg=FG, font=(FONT, 12, "bold")).pack(side="left", padx=14, pady=10)
            info = f"{len(qs)} questions" + (f"  ·  last score {last['score']}/{last['total']}" if last else "")
            tk.Label(r, text=info, bg=PANEL, fg=DIM, font=(FONT, 11)).pack(side="left")
            b = self.button(r, "Start", lambda t=title, q=qs: self.start(t, q))
            b.pack(side="right", padx=(4, 10), pady=6)
            self.start_btns.append(b)
            wrong = [q for q in qs if q["q"] in set(h.get("missed", []))]
            if wrong:
                self.button(r, f"Missed questions ({len(wrong)})", lambda t=title, q=wrong: self.start(t, q),
                            primary=False).pack(side="right", padx=4)
            if f.parent == MY_DECKS:
                self.button(r, "Edit", lambda f=f: open_path(f), primary=False).pack(side="right", padx=4)
        self.button(self.row(pady=10), "+  New deck", self.new_deck, primary=False).pack(side="left")

    def hidden(self):
        self.app.unbind("<Key>")
        self.home()

    def new_deck(self):
        name = tk.simpledialog.askstring("New deck", "Which book is this deck for?", parent=self)
        if not name:
            return
        f = MY_DECKS / (slug(name) + ".json")
        if not f.exists():
            d = json.loads(json.dumps(DECK_TEMPLATE))
            d["title"] = name
            f.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
        open_path(f)
        messagebox.showinfo("New deck", f"The deck file is open in your text editor:\n{f}\n\n"
                                        "Copy the example question for each new one. 'answer' is the position of the "
                                        "right option, counting from 0. Save it, then come back here.")
        self.home()

    def start(self, title, qs):
        self.deck_title = title
        self.order = random.sample(qs, len(qs))
        self.i, self.results = 0, []
        self.app.bind("<Key>", self.key)
        self.show()

    def show(self):
        self.clear()
        self.answered, self.sel = False, None
        q = self.order[self.i]
        sh = random.sample(list(enumerate(q["options"])), len(q["options"]))
        self.opts = [t for _, t in sh]
        self.correct = [k for k, _ in sh].index(q["answer"])
        score = sum(r for _, r in self.results)
        self.text(f"Question {self.i + 1} of {len(self.order)}  ·  score {score}", 11, DIM)
        self.text(q["q"], 17, bold=True, pady=(0, 12))
        self.btns = []
        self.choices = tk.Frame(self.body, bg=BG)
        self.choices.pack(fill="x")
        for k, t in enumerate(self.opts):
            b = tk.Button(self.choices, text=f"  {k + 1}.  {t}", anchor="w", justify="left", wraplength=720, bg=PANEL,
                          fg=FG, relief="solid", bd=1, font=(FONT, 12), padx=10, pady=8, cursor="hand2",
                          command=lambda k=k: self.pick(k))
            b.pack(fill="x", pady=3)
            self.btns.append(b)
        self.fb = self.text("", 12, pady=(10, 4))
        r = self.row(pady=8)
        self.button(r, "Quit quiz", self.home, primary=False).pack(side="left")
        self.act = self.button(r, "Check answer", self.advance, state="disabled")
        self.act.pack(side="right")
        self.app.say("Click an answer or press its number, then Check (Enter).")

    def pick(self, k):
        if self.answered:
            return
        self.sel = k
        for j, b in enumerate(self.btns):
            b.config(bg="#dbe4ff" if j == k else PANEL)
        self.act.config(state="normal")

    def advance(self):
        if self.sel is None:
            return
        q = self.order[self.i]
        if not self.answered:
            self.answered = True
            right = self.sel == self.correct
            self.results.append((q, right))
            for j, b in enumerate(self.btns):
                b.config(bg="#d3f9d8" if j == self.correct else "#ffe3e3" if j == self.sel else PANEL)
            head = "Right." if right else f"Not quite. The answer is {self.correct + 1}."
            self.fb.config(text=f"{head}  {q['why']}".strip(), fg=GOOD if right else BAD)
            self.act.config(text="Next question  →" if self.i + 1 < len(self.order) else "See my score")
        elif self.i + 1 < len(self.order):
            self.i += 1
            self.show()
        else:
            self.done()

    def done(self):
        self.app.unbind("<Key>")
        save_json(quiz.HISTORY, quiz.record(load_json(quiz.HISTORY, {}), self.results))
        score = sum(r for _, r in self.results)
        self.clear()
        self.title(f"Score: {score} of {len(self.results)}")
        missed = [q for q, r in self.results if not r]
        if missed:
            self.text("The ones you missed:", 12, DIM)
            for q in missed:
                self.text(f"•  {q['q']}\n    {q['options'][q['answer']]}", 11, pady=(0, 6))
        else:
            self.text("A perfect score.", 13, GOOD)
        r = self.row(pady=14)
        self.button(r, "Back to decks", self.home).pack(side="left")
        if missed:
            self.button(r, "Drill the missed ones", lambda: self.start(self.deck_title, missed),
                        primary=False).pack(side="left", padx=8)

    def key(self, e):
        if e.char and e.char.isdigit() and 1 <= int(e.char) <= len(getattr(self, "opts", [])):
            self.pick(int(e.char) - 1)
        elif e.keysym == "Return":
            self.advance()


# ------------------------------------------------------------------ Speed Reader
SAMPLE = ("Paste any text here, or open a file. This is a sample so you can try it. The words will flash one at a "
          "time in the same spot, so your eyes don't have to move along the line. Press Space to pause. Press the "
          "left arrow to go back a sentence whenever you lose the thread. Start slow, around 250 words a minute, "
          "and speed up once it feels easy. For hard material, read normally: being able to look back matters "
          "more than speed.")


class ReaderPage(Page):
    HELP = ("Speed Reader\n\n1. Paste text into the box or press Open a file (.txt or .md).\n"
            "2. Set the speed. 250 is a comfortable start.\n3. Press Start reading.\n\n"
            "While reading: Space pauses, Left goes back a sentence, Right skips ahead, Up/Down change speed, "
            "Esc stops.\n\nUse it for light reading. On hard material you understand less when you can't glance "
            "back, so read those normally.")
    HINT = "Paste text or open a file, then press Start reading."

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.wpm = tk.IntVar(value=250)
        self.job = None
        self.home()

    def home(self, text=None):
        self.stop()
        self.clear()
        self.title("Speed Reader", "Words flash one at a time in the same spot. Good for light reading.")
        self.steps(["Paste text below, or open a .txt or .md file.",
                    "Pick a speed (250 is comfortable to start).",
                    "Press Start reading. Space pauses, Left goes back a sentence, Esc stops."])
        self.box = tk.Text(self.body, font=(FONT, 12), wrap="word", relief="solid", bd=1, height=9, padx=8, pady=6)
        self.box.pack(fill="both", expand=True)
        self.box.insert("1.0", text or SAMPLE)
        r = self.row(pady=10)
        self.button(r, "Open a file…", self.open_file, primary=False).pack(side="left")
        self.button(r, "Clear", lambda: self.box.delete("1.0", "end"), primary=False).pack(side="left", padx=6)
        tk.Label(r, text="   Words a minute", bg=BG, fg=FG, font=(FONT, 11)).pack(side="left")
        tk.Scale(r, from_=100, to=900, resolution=25, orient="horizontal", variable=self.wpm, length=220, bg=BG,
                 highlightthickness=0).pack(side="left", padx=6)
        self.start_b = self.button(r, "Start reading  ▶", self.start)
        self.start_b.pack(side="right")

    def hidden(self):
        if hasattr(self, "canvas") and self.canvas.winfo_exists():
            self.home(self.source)

    def open_file(self):
        p = filedialog.askopenfilename(filetypes=[("Text", "*.txt *.md"), ("All files", "*")])
        if p:
            self.box.delete("1.0", "end")
            self.box.insert("1.0", Path(p).read_text(encoding="utf-8", errors="replace"))

    def start(self):
        self.source = self.box.get("1.0", "end")
        self.ws = reader.words(self.source)
        if not self.ws:
            self.app.say("There's no text to read yet.")
            return
        self.starts = reader.sentence_starts(self.ws)
        self.clear()
        self.status = self.text("", 11, DIM)
        self.canvas = tk.Canvas(self.body, bg=PANEL, highlightthickness=1, highlightbackground=LINE, height=220)
        self.canvas.pack(fill="x", pady=10)
        r = self.row()
        self.pause_btn = self.button(r, "Pause  (Space)", self.toggle)
        self.pause_btn.pack(side="left")
        self.button(r, "◀ Back a sentence", lambda: self.jump(-1), primary=False).pack(side="left", padx=6)
        self.button(r, "Ahead ▶", lambda: self.jump(1), primary=False).pack(side="left")
        self.button(r, "Stop  (Esc)", lambda: self.home(self.source), primary=False).pack(side="right")
        for k, fn in (("<space>", lambda e: self.toggle()), ("<Left>", lambda e: self.jump(-1)),
                      ("<Right>", lambda e: self.jump(1)), ("<Up>", lambda e: self.speed(25)),
                      ("<Down>", lambda e: self.speed(-25)), ("<Escape>", lambda e: self.home(self.source))):
            self.app.bind(k, fn)
        self.i, self.paused = 0, False
        self.app.say("Space pauses. Left goes back a sentence. Up and Down change the speed. Esc stops.")
        self.job = self.after(600, self.tick)

    def stop(self):
        if self.job:
            self.after_cancel(self.job)
            self.job = None
        for k in ("<space>", "<Left>", "<Right>", "<Up>", "<Down>", "<Escape>"):
            self.app.unbind(k)

    def draw(self):
        c = self.canvas
        c.delete("all")
        w = self.ws[self.i]
        k = reader.focus_index(w)
        cx, cy = max(c.winfo_width(), 600) // 2, 110
        font = (FONT, 40)
        left = c.create_text(0, cy, text=w[:k], font=font, anchor="e", fill=FG)
        mid = c.create_text(0, cy, text=w[k:k + 1], font=font, anchor="w", fill=BAD)
        right = c.create_text(0, cy, text=w[k + 1:], font=font, anchor="w", fill=FG)
        box = c.bbox(mid)
        mw = (box[2] - box[0]) if box and w[k:k + 1] else 0
        c.coords(left, cx - mw / 2, cy)
        c.coords(mid, cx - mw / 2, cy)
        c.coords(right, cx + mw / 2, cy)
        c.create_line(cx, cy - 50, cx, cy - 36, fill=DIM, width=2)
        c.create_line(cx, cy + 36, cx, cy + 50, fill=DIM, width=2)
        left_min = (len(self.ws) - self.i) / self.wpm.get()
        self.status.config(text=f"{self.wpm.get()} words a minute   ·   word {self.i + 1} of {len(self.ws)}   ·   "
                                f"about {left_min:.0f} min left" + ("   ·   PAUSED" if self.paused else ""))

    def tick(self):
        self.job = None
        if self.paused:
            return
        self.draw()
        if self.i + 1 < len(self.ws):
            delay = reader.delay_ms(self.ws[self.i], self.wpm.get())
            self.i += 1
            self.job = self.after(delay, self.tick)
        else:
            self.paused = True
            self.pause_btn.config(text="Read again")
            self.app.say("Done. Press Read again, or Stop to go back to the text.")

    def toggle(self):
        if self.paused and self.i + 1 >= len(self.ws):
            self.i = 0
        self.paused = not self.paused
        if self.job:
            self.after_cancel(self.job)
            self.job = None
        self.pause_btn.config(text="Resume  (Space)" if self.paused else "Pause  (Space)")
        if self.paused:
            self.i = max(0, self.i - 1)
            self.draw()
        else:
            self.tick()

    def jump(self, step):
        cur = max(s for s in self.starts if s <= max(0, self.i - 1))
        n = self.starts.index(cur) + step
        self.i = self.starts[min(max(n, 0), len(self.starts) - 1)]
        if self.paused:
            self.draw()

    def speed(self, d):
        self.wpm.set(min(900, max(100, self.wpm.get() + d)))
        if self.paused:
            self.draw()


# ------------------------------------------------------------------ Typing
class TypingPage(Page):
    HELP = ("Typing: learn Colemak\n\nColemak is a keyboard layout that puts the most used letters under your "
            "fingers, so your hands move less than on QWERTY.\n\nYou don't change any settings: type on your normal "
            "keyboard and this page reads each key as its Colemak letter. The picture shows where each letter is.\n\n"
            "1. Pick lesson 1 and press Start.\n2. Type the line shown. The blue letter is the next one; red means "
            "you pressed the wrong key.\n3. Move to the next lesson when you're above 95% accuracy.")
    HINT = "Pick a lesson and press Start."

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.home()

    def home(self):
        self.app.unbind("<Key>")
        self.clear()
        self.title("Typing: learn Colemak",
                   "Colemak puts the most used letters under your fingers. Learn it here without changing any settings: "
                   "type on your normal keyboard and each key is read as its Colemak letter.")
        self.steps(["Pick a lesson. Lesson 1 is the home row only.",
                    "Type the line. The blue letter is next; red means a wrong key.",
                    "Move on once your accuracy stays above 95%."])
        self.start_btns = []
        for i, (name, letters) in enumerate(colemak.LESSONS):
            r = self.card()
            tk.Label(r, text=f"Lesson {i + 1}: {name}", bg=PANEL, fg=FG, font=(FONT, 12, "bold")).pack(
                side="left", padx=14, pady=10)
            tk.Label(r, text="letters: " + " ".join(letters), bg=PANEL, fg=DIM, font=("Monospace", 11)).pack(side="left")
            b = self.button(r, "Start", lambda i=i: self.start(i))
            b.pack(side="right", padx=10, pady=6)
            self.start_btns.append(b)

    def hidden(self):
        self.home()

    def start(self, lesson):
        self.S = dict(lesson=lesson, text=colemak.lesson_words(lesson), pos=0, bad=False, start=0, chars=0, total=0,
                      errors=0)
        self.clear()
        self.text(f"Lesson {lesson + 1}: {colemak.LESSONS[lesson][0]}", 14, bold=True)
        self.stats = self.text("", 12, DIM)
        self.line = tk.Text(self.body, height=2, font=("Monospace", 26), wrap="word", bg=PANEL, relief="solid", bd=1,
                            padx=12, pady=10, cursor="arrow")
        self.line.tag_config("done", foreground=GOOD)
        self.line.tag_config("cur", background="#bac8ff")
        self.line.tag_config("bad", background="#ffc9c9")
        self.line.pack(fill="x", pady=10)
        self.kb = tk.Canvas(self.body, width=690, height=200, bg=BG, highlightthickness=0)
        self.kb.pack()
        self.text("Big letter = Colemak. Small letter = the key printed on your keyboard. "
                  "Underlined = where your index fingers rest.", 10, DIM)
        r = self.row()
        self.button(r, "Back to lessons", self.home, primary=False).pack(side="left")
        self.app.bind("<Key>", self.key)
        self.app.say("Just start typing.")
        self.render()

    def render(self):
        S = self.S
        letters, text, pos = colemak.LESSONS[S["lesson"]][1], S["text"], S["pos"]
        mins = (time.time() - S["start"]) / 60 if S["start"] else 0
        wpm = round(S["chars"] / 5 / mins) if mins else 0
        acc = round(100 * (S["total"] - S["errors"]) / S["total"]) if S["total"] else 100
        self.stats.config(text=f"Speed {wpm} words a minute    Accuracy {acc}%")
        self.line.config(state="normal")
        self.line.delete("1.0", "end")
        self.line.insert("1.0", text[:pos], "done", text[pos], "bad" if S["bad"] else "cur", text[pos + 1:])
        self.line.config(state="disabled")
        kb = self.kb
        kb.delete("all")
        for r, row in enumerate(colemak.ROWS):
            for j, q in enumerate(row):
                c, x, y = colemak.TO_CM[q], 10 + r * 25 + j * 64, 5 + r * 64
                kb.create_rectangle(x, y, x + 58, y + 58, fill="#bac8ff" if c == text[pos] else PANEL, outline=LINE)
                kb.create_text(x + 29, y + 24, text=c, fill=FG if c in letters else "#adb5bd", font=(FONT, 20))
                kb.create_text(x + 29, y + 47, text=q.upper(), fill=DIM, font=(FONT, 9))
                if c in "tn":
                    kb.create_line(x + 20, y + 55, x + 38, y + 55, fill=FG, width=2)

    def key(self, e):
        k = (e.char or "").lower()
        ch = " " if k == " " else colemak.TO_CM.get(k)
        if not ch:
            return
        S = self.S
        S["start"] = S["start"] or time.time()
        S["total"] += 1
        if ch == S["text"][S["pos"]]:
            S.update(pos=S["pos"] + 1, chars=S["chars"] + 1, bad=False)
            if S["pos"] == len(S["text"]):
                S.update(text=colemak.lesson_words(S["lesson"]), pos=0)
        else:
            S.update(errors=S["errors"] + 1, bad=True)
        self.render()


def alive(w):
    try:
        return w is not None and bool(w.winfo_exists())
    except tk.TclError:
        return False


def tutorial(app):
    pg = app.page
    first = lambda xs: xs[0][1] if xs and isinstance(xs[0], tuple) else (xs[0] if xs else None)
    in_reading = lambda: alive(getattr(pg("multipass"), "clock", None))
    return [
        {"title": "Welcome to Learning Kit", "target": lambda: app.tour_button,
         "text": "Learning Kit is for reading nonfiction fast and still remembering it. This "
                 "tutorial walks through every tool. At each step you do one real thing. It takes about five "
                 "minutes.",
         "do": "read this, then click Next. The Tutorial button runs it again any time."},
        {"title": "Five tools, one idea", "page": "home", "target": lambda: pg("home").grid,
         "text": "Most of a nonfiction book is not what you need, and reading it once is a weak way to keep what "
                 "is. Multi-Pass Reading finds the parts that matter and pulls them back out of your head before "
                 "you close the book. Flashcards and Quiz keep single facts, spaced over days. The Speed Reader is "
                 "for light reading. Typing is a bonus: learn a faster keyboard layout.",
         "do": "click Next."},
        {"title": "Multi-Pass: add something to read", "page": "multipass", "target": lambda: pg("multipass").bottom,
         "text": "Multi-Pass Reading takes a nonfiction text through short timed passes, each with one job: aim, "
                 "survey, scan, question, hunt, and lock it in. It starts with a queue of what you plan to read.",
         "do": "type the title of something you want to read (or any title to practise), then click Add to queue.",
         "start": lambda: len(pg("multipass").queue), "check": lambda n: len(pg("multipass").queue) > n},
        {"title": "Plan it", "page": "multipass",
         "target": lambda: (pg("multipass").start_btns or [(None, None)])[-1][1],
         "text": "Each reading starts with a plan. If the app doesn't know your normal reading speed yet, it asks "
                 "once; the workbook's Unit 0 measures it.",
         "do": "click Start next to it.", "check": lambda _: alive(getattr(pg("multipass"), "go", None))},
        {"title": "Length and depth", "target": lambda: getattr(pg("multipass"), "preview", None),
         "text": "Give the pages, or the words for an article, and pick a depth. The budget is your normal reading "
                 "time ÷ 2 for Mastery, ÷ 3 for Working, ÷ 6 for Gist, and this shows how it splits between the "
                 "passes. The recommended depth comes from your own scores.",
         "do": "type a page count, look at the pass times, then click Start pass 0.",
         "check": lambda _: in_reading()},
        {"title": "One pass at a time", "target": lambda: pg("multipass").box,
         "text": "The top says what this pass is for and how to do it; the clock gives it a limit, so you don't slide "
                 "into reading every word. What you type goes into a notes file for the text.",
         "do": "type one line, for example your aim.",
         "check": lambda _: in_reading() and pg("multipass").box.get("1.0", "end").strip() != ""},
        {"title": "Next pass, or stop for now", "target": lambda: pg("multipass").step_row,
         "text": "'Next pass' saves your note and moves on. If a pass runs over, the time comes out of the hunt, "
                 "never the lock-in. At the end you score the reading with six checks, and the scores set the depth "
                 "of your next one. 'Stop and go back' keeps what you typed and logs nothing.",
         "do": "click Stop and go back for now. You'll do a real reading after the tutorial.",
         "check": lambda _: not in_reading()},
        {"title": "Flashcards", "page": "cards", "target": lambda: first(pg("cards").review_btns),
         "text": "For facts you want to keep, like a name, a date or a formula. A card file is plain text, one "
                 "'question :: answer' per line. Only the cards that are due show up.",
         "do": "click Review on the first card file.",
         "check": lambda _: alive(getattr(pg("cards"), "ans", None))},
        {"title": "Answer in your head first", "target": lambda: pg("cards").r,
         "text": "Say the answer to yourself, then press Space to see it. Then be honest: 1 if you missed it, 2 if "
                 "you had it. A card you know comes back in 1, 2, 4, 8, 16, then 32 days. One you miss comes back "
                 "today and again tomorrow.",
         "do": "press Space, then 1 or 2.",
         "start": lambda: getattr(pg("cards"), "count", 0),
         "check": lambda n: getattr(pg("cards"), "count", 0) > n},
        {"title": "Quiz", "page": "quiz", "target": lambda: first(pg("quiz").start_btns),
         "text": "Multiple choice on a book, with the reason after every answer. At the end you can drill just the "
                 "ones you missed. The Multi-Pass decks follow the workbook, one deck per unit.",
         "do": "click Start.", "check": lambda _: alive(getattr(pg("quiz"), "choices", None))},
        {"title": "Pick, check, read why", "target": lambda: pg("quiz").choices,
         "text": "The options are shuffled every time, so you can't learn the positions.",
         "do": "click an answer (or press its number), then Check answer.",
         "check": lambda _: getattr(pg("quiz"), "answered", False)},
        {"title": "Speed Reader", "page": "reader", "target": lambda: pg("reader").start_b,
         "text": "Words flash one at a time in the same spot. It feels fast, but you can't glance back, and on hard "
                 "text that costs you understanding. So use it for light reading only. Left arrow jumps back a "
                 "sentence and Space pauses.",
         "do": "click Start reading, watch a few words, then press Esc.",
         "check": lambda _: alive(getattr(pg("reader"), "canvas", None))},
        {"title": "Typing: Colemak", "page": "typing", "target": lambda: first(pg("typing").start_btns),
         "text": "Colemak is a keyboard layout that keeps your most used letters under your fingers. You learn it "
                 "here without changing any settings: each key you press is read as its Colemak letter.",
         "do": "click Start on lesson 1.", "check": lambda _: alive(getattr(pg("typing"), "line", None))},
        {"title": "Just type", "target": lambda: pg("typing").line,
         "text": "Blue is the next letter. Red means a wrong key. The keyboard picture shows where each letter is.",
         "do": "type five letters.", "check": lambda _: getattr(pg("typing"), "S", {}).get("total", 0) >= 5},
        {"title": "You're ready", "page": "multipass", "target": lambda: app.tour_button,
         "text": "Your text is waiting in the queue. Read it now or later today; every reading you score counts "
                 "toward twenty hours of practice.\n\nF1 on any page shows help for that page.",
         "do": "click Done."},
    ]


def main(first="home"):
    app = App("Learning Kit", "Read a book. Remember it.", ACCENT, ABOUT, class_name="LearningKit")
    app.add_page("home", "Home", Home)
    app.add_page("multipass", "Multi-Pass Reading", MultiPassPage)
    app.add_page("cards", "Flashcards", CardsPage)
    app.add_page("quiz", "Quiz", QuizPage)
    app.add_page("reader", "Speed Reader", ReaderPage)
    app.add_page("typing", "Typing", TypingPage)
    icon = HERE / "icon.png"
    if icon.exists():
        app.iconphoto(True, tk.PhotoImage(file=str(icon)))
    app.set_tutorial(lambda: tutorial(app), DATA / "settings.json", version=2)
    app.run(first)


if __name__ == "__main__":
    handle_cli()
    main(sys.argv[1] if len(sys.argv) > 1 else "home")
