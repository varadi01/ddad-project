import string
import random
import os
import pandas
import pandas as pd
from src.file_service import OUTPUT_DIR
import json
import os
#import requests

COLUMNS = [
    "run_id",
    "project_id",
    "scope",
    "generated_at",
    "record_count",
    "accepted_count",
    "rejected_count",
    "case_count",
    "high_case_count",
]

export_path = OUTPUT_DIR / "run_report.json"

def generate_run_report(scope, start_time, total_rows, accepted_rows, rejected_rows, case_count, high_severity_count):
    report_df = pd.DataFrame(columns=COLUMNS)
    run_id = ''.join(random.choices(string.ascii_uppercase + string.digits, k=12))
    report_df = pd.DataFrame([{
        "run_id": run_id,
        "project_id": "P02",
        "scope": scope,
        "generated_at": start_time,
        "record_count": total_rows,
        "accepted_count": accepted_rows,
        "rejected_count": rejected_rows,
        "case_count": case_count,
        "high_case_count": high_severity_count,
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
    #res = requests.post(url="", json=json_payload)

    #print(json_payload)
