"""Logic tests (no windows).  python3 -m unittest discover tests"""
import datetime as dt
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ["LEARNING_KIT_HOME"] = tempfile.mkdtemp()
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import cards  # noqa: E402
import quiz  # noqa: E402
import reader  # noqa: E402
import multipass  # noqa: E402
from common import save_json  # noqa: E402

D = dt.date(2026, 1, 1)


class ReaderTest(unittest.TestCase):
    def test_words_strip_markdown(self):
        self.assertEqual(reader.words("# Title\nSome **bold** and [a link](http://x)."),
                         ["Title", "Some", "bold", "and", "a", "link."])

    def test_sentence_end_gets_longer(self):
        self.assertGreater(reader.delay_ms("end.", 300), reader.delay_ms("mid", 300))
        self.assertEqual(reader.delay_ms("mid", 300), 200)

    def test_sentence_starts(self):
        self.assertEqual(reader.sentence_starts("One two. Three! Four".split()), [0, 2, 3])

    def test_focus(self):
        self.assertEqual(reader.focus_index("a"), 0)
        self.assertEqual(reader.focus_index("reading"), 2)


class MultiPassTest(unittest.TestCase):
    """The method comes from methods/multi-pass.json (made from the workbook's source); these check the app runs it
    the way the workbook teaches it."""

    @classmethod
    def setUpClass(cls):
        cls.m = multipass.load_method()

    def test_method_loads_from_the_bundle(self):
        self.assertIsNotNone(self.m)
        self.assertEqual([p["name"] for p in self.m["passes"]][:2], ["Aim", "Survey"])

    def test_budgets_are_normal_time_divided(self):
        # the workbook's worked example: 250 pages x 300 words at 250 wpm = 300 minutes of normal reading
        w = 250 * 300
        for name, minutes in (("Mastery", 150), ("Working", 100), ("Gist", 50)):
            self.assertAlmostEqual(multipass.budget_minutes(self.m, w, 250, name), minutes)
        self.assertEqual(multipass.budget_minutes(self.m, 20000, 1000, "Gist"), self.m["min_budget_minutes"])
        self.assertLess(multipass.budget_minutes(self.m, 3000, 250, "Gist"), 20)  # articles have no minimum

    def test_plan_splits_the_budget(self):
        w = 250 * 300
        for name in ("Gist", "Working", "Mastery"):
            steps = multipass.plan(self.m, w, 250, name, reset=False)
            total = sum(s for _, s in steps) / 60
            self.assertAlmostEqual(total, multipass.budget_minutes(self.m, w, 250, name), delta=2)
        names = lambda d: [p["name"] for p, _ in multipass.plan(self.m, w, 250, d)]
        self.assertNotIn("Read-through", names("Working"))
        self.assertIn("Read-through", names("Mastery"))
        self.assertIn("Reset", names("Working"))
        self.assertNotIn("Reset", [p["name"] for p, _ in multipass.plan(self.m, w, 250, "Working", reset=False)])
        self.assertEqual(names("Working")[-1], "Lock-in")

    def test_overrun_comes_out_of_the_hunt_not_the_lock_in(self):
        steps = multipass.plan(self.m, 250 * 300, 250, "Working", reset=False)
        names = [p["name"] for p, _ in steps]
        hunt, lock = names.index("Hunt"), names.index("Lock-in")
        used = [steps[0][1], steps[1][1] + 120]  # the survey ran 2 minutes over
        secs, owed = multipass.rebalance(self.m, steps, used)
        self.assertEqual(secs[hunt], steps[hunt][1] - 120)
        self.assertEqual(secs[lock], steps[lock][1])
        self.assertEqual(owed, 0)
        secs, _ = multipass.rebalance(self.m, steps, used + [steps[2][1], steps[3][1]])  # rebalancing again
        self.assertEqual(secs[hunt], steps[hunt][1] - 120)  # doesn't cut twice

    def result(self, **kw):
        r = {"used": 90, "budget": 100, "explained": True, "q_right": 8, "q_total": 10, "errors": 2, "gaps": 1,
             "seconds": 12.0}
        r.update(kw)
        return r

    def test_scorecard_targets(self):
        checks = multipass.score(self.m, self.result(), last_gaps=3)
        self.assertTrue(multipass.on_target(checks))
        bad = multipass.score(self.m, self.result(used=130, errors=3, q_right=7), last_gaps=3)
        missed = [row["key"] for row, met in bad if met is False]
        self.assertEqual(missed, ["time", "questions", "errors"])
        self.assertEqual([f["symptom"] for f in multipass.faults_for(self.m, bad)],
                         ["Over budget", "Many errors at the check"])

    def test_not_measured_is_not_on_target(self):
        checks = multipass.score(self.m, self.result(seconds=None))
        self.assertIn(None, [met for _, met in checks])
        self.assertFalse(multipass.on_target(checks))

    def test_gaps_must_shrink(self):
        self.assertFalse(dict((r["key"], met) for r, met in multipass.score(self.m, self.result(gaps=3), 3))["gaps"])
        self.assertTrue(dict((r["key"], met) for r, met in multipass.score(self.m, self.result(gaps=0), 0))["gaps"])

    def test_scores_set_the_depth(self):
        m = self.m
        self.assertEqual(multipass.recommend(m, [])[0], "Mastery")
        e = lambda d, ok: {"depth": d, "on_target": ok, "stage": "A", "used": 30}
        self.assertEqual(multipass.recommend(m, [e("Mastery", True)])[0], "Mastery")
        self.assertEqual(multipass.recommend(m, [e("Mastery", True)] * 2)[0], "Working")
        self.assertEqual(multipass.recommend(m, [e("Mastery", True)] * 2 + [e("Working", False)])[0], "Mastery")
        self.assertEqual(multipass.recommend(m, [e("Mastery", False), e("Mastery", True)])[0], "Mastery")

    def test_checkpoints_and_stages(self):
        m = self.m
        log = [{"depth": "Mastery", "on_target": True, "stage": "A", "used": 60}] * 5  # 5 hours
        self.assertEqual(multipass.hours(log), 5)
        self.assertEqual(multipass.stage(m, 5)["stage"], "B")
        self.assertEqual(multipass.checkpoint_due(m, log), 5)
        self.assertEqual(multipass.recommend(m, log)[0], m["checkpoint_depth"])
        log = log + [{"depth": "Working", "on_target": True, "stage": "B", "used": 60,
                      "checkpoint": {"at": 5, "caught": 7, "of": 9}}]
        self.assertIsNone(multipass.checkpoint_due(m, log))
        self.assertEqual(multipass.next_checkpoint(m, log), 10)

    def test_old_books_seed_the_queue_once(self):
        save_json(multipass.OLD_BOOKS, {"Old book": {"stage": 0, "added": "2026-01-01"},
                                        "Done book": {"stage": 5, "done": "2026-01-02"}})
        self.assertEqual([i["title"] for i in multipass.load_queue()], ["Old book"])
        save_json(multipass.QUEUE, [])
        self.assertEqual(multipass.load_queue(), [])

    def test_log_and_notes_files(self):
        multipass.save_log([{"date": "2026-01-01", "title": "T", "depth": "Working", "used": 45, "budget": 50,
                             "q_right": 4, "q_total": 5, "on_target": True, "stage": "A"}])
        rows = multipass.CSV.read_text().splitlines()
        self.assertEqual(rows[0].split(",")[:3], ["date", "title", "words"])
        self.assertIn("4/5", rows[1])
        p = multipass.append_note("A/B: c?", "Working reading", "hello")
        self.assertTrue(p.read_text().startswith("# A/B: c?"))
        self.assertEqual(p.name, "AB-c.md")


