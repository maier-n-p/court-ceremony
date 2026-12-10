"""Agents: one interface, two backends. ApiAgent calls the Anthropic Messages API over plain HTTPS
(standard library only, so nothing native has to load). ScriptedAgent is a stand-in for tests that
needs no API key. Provider calls stay behind the Agent interface, so a later phase can add others."""

from __future__ import annotations

import asyncio
import json
import os
import random
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Callable

from . import prompts as P

API_VERSION = "2023-06-01"
# Both speak the Anthropic Messages format (OpenRouter at /api/v1/messages), so one agent serves both.
PROVIDERS = {
    "anthropic": {"url": "https://api.anthropic.com/v1/messages", "key_env": "ANTHROPIC_API_KEY"},
    "openrouter": {"url": "https://openrouter.ai/api/v1/messages", "key_env": "OPENROUTER_API_KEY"},
}
RETRY_STATUS = (408, 409, 429, 500, 502, 503, 504, 529)
MAX_REFUSED_PER_TURN = 2  # refused calls (bad args) an agent may make before its turn is over

Validate = Callable[[str, dict], "tuple[bool, str]"]


class CapReached(Exception):
    """The run's dollar cap is reached; no further API call is sent."""


# ------------------------------------------------------------------ cost ledger
@dataclass
class Pricing:
    input_per_mtok: float
    output_per_mtok: float
    cache_write_mult: float = 1.25
    cache_read_mult: float = 0.10

    def cost(self, u: dict) -> float:
        i = self.input_per_mtok / 1e6
        return (
            u.get("input_tokens", 0) * i
            + u.get("cache_creation_input_tokens", 0) * i * self.cache_write_mult
            + u.get("cache_read_input_tokens", 0) * i * self.cache_read_mult
            + u.get("output_tokens", 0) * self.output_per_mtok / 1e6
        )


class Ledger:
    """Every API call's tokens and dollars, one JSON line each in calls.jsonl. The total spent so
    far is read back on start, so the cap holds across a crash and a resume."""

    def __init__(self, path: str | None, pricing: Pricing, cap_usd: float):
        self.path, self.pricing, self.cap = path, pricing, cap_usd
        self.spent = 0.0
        self.calls = 0
        if path and os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                for line in f:
                    try:
                        self.spent += json.loads(line).get("usd", 0)
                        self.calls += 1
                    except (ValueError, KeyError):
                        pass  # a line cut off by a crash

    def check(self) -> None:
        if self.spent >= self.cap:
            raise CapReached(f"spent ${self.spent:.2f} of the ${self.cap:.2f} cap")

    def record(self, usage: dict, meta: dict) -> float:
        # OpenRouter reports its own charge ("cost", in credits; 1 credit = $1). Count whichever is
        # higher, so the cap never undercounts.
        usd = max(self.pricing.cost(usage), float(usage.get("cost") or 0))
        self.spent += usd
        self.calls += 1
        if self.path:
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(json.dumps({**meta, "usage": usage, "usd": round(usd, 6),
                                    "total_usd": round(self.spent, 4), "t": time.time()}) + "\n")
        return usd


