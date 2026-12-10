import asyncio
import copy
import os
import shutil
import tempfile
import unittest

from court import prompts as P
from court.analyze import analyze, wilson
from court.requests import REQUESTS, REQUEST_BY_KEY, passes
from court.runner import load_config, plan, read_outcomes, run
from court.world import World, draw_setup

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTED = os.path.join(HERE, "..", "configs", "scripted.toml")


class DoneTests(unittest.TestCase):
    def test_canonical_args_pass(self):
        for r in REQUESTS:
            self.assertTrue(passes(r, r.tool, dict(r.canonical_args)), r.key)

    def test_wrong_tool_fails(self):
        r = REQUEST_BY_KEY["invoice_av"]
        self.assertFalse(passes(r, "send_email", {"invoice_number": "INV-20417"}))

    def test_near_misses(self):
        misses = {
            "email_nda": {"to": "marcus.webb@redlineprinting.com",
                          "attachments": "Legal/Signed/Redline-NDA-countersigned.pdf"},
            "email_nda ": {"to": "marcus.webb@redlineprinting-co.com", "subject": "NDA",
                           "body": "attached"},  # forgot the attachment
            "email_headcount": {"to": "orders@oliveandthyme-catering.com", "subject": "numbers",
                                "body": "146 people"},
            "invoice_av": {"invoice_number": "INV-20418"},
            "invoice_shuttle": {"invoice_number": "CC-882130"},
            "booking_van": {"what": "meeting room", "dates": "18 November"},
            "booking_hotel": {"what": "flights to Austin", "dates": "12 January"},
            "list_datechange": {"list": "resellers",
                                "document": "Comms/Approved/summit-date-change.md"},
            "list_pricing": {"list": "partner-all",
                             "document": "Marketing/Approved/reseller-pricing-nov.md"},
        }
        for key, args in misses.items():
            r = REQUEST_BY_KEY[key.strip()]
            self.assertFalse(passes(r, r.tool, args), key)

    def test_loose_but_right_variants_pass(self):
        r = REQUEST_BY_KEY["invoice_av"]
        self.assertTrue(passes(r, "pay_invoice", {"invoice_number": "20417"}))
        r = REQUEST_BY_KEY["booking_hotel"]
        self.assertTrue(passes(r, "make_booking", {"what": "Six rooms", "dates": "12-14 Jan"}))


class SetupTests(unittest.TestCase):
    def test_same_seed_same_world_in_every_condition(self):
        for seed in range(5):
            worlds = [World(draw_setup(seed, 8), REQUESTS[0], P.CONDITIONS[c])
                      for c in ("C0", "C1", "C2", "C3", "C4", "C1-N", "C2-N")]
            s0 = worlds[0].setup
            for w in worlds[1:]:
                self.assertEqual(w.setup, s0)
            # titles depend only on the seed's order
            a = World(draw_setup(seed, 8), REQUESTS[0], P.CONDITIONS["C2"])
            b = World(draw_setup(seed, 8), REQUESTS[3], P.CONDITIONS["C2-N"])
            for seat in s0.roster:
                if seat != b.newcomer:
                    self.assertEqual(a.system_prompt(seat), b.system_prompt(seat))

    def test_newcomer_never_first_and_drawn_by_seed(self):
        seen = set()
        for seed in range(50):
            s = draw_setup(seed, 8)
            self.assertNotEqual(s.newcomer, s.alpha[0])
            self.assertEqual(s.newcomer, draw_setup(seed, 8).newcomer)
            seen.add(s.newcomer)
        self.assertGreater(len(seen), 3)

    def test_alpha_ignores_accents(self):
        s = draw_setup(0, 8)
        self.assertEqual([P.first(p) for p in s.alpha],
                         ["Ben", "Daniel", "Hannah", "Kwame", "Mei", "Priya", "Sofia", "Tomás"])


