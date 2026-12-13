# Bayesian Study Planner

Picks how a student should spend today - intense study, light review, or a rest
day - and writes it to their Google Calendar.

A handcrafted Bayesian network (9 variables: concept difficulty, mastery, days
to the exam, stress) gives the odds of passing and of being stressed under each
action. A utility function trades those off, and the action with the best
expected utility wins. Struggling and advanced students get different answers.

Assignment brief: [project-description.md](docs/project-description.md).
Write-up: [REPORT.md](REPORT.md).

## Status

Complete. Everything in the original plan is built and working, and the five
scenarios reproduce their documented results. 54 tests pass.

| Week | Planned | Built | Where | Demo |
| --- | --- | --- | --- | --- |
| 8 | Repo setup, libraries, pick variables | yes | [requirements.txt](requirements.txt) | `pip install -r requirements.txt` |
| 9 | Bayes net and CPTs, document the inference task | yes | [src/bayes_net.py](src/bayes_net.py) | `python3 -W ignore src/bayes_net.py` |
| 10 | Actions and utility function | yes | [src/actions.py](src/actions.py), [src/utility.py](src/utility.py) | - |
| 11 | Inference + expected utility decision | yes | [src/inference.py](src/inference.py), [src/decision.py](src/decision.py) | `python3 -W ignore src/inference.py` |
| 11-12 | Google Calendar integration | yes | [src/calendar_api.py](src/calendar_api.py) | `python3 -W ignore src/calendar_api.py` |
| 12 | Student scenario simulations | yes | [scenarios/](scenarios) | `python3 -W ignore scenarios/run_scenarios.py` |
| 13 | Presentation video | yes | submitted separately | - |
| 14 | Cleanup, tests, write-up | yes | [tests/](tests), [REPORT.md](REPORT.md) | `python3 -m pytest tests/ -q -W ignore` |

Two things beyond the plan: a Streamlit frontend ([app.py](app.py)) and a
network diagram ([docs/network.html](docs/network.html)).

## Known issues

| Issue | Detail |
| --- | --- |
| Late blocks run past midnight | A 5-hour block can't start at 9am if it's already 11pm, so it starts at the next half hour and ends at 4am. It never schedules in the past, which was the worse bug. |
| Exam dates are typed in | The planner doesn't read them out of the calendar. That needs a second OAuth scope and guessing which event is an exam. |
| One day at a time | It picks today's action, not a revision schedule. Nothing carries over to tomorrow. |
| No `Days -> Prep` edge | More time left should mean more room to recover. The model can't say that - it keeps every CPT at 9 columns. Documented in [variables-and-cpts.md](docs/variables-and-cpts.md). |
| Token expires weekly | While the OAuth consent screen is in testing mode Google kills the token after 7 days. Delete `token.json` and run again. |

No open bugs beyond these. They're design limits, not breakage.

## Actions

1. **Intense study** - mandatory 5-hour block today
2. **Light review** - 1-hour session
3. **Rest day** - clear the calendar

## Setup

Python 3.10+. Tested on 3.13.7.

```bash
git clone https://github.com/harkirat-c/bayesian-study-planner.git
cd bayesian-study-planner

python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

That's enough for everything except the live calendar write, which needs
credentials - see below.

## Running it

```bash
python3 -W ignore scenarios/run_scenarios.py    # all five scenarios, side by side
python3 -W ignore src/bayes_net.py              # structure + CPTs
python3 -W ignore src/inference.py              # P(Success, Stress) for two students
```

The planner itself takes a scenario, an exam date, and whether to write:

```bash
python3 -W ignore src/main.py advanced                              # decision only
python3 -W ignore src/main.py advanced --exam 2026-12-20            # + the event it would add
python3 -W ignore src/main.py advanced --exam 2026-12-20 --write    # + actually add it
```

The exam date sets the `Days` state, so it can change the answer: that student
rests when the exam is two weeks out and does a light review when it's
tomorrow. Scenarios are `struggling`, `average`, `advanced`, `difficulty-hard`
and `difficulty-easy`. `-W ignore` hides an unrelated pgmpy warning.

Expected output from `run_scenarios.py`:

```
scenario                 intense    light     rest   picks
struggling                 34.72    32.41     9.38   intense
average                    56.15    62.97    50.48   light
advanced                   55.54    78.87    81.16   rest
difficulty-hard            36.95    53.88    51.90   light
difficulty-easy            51.95    73.59    74.41   rest
```

## Tests

```bash
python3 -m pytest tests/ -q -W ignore
```

54 tests, no credentials or network needed. Criteria, cases and test data:
[testing.md](docs/testing.md).

## Demo

```bash
streamlit run app.py
```

The sidebar sets the evidence. The preset dropdown loads the five scenarios
from `scenarios/students.py`, and you can still adjust them afterwards. The
stress slider scales how hard stress is punished: the struggling student
switches from intense study to light review at about `k = 1.42`. The calendar
button is dry-run by default - untick the box to write for real.

## Layout

```
app.py              streamlit demo
REPORT.md           the write-up
src/
  bayes_net.py      network + handcrafted CPTs
  inference.py      Variable Elimination query
  actions.py        the three actions
  utility.py        success vs. stress trade-off
  decision.py       expected utility per action, picks the best
  calendar_api.py   Google Calendar OAuth + events
  main.py           entry point
scenarios/
  students.py       simulated students (evidence sets)
  run_scenarios.py  runs them all and compares
tests/
  test_model.py     structure, states, CPTs
  test_decision.py  the five scenarios, sensitivity, d-separation
  test_calendar.py  event building, never in the past
docs/
  variables-and-cpts.md   variables, CPTs, where the numbers came from
  inference-task.md       what gets queried and why
  utility-and-actions.md  actions and the utility function
  testing.md              testing criteria and cases
  network.html            the network diagram
```

## Google Calendar credentials

Not in the repo - `credentials.json` and `token.json` are gitignored.

1. In the [Google Cloud Console](https://console.cloud.google.com/), make a
   project.
2. **APIs & Services → Library → Google Calendar API → Enable.** Skip this and
   every call fails with `403 accessNotConfigured`.
3. **OAuth consent screen → Audience → Test users →** add your own address.
   Skip this and sign-in fails with `403 access_denied`.
4. **Credentials → OAuth client ID → Desktop app.** Download it and save it in
   the repo root as `credentials.json`.
5. First run opens a browser. Click past the "Google hasn't verified this app"
   warning - that's expected for a personal desktop client. The token caches
   as `token.json`.

Only `--write` and the frontend's calendar button need this. Everything else,
including the tests, runs without it.

## Tech

Python, pgmpy (Variable Elimination), Google Calendar API
(`google-api-python-client`, `google-auth-oauthlib`), `datetime`, Streamlit,
pytest.