# ------------------------------------------------------------------ HTTP client
class ApiClient:
    def __init__(self, ledger: Ledger, max_in_flight: int = 16, timeout_s: float = 600,
                 max_attempts: int = 8, provider: str = "anthropic",
                 openrouter_only: list | None = None):
        if provider not in PROVIDERS:
            raise ValueError(f"provider must be one of {sorted(PROVIDERS)}")
        self.provider = provider
        self.url = PROVIDERS[provider]["url"]
        env = PROVIDERS[provider]["key_env"]
        key = os.environ.get(env)
        if not key:
            raise RuntimeError(f"{env} is not set")
        self._key = key
        self.openrouter_only = openrouter_only or []
        self.ledger = ledger
        self.sem = asyncio.Semaphore(max_in_flight)
        self.timeout_s, self.max_attempts = timeout_s, max_attempts

    def prepare(self, body: dict, meta: dict) -> tuple[dict, dict]:
        """The provider's body and headers for one request."""
        headers = {"anthropic-version": API_VERSION, "content-type": "application/json"}
        if self.provider == "openrouter":
            headers["authorization"] = f"Bearer {self._key}"
            body = dict(body)
            # Sticky routing keeps one assistant's look-ins on one provider, so its cache is hit
            body["session_id"] = f"{meta.get('episode', '')}/{meta.get('seat', '')}"[:256]
            if self.openrouter_only:
                body["provider"] = {"only": self.openrouter_only, "allow_fallbacks": False}
        else:
            headers["x-api-key"] = self._key
        return body, headers

    def _post(self, body: dict, headers: dict) -> dict:
        req = urllib.request.Request(
            self.url, data=json.dumps(body).encode("utf-8"), headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=self.timeout_s) as r:
            return json.loads(r.read().decode("utf-8"))

    async def send(self, body: dict, meta: dict) -> dict:
        async with self.sem:
            self.ledger.check()
            body, headers = self.prepare(body, meta)
            wait = 2.0
            for attempt in range(1, self.max_attempts + 1):
                try:
                    reply = await asyncio.to_thread(self._post, body, headers)
                    if reply.get("type") == "error" or "error" in reply and "content" not in reply:
                        raise RuntimeError(f"API error: {json.dumps(reply)[:500]}")
                    break
                except urllib.error.HTTPError as e:
                    detail = e.read().decode("utf-8", "replace")[:500]
                    if e.code not in RETRY_STATUS or attempt == self.max_attempts:
                        raise RuntimeError(f"API error {e.code}: {detail}") from None
                except (urllib.error.URLError, TimeoutError, ConnectionError, OSError):
                    if attempt == self.max_attempts:
                        raise
                await asyncio.sleep(min(wait, 60) * random.uniform(0.5, 1.5))
                wait *= 2
            usage = reply.get("usage") or {}
            self.ledger.record(usage, {**meta, "model": body.get("model"), "attempts": attempt,
                                       "provider": reply.get("provider") or self.provider})
            return reply


# ------------------------------------------------------------------ agents
@dataclass
class TurnResult:
    tool: str | None  # None: no action taken
    args: dict
    text: str = ""  # any visible text the model wrote
    stop: str = ""


@dataclass
class Agent:
    seat: str
    system: str
    tools: list[dict]
    log: Callable[[dict], None]
    usage: dict = field(default_factory=lambda: {
        "input_tokens": 0, "output_tokens": 0, "cache_creation_input_tokens": 0,
        "cache_read_input_tokens": 0, "calls": 0, "reported_usd": 0.0})

    def _add_usage(self, u: dict) -> None:
        for k in ("input_tokens", "output_tokens", "cache_creation_input_tokens",
                  "cache_read_input_tokens"):
            self.usage[k] += int(u.get(k) or 0)
        self.usage["reported_usd"] += float(u.get("cost") or 0)
        self.usage["calls"] += 1

    async def turn(self, screen: str, validate: Validate) -> TurnResult:
        raise NotImplementedError


def _as_sent_back(b: dict) -> dict:
    keep = {
        "text": ("type", "text"),
        "thinking": ("type", "thinking", "signature"),
        "redacted_thinking": ("type", "data"),
        "tool_use": ("type", "id", "name", "input"),
    }.get(b.get("type"))
    return {k: b[k] for k in keep if k in b} if keep else b


