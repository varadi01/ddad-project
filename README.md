# Field Work (P02)

### Software structure
```text
data/*.csv ──► Python pipeline ──────────────► SQLite database ──► SQL reports
                 │  validation                (output/project.sqlite)   (output/sql/Qn.csv)
                 │  public API (context data)
                 │  Gemini (JSON extraction from free text)
                 │  review rules → flags → cases
                 ▼
            output/cases.csv ──► SharePoint list ──► Power Apps review app ──► F2 approval flow
                 │
                 └─ run report (JSON) ── Email sending (SMTP)──► F1 Power Automate flow ──► Excel table + receipt

Team only: review decisions ──► back into SQLite ──► precision per rule ──► one rule tuned (feedback loop)
```
### Usage

Clone & create virtual environment
```bash
git clone https://github.com/varadi01/ddad-project
cd ddad-project/src
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

To run the pipeline and create products in './output'
```bash
python main.py --scope team
```

To call F1
```
python main.py --scope team --send-report
```

### Expected Environmental Variables
- GEMINI_API_KEY

### Gemini evaluation

We evaluated on llm_dev_set.csv file. The results are following:
- task_type accuracy: 100%
- work_at_height accuracy: 80%
- hazard_mentioned accuracy: 100%
- Overall accuracy: 93.33%
- Exact match on each records: 80% (8 out of 10)

### F3 flow

This Power Automate flow automates report generation and notification whenever a SharePoint list item is updated to Resolved:
1. Trigger: Runs on item modification in the SharePoint list (filtered to proceed only when the status is `Resolved`).
2. Compose: Builds the document content (HTML) from the resolved item's fields.
3. Create file (OneDrive): Saves the temporary file to OneDrive.
4. Delay: Waits briefly to ensure the file is fully processed.
5. Convert file (OneDrive): Converts the temporary file into the target format (PDF).
6. Send an email (V2): Emails the converted report as an attachment via Outlook.
7. Create file 1 (OneDrive): Archives the final converted file in OneDrive.
8. Delete file (OneDrive): Removes the temporary html file to keep OneDrive clean.

### Two extensions
<ol>
    <li>Power BI dashboard</li>
    <li>Continous Integration</li>
    <li></li>
</ol>


### 
