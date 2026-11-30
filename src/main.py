"""Entry point.

Decides today's action for one scenario and prints the expected utility of
every option. Give it an exam date and it also builds the calendar event;
--write actually sends it.

    python3 -W ignore src/main.py [scenario] [--exam YYYY-MM-DD] [--write]
"""

import argparse
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scenarios"))

from actions import ACTIONS
from bayes_net import build_model
from calendar_api import add_event, days_bucket
from decision import decide
from students import STUDENTS


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("scenario", nargs="?", default="struggling", choices=list(STUDENTS))
    parser.add_argument("--exam", type=date.fromisoformat, help="exam date, YYYY-MM-DD")
    parser.add_argument("--write", action="store_true", help="send the event to Google Calendar")
    args = parser.parse_args()

    if args.write and not args.exam:
        parser.error("--write needs --exam YYYY-MM-DD")

    evidence = dict(STUDENTS[args.scenario])
    if args.exam:
        evidence["Days"] = days_bucket(args.exam)

    best, scores = decide(build_model(), evidence)

    header = f"{args.scenario} student"
    if args.exam:
        header += f", exam {args.exam} ({evidence['Days']})"
    print(header)
    for action, eu in scores.items():
        print(f"  {action:8s} {eu:6.2f}" + ("  <-" if action == best else ""))
    print(f"  {ACTIONS[best]}")

    if args.exam:
        event = add_event(best, args.exam, dry_run=not args.write)
        if args.write:
            print(f"\nadded to your calendar: {event['htmlLink']}")
        else:
            print(f"\ndry run, would add: {event['summary']} (--write to send it)")


if __name__ == "__main__":
    main()