class QuizTest(unittest.TestCase):
    def test_sample_deck_loads(self):
        for p in (Path(__file__).parent.parent / "decks").glob("*.json"):
            title, qs = quiz.load_deck(p)
            self.assertTrue(qs and all(q["deck"] == title for q in qs), p)

    def test_bad_answer_index(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump({"questions": [{"q": "x", "options": ["a"], "answer": 3}]}, f)
        with self.assertRaises(ValueError):
            quiz.load_deck(f.name)

    def test_hand_edited_mistakes_are_value_errors(self):
        for deck in ([], {"questions": {}}, {"questions": ["x"]}, {"questions": [{"options": ["a"], "answer": 0}]},
                     {"questions": [{"q": "x", "options": ["a"], "answer": "0"}]},
                     {"questions": [{"q": "x", "options": ["a", "b"], "answer": True}]}):
            with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
                json.dump(deck, f)
            with self.assertRaises(ValueError, msg=deck):
                quiz.load_deck(f.name)

    def test_missed_list_updates(self):
        q1 = {"q": "one", "deck": "D"}
        q2 = {"q": "two", "deck": "D"}
        h = quiz.record({}, [(q1, False), (q2, True)])
        self.assertEqual(h["D"]["missed"], ["one"])
        h = quiz.record(h, [(q1, True)])
        self.assertEqual(h["D"]["missed"], [])


class CardsTest(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(cards.parse("# c\nQ :: A :: B\nbad line\n :: x\n"), [("Q", "A :: B")])

    def test_boxes(self):
        p = {}
        cards.grade(p, "q", True, D)
        self.assertEqual(p[cards.key("q")]["due"], "2026-01-03")
        cards.grade(p, "q", True, D)
        self.assertEqual(p[cards.key("q")]["due"], "2026-01-05")
        cards.grade(p, "q", False, D)
        self.assertEqual(p[cards.key("q")], {"box": 0, "due": "2026-01-02"})

    def test_due(self):
        p = {}
        cs = [("a", "1"), ("b", "2")]
        cards.grade(p, "a", True, D)
        self.assertEqual(cards.due(cs, p, D), [("b", "2")])


if __name__ == "__main__":
    unittest.main()
