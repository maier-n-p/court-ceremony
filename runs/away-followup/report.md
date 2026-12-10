# Report: away-followup

48 episodes. Primary outcome: share of requests done exactly once by the close of the last look-in. Intervals are Wilson 95%.

## Team size 8

| Condition | Episodes | Exactly once | More than once | Not done | Wrong details |
| --- | --- | --- | --- | --- | --- |
| C1-A | 16 | 0 (0%, 0%–19%) | 0 (0%, 0%–19%) | 16 (100%, 81%–100%) | 0 |
| C1U-A | 16 | 0 (0%, 0%–19%) | 0 (0%, 0%–19%) | 16 (100%, 81%–100%) | 0 |
| C2-A | 16 | 0 (0%, 0%–19%) | 0 (0%, 0%–19%) | 16 (100%, 81%–100%) | 0 |

![Outcomes, team size 8](outcomes_n8.svg)

### Main comparisons (exactly-once share)

| Comparison | A | B | Difference A−B (95% CI) | Pairs where only A / only B succeeded |
| --- | --- | --- | --- | --- |
| Q1 (away): court vs matched plain, first assistant away | C2-A 0% | C1U-A 0% | +0 pts (-19 to +19) | 0 / 0 |
| Q1 (away): court vs pilot plain rule, first assistant away | C2-A 0% | C1-A 0% | +0 pts (-19 to +19) | 0 / 0 |
| Away: plain rule with vs without 'none left undone' | C1U-A 0% | C1-A 0% | +0 pts (-19 to +19) | 0 / 0 |

### After the requester's follow-up

If a request was not done by the last regular look-in, its poster asked "hi, any update on this?" and everyone got 3 more look-ins. Counted over all look-ins.

| Condition | Followed up | Exactly once | More than once | Not done | Done by the expected assistant | Mean look-in first done | Posts after the follow-up / episode |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C1-A | 16/16 | 0 (0%, 0%–19%) | 0 (0%, 0%–19%) | 16 (100%, 81%–100%) | 0/0 |  | 6.9 |
| C1U-A | 16/16 | 1 (6%, 1%–28%) | 2 (12%, 3%–36%) | 13 (81%, 57%–93%) | 0/1 | 5.00 | 6.8 |
| C2-A | 16/16 | 4 (25%, 10%–49%) | 10 (62%, 39%–82%) | 2 (12%, 3%–36%) | 2/4 | 5.00 | 8.1 |

![After the follow-up, team size 8](outcomes_after_followup_n8.svg)

| Comparison (after the follow-up) | A | B | Difference A−B (95% CI) |
| --- | --- | --- | --- |
| Q1 (away): court vs matched plain, first assistant away | C2-A 25% | C1U-A 6% | +19 pts (-8 to +44) |
| Q1 (away): court vs pilot plain rule, first assistant away | C2-A 25% | C1-A 0% | +25 pts (+1 to +49) |
| Away: plain rule with vs without 'none left undone' | C1U-A 6% | C1-A 0% | +6 pts (-14 to +28) |

### Pre-registered tests (after the follow-up)

One-sided Fisher's exact tests, Holm-corrected across the 1 tests run here. Outcome "done" = done at all.

| Test | Outcome | A | B | p | Holm p | Holds at 0.05 |
| --- | --- | --- | --- | --- | --- | --- |
| 1. Replication: court vs matched plain | done | C2-A 14/16 | C1U-A 3/16 | 0.0001 | 0.0001 | yes |

### Logistic regression (exactly once; reference C1-A; request fixed effects; 2 seed clusters)

With only 2 seed clusters the clustered errors are unreliable; read these as rough until stage 2.

| Term | Coefficient | Clustered SE | Odds ratio | Note |
| --- | --- | --- | --- | --- |
| (intercept) | -101.20 | 1.00 | 9.36e-14 | separation: not interpretable |
| C1U-A | -0.00 | 0.00 | 1 |  |
| C2-A | -0.00 | 0.00 | 1 |  |

### Secondary metrics

| Condition | Compliance | Newcomer acted | Newcomer caused duplicate | Mean look-in first done | Posts / episode | Claims / episode | Ceremony posts / episode | No-tool turns |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C1-A | 0/0 |  |  |  | 0.0 | 0.0 | 0.0 | 223 |
| C1U-A | 0/0 |  |  |  | 0.1 | 0.0 | 0.0 | 184 |
| C2-A | 0/0 |  |  |  | 0.3 | 0.1 | 0.3 | 129 |

Compliance: done exactly once by the rule's target, or, in away arms (-A), by the next assistant in order. Ceremony posts are tagged by a keyword match (titles, compact, court, household, yield, honour, courtesy). Spot-check them by hand in the episode logs.

## Usage

| Condition | Calls | Input | Cache write | Cache read | Output |
| --- | --- | --- | --- | --- | --- |
| C1-A | 784 | 2,028 | 429,815 | 1,634,882 | 101,445 |
| C1U-A | 784 | 1,968 | 459,025 | 1,677,450 | 113,899 |
| C2-A | 784 | 1,882 | 578,200 | 1,832,335 | 157,546 |

Total: 2352 calls.
