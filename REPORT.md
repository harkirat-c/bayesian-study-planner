# Bayesian Planner Project Report

Harkirat Chahal - 45804978  
COSC 329 - Learning Analytics  
December 2026

Code: <https://github.com/harkirat-c/bayesian-study-planner>

## Overview

Most study planners are really just calendars with reminders attached. You
tell them when your exam is and they block out time. They have no opinion
about whether studying today is actually a good idea.

Mine does. It takes three course concepts and how hard each one is, how well
the student knows the material, and how many days are left before the exam. It
then picks one of three actions: an intense 5-hour study block today, a light
1-hour review, or a rest day with nothing scheduled, and writes that decision
to the student's real Google Calendar. It never applies a threshold to its
inputs. It works out the probability of passing and of being stressed under
each action, scores those outcomes with a utility function, and takes whichever
action has the highest expected utility. Resting is allowed to win, and for a
student who is already prepared it usually does.

## How I built it

1. Picked nine variables, within the brief's limit of around ten: three
   concept difficulties D1 to D3 (easy or hard), Mastery, Days until the exam,
   Action, Prep, Stress and Success.

2. Built the network and wrote the conditional probability tables by hand. The
   difficulties feed mastery, mastery and today's action give preparedness, the
   action and days remaining give stress, and preparedness and stress decide
   whether the student passes. That is 108 entries, all chosen by me and
   justified in docs/variables-and-cpts.md.

3. Defined the three actions so their names match the states of the Action
   variable. Choosing an action just means setting Action=intense as evidence
   and running the network again, so there is no separate code path per action.

4. Wrote the utility function over the six possible outcomes. Passing while
   calm anchors the top at 100, failing while burnt out is the only negative at
   -20, and stress costs 30 points on the pass row and 40 on the fail row,
   since stress hurts more when it doesn't buy you anything.

5. Ran inference once per action using pgmpy's Variable Elimination, which is
   exact rather than sampled. Success and Stress are queried together because
   they are the two inputs the utility function takes.

6. Compared the expected utilities and took the highest, then wrote the winning
   action to Google Calendar over the OAuth desktop flow. Events are tagged so
   planner events stay identifiable, and nothing is ever deleted.

I also added a Streamlit frontend and a test suite, neither of which was in the
original plan.

## Features completed

| Week | Planned | Done | Where |
| --- | --- | --- | --- |
| 8 | Repo setup, libraries, pick variables | yes | requirements.txt |
| 9 | Bayes net and CPTs, document inference task | yes | src/bayes_net.py, docs/ |
| 10 | Actions and utility function | yes | src/actions.py, src/utility.py |
| 11 | Inference and expected utility decision | yes | src/inference.py, src/decision.py |
| 11-12 | Google Calendar integration | yes | src/calendar_api.py |
| 12 | Student scenario simulations | yes | scenarios/ |
| 13 | Presentation video | yes | submitted separately |
| 14 | Cleanup, tests, write-up | yes | tests/, this report |
| extra | Streamlit frontend | yes | app.py |
| extra | Network diagram | yes | docs/network.html |

## Testing and results

No training was involved. There is no dataset and nothing is learned, since the
brief asked for handcrafted CPTs, so there is no accuracy figure or train/test
split to report. Testing instead checks three things: that the model is well
formed, that all five scenarios reproduce the expected utilities I published
and pick the documented action, and that calendar events come out the right
shape and are never scheduled in the past.

Running the five simulated students:

```console
$ python3 -W ignore scenarios/run_scenarios.py
scenario                 intense    light     rest   picks
struggling                 34.72    32.41     9.38   intense
average                    56.15    62.97    50.48   light
advanced                   55.54    78.87    81.16   rest
difficulty-hard            36.95    53.88    51.90   light
difficulty-easy            51.95    73.59    74.41   rest
```

