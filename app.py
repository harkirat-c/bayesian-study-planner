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


st.set_page_config(page_title="Bayesian study planner", layout="centered")

st.title("Bayesian study planner")
st.write(
    "Decides what a student should do today - a five hour study block, a one hour "
    "review, or a rest day - and puts it on their Google Calendar."
)

with st.expander("How it decides"):
    st.write(
        "Describe the student on the left. A Bayesian network turns that into the "
        "odds of passing the exam and of being stressed, for each of the three "
        "actions. A utility function scores those outcomes, and the action with the "
        "best expected utility wins."
    )

with st.sidebar:
    st.header("The student")
    st.selectbox("Preset scenario", ["custom"] + list(STUDENTS), key="preset", on_change=load_preset)
    st.caption("Loads a simulated student. Everything below stays editable.")

    st.session_state.setdefault("exam", date.today() + timedelta(days=5))
    exam = st.date_input("Exam date", key="exam")
    days = days_bucket(exam)
    away = (exam - date.today()).days
    st.caption(f"{away} day{'' if away == 1 else 's'} away, so Days = **{days}**")

    difficulty = [st.selectbox(f"Concept {i}", ["easy", "hard"], key=f"D{i}") for i in (1, 2, 3)]

    st.session_state.setdefault("mastery", "med")
    mastery = st.selectbox("Mastery", ["unobserved", "low", "med", "high"], key="mastery")
    st.caption("Unobserved lets the network infer it from the three concepts.")

    k = st.slider("Stress tolerance", 0.5, 2.0, 1.0, 0.05)
    st.caption("How hard stress is punished. 1.0 is the table in the write-up; higher means a student who copes with it worse.")

evidence = {"D1": difficulty[0], "D2": difficulty[1], "D3": difficulty[2], "Days": days}
if mastery != "unobserved":
    evidence["Mastery"] = mastery

best, scores = decide(model(), evidence, utility_table(k))
joints = {a: query(model(), {**evidence, "Action": a}) for a in ACTIONS}
p_pass = {a: sum(j.get_value(Success="pass", Stress=t) for t in ("low", "med", "high")) for a, j in joints.items()}
p_high = {a: sum(j.get_value(Success=s, Stress="high") for s in ("fail", "pass")) for a, j in joints.items()}

st.header("Today's plan")
st.success(f"**{best}** - {ACTIONS[best]}")

second = max((eu, action) for action, eu in scores.items() if action != best)
st.caption(f"Best expected utility, {scores[best] - second[0]:.2f} ahead of {second[1]}.")

if k != 1.0:
    default_best, _ = decide(model(), evidence)
    note = f"Stress tolerance is set to {k:.2f}, not the default 1.00."
    if default_best != best:
        note += f" At 1.00 the pick would be {default_best}."
    st.info(note)

st.header("Why")
st.write("Each action trades the chance of passing against the chance of being stressed. Expected utility prices that trade, and the highest wins.")
st.table(
    pd.DataFrame(
        {
            "chance of passing": [f"{p_pass[a]:.0%}" for a in ACTIONS],
            "chance of high stress": [f"{p_high[a]:.0%}" for a in ACTIONS],
            "expected utility": [f"{scores[a]:.2f}" for a in ACTIONS],
            "": ["<- picked" if a == best else "" for a in ACTIONS],
        },
        index=list(ACTIONS),
    )
)

st.header("What the model expects")
st.write(f"The six outcomes under the **{best}** plan. This is exactly what the utility function scores:")
st.table(
    pd.DataFrame(
        [[f"{joints[best].get_value(Success=s, Stress=t):.4f}" for t in ("low", "med", "high")] for s in ("fail", "pass")],
        index=["fail", "pass"],
        columns=["stress low", "stress med", "stress high"],
    )
)
st.caption(
    "These six numbers are the joint posterior, and the utility function's only input. "
    + (
        "Mastery is unobserved, so the three difficulties drive the answer on their own."
        if mastery == "unobserved"
        else "Mastery is observed, which d-separates the difficulties - changing them does nothing."
    )
)

st.header("Put it on the calendar")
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
