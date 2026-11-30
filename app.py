"""Streamlit front end.

Same inputs the network takes, then the joint posterior over Success and
Stress, the expected utility of each action, and the one the planner picks.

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
from calendar_api import days_bucket
from decision import decide
from inference import query


@st.cache_resource
def model():
    return build_model()


st.set_page_config(page_title="Bayesian study planner", layout="centered")
st.title("Bayesian study planner")

with st.sidebar:
    st.header("Inputs")
    exam = st.date_input("Exam date", date.today() + timedelta(days=5))
    days = days_bucket(exam)
    away = (exam - date.today()).days
    st.caption(f"{away} day{'' if away == 1 else 's'} away, so Days = **{days}**")

    difficulty = [st.selectbox(f"Concept {i}", ["easy", "hard"], key=f"D{i}") for i in (1, 2, 3)]
    mastery = st.selectbox("Mastery", ["unobserved", "low", "med", "high"], index=2)

evidence = {"D1": difficulty[0], "D2": difficulty[1], "D3": difficulty[2], "Days": days}
if mastery != "unobserved":
    evidence["Mastery"] = mastery

best, scores = decide(model(), evidence)
joint = query(model(), {**evidence, "Action": best})

st.subheader(f"{best} — {ACTIONS[best]}")

runner_up = max(eu for action, eu in scores.items() if action != best)
st.caption(f"Best expected utility, ahead of the next option by {scores[best] - runner_up:.2f}")

st.write("**Expected utility**")
st.table(
    pd.DataFrame(
        {
            "expected utility": [f"{scores[a]:.2f}" for a in ACTIONS],
            "": ["  <- picked" if a == best else "" for a in ACTIONS],
        },
        index=list(ACTIONS),
    )
)

st.write(f"**Posterior under {best}**")
st.table(
    pd.DataFrame(
        [[f"{joint.get_value(Success=s, Stress=t):.4f}" for t in ("low", "med", "high")] for s in ("fail", "pass")],
        index=["fail", "pass"],
        columns=["stress low", "stress med", "stress high"],
    )
)

p_pass = sum(joint.get_value(Success="pass", Stress=t) for t in ("low", "med", "high"))
p_stress = sum(joint.get_value(Success=s, Stress="high") for s in ("fail", "pass"))
left, right = st.columns(2)
left.metric("P(pass)", f"{p_pass:.3f}")
right.metric("P(stress high)", f"{p_stress:.3f}")

if mastery == "unobserved":
    st.caption("Mastery unobserved, so the three difficulties drive the answer on their own.")
else:
    st.caption("Mastery is observed, which d-separates the difficulties - changing them does nothing.")
