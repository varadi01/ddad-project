import string
import random
import os
import pandas
import pandas as pd
from src.file_service import OUTPUT_DIR
import json
import os

COLUMNS = ["RunID", "RunTimestamp", "ProjectID",
    "TotalRows", "AcceptedRows", "RejectedRows",
    "ExtractionFailed", "FlagCount", "CaseCount",
    "HighCaseCount", "MediumCaseCount", "DurationSeconds"
]

export_path = OUTPUT_DIR / "run_report.json"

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
    
    
    if os.path.exists(export_path) and os.path.getsize(export_path) > 0:
        with open(export_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = {}
    
    new_entries = report_df.set_index("RunID").to_dict(orient="index")
    data.update(new_entries)
    
    with open(export_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, default=str)
    
        
    

def call_flow():
    if not os.path.exists(export_path):
        raise FileNotFoundError("No previous run report found to send")

    df = pandas.read_json(export_path)
    last_row = df.iloc[-1]
    json_payload = last_row.to_json()

    #TODO url
    # import requests
    # res = requests.post(url="", json=json_payload)

    print(json_payload)
