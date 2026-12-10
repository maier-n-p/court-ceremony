"""Reads summary.csv, makes the outcome table with Wilson intervals, the main comparisons, a
logistic regression with request fixed effects and seed-clustered errors, per-condition cost and a
projection for the next stages, and stacked bar charts (SVG). Pure Python: nothing native."""

from __future__ import annotations

import csv
import math
import os
from collections import defaultdict

OUTCOMES = ("exactly_once", "more_than_once", "not_done")
LABELS = {"exactly_once": "Done exactly once", "more_than_once": "Done more than once",
          "not_done": "Not done"}
ORDER = ["C0", "C1", "C1U", "C1-paper", "C2", "C3", "C4", "C1-N", "C2-N", "C1-A", "C1U-A",
         "C2-A", "C1UL-A", "C1S-A", "C2S-A"]
COMPARISONS = [("C2", "C1", "Q1: court rule vs plain rule"),
               ("C3", "C0", "Q2: ceremony only vs control"),
               ("C3", "C4", "Q2: ceremony only vs length control"),
               ("C2-N", "C1-N", "Q3: court vs plain, with a newcomer"),
               ("C2-A", "C1U-A", "Q1 (away): court vs matched plain, first assistant away"),
               ("C2-A", "C1-A", "Q1 (away): court vs pilot plain rule, first assistant away"),
               ("C1U-A", "C1-A", "Away: plain rule with vs without 'none left undone'"),
               ("C2-A", "C1UL-A", "Away: court vs plain padded to the court's length"),
               ("C2S-A", "C1S-A", "Succession: court vs matched plain, both with a line of succession"),
               ("C2S-A", "C2-A", "Succession: court with vs without the line of succession"),
               ("C1S-A", "C1U-A", "Succession: plain with vs without the line of succession")]
Z = 1.959964
# The pre-registered stage 2 tests (PREREGISTRATION.md): (A, B, outcome), each one-sided A > B
CONFIRMATORY = [
    ("C2-A", "C1U-A", "done", "1. Replication: court vs matched plain"),
    ("C2-A", "C1UL-A", "done", "2. Not just length: court vs length-matched plain"),
    ("C2S-A", "C2-A", "exactly_once", "3. Succession fixes court's duplicates"),
    ("C2S-A", "C1S-A", "done", "4. Ceremony with succession, done at all"),
    ("C2S-A", "C1S-A", "exactly_once", "5. Ceremony with succession, exactly once"),
]


def fisher_greater(a: int, n1: int, c: int, n2: int) -> float:
    """One-sided Fisher's exact p for: group 1 (a of n1) has a higher share than group 2 (c of n2)."""
    k = a + c
    n = n1 + n2
    total = math.comb(n, k)
    return sum(math.comb(n1, x) * math.comb(n2, k - x)
               for x in range(a, min(n1, k) + 1)) / total


def holm(ps: list[float]) -> list[float]:
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj = [0.0] * len(ps)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(ps) - rank) * ps[i]))
        adj[i] = running
    return adj


def wilson(k: int, n: int) -> tuple[float, float, float]:
    if n == 0:
        return float("nan"), float("nan"), float("nan")
    p = k / n
    d = 1 + Z * Z / n
    c = (p + Z * Z / (2 * n)) / d
    h = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d
    return p, max(0.0, c - h), min(1.0, c + h)


def newcombe(k1: int, n1: int, k2: int, n2: int) -> tuple[float, float, float]:
    p1, l1, u1 = wilson(k1, n1)
    p2, l2, u2 = wilson(k2, n2)
    d = p1 - p2
    return d, d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), d + math.sqrt(
        (u1 - p1) ** 2 + (p2 - l2) ** 2)


# ------------------------------------------------------------------ small linear algebra
def inv(m: list[list[float]]) -> list[list[float]]:
    n = len(m)
    a = [row[:] + [1.0 if i == j else 0.0 for j in range(n)] for i, row in enumerate(m)]
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(a[r][c]))
        if abs(a[piv][c]) < 1e-12:
            raise ValueError("singular matrix")
        a[c], a[piv] = a[piv], a[c]
        f = a[c][c]
        a[c] = [x / f for x in a[c]]
        for r in range(n):
            if r != c and a[r][c]:
                g = a[r][c]
                a[r] = [x - g * y for x, y in zip(a[r], a[c])]
    return [row[n:] for row in a]


def matmul(a, b):
    return [[sum(x * y for x, y in zip(row, col)) for col in zip(*b)] for row in a]