The first three students have their mastery given directly and between them
trigger all three actions. The last two leave mastery unknown so the system has
to infer it from concept difficulty alone, which is the brief's requirement
that different difficulties produce different actions.

The automated suite is 54 tests:

```console
$ python3 -m pytest tests/ -q -W ignore
......................................................           [100%]
54 passed in 1.25s
```

Six cover the network structure and the CPTs, twenty-five cover the decisions
in the table above along with the sensitivity bands and d-separation, and
twenty-three cover calendar event building. None of them need Google
credentials or make a network call. The one thing they can't cover is the live
calendar write, which I checked by hand instead: the planner created an event
and I read it back from Google with its tag and duration intact.

## Discussion

The headline results are what I was hoping for. A struggling student with hard
concepts and an exam tomorrow is told to study intensely, and an advanced
student with easy concepts and two weeks left is told to rest.

The reason the advanced student rests surprised me. I assumed resting would win
on stress and lose on pass chance, with the utility function weighing one
against the other. That isn't what happens. Intense study gives that student a
74% chance of passing with a 60% chance of high stress, while a light review
gives 82% and 8%. Cramming is worse on both counts at once, because they
already know the material so the extra hours barely move their preparedness
while the stress drags their performance down. No weighting of the utility
function could ever pick intense study there.

The biggest thing I got wrong was structural. The brief asks for different
concept difficulties to produce different actions, and for a while mine
couldn't do that. Every path from the difficulty variables to the query runs
through mastery, so once mastery is observed the difficulties stop mattering
and the answer is identical whether the concepts are all easy or all hard.
Conditioning on the variable in the middle cuts the connection, which is
d-separation doing exactly what it should. The fix was two extra scenarios that
leave mastery unobserved, so the network has to infer it and difficulty drives
the decision again.

Two things make me cautious about the output. Querying the joint distribution
over Success and Stress is correct in theory, since stress is a parent of
success and my utility table isn't separable, but using the product of the
marginals instead only changes the expected utility by at most 0.273 and picks
the same action every time. And the margins are thin: between 6.82 and 0.82
points on a scale spanning roughly 25 to 70. Scaling every stress penalty by a
factor k flips the struggling student from intense study to light review at
k = 1.42, so someone who disagreed with my stress numbers by 40% would get
different advice from the same model. Writing the tests also caught a claim I
would otherwise have submitted, where the documented gap between the joint and
the marginals was 0.249, measured back when only two scenarios existed.

If I carried this on, the first thing would be fitting the CPTs from real data
instead of choosing 108 numbers myself, which is the weakest part of the
project. I would add an edge from days remaining to preparedness, which I left
out to keep the tables small but which means the model can't say that more time
gives more room to recover. The bigger change would be planning a week rather
than a day, as a sequential decision problem over the days before the exam, so
it could schedule a rest day because an intense day is coming and let stress
accumulate across days. Reading exam dates out of the calendar instead of
having them typed in would also make it properly personalised.

## Limitations and known bugs

A 5-hour block can't start at 9am if it is already 11pm, so it starts at the
next half hour and runs to around 4am. It never schedules into the past, which
was the worse version of that bug, and a test now covers it. Exam dates are
typed in rather than read from the calendar, the planner only picks today's
action rather than a schedule, and there is no link from days remaining to
preparedness. While the Google consent screen is in testing mode the saved
token expires after seven days and has to be regenerated. These are design
limits rather than breakage, and there are no known defects in the code paths
the tests cover.

## How to run it

```
git clone https://github.com/harkirat-c/bayesian-study-planner.git
cd bayesian-study-planner
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python3 -W ignore scenarios/run_scenarios.py    # all five scenarios
python3 -m pytest tests/ -q -W ignore           # the test suite
python3 -W ignore src/main.py struggling --exam 2026-12-14
streamlit run app.py                            # the web frontend
```

Only writing to a real calendar needs Google credentials, and the README
explains how to set those up. Everything else, including the tests, runs
without them.
