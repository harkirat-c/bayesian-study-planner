"""Expected utility of each action, and the action to take.

Runs inference with the action applied as evidence, then scores the resulting
joint posterior with the utility table. docs/utility-and-actions.md explains
the method and the numbers.
"""

from actions import ACTIONS
from inference import query
from utility import UTILITY


def expected_utility(model, evidence, action, utility=UTILITY):
    joint = query(model, {**evidence, "Action": action})
    return sum(joint.get_value(Success=s, Stress=t) * u for (s, t), u in utility.items())


def decide(model, evidence, utility=UTILITY):
    scores = {action: expected_utility(model, evidence, action, utility) for action in ACTIONS}
    return max(scores, key=scores.get), scores
