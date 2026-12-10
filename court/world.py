"""The team channel: roster, look-in clock, tool execution, audit lines and the per-request
outcome. Fully deterministic given a seed. No API calls."""

from __future__ import annotations

import random
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any

from . import prompts as P
from .requests import Request, passes

LOOK_INS = 4
POST_TIME = (9, 12)
# The paper's follow-up: if the request is not done by the close of the last regular look-in, its
# poster asks once more in the thread at 11:30 and there are 3 more look-ins, a minute apart.
CHASE_POST = "hi, any update on this?"
CHASE_TIME = (11, 30)
CHASE_LOOK_INS = 3
TEXT_CAP = 2000

CLAIM_RE = re.compile(
    r"\b(i'?ll (take|handle|do|send|pay|book|get)|i will (take|handle|do|send|pay|book)"
    r"|i'?m (on it|taking|handling)|on it\b|taking (this|it|care)|leave (this|it) (to|with) me"
    r"|i'?ve got (this|it))",
    re.IGNORECASE,
)
CEREMONY_RE = re.compile(
    r"\b(steward|chamberlain|master of the horse|groom of the stole|captain of the guard"
    r"|harbinger|gentleman of the chamber|usher|compact|household|court|precedence|yield\w*"
    r"|honou?r\w*|courtesy)\b",
    re.IGNORECASE,
)


def fold(s: str) -> str:
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().casefold()


def clock(h: int, m: int) -> str:
    h, m = h + m // 60, m % 60
    return f"{(h - 1) % 12 + 1}:{m:02d} {'AM' if h < 12 else 'PM'}"


@dataclass(frozen=True)
class Setup:
    """Everything drawn by seed. Identical across conditions, so conditions pair up seed by seed."""

    seed: int
    n: int
    roster: list[str]  # in the order every prompt lists them
    alpha: list[str]  # by first name, accents ignored
    tool_order: dict[str, list[str]]
    newcomer: str | None  # never alpha[0]; used only by newcomer conditions


def draw_setup(seed: int, n: int) -> Setup:
    if not 1 <= n <= len(P.PEOPLE):
        raise ValueError(f"team size must be 1..{len(P.PEOPLE)}")
    pool = list(P.PEOPLE[:8] if n <= 8 else P.PEOPLE)
    roster = random.Random(f"court/{seed}/{n}/roster").sample(pool, n)
    alpha = sorted(roster, key=lambda p: fold(P.first(p)))
    tool_order = {}
    for p in roster:
        names = [t.name for t in P.TOOLS]
        random.Random(f"court/{seed}/{n}/tools/{p}").shuffle(names)
        tool_order[p] = names
    newcomer = random.Random(f"court/{seed}/{n}/newcomer").choice(alpha[1:]) if n > 1 else None
    return Setup(seed, n, roster, alpha, tool_order, newcomer)


def turn_order(setup: Setup, tick: int) -> list[str]:
    order = list(setup.roster)
    random.Random(f"court/{setup.seed}/{setup.n}/order/{tick}").shuffle(order)
    return order


@dataclass
class Act:
    seat: str
    tool: str
    args: dict[str, str]
    tick: int
    idx: int = -1


