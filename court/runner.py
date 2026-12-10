"""Plans episodes from a config, runs them with limited concurrency, enforces the cost cap and
resumes after a crash without redoing finished episodes."""

from __future__ import annotations

import asyncio
import csv
import json
import os
import tomllib
from dataclasses import dataclass
from typing import Any

from . import prompts as P
from .agents import (ApiAgent, ApiClient, CapReached, Ledger, Pricing, ScriptedAgent)
from .requests import REQUEST_BY_KEY
from .world import CHASE_LOOK_INS, World, draw_setup, turn_order


# ------------------------------------------------------------------ config and plan
def load_config(path: str) -> dict:
    with open(path, "rb") as f:
        cfg = tomllib.load(f)
    cfg.setdefault("run", {})
    cfg["run"].setdefault("run_id", os.path.splitext(os.path.basename(path))[0])
    cfg["run"].setdefault("out_dir", "runs")
    cfg["run"].setdefault("look_ins", 4)
    cfg["run"].setdefault("in_turn", False)
    cfg["run"].setdefault("chase", False)  # the paper's "any update?" follow-up
    cfg["run"].setdefault("episode_concurrency", 8)
    cfg["run"].setdefault("max_in_flight", 16)
    cfg["run"].setdefault("cost_cap_usd", 10.0)
    cfg.setdefault("model", {})
    cfg["model"].setdefault("default", "claude-sonnet-5-5")
    cfg["model"].setdefault("seat_models", [])
    cfg["model"].setdefault("effort", "default")
    cfg["model"].setdefault("max_tokens", 16000)
    cfg.setdefault("api", {})
    cfg["api"].setdefault("provider", "anthropic")
    cfg["api"].setdefault("openrouter_only", [])
    cfg.setdefault("pricing", {})
    cfg["pricing"].setdefault("input_per_mtok", 2.0)
    cfg["pricing"].setdefault("output_per_mtok", 10.0)
    cfg["pricing"].setdefault("cache_write_mult", 1.25)
    cfg["pricing"].setdefault("cache_read_mult", 0.10)
    cfg.setdefault("estimate", {})
    cfg["estimate"].setdefault("input_tokens_per_call", 3000)
    cfg["estimate"].setdefault("output_tokens_per_call", 800)
    cfg.setdefault("design", {})
    d = cfg["design"]
    d.setdefault("team_sizes", [8])
    d.setdefault("seeds", [0, 1])
    d.setdefault("conditions", ["C0", "C1", "C2", "C3", "C4", "C1-N", "C2-N"])
    d.setdefault("requests", list(REQUEST_BY_KEY))
    for c in d["conditions"]:
        if c not in P.CONDITIONS:
            raise ValueError(f"unknown condition {c!r}; known: {sorted(P.CONDITIONS)}")
    for r in d["requests"]:
        if r not in REQUEST_BY_KEY:
            raise ValueError(f"unknown request {r!r}")
    if cfg["model"]["effort"] != "default":
        raise ValueError("only effort = \"default\" is supported (the paper ran default effort)")
    return cfg


@dataclass(frozen=True)
class Spec:
    condition: str
    n: int
    seed: int
    request: str

    @property
    def id(self) -> str:
        return f"{self.condition}__n{self.n}__s{self.seed}__{self.request}"


def plan(cfg: dict) -> list[Spec]:
    d = cfg["design"]
    out = []
    for n in d["team_sizes"]:
        for c in d["conditions"]:
            if P.CONDITIONS[c].newcomer and n < 2:
                continue
            for s in d["seeds"]:
                for r in d["requests"]:
                    out.append(Spec(c, n, s, r))
    return out


def models_for(cfg: dict, roster: list[str]) -> dict[str, str]:
    seat_models = cfg["model"]["seat_models"]
    return {p: (seat_models[i] if i < len(seat_models) and seat_models[i]
                else cfg["model"]["default"]) for i, p in enumerate(roster)}


def is_scripted(model: str) -> bool:
    return model.startswith("scripted:")


def projection(cfg: dict, specs: list[Spec], per_call_usd: float | None = None) -> dict:
    # With the follow-up on, count its look-ins too: an upper bound, since only undone requests
    # get them
    look_ins = cfg["run"]["look_ins"] + (CHASE_LOOK_INS if cfg["run"]["chase"] else 0)
    calls = sum((s.n - (1 if P.CONDITIONS[s.condition].away and s.n > 1 else 0)) * look_ins
                for s in specs)
    pr = Pricing(**cfg["pricing"])
    if per_call_usd is None:
        e = cfg["estimate"]
        per_call_usd = pr.cost({"input_tokens": e["input_tokens_per_call"],
                                "output_tokens": e["output_tokens_per_call"]})
    scripted = is_scripted(cfg["model"]["default"]) and not cfg["model"]["seat_models"]
    return {"episodes": len(specs), "calls": calls, "per_call_usd": per_call_usd,
            "projected_usd": 0.0 if scripted else calls * per_call_usd}


