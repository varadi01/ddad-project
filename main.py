import argparse
from pathlib import Path

from src import pipeline, flow_caller


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--scope",
        required=True,
        choices=["team", "solo",],
    )

    commands = parser.add_mutually_exclusive_group(required=False)
    commands.add_argument(
        "--send-report",
    )
    commands.add_argument(
        "--import-reviews",
        type=Path,
        metavar="FILE",
    )
    #todo scopes

    args = parser.parse_args()

    # if args.import_reviews:
    #     import_reviews(args.scope, args.import_reviews)
    if args.send_report:
        flow_caller.call_flow()
    else:
        pipeline.run()


if __name__ == "__main__":
    main()