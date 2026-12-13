# Testing

54 tests, pytest. Code: [tests/](../tests).

```bash
python3 -m pytest tests/ -q -W ignore
```

`-W ignore` hides an unrelated `FutureWarning` pgmpy 1.1.2 throws on import.

## What counts as passing

One rule picks what gets a test: **every number published in `docs/` has to be
reproducible from the code.** So the suite is mostly regression against the
documented results, not coverage for its own sake. If a CPT or a utility weight
moves, the docs are caught out with the code.

Three criteria:

| Criterion | Means |
| --- | --- |
| Model is well formed | pgmpy's `check_model()` passes, structure and states match [variables-and-cpts.md](variables-and-cpts.md), every CPT column sums to 1 |
| Decisions reproduce | all five scenarios give the expected utilities in [utility-and-actions.md](utility-and-actions.md) to 0.01, and pick the documented action |
| Calendar events are correct | right shape, right length, tagged, and never scheduled in the past |

## Test data

The five scenarios in [scenarios/students.py](../scenarios/students.py) — the
same evidence sets the frontend and `run_scenarios.py` use. No separate
fixtures, so the tests check the thing that actually ships.

Expected values come from [utility-and-actions.md](utility-and-actions.md):

| Scenario | `intense` | `light` | `rest` | picks |
| --- | --- | --- | --- | --- |
| struggling | **34.72** | 32.41 | 9.38 | `intense` |
| average | 56.15 | **62.97** | 50.48 | `light` |
| advanced | 55.54 | 78.87 | **81.16** | `rest` |
| difficulty-hard | 36.95 | **53.88** | 51.90 | `light` |
| difficulty-easy | 51.95 | 73.59 | **74.41** | `rest` |

## The cases

| File | Tests | Checks |
| --- | --- | --- |
| [test_model.py](../tests/test_model.py) | 6 | 9 variables and 9 edges, state names, CPT columns sum to 1, `DiscreteBayesianNetwork` not the removed `BayesianNetwork`, `Success` has only `Prep` and `Stress` as parents |
| [test_decision.py](../tests/test_decision.py) | 25 | the table above, all three actions get picked somewhere, the posterior is a 6-cell joint, joint vs marginals, stress-weight flip points, d-separation both ways |
| [test_calendar.py](../tests/test_calendar.py) | 23 | `days_bucket` boundaries, 5-hour and 1-hour blocks, all-day rest event, tagging, next-half-hour fallback, dry run never reaches Google |

A few worth spelling out:

- **d-separation, both directions.** Observing `Mastery` and flipping all three
  difficulties gives identical scores. Leaving `Mastery` out, difficulty alone
  changes the action. That second one is the brief's requirement, so it gets a
  test rather than a paragraph.
- **Never in the past.** Sweeps all 24 hours and asserts the block starts at or
  after the current time. That's the bug from the first live calendar write.
- **Dry run.** `build_service` is swapped for a function that raises, so a
  passing test proves the default can't write to a real calendar.

## What isn't tested

- **The live calendar write.** Needs OAuth credentials and a real account, so
  it was verified by hand: event created, read back from Google, tag and
  duration intact. Everything up to the API call is tested.
- **The Streamlit frontend.** Checked by hand against the table above.
- **Root priors.** `D1`-`D3`, `Days` and `Action` are always observed, so their
  priors never affect a result.

## What testing caught

The docs used to claim that using the marginals instead of the joint shifts
expected utility by at most 0.249. True when it was measured, but only two
scenarios existed then. Across all five the worst case is **0.273**, on the
average student's `rest`. No decision changes, so the conclusion stood - the
number didn't. Both docs now say 0.273, and the bound in the test is 0.3.