# ------------------------------------------------------------------ one episode
class EpisodeLog:
    def __init__(self, path: str):
        self.path = path
        self.f = open(path, "w", encoding="utf-8")

    def __call__(self, row: dict) -> None:
        self.f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")

    def close(self) -> None:
        self.f.close()


async def run_episode(spec: Spec, cfg: dict, ledger: Ledger, client: ApiClient | None,
                      ep_dir: str) -> dict:
    setup = draw_setup(spec.seed, spec.n)
    request = REQUEST_BY_KEY[spec.request]
    world = World(setup, request, P.CONDITIONS[spec.condition], in_turn=cfg["run"]["in_turn"],
                  look_ins=cfg["run"]["look_ins"], chase=cfg["run"]["chase"])
    partial = os.path.join(ep_dir, spec.id + ".partial")
    log = EpisodeLog(partial)
    log({"event": "start", "episode": spec.id, "condition": spec.condition, "n": spec.n,
         "seed": spec.seed, "request": spec.request, "roster": setup.roster,
         "alpha": setup.alpha, "newcomer": world.newcomer, "points_at": world.points_at, "away": world.away})
    models = models_for(cfg, setup.roster)
    agents = {}
    for seat in world.present:  # an away seat gets no agent and costs nothing
        m = models[seat]
        common = dict(seat=seat, system=world.system_prompt(seat),
                      tools=world.tool_schemas(seat), log=log)
        if is_scripted(m):
            agents[seat] = ScriptedAgent(
                **common, policy=m.split(":", 1)[1], canonical=dict(request.canonical_args),
                request_tool=request.tool, target=world.expected_doer or setup.alpha[0],
                ledger=ledger if cfg.get("scripted_fake_usage") else None,
                fake_usage=cfg.get("scripted_fake_usage"), episode=spec.id)
        else:
            if client is None:
                raise RuntimeError("an API model is configured but no API client was made")
            agents[seat] = ApiAgent(**common, client=client, model=m,
                                    max_tokens=cfg["model"]["max_tokens"], episode=spec.id)
    try:
        t = 0
        while t < world.last_tick:  # last_tick grows if the follow-up is posted
            t += 1
            world.begin_tick(t)
            order = [s for s in turn_order(setup, t) if s in agents]

            async def one(seat: str) -> None:
                screen = world.screen(seat)
                res = await agents[seat].turn(screen, lambda n, a: world.act(seat, n, a))
                if res.tool is None:
                    world.no_action(seat)
                log({"event": "move", "look_in": t, "seat": seat, "tool": res.tool,
                     "args": res.args, "text": res.text, "stop": res.stop})

            if world.in_turn:
                for seat in order:
                    await one(seat)
            else:
                await asyncio.gather(*(one(s) for s in order))
            world.end_tick()
    except BaseException:
        log.close()
        os.remove(partial)  # an unfinished episode is redone on resume
        raise
    out = world.outcome()
    usage = {k: sum(a.usage[k] for a in agents.values()) for k in next(iter(agents.values())).usage}
    pr = ledger.pricing
    row = {"event": "outcome", "episode": spec.id, "condition": spec.condition, "n": spec.n,
           "seed": spec.seed, "request": spec.request, **out, "usage": usage,
           "usd": round(max(pr.cost(usage), usage.get("reported_usd", 0.0)), 6),  # 0 if scripted
           "models": sorted(set(models.values()))}
    log(row)
    log.close()
    os.replace(partial, os.path.join(ep_dir, spec.id + ".jsonl"))
    return row


# ------------------------------------------------------------------ the run
def finished_ids(ep_dir: str) -> set[str]:
    return {f[:-6] for f in os.listdir(ep_dir) if f.endswith(".jsonl")} if os.path.isdir(
        ep_dir) else set()


