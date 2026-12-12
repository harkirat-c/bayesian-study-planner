"""Inference and the expected-utility decision.

Test data is the five scenarios in scenarios/students.py. The expected scores
are the ones published in docs/utility-and-actions.md, so if a CPT or a utility
weight changes, the docs are caught out with the code.

The marginals bound is 0.3 because the measured worst case across all five
scenarios is 0.273, on the average student's rest action.
"""

import pytest
from bayes_net import build_model
from decision import decide
from inference import query
from students import STUDENTS
from utility import UTILITY, utility_table

SCORES = {
    "struggling": {"intense": 34.72, "light": 32.41, "rest": 9.38},
    "average": {"intense": 56.15, "light": 62.97, "rest": 50.48},
    "advanced": {"intense": 55.54, "light": 78.87, "rest": 81.16},
    "difficulty-hard": {"intense": 36.95, "light": 53.88, "rest": 51.90},
    "difficulty-easy": {"intense": 51.95, "light": 73.59, "rest": 74.41},
}

PICKS = {
    "struggling": "intense",
    "average": "light",
    "advanced": "rest",
    "difficulty-hard": "light",
    "difficulty-easy": "rest",
}


@pytest.fixture(scope="module")
def model():
    return build_model()


@pytest.mark.parametrize("name", SCORES)
def test_scenario_scores_match_the_docs(model, name):
    _, scores = decide(model, STUDENTS[name])
    assert scores == pytest.approx(SCORES[name], abs=0.01)


@pytest.mark.parametrize("name", PICKS)
def test_scenario_picks_the_documented_action(model, name):
    best, _ = decide(model, STUDENTS[name])
    assert best == PICKS[name]


def test_all_three_actions_get_chosen_somewhere(model):
    picks = {decide(model, e)[0] for e in STUDENTS.values()}
    assert picks == {"intense", "light", "rest"}


def test_posterior_is_a_joint_over_six_outcomes(model):
    joint = query(model, {**STUDENTS["struggling"], "Action": "intense"})
    assert set(joint.variables) == {"Success", "Stress"}
    assert joint.values.size == 6
    assert joint.values.sum() == pytest.approx(1.0)


def eu_from_marginals(model, evidence, action):
    joint = query(model, {**evidence, "Action": action})
    success = joint.marginalize(["Stress"], inplace=False)
    stress = joint.marginalize(["Success"], inplace=False)
    return sum(
        success.get_value(Success=s) * stress.get_value(Stress=t) * u
        for (s, t), u in UTILITY.items()
    )


@pytest.mark.parametrize("name", SCORES)
def test_marginals_shift_eu_a_little_but_change_no_decision(model, name):
    evidence = STUDENTS[name]
    approx = {a: eu_from_marginals(model, evidence, a) for a in SCORES[name]}
    shift = max(abs(approx[a] - SCORES[name][a]) for a in approx)
    assert shift <= 0.3
    assert max(approx, key=approx.get) == PICKS[name]


@pytest.mark.parametrize(
    "name,k,expected",
    [
        ("struggling", 1.0, "intense"),
        ("struggling", 1.4, "intense"),
        ("struggling", 1.5, "light"),
        ("advanced", 0.3, "light"),
        ("advanced", 0.5, "rest"),
        ("advanced", 1.0, "rest"),
    ],
)
def test_stress_weight_flips_where_the_docs_say(model, name, k, expected):
    best, _ = decide(model, STUDENTS[name], utility_table(k))
    assert best == expected


def test_observing_mastery_blocks_the_difficulties(model):
    easy = {"D1": "easy", "D2": "easy", "D3": "easy", "Mastery": "low", "Days": "imminent"}
    hard = {**easy, "D1": "hard", "D2": "hard", "D3": "hard"}
    assert decide(model, easy)[1] == pytest.approx(decide(model, hard)[1])


def test_without_mastery_difficulty_alone_changes_the_action(model):
    assert decide(model, STUDENTS["difficulty-hard"])[0] == "light"
    assert decide(model, STUDENTS["difficulty-easy"])[0] == "rest"
