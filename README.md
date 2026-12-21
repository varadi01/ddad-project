# Field Work (P02)

### Software structure
```text
data/*.csv ──► Python pipeline ──────────────► SQLite database ──► SQL reports
                 │                              (output/project.sqlite)   (output/sql/Qn.csv)
                 │  public API (context data)
                 │  Gemini (JSON extraction from free text)
                 │  review rules → flags → cases
                 ▼
            output/cases.csv ──► SharePoint list ──► Power Apps review app ──► F2 approval flow
                 │
                 └─ run report (JSON) ──HTTP──► F1 Power Automate flow ──► Excel table + receipt

Team only: review decisions ──► back into SQLite ──► precision per rule ──► one rule tuned (feedback loop)
```
### Usage

To run the pipeline and create products in './output'
```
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

TODO

### Two ectensions
<ol>
    <li>Power BI dashboard</li>
    <li>Continous Integration</li>
</ol>


### 