import os
from typing import Literal
from pydantic import BaseModel
from dotenv import load_dotenv
from google import genai
from google.genai import types
import pandas as pd
from dataaccess.data_reader import get_data_from_csv

load_dotenv()

class WorkOrderExtraction(BaseModel):
    task_type: Literal[
        "mowing", 
        "tree_work", 
        "gutter_cleaning", 
        "painting", 
        "paving_repair", 
        "leaf_clearing", 
        "other"
    ]
    work_at_height: bool
    hazard_mentioned: bool

SYSTEM_INSTRUCTION = """
You are a precise data analysis assistant that extracts structured information from campus outdoor maintenance work request texts.
Extract the following fields accurately:
- task_type: one of mowing, tree_work, gutter_cleaning, painting, paving_repair, leaf_clearing, other.
- work_at_height: true if the job requires a lift platform, roof, or ladder above ground level; false otherwise.
- hazard_mentioned: true if the text mentions a specific hazard (e.g., wasp nest, broken glass, power line); false otherwise.
""".strip()


def build_prompt(request_text):
    return f"""
Extract structured information from the following campus outdoor maintenance work request text: {request_text}
"""
def call_gemini(prompt):
    api_key = os.environ.get("GEMINI_API_KEY")
    client = genai.Client(api_key=api_key)
    
    response = client.models.generate_content(
            model="gemini-3.1-flash-lite",
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                response_mime_type="application/json",
                response_json_schema=WorkOrderExtraction.model_json_schema(),
                temperature=0.1,
            ),
    )
    
    return WorkOrderExtraction.model_validate_json(response.text)

def classify_request(request_text):
    prompt = build_prompt(request_text)
    return call_gemini(prompt)



def main():
    wo, _, _ = get_data_from_csv
    datas = pd.DataFrame(wo.df)
    
    new_data = pd.DataFrame(columns=['WorkOrderID', 'SiteID', 'CrewID', 'WorkDate', 'PlannedHours', 'Outdoor', "RequestText", "task_type", "work_at_height", "hazard_mentioned"])
    for _, rows in datas.iterrows():
        request_text = rows["RequestText"]
        classification = classify_request(request_text)
        new_data = pd.concat([new_data, pd.DataFrame([{
            'WorkOrderID': rows['WorkOrderID'],
            'SiteID': rows['SiteID'],
            'CrewID': rows['CrewID'],
            'WorkDate': rows['WorkDate'],
            'PlannedHours': rows['PlannedHours'],
            'Outdoor': rows['Outdoor'],
            "RequestText": request_text,
            "task_type": classification.task_type,
            "work_at_height": classification.work_at_height,
            "hazard_mentioned": classification.hazard_mentioned
        }])], ignore_index=True)
            
    
    new_data.to_csv("./data/classified_work_orders.csv", index=False)
if __name__ == "__main__":
    main()
