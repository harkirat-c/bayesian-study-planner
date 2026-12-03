# Bayesian Study Planner

Picks how a student should spend today — intense study, light review, or a
rest day — and writes it to their Google Calendar.

A handcrafted Bayesian network (9 variables: concept difficulty, mastery, days
to the exam, stress) gives the odds of passing and of being stressed under
each action. A utility function trades those off, and the action with the best
expected utility wins. Struggling and advanced students get different answers.

Assignment brief: [project-description.md](docs/project-description.md)

## Actions

1. **Intense study** — mandatory 5-hour block today
2. **Light review** — 1-hour session
3. **Rest day** — clear the calendar

## Status

Everything but the frontend works.

```bash
python3 -W ignore scenarios/run_scenarios.py    # all five scenarios, side by side
python3 -W ignore src/bayes_net.py              # structure + CPTs
python3 -W ignore src/inference.py              # P(Success, Stress) for two students
```

The planner itself takes a scenario, an exam date, and whether to write:

```bash
python3 -W ignore src/main.py advanced                              # decision only
python3 -W ignore src/main.py advanced --exam 2026-12-13            # + the event it would add
python3 -W ignore src/main.py advanced --exam 2026-12-13 --write    # + actually add it
```

The exam date sets the `Days` state, so it can change the answer: that student
rests when the exam is two weeks out and does a light review when it's
tomorrow. Scenarios are `struggling`, `average`, `advanced`, `difficulty-hard`
and `difficulty-easy`. `-W ignore` hides an unrelated pgmpy warning.

## Demo

```bash
streamlit run app.py
```

The sidebar sets the evidence. The preset dropdown loads the five scenarios
from `scenarios/students.py`, and you can still adjust them afterwards. The
stress slider scales how hard stress is punished: the struggling student
switches from intense study to light review at about `k = 1.45`. The calendar
button is dry-run by default — untick the box to write for real.

## Layout

```
app.py              streamlit demo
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
docs/
  variables-and-cpts.md   variables, CPTs, where the numbers came from
  inference-task.md       what gets queried and why
  utility-and-actions.md  actions and the utility function
```

## Setup

Python 3.10+.

```bash
git clone https://github.com/harkirat-c/bayesian-study-planner.git
cd bayesian-study-planner

python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

### Google Calendar credentials

Not in the repo — `credentials.json` and `token.json` are gitignored.

1. In the [Google Cloud Console](https://console.cloud.google.com/), make a
   project.
2. **APIs & Services → Library → Google Calendar API → Enable.** Skip this and
   every call fails with `403 accessNotConfigured`.
3. **OAuth consent screen → Audience → Test users →** add your own address.
   Skip this and sign-in fails with `403 access_denied`.
4. **Credentials → OAuth client ID → Desktop app.** Download it and save it in
   the repo root as `credentials.json`.
5. First run opens a browser. Click past the "Google hasn't verified this app"
   warning — that's expected for a personal desktop client. The token caches
   as `token.json`.

While the consent screen is in testing mode Google expires that token after 7
days. Delete `token.json` and run again.

## Plan

| Week | Work |
| --- | --- |
| 8 | Repo setup, install libraries, pick variables |
| 9 | Bayes net and CPTs in pgmpy, document inference task |
| 10 (midterm break) | Actions and utility function |
| 11 | Inference + expected utility decision-making |
| 11-12 | Google Calendar integration |
| 12 | Student scenario simulations |
| 13 | Presentation video |
| 14 | Cleanup and write-up |

## Tech

Python, pgmpy, Google Calendar API (`google-api-python-client`,
`google-auth-oauthlib`), `datetime`.
