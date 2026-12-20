import argparse
from pathlib import Path

from src import pipeline, run_report, review_importer


def main():
    parser = argparse.ArgumentParser()

    commands = parser.add_mutually_exclusive_group(required=True)
    commands.add_argument(
        "--scope",
        choices=["team", "solo", ],
    )
    commands.add_argument(
        "--send-report",
    )
    commands.add_argument(
        "--import-reviews",
        type=Path,
    )

    args = parser.parse_args()

    if args.import_reviews:
        print("Importing reviews..")
        review_importer.import_reviews(args.import_reviews)
    elif args.send_report:
        print("Sending run-report..")
        run_report.call_flow()
    else:
        print("Running Pipeline..")
        pipeline.run(args.scope)


if __name__ == "__main__":
    main()