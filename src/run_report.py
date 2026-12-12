import string
import random
import pandas as pd
from src.file_service import OUTPUT_DIR

COLUMNS = ["RunID", "RunTimestamp", "ProjectID",
    "TotalRows", "AcceptedRows", "RejectedRows",
    "ExtractionFailed", "FlagCount", "CaseCount",
    "HighCaseCount", "MediumCaseCount", "DurationSeconds"
]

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
    export_path = OUTPUT_DIR / "run_report.csv"
    if (len(open(export_path, "r").read()) == 0):
        report_df.to_csv(export_path, index=False, mode="w")
    else:
        report_df.to_csv(export_path, mode="a", index=False, header=False)
    
    