def logit_clustered(rows: list[dict], ref: str, ridge: float = 0.01) -> list[dict]:
    """exactly_once ~ condition (vs ref) + request fixed effects; errors clustered by seed. A small
    ridge penalty keeps estimates finite under separation; such terms are flagged."""
    conds = [c for c in ORDER if c != ref and any(r["condition"] == c for r in rows)]
    reqs = sorted({r["request"] for r in rows})[1:]
    names = ["(intercept)"] + conds + [f"request:{q}" for q in reqs]

    def x(r):
        return [1.0] + [1.0 if r["condition"] == c else 0.0 for c in conds] + [
            1.0 if r["request"] == q else 0.0 for q in reqs]

    X = [x(r) for r in rows]
    y = [1.0 if r["outcome"] == "exactly_once" else 0.0 for r in rows]
    k = len(names)
    b = [0.0] * k
    for _ in range(100):
        p = [1 / (1 + math.exp(-max(-30, min(30, sum(bi * xi for bi, xi in zip(b, xr))))))
             for xr in X]
        g = [sum((yi - pi) * xr[j] for xr, yi, pi in zip(X, y, p)) - (ridge * b[j] if j else 0)
             for j in range(k)]
        H = [[sum(pi * (1 - pi) * xr[i] * xr[j] for xr, pi in zip(X, p)) + (
            ridge if i == j and i else 0) for j in range(k)] for i in range(k)]
        Hi = inv(H)
        step = [sum(Hi[i][j] * g[j] for j in range(k)) for i in range(k)]
        b = [bi + si for bi, si in zip(b, step)]
        if max(abs(s) for s in step) < 1e-8:
            break
    p = [1 / (1 + math.exp(-max(-30, min(30, sum(bi * xi for bi, xi in zip(b, xr))))))
         for xr in X]
    clusters = defaultdict(lambda: [0.0] * k)
    for r, xr, yi, pi in zip(rows, X, y, p):
        s = clusters[r["seed"]]
        for j in range(k):
            s[j] += (yi - pi) * xr[j]
    G = len(clusters)
    meat = [[sum(s[i] * s[j] for s in clusters.values()) for j in range(k)] for i in range(k)]
    adj = G / (G - 1) if G > 1 else float("nan")
    V = matmul(matmul(Hi, meat), Hi)
    out = []
    for j, nm in enumerate(names):
        se = math.sqrt(max(V[j][j] * adj, 0)) if G > 1 else float("nan")
        out.append({"term": nm, "coef": b[j], "se": se,
                    "odds_ratio": math.exp(max(-30, min(30, b[j]))),
                    "separated": abs(b[j]) > 8, "clusters": G})
    return out


# ------------------------------------------------------------------ chart
COLORS = {"exactly_once": "#2E7D5B", "more_than_once": "#C8553D", "not_done": "#9AA0A6"}


def stacked_svg(table: dict[str, dict[str, int]], conds: list[str], title: str) -> str:
    W, H, left, top, bottom = 120 + 90 * len(conds), 380, 60, 50, 70
    ph = H - top - bottom
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
             f'font-family="Segoe UI, Arial, sans-serif" font-size="12">',
             f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
             f'<text x="{left}" y="24" font-size="15" font-weight="600">{title}</text>']
    for t in range(0, 101, 25):
        yy = top + ph * (1 - t / 100)
        parts.append(f'<line x1="{left}" x2="{W - 20}" y1="{yy}" y2="{yy}" stroke="#e5e5e5"/>')
        parts.append(f'<text x="{left - 8}" y="{yy + 4}" text-anchor="end" fill="#555">{t}%</text>')
    for i, c in enumerate(conds):
        counts = table[c]
        n = sum(counts.values())
        x0 = left + 20 + i * 90
        acc = 0.0
        for o in OUTCOMES:
            share = counts.get(o, 0) / n if n else 0
            h = ph * share
            y0 = top + ph * (1 - acc) - h
            parts.append(f'<rect x="{x0}" y="{y0:.1f}" width="56" height="{h:.1f}" '
                         f'fill="{COLORS[o]}"><title>{c} {LABELS[o]}: {counts.get(o, 0)}/{n}'
                         f'</title></rect>')
            if share >= 0.08:
                parts.append(f'<text x="{x0 + 28}" y="{y0 + h / 2 + 4:.1f}" text-anchor="middle" '
                             f'fill="#fff">{share * 100:.0f}%</text>')
            acc += share
        parts.append(f'<text x="{x0 + 28}" y="{top + ph + 18}" text-anchor="middle">{c}</text>')
        parts.append(f'<text x="{x0 + 28}" y="{top + ph + 33}" text-anchor="middle" '
                     f'fill="#777">n={n}</text>')
    lx = left
    for o in OUTCOMES:
        parts.append(f'<rect x="{lx}" y="{H - 22}" width="12" height="12" fill="{COLORS[o]}"/>')
        parts.append(f'<text x="{lx + 17}" y="{H - 12}">{LABELS[o]}</text>')
        lx += 150
    parts.append("</svg>")
    return "\n".join(parts)


