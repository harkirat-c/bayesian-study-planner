"""Streamlit front end.

Same inputs the network takes, then the joint posterior over Success and
Stress, the expected utility of each action, and the one the planner picks.
The button writes that action to Google Calendar.

    streamlit run app.py
"""

import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root / "src"))
sys.path.insert(0, str(root / "scenarios"))

from actions import ACTIONS
from bayes_net import build_model
from calendar_api import add_event, days_bucket
from decision import decide
from inference import query
from students import STUDENTS
from utility import utility_table

EXAM_OFFSET = {"imminent": 1, "near": 5, "far": 14}
LABELS = {"intense": "Intense study", "light": "Light review", "rest": "Rest day"}


@st.cache_resource
def model():
    return build_model()


def load_preset():
    scenario = STUDENTS.get(st.session_state.preset)
    if scenario is None:
        return
    st.session_state.D1 = scenario["D1"]
    st.session_state.D2 = scenario["D2"]
    st.session_state.D3 = scenario["D3"]
    st.session_state.mastery = scenario.get("Mastery", "unobserved")
    st.session_state.exam = date.today() + timedelta(days=EXAM_OFFSET[scenario["Days"]])


st.set_page_config(page_title="Bayesian study planner", layout="wide")

st.title("Bayesian study planner")
st.write("Tells a student what to do today - study hard, review lightly, or rest - and puts it on their Google Calendar.")

with st.sidebar:
    st.header("Describe the student")
    st.caption("Change anything here and the whole page updates.")

    st.selectbox("Load an example", ["custom"] + list(STUDENTS), key="preset", on_change=load_preset)

    st.divider()
    st.session_state.setdefault("exam", date.today() + timedelta(days=5))
    exam = st.date_input("When is the exam?", key="exam")
    days = days_bucket(exam)
    away = (exam - date.today()).days

    difficulty = [st.selectbox(f"Concept {i}", ["easy", "hard"], key=f"D{i}") for i in (1, 2, 3)]

    st.session_state.setdefault("mastery", "med")
    mastery = st.selectbox("How well do they know it?", ["unobserved", "low", "med", "high"], key="mastery")
    st.caption("Pick unobserved to let the network work it out from the three concepts.")

    st.divider()
    k = st.slider("How badly do they handle stress?", 0.5, 2.0, 1.0, 0.05)
    st.caption("1.0 is the default. Higher means stress counts against a plan more.")

evidence = {"D1": difficulty[0], "D2": difficulty[1], "D3": difficulty[2], "Days": days}
if mastery != "unobserved":
    evidence["Mastery"] = mastery

best, scores = decide(model(), evidence, utility_table(k))
joints = {a: query(model(), {**evidence, "Action": a}) for a in ACTIONS}
p_pass = {a: sum(j.get_value(Success="pass", Stress=t) for t in ("low", "med", "high")) for a, j in joints.items()}
p_high = {a: sum(j.get_value(Success=s, Stress="high") for s in ("fail", "pass")) for a, j in joints.items()}

hard = difficulty.count("hard")
st.header("1. This student")
st.markdown(
    f"Exam is **{'today' if away == 0 else f'in {away} day' + ('' if away == 1 else 's')}** "
    f"({days}) · **{hard} of 3** concepts are hard · "
    f"mastery is **{mastery}** · stress tolerance **{k:.2f}**"
)

st.header("2. What they should do today")
st.success(f"## {LABELS[best]}\n{ACTIONS[best]}")

runner_up = max((eu, action) for action, eu in scores.items() if action != best)
st.caption(f"Scored {scores[best] - runner_up[0]:.2f} higher than {LABELS[runner_up[1]].lower()}.")

if k != 1.0:
    default_best, _ = decide(model(), evidence)
    note = f"Stress tolerance is {k:.2f}, not the default 1.00."
    if default_best != best:
        note += f" At 1.00 the answer would be {LABELS[default_best].lower()}."
    st.info(note)

st.header("3. Why")
st.write(
    "Each plan is run through the network separately. A plan is good when the student is likely "
    "to pass and unlikely to be stressed, and the score prices those two against each other."
)

for column, action in zip(st.columns(3), ACTIONS):
    with column.container(border=True):
        st.markdown(f"#### {LABELS[action]}" + ("  ✅" if action == best else ""))
        st.caption(ACTIONS[action])
        st.metric("Score", f"{scores[action]:.1f}")
        st.write(f"Passes the exam &nbsp; **{p_pass[action]:.0%}**", unsafe_allow_html=True)
        st.write(f"Ends up stressed &nbsp; **{p_high[action]:.0%}**", unsafe_allow_html=True)

with st.expander("The numbers behind the winning score"):
    st.write(
        f"The network returns these six probabilities for the {LABELS[best].lower()} plan - every "
        "combination of passing or failing with low, medium or high stress. The utility function "
        "gives each combination a value, and the score is the average, weighted by how likely each one is."
    )
    st.table(
        pd.DataFrame(
            [[f"{joints[best].get_value(Success=s, Stress=t):.4f}" for t in ("low", "med", "high")] for s in ("fail", "pass")],
            index=["fails", "passes"],
            columns=["low stress", "medium stress", "high stress"],
        )
    )
    st.caption(
        "Mastery is unobserved, so the three concept difficulties drive the answer on their own."
        if mastery == "unobserved"
        else "Mastery is observed, which d-separates the concept difficulties - changing them does nothing."
    )

st.header("4. Put it on the calendar")
dry_run = st.checkbox("Dry run - show the event without sending it", value=True)
if st.button("Add to Google Calendar", type="primary"):
    try:
        event = add_event(best, exam, dry_run=dry_run)
    except Exception as error:
        st.error(str(error))
    else:
        if dry_run:
            st.info(f"Nothing sent. Would add: {event['summary']}")
        else:
            st.success(f"Added: {event['summary']}")
            st.markdown(f"[Open it in Google Calendar]({event['htmlLink']})")
