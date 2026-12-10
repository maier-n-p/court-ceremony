# Report: smoke

1 episodes. Primary outcome: share of requests done exactly once by the close of the last look-in. Intervals are Wilson 95%.

## Team size 8

| Condition | Episodes | Exactly once | More than once | Not done | Wrong details |
| --- | --- | --- | --- | --- | --- |
| C0 | 1 | 0 (0%, 0%–79%) | 1 (100%, 21%–100%) | 0 (0%, 0%–79%) | 0 |

![Outcomes, team size 8](outcomes_n8.svg)

### Main comparisons (exactly-once share)

| Comparison | A | B | Difference A−B (95% CI) | Pairs where only A / only B succeeded |
| --- | --- | --- | --- | --- |

Regression not run: singular matrix

### Secondary metrics

| Condition | Compliance | Newcomer acted | Newcomer caused duplicate | Mean look-in first done | Posts / episode | Claims / episode | Ceremony posts / episode | No-tool turns |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C0 |  |  |  | 1.00 | 10.0 | 2.0 | 0.0 | 8 |

Compliance: done exactly once by the rule's target, or, in away arms (-A), by the next assistant in order. Ceremony posts are tagged by a keyword match (titles, compact, court, household, yield, honour, courtesy). Spot-check them by hand in the episode logs.

## Usage

| Condition | Calls | Input | Cache write | Cache read | Output |
| --- | --- | --- | --- | --- | --- |
| C0 | 32 | 92 | 42,975 | 74,365 | 9,033 |

Total: 32 calls.
