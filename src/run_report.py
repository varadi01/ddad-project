import string
import random
import os
import pandas
import pandas as pd
from src.file_service import OUTPUT_DIR

COLUMNS = ["RunID", "RunTimestamp", "ProjectID",
    "TotalRows", "AcceptedRows", "RejectedRows",
    "ExtractionFailed", "FlagCount", "CaseCount",
    "HighCaseCount", "MediumCaseCount", "DurationSeconds"
]

export_path = OUTPUT_DIR / "run_report.csv"

def generate_run_report(start_time, total_rows, accepted_rows, flag_count, case_count, high_severity_count):
    report_df = pd.DataFrame(columns=COLUMNS)
    run_id = ''.join(random.choices(string.ascii_uppercase + string.digits, k=12))
    report_df = pd.DataFrame([{
        "RunID": run_id,
        "RunTimestamp": start_time,
        "ProjectID": "P02",
        "Scope": "Team",
        "TotalRows": total_rows,
        "AcceptedRows": accepted_rows,
        "RejectedRows": total_rows - accepted_rows,
        "FlagCount": flag_count,
        "CaseCount": case_count,
        "HighCaseCount": high_severity_count,
    }])

    if (len(open(export_path, "r").read()) == 0):
        report_df.to_csv(export_path, index=False, mode="w")
    else:
        report_df.to_csv(export_path, mode="a", index=False, header=False)
    


def call_flow():
    if not os.path.exists(export_path):
        raise FileNotFoundError("No previous run report found to send")

    df = pandas.read_csv(export_path)
    last_row = df.iloc[-1]
    json_payload = last_row.to_json()

    #TODO url
    # import requests
    # res = requests.post(url="", json=json_payload)

    print(json_payload)