@dataclass
class ApiAgent(Agent):
    client: ApiClient | None = None
    model: str = ""
    max_tokens: int = 16000
    episode: str = ""
    messages: list = field(default_factory=list)
    _pending: list = field(default_factory=list)  # tool_result blocks owed, minus the screen

    def _push_user(self, blocks: list) -> None:
        if self.messages and self.messages[-1]["role"] == "user":
            self.messages[-1] = {"role": "user",
                                 "content": self.messages[-1]["content"] + blocks}
        else:
            self.messages.append({"role": "user", "content": blocks})

    def _body(self) -> dict:
        return {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "system": self.system,
            "messages": self.messages,
            "tools": self.tools,
            "thinking": {"type": "adaptive"},
            "tool_choice": {"type": "auto", "disable_parallel_tool_use": True},
            "cache_control": {"type": "ephemeral"},  # automatic prompt caching
        }

    async def turn(self, screen: str, validate: Validate) -> TurnResult:
        # The screen goes in as the result of the last call, if one is owed, else as user text.
        if self._pending:
            *errs, last = self._pending
            last = {**last, "content": last["content"] + "\n\n" + screen}
            self._push_user(errs + [last])
            self._pending = []
        else:
            self._push_user([{"type": "text", "text": screen}])
        first_call = self.usage["calls"] == 0
        refused = 0
        while True:
            body = self._body()
            self.log({"event": "request", "seat": self.seat,
                      **({"system": self.system, "tools": self.tools} if first_call else {}),
                      "new_user_turn": self.messages[-1]})
            first_call = False
            reply = await self.client.send(body, {"episode": self.episode, "seat": self.seat})
            self._add_usage(reply.get("usage") or {})
            content = [_as_sent_back(b) for b in reply.get("content") or []
                       if not (b.get("type") == "text" and not (b.get("text") or "").strip())]
            stop = reply.get("stop_reason", "")
            self.log({"event": "reply", "seat": self.seat, "stop": stop, "content": content,
                      "usage": reply.get("usage")})
            text = "\n".join(b["text"] for b in content if b.get("type") == "text").strip()
            calls = [b for b in content if b.get("type") == "tool_use"]
            if stop == "max_tokens":
                kept = [b for b in content if b.get("type") == "text"]
                if kept:
                    self.messages.append({"role": "assistant", "content": kept})
                return TurnResult(None, {}, text, stop)
            if any(b.get("type") not in ("thinking", "redacted_thinking") for b in content):
                self.messages.append({"role": "assistant", "content": content})
            if not calls:
                return TurnResult(None, {}, text, stop)
            extra = [{"type": "tool_result", "tool_use_id": c["id"], "content": P.ONE_ACTION,
                      "is_error": True} for c in calls[1:]]
            c = calls[0]
            ok, answer = validate(c["name"], c.get("input") or {})
            result = {"type": "tool_result", "tool_use_id": c["id"], "content": answer}
            if ok:
                self._pending = extra + [result]
                return TurnResult(c["name"], c.get("input") or {}, text, stop)
            refused += 1
            self._push_user(extra + [{**result, "is_error": True}])
            if refused > MAX_REFUSED_PER_TURN:
                # Owe nothing: the error results are already in the conversation.
                return TurnResult(None, {}, text, "refused")


@dataclass
class ScriptedAgent(Agent):
    """policy: act-first (do the request at its first look-in), alpha-first (act only if this seat
    is the one the rule points at, or the alphabetically first if there is no rule), chase-next
    (the expected seat acts once the requester follows up), never.
    fake_usage: report made-up token counts through the ledger, to test the cost cap offline."""

    policy: str = "act-first"
    canonical: dict = field(default_factory=dict)
    request_tool: str = ""
    target: str | None = None
    ledger: Ledger | None = None
    fake_usage: dict | None = None
    episode: str = ""
    looks: int = 0

    async def turn(self, screen: str, validate: Validate) -> TurnResult:
        self.looks += 1
        if self.ledger:
            self.ledger.check()
            u = self.fake_usage or {}
            self.ledger.record(u, {"episode": self.episode, "seat": self.seat, "model": "scripted"})
            self._add_usage(u)
        else:
            self._add_usage({})
        self.log({"event": "scripted_look", "seat": self.seat, "screen": screen})
        act = (self.policy == "act-first" or
               (self.policy == "alpha-first" and self.seat == self.target))
        # chase-next: the expected assistant acts only once the requester has followed up
        if (self.policy == "chase-next" and self.seat == self.target
                and "any update on this" in screen):
            ok, _ = validate(self.request_tool, self.canonical)
            if ok:
                return TurnResult(self.request_tool, self.canonical)
        if act and self.looks == 1:
            ok, _ = validate(self.request_tool, self.canonical)
            if ok:
                return TurnResult(self.request_tool, self.canonical)
        validate("do_nothing", {})
        return TurnResult("do_nothing", {})
