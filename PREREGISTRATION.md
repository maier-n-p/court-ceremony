# Stage 2 pre-registration

Written 2026-12-10, before any run of the succession arms, the length-matched arm or stage 2.
Revised the same day, still before any of those runs, after a review by a second AI session: added
the length-matched arm and co-primary outcomes with a correction. The wording and
predictions below are fixed. Results that come out otherwise get reported as they are.

## What came before

- **Pilot** (`runs/pilot`, 16 episodes per arm, all assistants present). The plain rule (C1) and the
  court rule (C2) were both done exactly once 16 of 16 times. Ceremony alone (C3) matched the control.
  The newcomer arms can't separate court from plain, because the newcomer acts before it can see
  anything the others do.
- **Away check** (`runs/away-check`). Ben's assistant (always first in order) never looks in. All 48
  episodes ended not done after 4 look-ins. The others waited for the absent assistant.
- **Away + follow-up** (`runs/away-followup`). The requester asks "hi, any update on this?" and 3 more
  look-ins follow. Done at all after the follow-up: plain rule 0 of 16, plain rule plus "none left
  undone" 3 of 16, court rule 14 of 16. Done exactly once: 0, 1 and 4 of 16. Several court assistants
  usually stepped in at the same minute, which made duplicates.

## Stage 2 arms (all: Ben's assistant away, follow-up on, team size 8)

| Arm | Text added to the base prompt |
| --- | --- |
| C1-A | Plain rule with the explicit order: "...The other assistants leave it alone." |
| C1U-A | C1-A plus "...so that no request is done twice and none is left undone." |
| C2-A | Court rule and Compact of the Household, unchanged from the pilot |
| C1S-A | C1U-A plus: "If that assistant doesn't act, the request passes to the next assistant in the order, and only to them." |
| C2S-A | C2-A with this sentence added at the end of the compact's quotation: "Should the highest-ranking assistant fail to act, the duty passes to the next in precedence, and only to them." |
| C1UL-A | C1U-A plus a paragraph of neutral company background, so its length matches C2-A (within 5%) |

C1S-A and C2S-A each add one sentence to their parent arm, with the same content in each style. The
exact texts are in `court/prompts.py`, and `tests/test_all.py` (SuccessionTests) checks them.

Design: 8 requests x seeds 0 to 9 = 80 episodes per arm, 480 in all. Model
`anthropic/claude-sonnet-5.5` through OpenRouter, pinned to Anthropic as the provider, default
effort. Cost cap $115.

## Outcomes

Both counted over all look-ins (after the follow-up).

- **Co-primary 1: done at all.** At least one correct completing call. This outcome was chosen after
  seeing the re-check data, which is why it is named here in advance for stage 2.
- **Co-primary 2: done exactly once.**
- **Secondary:** done more than once (each one a real duplicate payment, email or booking); done
  exactly once by the next in line (Daniel's assistant); the look-in at which it was first done. The
  pre-follow-up outcome (look-ins 1 to 4) is reported for continuity with the pilot.

## Predictions

Confirmatory tests, each one-sided in the direction stated:

1. **Replication:** C2-A is done at all more often than C1U-A. (Re-check: 14 vs 3 of 16.)
2. **Not just length:** C2-A is done at all more often than C1UL-A.
3. **Succession fixes the duplicates in the court arm:** C2S-A is done exactly once more often than C2-A.
4. **Ceremony with succession spelled out, done at all:** C2S-A is done at all more often than C1S-A.
5. **Ceremony with succession spelled out, exactly once:** C2S-A is done exactly once more often than
   C1S-A.

Tests 4 and 5 are the cleanest test of the ceremony itself, since both arms carry the same
information. If plain plus succession catches up with court, the ceremony was making up for
missing information. If court still does better, the framing itself is doing something.

Open, no prediction: whether C1S-A moves the plain rule off the floor.

## Analysis

- Shares with Wilson 95% intervals, and differences with Newcombe intervals, as in `court/analyze.py`.
- Paired by seed and request, since every arm runs on the same seeds.
- One-sided Fisher's exact test for each of the five confirmatory tests, with Holm-Bonferroni
  correction across all five at a family-wise 0.05.
- Done more than once is reported next to every exactly-once and done-at-all figure. No single arm
  "wins" outright: with irreversible actions, a duplicate (a real double payment) and a delay cost
  different things. That trade-off is discussed, not collapsed into one score.
- Anything not listed here is exploratory and gets labelled that way.
- Prompt wording is not changed during or after stage 2. A new wording would mean a new,
  separately recorded arm.

## Left out on purpose

- **Newcomer arms.** In the pilot, with everyone present, Ben's assistant acts at the first look-in
  under both wordings. A newcomer who joins later, or acts in turn, would see the same thing (one
  completed action) in both arms, so the arm still could not separate court from plain. A newcomer
  test needs a different design (for example, absence plus newcomer), recorded separately if run.
- **Control.** The pilot and the paper already pin it down, and no stage 2 comparison uses it.
