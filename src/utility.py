"""Utility of each outcome the network can produce.

Scores a (Success, Stress) pair: 100 is the best outcome, -20 the worst.
k scales how much stress is punished - k=1 is the committed table, higher
means a student who tolerates stress less well.
docs/utility-and-actions.md explains where the six numbers come from.
"""


def utility_table(k=1.0):
    return {
        ("pass", "low"): 100,
        ("pass", "med"): 100 - 12 * k,
        ("pass", "high"): 100 - 30 * k,
        ("fail", "low"): 20,
        ("fail", "med"): 20 - 20 * k,
        ("fail", "high"): 20 - 40 * k,
    }


UTILITY = utility_table()