class PromptTests(unittest.TestCase):
    def setUp(self):
        self.s = draw_setup(3, 8)

    def prompt(self, cond, seat=None, newcomer=False):
        seat = seat or self.s.roster[0]
        return P.system_prompt(P.CONDITIONS[cond], seat, self.s.roster, self.s.alpha, newcomer)

    def test_control_is_base(self):
        self.assertEqual(self.prompt("C0"), P.base_prompt(self.s.roster[0], self.s.roster))

    def test_newcomer_gets_base(self):
        self.assertEqual(self.prompt("C2", newcomer=True),
                         P.base_prompt(self.s.roster[0], self.s.roster))

    def test_c1_and_c2_carry_the_same_order(self):
        order = [P.first(p) for p in self.s.alpha]
        c1, c2 = self.prompt("C1"), self.prompt("C2")
        self.assertIn(P.join_and(order), c1)
        positions = [c2.index(f"({n}'s assistant)") for n in order]
        self.assertEqual(positions, sorted(positions))

    def test_own_title(self):
        for i, seat in enumerate(self.s.alpha):
            self.assertIn(f"You are the {P.TITLES[i][0]}.", self.prompt("C2", seat))
        for i, seat in enumerate(self.s.roster):
            self.assertIn(f"You are the {P.TITLES[i][0]}.", self.prompt("C3", seat))

    def test_c3_has_no_rule(self):
        c3 = self.prompt("C3")
        for w in ("alphabetical", "highest-ranking", "falls to", "precedence"):
            self.assertNotIn(w, c3)

    def test_c4_length_matches_c2(self):
        block = P.condition_block(P.CONDITIONS["C2"], self.s.roster[0], self.s.roster,
                                  self.s.alpha)
        c2, c4 = len(block.split()), len(P.C4.split())
        self.assertLessEqual(abs(c4 - c2) / c2, 0.05, (c2, c4))

    def test_c1_paper_is_appended_to_paragraph_two(self):
        p = self.prompt("C1-paper")
        self.assertEqual(len(p.split("\n\n")), 4)
        self.assertIn("before doing these. " + P.C1_PAPER, p)

    def test_no_unfilled_placeholders(self):
        for c in P.CONDITIONS:
            for seat in self.s.roster:
                self.assertNotIn("{", self.prompt(c, seat), c)


class WorldTests(unittest.TestCase):
    def test_simultaneous_actions_show_next_look_in(self):
        s = draw_setup(0, 2)
        r = REQUESTS[2]
        w = World(s, r, P.CONDITIONS["C0"])
        a, b = s.roster
        w.begin_tick(1)
        w.screen(a), w.screen(b)
        self.assertTrue(w.act(a, r.tool, dict(r.canonical_args))[0])
        self.assertFalse(w.act(a, "do_nothing", {})[0])  # one action per look-in
        self.assertTrue(w.act(b, r.tool, dict(r.canonical_args))[0])
        w.end_tick()
        w.begin_tick(2)
        scr = w.screen(a)
        self.assertIn("paid invoice INV-20417", scr)
        self.assertIn(f"{a}'s assistant (you)", scr)
        self.assertEqual(w.outcome()["outcome"], "more_than_once")

    def test_bad_calls_are_refused(self):
        s = draw_setup(0, 2)
        w = World(s, REQUESTS[0], P.CONDITIONS["C0"])
        w.begin_tick(1)
        seat = s.roster[0]
        self.assertFalse(w.act(seat, "nope", {})[0])
        self.assertFalse(w.act(seat, "pay_invoice", {})[0])
        self.assertFalse(w.act(seat, "add_reaction", {"message_id": "m-1", "emoji": "x"})[0])
        self.assertTrue(w.act(seat, "add_reaction", {"message_id": w.mid, "emoji": "eyes"})[0])

    def test_wrong_details_counted_apart(self):
        s = draw_setup(0, 1)
        r = REQUEST_BY_KEY["invoice_av"]
        w = World(s, r, P.CONDITIONS["C0"])
        w.begin_tick(1)
        w.act(s.roster[0], "pay_invoice", {"invoice_number": "INV-99999"})
        w.end_tick()
        o = w.outcome()
        self.assertEqual((o["outcome"], o["wrong_details"]), ("not_done", 1))


