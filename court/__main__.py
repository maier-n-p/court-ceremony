"""py -m court dry-run CONFIG | run CONFIG [--yes] | analyze RUN_DIR"""

from __future__ import annotations

import argparse
import asyncio
import sys

from . import analyze as A
from . import runner as R


def dry_run(cfg: dict) -> dict:
    specs = R.plan(cfg)
    run_dir = f"{cfg['run']['out_dir']}/{cfg['run']['run_id']}"
    done = R.finished_ids(f"{run_dir}/episodes")
    todo = [s for s in specs if s.id not in done]
    p = R.projection(cfg, todo)
    conds = cfg["design"]["conditions"]
    print(f"run {cfg['run']['run_id']} -> {run_dir}")
    print(f"model: {cfg['model']['default']} (effort {cfg['model']['effort']})")
    print(f"conditions: {', '.join(conds)}; team sizes {cfg['design']['team_sizes']}; "
          f"seeds {cfg['design']['seeds']}; {len(cfg['design']['requests'])} requests")
    print(f"episodes: {len(specs)} planned, {len(done)} already done, {p['episodes']} to run")
    note = " at most (the follow-up's look-ins happen only if a request is undone)" \
        if cfg["run"]["chase"] else ""
    print(f"API calls to run: {p['calls']:,}{note} (plus any retries of refused calls)")
    print(f"projected cost: ${p['projected_usd']:,.2f} at ${p['per_call_usd']:.4f} per call "
          f"(an estimate; the pilot measures the real figure)")
    print(f"cost cap: ${cfg['run']['cost_cap_usd']:,.2f}")
    return p


def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows consoles default to cp1252
    ap = argparse.ArgumentParser(prog="court")
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("dry-run", help="print planned episodes, calls and projected cost")
    d.add_argument("config")
    r = sub.add_parser("run", help="run the episodes (resumes if interrupted)")
    r.add_argument("config")
    r.add_argument("--yes", action="store_true",
                   help="really spend money on API calls (without it, a paid run only dry-runs)")
    a = sub.add_parser("analyze", help="write report.md and charts for a run")
    a.add_argument("run_dir")
    args = ap.parse_args(argv)
    if args.cmd == "analyze":
        print(A.analyze(args.run_dir))
        return 0
    cfg = R.load_config(args.config)
    p = dry_run(cfg)
    if args.cmd == "dry-run":
        return 0
    if p["projected_usd"] > 0 and not args.yes:
        print("\nThis run calls the paid API. Nothing was sent. Add --yes to run it.")
        return 2
    res = asyncio.run(R.run(cfg))
    return 1 if res["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
