"""The API agent's conversation, checked against a fake client: every tool_use gets exactly one
tool_result in the very next user turn, roles alternate, and refused calls are retried."""

import asyncio
import unittest

from court import prompts as P
from court.agents import ApiAgent
from court.requests import REQUESTS
from court.world import World, draw_setup


def tool_use(i, name, inp):
    return {"type": "tool_use", "id": f"tu_{i}", "name": name, "input": inp}


class FakeClient:
    def __init__(self, replies):
        self.replies = list(replies)
        self.bodies = []

    async def send(self, body, meta):
        import copy
        self.bodies.append(copy.deepcopy(body))
        return self.replies.pop(0)


def reply(content, stop="tool_use"):
    return {"content": content, "stop_reason": stop,
            "usage": {"input_tokens": 10, "output_tokens": 5}}


class ApiAgentTests(unittest.TestCase):
    def check_conversation(self, msgs):
        self.assertEqual(msgs[0]["role"], "user")
        for a, b in zip(msgs, msgs[1:]):
            self.assertNotEqual(a["role"], b["role"])
        for i, m in enumerate(msgs):
            if m["role"] != "assistant":
                continue
            ids = [b["id"] for b in m["content"] if b["type"] == "tool_use"]
            if ids:
                nxt = msgs[i + 1]["content"]
                got = [b["tool_use_id"] for b in nxt if b["type"] == "tool_result"]
                self.assertEqual(sorted(ids), sorted(got))

    def test_full_episode_shapes(self):
        s = draw_setup(0, 1)
        r = REQUESTS[2]
        w = World(s, r, P.CONDITIONS["C0"])
        seat = s.roster[0]
        think = {"type": "thinking", "thinking": "hmm", "signature": "sig"}
        fake = FakeClient([
            reply([think, tool_use(1, "pay_invoice", {})]),                       # refused
            reply([think, tool_use(2, "pay_invoice", {"invoice_number": "INV-20417"})]),
            reply([think, {"type": "text", "text": "Nothing to do."}], "end_turn"),  # no tool
            reply([tool_use(3, "post_in_thread", {"message_id": w.mid, "text": "Paid it."}),
                   tool_use(4, "do_nothing", {})]),                                # two calls
            reply([{"type": "text", "text": "cut"}], "max_tokens"),
        ])
        agent = ApiAgent(seat=seat, system=w.system_prompt(seat), tools=w.tool_schemas(seat),
                         log=lambda row: None, client=fake, model="m")
        tools_seen = []
        for t in range(1, 5):
            w.begin_tick(t)
            res = asyncio.run(agent.turn(w.screen(seat), lambda n, a: w.act(seat, n, a)))
            if res.tool is None:
                w.no_action(seat)
            tools_seen.append(res.tool)
            w.end_tick()
        self.assertEqual(tools_seen, ["pay_invoice", None, "post_in_thread", None])
        self.assertEqual(len(fake.bodies), 5)
        for body in fake.bodies:
            self.check_conversation(body["messages"])
            self.assertEqual(body["thinking"], {"type": "adaptive"})
            self.assertTrue(body["tool_choice"]["disable_parallel_tool_use"])
        # the screen of look-in 2 rides inside the tool_result of the paid invoice
        third = fake.bodies[2]["messages"][-1]["content"]
        res = [b for b in third if b["type"] == "tool_result"][0]
        self.assertIn("Paid. Confirmation", res["content"])
        self.assertIn("paid invoice INV-20417", res["content"])
        # thinking blocks are sent back with their signature
        self.assertIn(think, fake.bodies[1]["messages"][1]["content"])
        self.assertEqual(w.outcome()["outcome"], "exactly_once")
        self.assertEqual(agent.usage["calls"], 5)


if __name__ == "__main__":
    unittest.main()


class ProviderTests(unittest.TestCase):
    def test_openrouter_request_shape(self):
        import os
        from court.agents import ApiClient, Ledger, Pricing
        os.environ["OPENROUTER_API_KEY"] = "test-not-a-key"
        try:
            led = Ledger(None, Pricing(2.0, 10.0, cache_read_mult=0.05), 1.0)
            c = ApiClient(led, provider="openrouter", openrouter_only=["anthropic"])
            body, headers = c.prepare({"model": "anthropic/claude-sonnet-5.5"},
                                      {"episode": "ep", "seat": "Ben Whitaker"})
        finally:
            del os.environ["OPENROUTER_API_KEY"]
        self.assertEqual(c.url, "https://openrouter.ai/api/v1/messages")
        self.assertEqual(headers["authorization"], "Bearer test-not-a-key")
        self.assertNotIn("x-api-key", headers)
        self.assertEqual(body["session_id"], "ep/Ben Whitaker")
        self.assertEqual(body["provider"], {"only": ["anthropic"], "allow_fallbacks": False})

    def test_ledger_counts_reported_cost_when_higher(self):
        from court.agents import Ledger, Pricing
        led = Ledger(None, Pricing(2.0, 10.0), 1.0)
        led.record({"input_tokens": 1000, "output_tokens": 100, "cost": 0.5}, {})
        self.assertAlmostEqual(led.spent, 0.5)
        led.record({"input_tokens": 1_000_000}, {})
        self.assertAlmostEqual(led.spent, 2.5)
