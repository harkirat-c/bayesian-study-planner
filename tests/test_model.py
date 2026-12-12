"""The network itself: structure, states, and valid CPTs.

Checks the model in src/bayes_net.py matches the one documented in
docs/variables-and-cpts.md, so the diagram and the code can't drift apart.
"""

import numpy as np
import pytest
from bayes_net import build_model
from pgmpy.models import DiscreteBayesianNetwork

EDGES = {
    ("D1", "Mastery"),
    ("D2", "Mastery"),
    ("D3", "Mastery"),
    ("Mastery", "Prep"),
    ("Action", "Prep"),
    ("Action", "Stress"),
    ("Days", "Stress"),
    ("Prep", "Success"),
    ("Stress", "Success"),
}

STATES = {
    "D1": ["easy", "hard"],
    "D2": ["easy", "hard"],
    "D3": ["easy", "hard"],
    "Days": ["imminent", "near", "far"],
    "Action": ["intense", "light", "rest"],
    "Mastery": ["low", "med", "high"],
    "Prep": ["low", "med", "high"],
    "Stress": ["low", "med", "high"],
    "Success": ["fail", "pass"],
}


@pytest.fixture(scope="module")
def model():
    return build_model()


def test_model_is_valid(model):
    assert model.check_model()


def test_it_is_a_discrete_bayesian_network(model):
    assert isinstance(model, DiscreteBayesianNetwork)


def test_nine_variables_and_nine_edges(model):
    assert set(model.nodes()) == set(STATES)
    assert set(model.edges()) == EDGES


def test_states_match_the_docs(model):
    for cpd in model.get_cpds():
        assert cpd.state_names[cpd.variable] == STATES[cpd.variable]


def test_every_cpt_column_sums_to_one(model):
    for cpd in model.get_cpds():
        assert np.allclose(cpd.get_values().sum(axis=0), 1)


def test_success_depends_only_on_prep_and_stress(model):
    assert set(model.get_parents("Success")) == {"Prep", "Stress"}