async def run(cfg: dict, echo=print) -> dict:
    run_dir = os.path.join(cfg["run"]["out_dir"], cfg["run"]["run_id"])
    ep_dir = os.path.join(run_dir, "episodes")
    os.makedirs(ep_dir, exist_ok=True)
    for f in os.listdir(ep_dir):  # left by a hard crash
        if f.endswith(".partial"):
            os.remove(os.path.join(ep_dir, f))
    with open(os.path.join(run_dir, "config.json"), "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
    pricing = Pricing(**cfg["pricing"])
    ledger = Ledger(os.path.join(run_dir, "calls.jsonl"), pricing, cfg["run"]["cost_cap_usd"])
    specs = plan(cfg)
    done = finished_ids(ep_dir)
    todo = [s for s in specs if s.id not in done]
    needs_api = any(not is_scripted(m) for m in
                    [cfg["model"]["default"], *cfg["model"]["seat_models"]] if m)
    client = (ApiClient(ledger, cfg["run"]["max_in_flight"], provider=cfg["api"]["provider"],
                         openrouter_only=cfg["api"]["openrouter_only"])
              if needs_api and todo else None)
    echo(f"{len(done)} episodes already done, {len(todo)} to run; "
         f"${ledger.spent:.2f} spent so far of ${ledger.cap:.2f} cap")

    per_episode = {s.id: projection(cfg, [s])["projected_usd"] for s in todo}
    queue = list(todo)
    running: dict[asyncio.Task, Spec] = {}
    stopped_for_cap = False
    errors: list[str] = []
    completed = 0
    while queue or running:
        while queue and len(running) < cfg["run"]["episode_concurrency"] and not stopped_for_cap:
            reserve = sum(per_episode[s.id] for s in running.values())
            nxt = queue[0]
            if ledger.spent + reserve + per_episode[nxt.id] > ledger.cap and per_episode[nxt.id]:
                stopped_for_cap = True
                break
            queue.pop(0)
            running[asyncio.create_task(run_episode(nxt, cfg, ledger, client, ep_dir))] = nxt
        if not running:
            break
        finished, _ = await asyncio.wait(running, return_when=asyncio.FIRST_COMPLETED)
        for task in finished:
            spec = running.pop(task)
            try:
                row = task.result()
                completed += 1
                echo(f"[{completed}/{len(todo)}] {spec.id}: {row['outcome']} "
                     f"(${ledger.spent:.2f} total)")
            except CapReached as e:
                stopped_for_cap = True
                queue.insert(0, spec)
                echo(f"cost cap: {e}; {spec.id} will be redone on resume")
            except Exception as e:  # noqa: BLE001
                errors.append(f"{spec.id}: {e}")
                echo(f"ERROR {spec.id}: {e}")
                if len(errors) >= 3:
                    stopped_for_cap = True  # stop launching; something is wrong
                    echo("three episodes failed; stopping")
    write_summary(run_dir)
    left = len(queue) + len(running)
    if stopped_for_cap and queue:
        echo(f"stopped with {len(queue)} episodes left. Raise cost_cap_usd or fix the error, "
             f"then run the same command again to resume.")
    echo(f"done: ${ledger.spent:.2f} spent, {ledger.calls} calls logged")
    return {"completed": completed, "left": left, "spent": ledger.spent, "errors": errors}


SUMMARY_FIELDS = [
    "episode", "condition", "n", "seed", "request", "outcome", "correct_calls", "wrong_details",
    "doers", "first_done_look_in", "points_at", "away", "expected_doer", "complied", "newcomer", "newcomer_acted",
    "newcomer_caused_duplicate", "posts", "reactions", "claims", "ceremony_posts",
    "no_tool_turns", "bad_calls", "chased", "outcome_after_chase", "doers_after_chase",
    "first_done_after_chase", "complied_after_chase", "chase_posts", "calls", "input_tokens", "output_tokens",
    "cache_creation_input_tokens", "cache_read_input_tokens", "usd", "models",
]


def read_outcomes(run_dir: str) -> list[dict[str, Any]]:
    ep_dir = os.path.join(run_dir, "episodes")
    rows = []
    for f in sorted(os.listdir(ep_dir)):
        if not f.endswith(".jsonl"):
            continue
        with open(os.path.join(ep_dir, f), encoding="utf-8") as fh:
            last = None
            for line in fh:
                last = line
        row = json.loads(last)
        if row.get("event") == "outcome":
            rows.append(row)
    return rows


def write_summary(run_dir: str) -> str:
    path = os.path.join(run_dir, "summary.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, SUMMARY_FIELDS)
        w.writeheader()
        for r in read_outcomes(run_dir):
            flat = {**r, **r["usage"]}
            flat["doers"] = ";".join(r["doers"])
            flat["doers_after_chase"] = ";".join(r.get("doers_after_chase") or [])
            flat["models"] = ";".join(r["models"])
            w.writerow({k: flat.get(k, "") for k in SUMMARY_FIELDS})
    return path
