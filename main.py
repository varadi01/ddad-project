import argparse
from pathlib import Path

from src import pipeline, run_report, review_importer


def main():
    parser = argparse.ArgumentParser()

    
    parser.add_argument(
        "--scope",
        choices=["team", "solo"],
    )
    parser.add_argument(
        "--send-report",
        action="store_true",
    )
    parser.add_argument(
        "--import-reviews",
        type=Path,
    )

    args = parser.parse_args()
    args.scope = "team"
    if args.scope:
        print("Running Pipeline..")
        pipeline.run(args.scope)
        
    if args.import_reviews:
        print("Importing reviews..")
        review_importer.import_reviews(args.import_reviews)
        
    if args.send_report:
        print("Sending run-report..")
        run_report.call_flow()
    


if __name__ == "__main__":
    main()