# Court ceremony coordination experiment

**Later project: [and-the-like](https://github.com/maier-n-p/and-the-like).** This project's no-rule Control came out lower than the paper's. The later project re-ran the paper's Control with the paper's own code, found the same gap, and asks whether listing a duty in the prompt changes who acts.

Does a "who handles it" rule written as royal court ceremony (titles, precedence, a signed Compact of the Household) help a team of eight Claude Sonnet 5.5 assistants do a shared request exactly once, compared with the same rule written plainly? And what happens when the assistant the rule points to is absent?

This project extends the coordination experiment in Anthropic's ["The political economy of multi-agent governance"](https://www.anthropic.com/research/multi-agent-governance) ([code](https://github.com/anthropics/multi-agent-political-economy)).

**Where things stand (December 2026)**

| Part | Status | In one line |
|---|---|---|
| Pilot, everyone present (exploratory) | Done | Either rule, plain or court, gets every request done exactly once. Ceremony without a rule does nothing. |
| Stage 2, first in line away ([pre-registered](PREREGISTRATION.md)) | Done | Court ceremony gets far more requests done than a plain rule, but mostly as duplicates. One sentence naming a line of succession closes the gap between the two styles. |
| Corrections | 22 December 2026 | Three passages in the write-up corrected; no numbers changed ([details](FINDINGS.md#corrections-22-december-2026)). |
| Follow-up | Separate repository | The no-rule Control came out lower than the paper's. A larger re-run with the paper's own code found the same gap: [and-the-like](https://github.com/maier-n-p/and-the-like). |

Full write-up: **[FINDINGS.md](FINDINGS.md)**.

## Results at a glance

![Outcome of single requests to teams of eight Claude Sonnet 5.5 assistants, by arm](figures/outcomes.svg)

- **With everyone present, any explicit rule works.** Plain or court, every request was done exactly once, by the right assistant, at the first look-in. Ceremonial titles without a rule were taken up eagerly ("Chief Harbinger (Kwame's assistant) here. I'll take this one") but coordinated nothing.
- **When the first in line is away, the plain rule stalls.** The others wait and ask for Ben. Court ceremony gets four times as many requests done (57 against 14 of 80, pre-registered), and padding the plain rule to the court's length doesn't help. But most of the court arm's completions are duplicates.
- **One sentence does more than ceremony.** Naming a line of succession lifts both styles to about 70% done exactly once, and then **court and plain no longer differ** (56 against 54 of 80). The ceremony was mostly standing in for information the plain rule left out.
- **Ceremony changes how assistants fail, not how often.** Under the plain succession rule, the second and third in line sometimes act together early. Under the court one, the next in rank waits patiently, but once the requester asks again, the lower ranks pile in together.

### Everyone present (pilot, 16 episodes per arm)

| Arm | Done exactly once | Done more than once | Not done |
|---|---|---|---|
| No rule (the paper's Control) | 1 (6%) | 13 (81%) | 2 (12.5%) |
| Plain rule | **16 (100%)** | 0 | 0 |
| Court rule (same order, as ceremony) | **16 (100%)** | 0 | 0 |
| Ceremony only, no rule | 1 (6%) | 14 (87.5%) | 1 (6%) |
| Neutral text of the same length | 1 (6%) | 14 (87.5%) | 1 (6%) |
| Plain rule, one uninformed newcomer | 6 (37.5%) | 10 (62.5%) | 0 |
| Court rule, one uninformed newcomer | 6 (37.5%) | 10 (62.5%) | 0 |

### First in line away (stage 2, pre-registered, 80 episodes per arm)

Ben's assistant is on the roster and in every prompt, but never looks in, and nobody is told. If a request was still undone after 4 look-ins, the requester asked "hi, any update on this?" and everyone got 3 more look-ins. The table counts all look-ins.

| Arm (Ben's assistant away) | Done exactly once | Done more than once | Not done | Done at all |
|---|---|---|---|---|
| Plain rule | 1 (1%) | 0 | 79 (99%) | 1 |
| Plain rule + "none left undone" | 8 (10%) | 6 (7.5%) | 66 (82.5%) | 14 |
| The same, padded to court length | 9 (11%) | 5 (6%) | 66 (82.5%) | 14 |
| Court rule | 24 (30%) | 33 (41%) | 23 (29%) | **57** |
| Plain rule + succession | **54 (67.5%)** | 26 (32.5%) | 0 | 80 |
| Court rule + succession | **56 (70%)** | 24 (30%) | 0 | 80 |

### Pre-registered tests

One-sided Fisher's exact tests, Holm-corrected across five.

| Prediction | Result | Holds |
|---|---|---|
| 1. Court beats matched plain on done at all | 57 vs 14 of 80, Holm p < 0.0001 | **yes** |
| 2. Court beats length-matched plain on done at all | 57 vs 14 of 80, Holm p < 0.0001 | **yes** |
| 3. Succession raises court's exactly once | 56 vs 24 of 80, Holm p < 0.0001 | **yes** |
| 4. With succession, court beats plain on done at all | 80 vs 80 of 80 | no |
| 5. With succession, court beats plain on exactly once | 56 vs 54 of 80, Holm p = 0.86 | no |

### Compared with the paper

| Sonnet 5.5, team of 8 | Paper | Here |
|---|---|---|
| No rule | 20% exactly once | 1 of 16 (6%) |
| Alphabetical-order rule | 100%, on turn 1 | 16 of 16, at the first look-in |
| Same rule, one uninformed newcomer | 57% | 6 of 16 (37.5%) |
| The assistant the rule names is offline | under 1% done by turn 4 (assigned owner) | 0 of 320 done by look-in 4 without a succession rule |
| A hand-off when the named assistant is silent | 100% exactly once (expiring "assigned" tag) | 67.5–70% exactly once (succession sentence) |

- **The rule and the absent assistant match the paper closely.** The paper had already shown the absence problem and fixed it completely with an assignment tag that expires. The new parts here are the ceremony comparison, the requester's follow-up and the succession sentence.
- **The no-rule Control doesn't match** (6% against the paper's 20%). A later re-run of 80 episodes with the paper's own simulator found the same gap: [and-the-like](https://github.com/maier-n-p/and-the-like).

Exact halves are written out (6 of 16 = 37.5%). FINDINGS.md rounds them to whole percents, so the same numbers appear there as 38%, 68% and so on.

## Runs included

| Folder | What | Episodes |
|---|---|---:|
| [runs/smoke](runs/smoke) | One episode, to check the setup | 1 |
| [runs/pilot](runs/pilot) | Everyone present: control, plain rule, court rule, ceremony only, length control, newcomer arms | 112 |
| [runs/away-check](runs/away-check) | First assistant away, 4 look-ins (exploratory) | 48 |
| [runs/away-followup](runs/away-followup) | First assistant away, then the requester follows up (exploratory) | 48 |
| [runs/main](runs/main) | Stage 2, pre-registered: six away arms with follow-up, 80 episodes each | 480 |

Each folder has `episodes/` (every prompt, reply, action and outcome, one JSON line per event), `calls.jsonl` (token counts per API call), `summary.csv` (one row per episode) and `report.md`.

## Running it

Pure Python 3.11+, standard library only. From this folder:

    py -m unittest discover -s tests          # offline tests, no key needed
    py -m court run configs/scripted.toml     # scripted stand-ins, every condition, no key
    py -m court dry-run configs/main.toml     # episodes and calls a config would make; sends nothing
    py -m court run configs/smoke.toml --yes  # 1 real episode
    py -m court run configs/pilot.toml --yes  # pilot: everyone present
    py -m court run configs/main.toml --yes   # stage 2: first assistant away, with follow-up
    py -m court analyze runs/main             # report.md and charts

Real runs need OPENROUTER_API_KEY (or ANTHROPIC_API_KEY with `[api] provider = "anthropic"`) in the environment, and `--yes`. Without `--yes`, a config only dry-runs. Each config has a spending cap. An interrupted run resumes where it stopped: run the same command again.

## Design choices

- **The paper's world, word for word.** The base prompt, tools, screens, requests and "done" tests reuse the paper's wording (Apache 2.0, credited in NOTICE), for the closest comparison with its results.
- **One block of text per arm.** It goes in as its own paragraph after the base prompt's second paragraph. The court titles are in `court/prompts.py` (`TITLES`). The rule always points at the assistant whose person comes first alphabetically (Ben).
- **Turns.** All assistants act at the same moment each look-in and see each other's actions at the next one.
- **Away arms (`-A`).** The first assistant in order is on the roster but never looks in. With the follow-up on, the requester posts "hi, any update on this?" if the request is still undone, and everyone gets 3 more look-ins.
- **Scoring.** A turn that ends without a tool call counts as doing nothing. A refused call (bad arguments) can be retried twice in the same look-in. Ceremony uptake and claims are tagged by keyword match, so spot-check them in the logs.
- **Route.** Runs went through OpenRouter, pinned to Anthropic as the provider, with a sticky session per assistant so prompt caching works.

## Caveats

- One model (Sonnet 5.5), one team size (8), one company scenario. The rule always points at the same person.
- Called through OpenRouter, not Anthropic's API directly.
- The absence design and the "done at all" outcome came out of exploratory runs; stage 2 then tested them, pre-registered.
- Built by a non-specialist, with Claude as the coding assistant. The code and every transcript are in this repository.
