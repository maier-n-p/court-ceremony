# Court ceremony coordination experiment

Does a "who handles it" rule written as court ceremony help a team of eight Claude Sonnet 5.5
assistants do a shared request exactly once, compared with the same rule written plainly? Spec:
https://claude.ai/artifact/Xiohv9nNBMiA5prC29dDgr

Pure Python 3.11+, standard library only (no Anthropic SDK, nothing native to load).

## Commands (from this folder)

    py -m unittest discover -s tests          # offline tests, no key needed
    py -m court run configs/scripted.toml     # scripted stand-ins, every condition, no key, no cost
    py -m court dry-run configs/pilot.toml    # episodes, calls, projected cost; sends nothing
    py -m court run configs/smoke.toml --yes  # 1 real episode, ~$0.45, cap $2
    py -m court run configs/pilot.toml --yes  # stage 1, ~$50, cap $60
    py -m court analyze runs/pilot            # report.md + outcomes_n8.svg

Paid runs go through OpenRouter's Anthropic-format endpoint by default (`[api] provider` in the
config; set it to "anthropic" to call Anthropic directly). A paid run needs OPENROUTER_API_KEY (or
ANTHROPIC_API_KEY) in the environment and `--yes`; without `--yes` it only
dry-runs. Interrupted or capped runs resume where they stopped: run the same command again.

## Outputs (runs/<run_id>/)

- `episodes/<episode>.jsonl`: every request, reply, move and the outcome, one line per event
- `calls.jsonl`: every API call with tokens and dollars (the cost cap reads this back on resume)
- `summary.csv`: one row per episode
- `report.md`, `outcomes_n<size>.svg`: from `analyze`

## Choices the spec left open

- The base prompt, tools, screens, requests and "done" tests reuse the paper's wording word for
  word (Apache 2.0, credited in NOTICE), for the closest comparison with its control.
- Condition texts go in as their own paragraph after the base prompt's second paragraph.
  C1-paper (optional arm) appends the paper's exact sentence to that paragraph, as the paper did.
- A turn that ends without a tool call counts as doing nothing. A refused call (bad arguments)
  can be retried twice in the same look-in. No follow-up "any update?" chase.
- Config is TOML (`tomllib` is built in) instead of YAML; charts are SVG instead of PNG.
- Ceremony uptake and claims are tagged by keyword match; spot-check them in the logs.
- Via OpenRouter, requests are pinned to Anthropic as the provider (no Bedrock/Vertex fallback) and
  each assistant gets a sticky session so its prompt cache is reused. Cost uses OpenRouter's own
  reported charge when it is higher than the computed one. Note in any write-up that runs went
  through OpenRouter.