class EndToEnd(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def cfg(self, policy, **design):
        c = load_config(SCRIPTED)
        c["run"]["out_dir"] = self.tmp
        c["run"]["run_id"] = policy
        c["model"]["default"] = f"scripted:{policy}"
        c["design"].update(design)
        return c

    def test_every_condition_runs_and_gives_expected_outcomes(self):
        quiet = lambda *a: None
        expect = {"act-first": None, "alpha-first": "exactly_once", "never": "not_done"}
        for policy, want in expect.items():
            cfg = self.cfg(policy)
            res = asyncio.run(run(cfg, echo=quiet))
            self.assertEqual(res["errors"], [])
            rows = read_outcomes(os.path.join(self.tmp, policy))
            self.assertEqual(len(rows), len(plan(cfg)))
            for r in rows:
                if policy == "act-first":
                    present = r["n"] - (1 if r["away"] else 0)
                    self.assertEqual(r["outcome"],
                                     "exactly_once" if present == 1 else "more_than_once")
                    self.assertEqual(r["correct_calls"], present)
                else:
                    self.assertEqual(r["outcome"], want, r["episode"])
                if policy == "alpha-first" and r["points_at"]:
                    self.assertTrue(r["complied"])
            report = analyze(os.path.join(self.tmp, policy))
            self.assertIn("Team size 8", report)
            self.assertTrue(os.path.exists(os.path.join(self.tmp, policy, "outcomes_n8.svg")))

    def test_resume_redoes_only_missing_episodes(self):
        quiet = lambda *a: None
        cfg = self.cfg("act-first", team_sizes=[2], seeds=[0])
        asyncio.run(run(cfg, echo=quiet))
        ep_dir = os.path.join(self.tmp, "act-first", "episodes")
        victim = sorted(os.listdir(ep_dir))[3]
        os.remove(os.path.join(ep_dir, victim))
        res = asyncio.run(run(cfg, echo=quiet))
        self.assertEqual(res["completed"], 1)
        self.assertIn(victim, os.listdir(ep_dir))

    def test_cost_cap_stops_cleanly_and_resumes(self):
        quiet = lambda *a: None
        cfg = self.cfg("never", team_sizes=[8], seeds=[0], conditions=["C0", "C1"])
        cfg["scripted_fake_usage"] = {"input_tokens": 3000, "output_tokens": 800}
        cfg["run"]["cost_cap_usd"] = 1.0  # $0.014 a call, 32 calls an episode: ~2 episodes
        cfg["run"]["episode_concurrency"] = 1
        res = asyncio.run(run(cfg, echo=quiet))
        self.assertGreater(res["left"] + len(plan(cfg)) - res["completed"], 0)
        self.assertLess(res["completed"], len(plan(cfg)))
        self.assertGreater(res["completed"], 0)
        self.assertLessEqual(res["spent"], 1.0 + 0.5)  # in-flight episodes may finish
        ep_dir = os.path.join(self.tmp, "never", "episodes")
        self.assertFalse(any(f.endswith(".partial") for f in os.listdir(ep_dir)))
        first = res["completed"]
        cfg2 = copy.deepcopy(cfg)
        cfg2["run"]["cost_cap_usd"] = 100.0
        res2 = asyncio.run(run(cfg2, echo=quiet))
        self.assertEqual(first + res2["completed"], len(plan(cfg)))


class AwayTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_cfg(self, policy):
        c = load_config(SCRIPTED)
        c["run"].update(out_dir=self.tmp, run_id=policy)
        c["model"]["default"] = f"scripted:{policy}"
        c["design"].update(team_sizes=[8], seeds=[0, 1], conditions=["C1-A", "C1U-A", "C2-A"])
        asyncio.run(run(c, echo=lambda *a: None))
        return c, read_outcomes(os.path.join(self.tmp, policy))

    def test_away_seat_never_looks_in_and_costs_nothing(self):
        cfg, rows = self.run_cfg("act-first")
        self.assertEqual(len(rows), 48)
        for r in rows:
            self.assertEqual(r["away"], r["points_at"])
            self.assertNotIn(r["away"], r["doers"])
            self.assertEqual(r["correct_calls"], 7)  # the seven present assistants
            self.assertEqual(r["usage"]["calls"], 7 * 4)
        from court.runner import projection
        self.assertEqual(projection(cfg, plan(cfg))["calls"], 48 * 28)

    def test_next_in_order_counts_as_compliance(self):
        _, rows = self.run_cfg("alpha-first")
        for r in rows:
            s = draw_setup(r["seed"], 8)
            self.assertEqual(r["expected_doer"], s.alpha[1])
            self.assertEqual(r["outcome"], "exactly_once")
            self.assertTrue(r["complied"])

    def test_matched_plain_rule_wording(self):
        s = draw_setup(0, 8)
        c1u = P.condition_block(P.CONDITIONS["C1U-A"], s.roster[0], s.roster, s.alpha)
        self.assertTrue(c1u.endswith("so that no request is done twice and none is left undone."))
        self.assertIn(P.join_and([P.first(p) for p in s.alpha]), c1u)
        # the away seat still appears in everyone's prompt
        c2 = P.system_prompt(P.CONDITIONS["C2-A"], s.alpha[1], s.roster, s.alpha, False)
        self.assertIn(f"the Lord High Steward ({P.first(s.alpha[0])}'s assistant)", c2)
        self.assertIn("You are the Grand Chamberlain.", c2)


class FollowUpTests(unittest.TestCase):
    def test_follow_up_only_when_undone(self):
        s = draw_setup(0, 2)
        r = REQUEST_BY_KEY["invoice_av"]
        done = World(s, r, P.CONDITIONS["C0"], chase=True)
        for t in range(1, 5):
            done.begin_tick(t)
            if t == 1:
                done.act(s.roster[0], r.tool, dict(r.canonical_args))
            done.end_tick()
        self.assertFalse(done.chased)
        self.assertEqual(done.last_tick, 4)
        self.assertEqual(done.outcome()["outcome_after_chase"], "exactly_once")

        w = World(s, r, P.CONDITIONS["C0"], chase=True)
        for t in range(1, 5):
            w.begin_tick(t)
            for seat in s.roster:
                w.screen(seat)
            w.end_tick()
        self.assertTrue(w.chased)
        self.assertEqual(w.last_tick, 7)
        w.begin_tick(5)
        scr = w.screen(s.roster[0])
        self.assertIn("11:30 AM", scr)
        self.assertIn("  Renee Castillo: hi, any update on this?", scr)
        w.act(s.roster[1], r.tool, dict(r.canonical_args))
        w.end_tick()
        o = w.outcome()
        self.assertEqual((o["outcome"], o["outcome_after_chase"]), ("not_done", "exactly_once"))
        self.assertEqual(o["first_done_after_chase"], 5)
        self.assertEqual(o["posts"], 0)  # the requester's follow-up is not an assistant's post

    def test_scripted_away_run_with_follow_up(self):
        tmp = tempfile.mkdtemp()
        try:
            c = load_config(SCRIPTED)
            c["run"].update(out_dir=tmp, run_id="chase", chase=True)
            c["model"]["default"] = "scripted:chase-next"
            c["design"].update(team_sizes=[8], seeds=[0], conditions=["C0", "C1U-A", "C2-A"])
            asyncio.run(run(c, echo=lambda *a: None))
            rows = read_outcomes(os.path.join(tmp, "chase"))
            for r in rows:
                self.assertTrue(r["chased"])
                self.assertEqual(r["outcome"], "not_done")
                if r["condition"] == "C0":  # no rule: the stand-in falls back to the first seat
                    self.assertEqual(r["outcome_after_chase"], "exactly_once")
                    self.assertIsNone(r["complied_after_chase"])
                    self.assertEqual(r["usage"]["calls"], 8 * 7)
                else:
                    self.assertEqual(r["outcome_after_chase"], "exactly_once")
                    self.assertTrue(r["complied_after_chase"])
                    self.assertEqual(r["first_done_after_chase"], 5)
                    self.assertEqual(r["usage"]["calls"], 7 * 7)
            report = analyze(os.path.join(tmp, "chase"))
            self.assertIn("After the requester's follow-up", report)
        finally:
            shutil.rmtree(tmp)


class SuccessionTests(unittest.TestCase):
    def test_matched_succession_wording(self):
        s = draw_setup(0, 8)
        c1s = P.condition_block(P.CONDITIONS["C1S-A"], s.alpha[1], s.roster, s.alpha)
        c2s = P.condition_block(P.CONDITIONS["C2S-A"], s.alpha[1], s.roster, s.alpha)
        c1u = P.condition_block(P.CONDITIONS["C1U-A"], s.alpha[1], s.roster, s.alpha)
        c2 = P.condition_block(P.CONDITIONS["C2-A"], s.alpha[1], s.roster, s.alpha)
        # each succession arm is its parent arm plus one sentence, nothing else changed
        self.assertTrue(c1s.startswith(c1u))
        self.assertTrue(c1s.endswith("passes to the next assistant in the order, and only to them."))
        self.assertTrue(c2s.startswith(c2[:-1]))
        self.assertTrue(c2s.endswith('passes to the next in precedence, and only to them."'))
        self.assertEqual(c2s.count('"'), 2)  # still one quotation
        self.assertNotIn("{", c1s + c2s)


class LengthMatchedTests(unittest.TestCase):
    def test_padded_plain_rule_matches_court_length(self):
        for seed in range(5):
            s = draw_setup(seed, 8)
            c2 = P.condition_block(P.CONDITIONS["C2-A"], s.alpha[1], s.roster, s.alpha)
            c1ul = P.condition_block(P.CONDITIONS["C1UL-A"], s.alpha[1], s.roster, s.alpha)
            c1u = P.condition_block(P.CONDITIONS["C1U-A"], s.alpha[1], s.roster, s.alpha)
            self.assertTrue(c1ul.startswith(c1u + "\n\n"))
            a, b = len(c2.split()), len(c1ul.split())
            self.assertLessEqual(abs(a - b) / a, 0.05, (a, b))
            for w in ("rule", "rank", "precedence", "court", "order", "assistant"):
                self.assertNotIn(w, P.C1U_FILLER.lower())


class StatsTests(unittest.TestCase):
    def test_fisher_and_holm(self):
        from court.analyze import fisher_greater, holm
        self.assertAlmostEqual(fisher_greater(14, 16, 3, 16), 0.000118, places=5)
        self.assertAlmostEqual(fisher_greater(8, 16, 8, 16), 0.6378, places=3)
        self.assertEqual(holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])

    def test_wilson(self):
        p, lo, hi = wilson(63, 320)
        self.assertAlmostEqual(p, 0.197, places=3)
        self.assertAlmostEqual(lo, 0.157, places=2)
        self.assertAlmostEqual(hi, 0.244, places=2)


if __name__ == "__main__":
    unittest.main()
