"""Calendar event building.

Nothing here touches Google. event_for() is pure, and add_event() is checked in
dry-run mode with build_service() replaced by something that raises, so the
suite runs with no credentials and no network.
"""

from datetime import date, datetime, time, timedelta

import calendar_api
import pytest
from calendar_api import add_event, days_bucket, event_for

DAY = date(2026, 12, 12)
EXAM = date(2026, 12, 17)


def at(hour, minute=0):
    return datetime.combine(DAY, time(hour, minute)).astimezone()


def start_of(event):
    return datetime.fromisoformat(event["start"]["dateTime"])


def end_of(event):
    return datetime.fromisoformat(event["end"]["dateTime"])


@pytest.mark.parametrize(
    "days,bucket",
    [(0, "imminent"), (1, "imminent"), (2, "imminent"),
     (3, "near"), (5, "near"), (7, "near"),
     (8, "far"), (30, "far")],
)
def test_days_bucket_boundaries(days, bucket):
    assert days_bucket(DAY + timedelta(days=days), DAY) == bucket


def test_intense_is_a_five_hour_block_at_nine():
    event = event_for("intense", EXAM, DAY, now=at(7))
    assert start_of(event) == at(9)
    assert end_of(event) - start_of(event) == timedelta(hours=5)


def test_light_is_a_one_hour_block_at_six():
    event = event_for("light", EXAM, DAY, now=at(7))
    assert start_of(event) == at(18)
    assert end_of(event) - start_of(event) == timedelta(hours=1)


def test_rest_is_an_all_day_event_with_an_exclusive_end():
    event = event_for("rest", EXAM, DAY)
    assert event["start"] == {"date": "2026-12-12"}
    assert event["end"] == {"date": "2026-12-13"}
    assert "dateTime" not in event["start"]


@pytest.mark.parametrize("action", ["intense", "light", "rest"])
def test_every_event_is_tagged(action):
    event = event_for(action, EXAM, DAY, now=at(7))
    assert event["extendedProperties"]["private"]["studyPlanner"] == action


@pytest.mark.parametrize("action", ["intense", "light", "rest"])
def test_the_description_carries_the_exam_date_and_bucket(action):
    event = event_for(action, EXAM, DAY, now=at(7))
    assert event["description"] == "Study planner: exam 2026-12-17, near"


@pytest.mark.parametrize(
    "now,expected",
    [(at(22, 43), at(23, 0)), (at(14, 5), at(14, 30)), (at(14, 0), at(14, 30))],
)
def test_a_slot_that_has_passed_moves_to_the_next_half_hour(now, expected):
    event = event_for("intense", EXAM, DAY, now=now)
    assert start_of(event) == expected


@pytest.mark.parametrize("action", ["intense", "light"])
def test_a_block_never_starts_in_the_past(action):
    for hour in range(0, 24):
        now = at(hour, 17)
        assert start_of(event_for(action, EXAM, DAY, now=now)) >= now


def test_add_event_is_dry_run_by_default(monkeypatch):
    def boom():
        raise AssertionError("dry run must not reach Google")

    monkeypatch.setattr(calendar_api, "build_service", boom)
    assert add_event("rest", EXAM, DAY) == event_for("rest", EXAM, DAY)