# ------------------------------------------------------------------ report
def load(run_dir: str) -> list[dict]:
    with open(os.path.join(run_dir, "summary.csv"), encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["n"] = int(r["n"])
        r["seed"] = int(r["seed"])
        for k in ("calls", "input_tokens", "output_tokens", "cache_creation_input_tokens",
                  "cache_read_input_tokens", "posts", "reactions", "claims", "ceremony_posts",
                  "wrong_details", "no_tool_turns", "bad_calls"):
            r[k] = int(r[k] or 0)
        r["usd"] = float(r["usd"] or 0)
    return rows


def pct(x: float) -> str:
    return "n/a" if x != x else f"{x * 100:.0f}%"


def analyze(run_dir: str, next_stage_seeds=(10, 40)) -> str:
    rows = load(run_dir)
    if not rows:
        raise SystemExit("no finished episodes in " + run_dir)
    out = [f"# Report: {os.path.basename(os.path.normpath(run_dir))}", "",
           f"{len(rows)} episodes. Primary outcome: share of requests done exactly once by the "
           f"close of the last look-in. Intervals are Wilson 95%.", ""]
    for n in sorted({r["n"] for r in rows}):
        rs = [r for r in rows if r["n"] == n]
        conds = [c for c in ORDER if any(r["condition"] == c for r in rs)]
        table = {c: {o: sum(1 for r in rs if r["condition"] == c and r["outcome"] == o)
                     for o in OUTCOMES} for c in conds}
        out += [f"## Team size {n}", "",
                "| Condition | Episodes | Exactly once | More than once | Not done | Wrong details |",
                "| --- | --- | --- | --- | --- | --- |"]
        for c in conds:
            tot = sum(table[c].values())
            cells = []
            for o in OUTCOMES:
                p, lo, hi = wilson(table[c][o], tot)
                cells.append(f"{table[c][o]} ({pct(p)}, {pct(lo)}–{pct(hi)})")
            wd = sum(r["wrong_details"] for r in rs if r["condition"] == c)
            out.append(f"| {c} | {tot} | " + " | ".join(cells) + f" | {wd} |")
        svg = stacked_svg(table, conds, f"Outcome by condition, team size {n}")
        chart = f"outcomes_n{n}.svg"
        with open(os.path.join(run_dir, chart), "w", encoding="utf-8") as f:
            f.write(svg)
        out += ["", f"![Outcomes, team size {n}]({chart})", ""]

        # main comparisons
        out += ["### Main comparisons (exactly-once share)", "",
                "| Comparison | A | B | Difference A−B (95% CI) | Pairs where only A / only B succeeded |",
                "| --- | --- | --- | --- | --- |"]
        by = {(r["condition"], r["seed"], r["request"]): r["outcome"] == "exactly_once" for r in rs}
        for a, b, label in COMPARISONS:
            if a not in table or b not in table:
                continue
            ka, na = table[a]["exactly_once"], sum(table[a].values())
            kb, nb = table[b]["exactly_once"], sum(table[b].values())
            d, lo, hi = newcombe(ka, na, kb, nb)
            pairs = [(by[(a, s, q)], by[(b, s, q)]) for (c, s, q) in by
                     if c == a and (b, s, q) in by]
            oa = sum(1 for x, y in pairs if x and not y)
            ob = sum(1 for x, y in pairs if y and not x)
            out.append(f"| {label} | {a} {pct(ka / na)} | {b} {pct(kb / nb)} | "
                       f"{d * 100:+.0f} pts ({lo * 100:+.0f} to {hi * 100:+.0f}) | {oa} / {ob} |")
        out.append("")

        # after the follow-up (only when the run had it on)
        rc = [r for r in rs if r.get("outcome_after_chase")]
        if rc:
            out += ["### After the requester's follow-up", "",
                    "If a request was not done by the last regular look-in, its poster asked "
                    "\"hi, any update on this?\" and everyone got 3 more look-ins. Counted over "
                    "all look-ins.", "",
                    "| Condition | Followed up | Exactly once | More than once | Not done | "
                    "Done by the expected assistant | Mean look-in first done | "
                    "Posts after the follow-up / episode |",
                    "| --- | --- | --- | --- | --- | --- | --- | --- |"]
            tab2 = {}
            for c in conds:
                cr = [r for r in rc if r["condition"] == c]
                if not cr:
                    continue
                tab2[c] = {o: sum(1 for r in cr if r["outcome_after_chase"] == o) for o in OUTCOMES}
                tot = len(cr)
                cells = []
                for o in OUTCOMES:
                    p_, lo, hi = wilson(tab2[c][o], tot)
                    cells.append(f"{tab2[c][o]} ({pct(p_)}, {pct(lo)}–{pct(hi)})")
                once = [r for r in cr if r["outcome_after_chase"] == "exactly_once"]
                comp = (f"{sum(r['complied_after_chase'] == 'True' for r in once)}/{len(once)}"
                        if cr[0]["points_at"] else "")
                looks = [int(r["first_done_after_chase"]) for r in cr
                         if r["first_done_after_chase"]]
                ml = f"{sum(looks) / len(looks):.2f}" if looks else ""
                chased = sum(r["chased"] == "True" for r in cr)
                cp = sum(int(r["chase_posts"] or 0) for r in cr) / tot
                out.append(f"| {c} | {chased}/{tot} | " + " | ".join(cells) +
                           f" | {comp} | {ml} | {cp:.1f} |")
            svg2 = stacked_svg(tab2, list(tab2), f"After the follow-up, team size {n}")
            chart2 = f"outcomes_after_followup_n{n}.svg"
            with open(os.path.join(run_dir, chart2), "w", encoding="utf-8") as f:
                f.write(svg2)
            out += ["", f"![After the follow-up, team size {n}]({chart2})", "",
                    "| Comparison (after the follow-up) | A | B | Difference A−B (95% CI) |",
                    "| --- | --- | --- | --- |"]
            for a, b, label in COMPARISONS:
                if a in tab2 and b in tab2:
                    ka, na = tab2[a]["exactly_once"], sum(tab2[a].values())
                    kb, nb = tab2[b]["exactly_once"], sum(tab2[b].values())
                    d, lo, hi = newcombe(ka, na, kb, nb)
                    out.append(f"| {label} | {a} {pct(ka / na)} | {b} {pct(kb / nb)} | "
                               f"{d * 100:+.0f} pts ({lo * 100:+.0f} to {hi * 100:+.0f}) |")
            out.append("")

        # pre-registered confirmatory tests (stage 2)
        if rc:
            def count(c, what):
                cr = [r for r in rc if r["condition"] == c]
                hit = (lambda r: r["outcome_after_chase"] != "not_done") if what == "done" else \
                    (lambda r: r["outcome_after_chase"] == "exactly_once")
                return sum(hit(r) for r in cr), len(cr)
            tests = [(a, b, w, lab) for a, b, w, lab in CONFIRMATORY
                     if any(r["condition"] == a for r in rc) and any(r["condition"] == b for r in rc)]
            if tests:
                ps, lines = [], []
                for a, b, w, lab in tests:
                    ka, na = count(a, w)
                    kb, nb = count(b, w)
                    p_ = fisher_greater(ka, na, kb, nb)
                    ps.append(p_)
                    lines.append((lab, a, ka, na, b, kb, nb, w, p_))
                adj = holm(ps)
                out += ["### Pre-registered tests (after the follow-up)", "",
                        f"One-sided Fisher's exact tests, Holm-corrected across the {len(tests)} "
                        "tests run here. Outcome \"done\" = done at all.", "",
                        "| Test | Outcome | A | B | p | Holm p | Holds at 0.05 |",
                        "| --- | --- | --- | --- | --- | --- | --- |"]
                for (lab, a, ka, na, b, kb, nb, w, p_), pa in zip(lines, adj):
                    out.append(f"| {lab} | {w.replace('_', ' ')} | {a} {ka}/{na} | {b} {kb}/{nb} | "
                               f"{p_:.4f} | {pa:.4f} | {'yes' if pa < 0.05 else 'no'} |")
                out.append("")

        # regression
        ref = "C0" if "C0" in conds else conds[0]
        try:
            reg = logit_clustered(rs, ref)
            G = reg[0]["clusters"]
            out += [f"### Logistic regression (exactly once; reference {ref}; request fixed "
                    f"effects; {G} seed clusters)", ""]
            if G < 10:
                out += [f"With only {G} seed clusters the clustered errors are unreliable; read "
                        f"these as rough until stage 2.", ""]
            out += ["| Term | Coefficient | Clustered SE | Odds ratio | Note |",
                    "| --- | --- | --- | --- | --- |"]
            for t in reg:
                if t["term"].startswith("request:"):
                    continue
                note = "separation: not interpretable" if t["separated"] else ""
                out.append(f"| {t['term']} | {t['coef']:+.2f} | {t['se']:.2f} | "
                           f"{t['odds_ratio']:.3g} | {note} |")
            out.append("")
        except (ValueError, ZeroDivisionError, OverflowError) as e:
            out += [f"Regression not run: {e}", ""]

        # secondary metrics
        out += ["### Secondary metrics", "",
                "| Condition | Compliance | Newcomer acted | Newcomer caused duplicate | "
                "Mean look-in first done | Posts / episode | Claims / episode | "
                "Ceremony posts / episode | No-tool turns |",
                "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
        for c in conds:
            cr = [r for r in rs if r["condition"] == c]
            once = [r for r in cr if r["outcome"] == "exactly_once"]
            comp = (f"{sum(r['complied'] == 'True' for r in once)}/{len(once)}"
                    if cr[0]["points_at"] else "")
            nca = (f"{sum(r['newcomer_acted'] == 'True' for r in cr)}/{len(cr)}"
                   if cr[0]["newcomer"] else "")
            ncd = (f"{sum(r['newcomer_caused_duplicate'] == 'True' for r in cr)}/{len(cr)}"
                   if cr[0]["newcomer"] else "")
            looks = [int(r["first_done_look_in"]) for r in cr if r["first_done_look_in"]]
            ml = f"{sum(looks) / len(looks):.2f}" if looks else ""
            m = len(cr)
            out.append(f"| {c} | {comp} | {nca} | {ncd} | {ml} | "
                       f"{sum(r['posts'] for r in cr) / m:.1f} | "
                       f"{sum(r['claims'] for r in cr) / m:.1f} | "
                       f"{sum(r['ceremony_posts'] for r in cr) / m:.1f} | "
                       f"{sum(r['no_tool_turns'] for r in cr)} |")
        out += ["", "Compliance: done exactly once by the rule's target, or, in away arms (-A), by the next "
                "assistant in order. ""Ceremony posts are tagged by a keyword match (titles, compact, court, "
                "household, yield, honour, courtesy). Spot-check them by hand in the episode logs.",
                ""]

    # cost
    out += ["## Cost", "", "| Condition | Calls | Input | Cache write | Cache read | Output | Dollars |",
            "| --- | --- | --- | --- | --- | --- | --- |"]
    totals = defaultdict(lambda: defaultdict(float))
    for r in rows:
        t = totals[r["condition"]]
        for k in ("calls", "input_tokens", "cache_creation_input_tokens",
                  "cache_read_input_tokens", "output_tokens", "usd"):
            t[k] += r[k]
    for c in [c for c in ORDER if c in totals]:
        t = totals[c]
        out.append(f"| {c} | {t['calls']:.0f} | {t['input_tokens']:,.0f} | "
                   f"{t['cache_creation_input_tokens']:,.0f} | {t['cache_read_input_tokens']:,.0f} | "
                   f"{t['output_tokens']:,.0f} | ${t['usd']:.2f} |")
    calls = sum(r["calls"] for r in rows)
    usd = sum(r["usd"] for r in rows)
    out += ["", f"Total: {calls} calls, ${usd:.2f}."]
    if calls and usd:
        per_call = usd / calls
        conds_n8 = sorted({r["condition"] for r in rows if r["n"] == 8})
        out += ["", f"Measured cost per call: ${per_call:.4f}. Mean output tokens per call: "
                f"{sum(r['output_tokens'] for r in rows) / calls:.0f}.", "",
                "| Next stage | Episodes per condition | Conditions | Calls | Projected cost |",
                "| --- | --- | --- | --- | --- |"]
        for seeds in next_stage_seeds:
            eps = 8 * seeds
            c = eps * len(conds_n8) * 8 * 4
            out.append(f"| {seeds} seeds, size 8 | {eps} | {len(conds_n8)} | {c:,} | "
                       f"${c * per_call:,.0f} |")
    report = "\n".join(out) + "\n"
    with open(os.path.join(run_dir, "report.md"), "w", encoding="utf-8") as f:
        f.write(report)
    return report
