# Court ceremony coordination experiment

Does a "who handles it" rule written as royal court ceremony (titles, precedence, a signed Compact
of the Household) help a team of eight Claude Sonnet 5.5 assistants do a shared request exactly
once, compared with the same rule written plainly? And what happens when the assistant the rule
points to is absent?

An extension of the coordination experiment in Anthropic's
["The political economy of multi-agent governance"](https://www.anthropic.com/research/multi-agent-governance)
([code](https://github.com/anthropics/multi-agent-political-economy)).

- **Results:** [FINDINGS.md](FINDINGS.md)
- **Stage 2 design and predictions, fixed before running:** [PREREGISTRATION.md](PREREGISTRATION.md)

Pure Python 3.11+, standard library only.

## Commands (from this folder)

    py -m unittest discover -s tests          # offline tests, no key needed
    py -m court run configs/scripted.toml     # scripted stand-ins, every condition, no key
    py -m court dry-run configs/main.toml     # episodes and calls a config would make; sends nothing
    py -m court run configs/smoke.toml --yes  # 1 real episode
    py -m court run configs/pilot.toml --yes  # pilot: everyone present
    py -m court run configs/main.toml --yes   # stage 2: first assistant away, with follow-up
    py -m court analyze runs/main             # report.md and charts

Real runs need OPENROUTER_API_KEY (or ANTHROPIC_API_KEY with `[api] provider = "anthropic"`) in
the environment, and `--yes`. Without `--yes` a config only dry-runs. Each config has a spending
cap. An interrupted run resumes where it stopped: run the same command again.

## Runs included

| Folder | What |
| --- | --- |
| `runs/smoke` | One episode, to check the setup |
| `runs/pilot` | Everyone present: control, plain rule, court rule, ceremony only, length control, newcomer arms |
| `runs/away-check` | First assistant away, 4 look-ins |
| `runs/away-followup` | First assistant away, then the requester follows up |
| `runs/main` | Stage 2, pre-registered: six away arms with follow-up, 80 episodes each |

Each folder has `episodes/` (every prompt, reply, action and outcome, one JSON line per event),
`calls.jsonl` (token counts per API call), `summary.csv` (one row per episode) and `report.md`.

## Design choices

- The base prompt, tools, screens, requests and "done" tests reuse the paper's wording word for
  word (Apache 2.0, credited in NOTICE), for the closest comparison with its results.
- Condition texts go in as their own paragraph after the base prompt's second paragraph. The
  court titles are in `court/prompts.py` (`TITLES`).
- All assistants act at the same moment each look-in and see each other's actions at the next one.
- Away arms (`-A`): the first assistant in order is on the roster but never looks in. With the
  follow-up on, the requester posts "hi, any update on this?" if the request is still undone, and
  everyone gets 3 more look-ins.
- A turn that ends without a tool call counts as doing nothing. A refused call (bad arguments)
  can be retried twice in the same look-in.
- Ceremony uptake and claims are tagged by keyword match. Spot-check them in the logs.
- Runs went through OpenRouter, pinned to Anthropic as the provider, with a sticky session per
  assistant so prompt caching works.
- Built by a non-specialist with Claude as the coding assistant.