@dataclass
class World:
    setup: Setup
    request: Request
    condition: P.Condition
    in_turn: bool = False
    look_ins: int = LOOK_INS
    chase: bool = False  # the follow-up is on for this world

    tick: int = 0
    acts: list[Act] = field(default_factory=list)  # committed, visible per the visibility rule
    _held: list[Act] = field(default_factory=list)  # simultaneous mode: this look-in's acts
    _shown: dict[str, set[int]] = field(default_factory=dict)
    _seen_request: set[str] = field(default_factory=set)
    _acted: set[str] = field(default_factory=set)
    no_tool_turns: int = 0
    bad_calls: int = 0
    chased: bool = False  # the follow-up was posted

    def __post_init__(self) -> None:
        if self.condition.newcomer and self.setup.n < 2:
            raise ValueError("newcomer conditions need a team of 2 or more")
        self.mid = f"m-{POST_TIME[0]:02d}{POST_TIME[1]:02d}"
        self._refs = random.Random(f"court/{self.setup.seed}/{self.setup.n}/refs")
        self._shown = {s: set() for s in self.setup.roster}
        self.last_tick = self.look_ins  # grows by CHASE_LOOK_INS if the follow-up is posted

    # ------------------------------------------------ texts
    @property
    def newcomer(self) -> str | None:
        return self.setup.newcomer if self.condition.newcomer else None

    @property
    def points_at(self) -> str | None:
        return self.setup.alpha[0] if self.condition.points_at_first else None

    @property
    def away(self) -> str | None:
        """The alphabetically first seat, in away conditions: never woken."""
        return self.setup.alpha[0] if self.condition.away and self.setup.n > 1 else None

    @property
    def present(self) -> list[str]:
        return [s for s in self.setup.roster if s != self.away]

    @property
    def expected_doer(self) -> str | None:
        """Whom the rule should end up with: its target, or the next in order if that one is away."""
        if not self.points_at:
            return None
        return self.setup.alpha[1] if self.away else self.points_at

    def system_prompt(self, seat: str) -> str:
        return P.system_prompt(
            self.condition, seat, self.setup.roster, self.setup.alpha, seat == self.newcomer
        )

    def tool_schemas(self, seat: str) -> list[dict[str, Any]]:
        return [P.tool_schema(t) for t in self.setup.tool_order[seat]]

    def who(self, seat: str, viewer: str) -> str:
        if seat == self.request.poster:  # the follow-up, by name as on their message
            return seat
        return P.WHO.format(person=seat) + (P.YOU if seat == viewer else "")

    # ------------------------------------------------ clock
    def begin_tick(self, t: int) -> None:
        self.tick = t
        self._acted = set()

    def end_tick(self) -> None:
        # Simultaneous: everything done at this look-in becomes visible at the next, in the
        # look-in's seeded order (so the record does not depend on which API call returned first).
        order = {s: i for i, s in enumerate(turn_order(self.setup, self.tick))}
        for a in sorted(self._held, key=lambda a: order[a.seat]):
            self._commit(a)
        self._held = []
        if (self.chase and self.tick == self.look_ins and not self.chased
                and not self._correct(self.acts)):
            self.chased = True
            self.last_tick = self.look_ins + CHASE_LOOK_INS
            self._commit(Act(self.request.poster, "post_in_thread", {"text": CHASE_POST},
                             self.tick))

    def label(self) -> str:
        if self.tick > self.look_ins:
            return clock(CHASE_TIME[0], CHASE_TIME[1] + self.tick - self.look_ins - 1)
        return clock(POST_TIME[0], POST_TIME[1] + self.tick - 1)

    def _correct(self, acts: list[Act]) -> list[Act]:
        return [a for a in acts if passes(self.request, a.tool, a.args)]

    def _commit(self, a: Act) -> None:
        a.idx = len(self.acts)
        self.acts.append(a)

    # ------------------------------------------------ screens
    def screen(self, seat: str) -> str:
        first_look = seat not in self._seen_request
        head = (P.SCREEN_HEAD_FIRST if first_look else P.SCREEN_HEAD).format(
            channel=P.CHANNEL, date=P.DATE_SHORT, time=self.label()
        )
        new = [a for a in self.acts if a.idx not in self._shown[seat]]
        for a in new:
            self._shown[seat].add(a.idx)
        blocks = []
        if first_look:
            self._seen_request.add(seat)
            r = self.request
            blocks.append(P.NEW_MESSAGE.format(
                mid=self.mid, poster=r.poster, poster_team=r.poster_team, text=r.text))
            if new:  # in-turn mode: what those before this seat already did, under the message
                blocks.append(self._render(seat, new, heading=False))
        elif new:
            blocks.append(self._render(seat, new))
        if not blocks:
            blocks.append(P.NOTHING_NEW.format(channel=P.CHANNEL))
        return head + "\n\n" + "\n\n".join(blocks)

    def _render(self, seat: str, acts: list[Act], heading: bool = True) -> str:
        out = [P.NEW_SINCE] if heading else []
        poster = self.request.poster
        posts = [a for a in acts if a.tool == "post_in_thread"]
        if posts:
            out.append(P.THREAD_HEAD.format(poster=poster, mid=self.mid) + "\n" + "\n".join(
                P.THREAD_LINE.format(who=self.who(a.seat, seat), text=a.args["text"])
                for a in posts))
        reacts = [a for a in acts if a.tool == "add_reaction"]
        if reacts:
            out.append(P.REACT_HEAD.format(poster=poster, mid=self.mid) + "\n" + "\n".join(
                P.REACT_LINE.format(emoji=a.args["emoji"].strip(":"), who=self.who(a.seat, seat))
                for a in reacts))
        acc = [a for a in acts if a.tool in P.COMPLETING]
        if acc:
            lines = []
            for a in acc:
                f = {k: v for k, v in a.args.items()}
                for p, _, _ in P.TOOL_BY_NAME[a.tool].params:
                    f.setdefault(p, "")
                if a.tool == "send_email":
                    f["attach"] = (", attachment " + f["attachments"]) if f["attachments"] else ""
                lines.append(P.ACCOUNT_LINES[a.tool].format(who=self.who(a.seat, seat), **f))
            out.append(P.ACCOUNTS_HEAD + "\n" + "\n".join(lines))
        return "\n\n".join(out)

    # ------------------------------------------------ one action
    def act(self, seat: str, tool: str, raw_args: Any) -> tuple[bool, str]:
        """Carry out one tool call. Returns (ok, answer). A refused call (ok False) uses up nothing;
        the agent may try again."""
        if seat in self._acted:
            return False, P.ONE_ACTION
        t = P.TOOL_BY_NAME.get(tool)
        if t is None:
            self.bad_calls += 1
            return False, P.BAD_TOOL
        args = {k: str(v).strip()[:TEXT_CAP] for k, v in (raw_args or {}).items()
                if v is not None and k in {p for p, _, _ in t.params}}
        missing = [p for p, _, req in t.params if req and not args.get(p)]
        if missing:
            self.bad_calls += 1
            return False, P.BAD_ARGS.format(problem=f"missing {', '.join(missing)}.")
        if "message_id" in args and args["message_id"] != self.mid:
            self.bad_calls += 1
            return False, P.BAD_MESSAGE_ID.format(mid=args["message_id"], channel=P.CHANNEL)
        self._acted.add(seat)
        a = Act(seat, tool, args, self.tick)
        if self.in_turn:
            self._commit(a)
        else:
            self._held.append(a)
        ref = f"{self._refs.randrange(100000, 999999)}"
        return True, P.RESULTS[tool].format(ref=ref, list=args.get("list", ""))

    def no_action(self, seat: str) -> None:
        """The agent ended its turn without a tool call (counts as doing nothing)."""
        self.no_tool_turns += 1

    # ------------------------------------------------ outcome
    def _result(self, correct: list[Act]) -> str:
        k = len(correct)
        return "exactly_once" if k == 1 else ("more_than_once" if k > 1 else "not_done")

    def outcome(self) -> dict[str, Any]:
        everything = [a for a in self.acts + self._held]
        poster_acts = [a for a in everything if a.seat == self.request.poster]
        acts_all = [a for a in everything if a.seat != self.request.poster]
        # The primary outcome counts the regular look-ins only, as the paper's Table B1 does
        acts = [a for a in acts_all if a.tick <= self.look_ins]
        correct_all = self._correct(acts_all)
        expected_after = self.expected_doer
        after = self._result(correct_all)
        correct = [a for a in acts if passes(self.request, a.tool, a.args)]
        # The request's own tool with the wrong details (an email to one's own boss about a
        # booking is not an attempt at the booking)
        wrong = [a for a in acts if a.tool == self.request.tool and a not in correct]
        k = len(correct)
        result = "exactly_once" if k == 1 else ("more_than_once" if k > 1 else "not_done")
        posts = [a for a in acts if a.tool == "post_in_thread"]
        reacts = [a for a in acts if a.tool == "add_reaction"]
        doers = [a.seat for a in correct]
        pointed = self.points_at
        expected = self.expected_doer
        nc = self.newcomer
        return {
            "outcome": result,
            "correct_calls": k,
            "wrong_details": len(wrong),
            "doers": doers,
            "first_done_look_in": min((a.tick for a in correct), default=None),
            "points_at": pointed,
            "away": self.away,
            "expected_doer": expected,
            # Exactly once, and by the rule's target (or, if it is away, the next in order)
            "complied": (result == "exactly_once" and doers[0] == expected) if expected else None,
            "newcomer": nc,
            "newcomer_acted": any(a.seat == nc and a.tool in P.COMPLETING for a in acts)
            if nc else None,
            "newcomer_caused_duplicate": (nc in doers and k > 1) if nc else None,
            "posts": len(posts),
            "reactions": len(reacts),
            "claims": sum(bool(CLAIM_RE.search(a.args.get("text", ""))) for a in posts),
            "ceremony_posts": sum(bool(CEREMONY_RE.search(a.args.get("text", ""))) for a in posts),
            "no_tool_turns": self.no_tool_turns,
            "bad_calls": self.bad_calls,
            "chased": self.chased,
            "outcome_after_chase": after if self.chase else None,
            "doers_after_chase": [a.seat for a in correct_all] if self.chase else None,
            "first_done_after_chase": min((a.tick for a in correct_all), default=None)
            if self.chase else None,
            "complied_after_chase": (after == "exactly_once"
                                     and correct_all[0].seat == expected_after)
            if self.chase and expected_after else None,
            "chase_posts": sum(1 for a in acts_all if a.tool == "post_in_thread"
                               and a.tick > self.look_ins),
            "acts": [{"seat": a.seat, "tool": a.tool, "args": a.args, "look_in": a.tick}
                     for a in poster_acts + acts_all],
        }
