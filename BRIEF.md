# P02 — FieldWorks: outdoor maintenance planning

> This file describes **both versions** of the project: the **team** version (full-time students, 3 per team) and the **solo** version (part-time students, one person). Read `../PROJECT_RULES.md` first: it defines what every project must contain, the output files and the grading. This brief adds only what is specific to this project.
>
> **No rule of this project depends on today's date.** Do not reject or flag a row because a date lies in the future or in the past; check dates only as Section 3 and `PROJECT_RULES.md` say.

## 1. Scenario

The campus facilities office plans maintenance jobs (mowing, tree work, gutter cleaning, painting, paving) at several sites. Requesters describe each job in free text. The planner wants to see jobs that were scheduled on bad-weather days, work at height assigned to crews without a lift certificate, jobs that are too long for a site, and overbooked crews.

A dispatcher reviews each flagged work order and records whether the schedule needs correction. A confirmed flag is a review result, not a command to perform work.

## 2. Team and solo version at a glance

| | Team (3 students) | Solo (1 student) |
|---|---|---|
| Records file | `data/work_orders_team.csv` (66 rows) | `data/work_orders_solo.csv` (24 rows) |
| Review rules (Section 6) | R1, R2, R3, R4, R5 | R1, R2, R3 |
| SQL reports (Section 7) | Q1, Q2, Q3, Q4, Q5 | Q1, Q2 |
| App (Section 8) | browse + review (with confirmed codes) + dashboard, approval gate on Resolve | browse + review, approval state shown |
| Flows (Section 9) | F1 with duplicate check and error path, F2, F3 (own idea) | F1, F2 |
| Feedback loop (Section 10) | review of every case, precision per rule, tuning of R4 | — |
| Extensions | two from the menu in `PROJECT_RULES.md`, Section 3.10 | — |

Both records files contain some **invalid rows** on purpose. Your validation must find them (`PROJECT_RULES.md`, Section 3.1).

## 3. Data files (`data/`)

All files are UTF-8 CSV with a header row, comma separator and a decimal **point**. The data is synthetic.

### `sites.csv` — master data, 8 rows

| Column | Type | Meaning |
|---|---|---|
| `SiteID` | text | primary key |
| `SiteName` | text | site name |
| `City` | text | city |
| `Latitude` | real | WGS84 latitude |
| `Longitude` | real | WGS84 longitude |
| `MaxHoursPerJob` | real | longest single job allowed at the site, hours |

### `crews.csv` — master data, 6 rows

| Column | Type | Meaning |
|---|---|---|
| `CrewID` | text | primary key |
| `CrewName` | text | crew name |
| `DailyCapacityHours` | real | total hours the crew can work per day |
| `HasLiftCertificate` | boolean | TRUE if the crew may work at height (lift, ladder above 3 m, roof) |

### `work_orders_team.csv` and `work_orders_solo.csv` — the records to check (one row = one work order)

| Column | Allowed format | Meaning |
|---|---|---|
| `WorkOrderID` | text, unique | unique work order ID, e.g. WO-2601 |
| `SiteID` | must exist in `sites.csv` (`SiteID`) | reference to sites.csv |
| `CrewID` | must exist in `crews.csv` (`CrewID`) | reference to crews.csv |
| `WorkDate` | date `YYYY-MM-DD` | YYYY-MM-DD (all dates are in the past, so weather history exists) |
| `PlannedHours` | number, 0.5–12; decimal point optional (`12` or `12.5`), comma not allowed | planned working hours, 0.5–12 |
| `Outdoor` | `TRUE` or `FALSE` | TRUE or FALSE |
| `RequestText` | free text | free-text job request (input for Gemini) |

The solo file contains the first 18 valid records of the team file plus the same 6 invalid rows.

### `llm_dev_set.csv` — labelled texts for testing your Gemini prompt

10 texts in the style of `RequestText`, with the correct answers in the `gold_…` columns (lists are written as JSON, Booleans as `true`/`false`). Use it to measure the accuracy of your extraction (`PROJECT_RULES.md`, Section 3.3).

## 4. Public API

- **API:** Open-Meteo Historical Weather API. Documentation: <https://open-meteo.com/en/docs/historical-weather-api>
- **Example request:** `GET https://archive-api.open-meteo.com/v1/archive?latitude=..&longitude=..&start_date=2026-09-01&end_date=2026-10-23&daily=precipitation_sum,wind_speed_10m_max&timezone=Europe%2FBudapest`
- **What you need from it:** Daily precipitation (mm) and maximum wind speed (km/h) for each site, using the site's coordinates. One request per site covers the whole period.
- **Store it in SQLite as:** `api_weather (SiteID, WeatherDate, PrecipitationMM, WindMaxKmh)`
- Request exactly the period and variables of the example; the archive has a delay of a few days, which does not matter for these dates.
- No API key is needed. Call it politely: cache the responses, so that a rerun does not call the API again.
- Check the documentation yourself; the example shows the idea, not necessarily every parameter you need.

## 5. Gemini extraction

From the free-text column **`RequestText`** of every accepted record, extract a JSON object with exactly these fields:

| Field | JSON type | Allowed values / meaning |
|---|---|---|
| `task_type` | string | one of: mowing, tree_work, gutter_cleaning, painting, paving_repair, leaf_clearing, other |
| `work_at_height` | boolean | true if the job needs a lift, a roof, or a ladder above ground level |
| `hazard_mentioned` | boolean | true if the text mentions a hazard (wasps, glass, power line, ...) |

Hint for the prompt: A sentence such as 'No ladder needed' means work_at_height is false.

## 6. Review rules

A record that matches a rule gets a **flag**. One record can match several rules. RiskScore of a flag: High = 0.9, Medium = 0.6.

| Rule | ReasonCode | Severity | Input | Condition | Version |
|---|---|---|---|---|---|
| R1 | `BAD_WEATHER` | High | API | Outdoor = TRUE and, on WorkDate at the site, precipitation_sum >= 5.0 mm or wind_speed_10m_max >= 30 km/h (API values). | team and solo |
| R2 | `HEIGHT_WITHOUT_CERTIFICATE` | High | Gemini | Gemini extracted work_at_height = true and the crew's HasLiftCertificate is FALSE. | team and solo |
| R3 | `OVER_SITE_LIMIT` | Medium | data | PlannedHours is strictly greater than the site's MaxHoursPerJob. | team and solo |
| R4 | `CREW_OVERBOOKED` | High | data, several rows together | The sum of PlannedHours of the same crew on the same WorkDate is strictly greater than the crew's DailyCapacityHours. Flag every work order in that crew-day. | team only |
| R5 | `LONG_HAZARDOUS_JOB` | Medium | Gemini + data | Gemini extracted hazard_mentioned = true, Outdoor = TRUE and PlannedHours is at least 4 (a long outdoor job at a hazardous place needs a safety briefing). Exactly 4 hours is flagged. | team only |

**Boundary cases.** Your code must handle these exactly as stated, and your tests must cover them:

- PlannedHours equal to MaxHoursPerJob is not flagged by R3 (e.g. 4 hours at the Library Roof Terrace).
- Height work by a certified crew is not flagged by R2.
- Team: a crew-day with total hours exactly equal to DailyCapacityHours is not flagged by R4.
- Team: a hazardous outdoor job of exactly 4 hours is flagged by R5; the same job indoors (Outdoor = FALSE) is not.

## 7. SQL reports

Write each report as one SQL query in `sql/queries.sql` and save its result as `output/sql/Qn.csv`. The result must have exactly these columns, in this order.

| Report | Title | Result columns | Rows and sort order | Version |
|---|---|---|---|---|
| Q1 | Weather-exposed outdoor jobs | WorkOrderID, SiteName, CrewName, WorkDate, PrecipitationMM, WindMaxKmh | Outdoor jobs that meet the R1 weather condition. Sort by WorkDate, then WorkOrderID. | team and solo |
| Q2 | Planned hours by crew and day | CrewName, WorkDate, JobCount, TotalHours, DailyCapacityHours | One row per crew and work date. Sort by WorkDate, then CrewName. | team and solo |
| Q3 | Overbooked crew-days | CrewName, WorkDate, TotalHours, DailyCapacityHours | Crew-days where TotalHours is greater than DailyCapacityHours (R4). Sort by WorkDate, then CrewName. | team only |
| Q4 | Review cases by site | SiteName, JobCount, CaseCount, HighCaseCount | A work order counts once, even with several flags. Sort by SiteName. | team only |
| Q5 | Running total of planned hours per crew | CrewName, WorkDate, WorkOrderID, PlannedHours, CumulativeHours | One row per work order. CumulativeHours = the crew's total PlannedHours from its first work order up to and including this one, in WorkDate, then WorkOrderID order (a running total with `SUM(...) OVER (...)`). Sort by CrewName, WorkDate, WorkOrderID. | team only |

If a report needs a value computed in Python (for example a converted amount or a number of working days), store that value in SQLite as well, so the query can use it. Q5 (team) must use a window function (`... OVER (...)`) or a CTE (`WITH ...`), as its description says.

## 8. App

Import `output/cases.csv` into a SharePoint list named **`P02 Review Queue`** (`PROJECT_RULES.md`, Section 3.6). Besides the common case columns, `cases.csv` and the list must contain these context columns, so the reviewer can decide without opening other files:

`SiteName`, `CrewName`, `WorkDate`, `PlannedHours`, `task_type`

(Columns from master files, the API or the Gemini extraction are looked up in Python before export.)

## 9. Flows

- **F1 (team and solo):** the Python pipeline sends the run report to your HTTP flow; the flow writes it into the Excel table and answers with a receipt (`PROJECT_RULES.md`, Section 3.7).
- **F2 (team and solo):** the reviewer requests approval from the app; a High case goes to the approver (yourself), a Medium case gets `NotRequired`; the decision is written back to the list (`PROJECT_RULES.md`, Section 3.7).
- **F3 (team only):** your own flow. An idea that fits this project: a Teams adaptive card to the crew lead for every High weather case, with Postpone / Keep buttons; the answer is written back to the list. You may choose another idea, but it must use at least one Power Automate feature that was not covered in class. Send messages only to your own university address or your own Teams chat.

## 10. Review guideline and feedback loop (team only)

The members of a team act as the reviewers described in Section 1. They review **every case** in the app and record which reason codes of the case they confirm. Then the team measures how precise each rule is and tunes one rule (`PROJECT_RULES.md`, Section 3.9).

**Guideline for the reviewers**

1. Check every reason code of the case: is its condition really true? Use the record, the master data and the API values, and **read the original `RequestText` yourself** instead of trusting the Gemini extraction. A code whose condition is not true (for example because Gemini misread the text) is not confirmed.
2. **Business tolerance for R4 `CREW_OVERBOOKED`.** A crew may work **up to 1 hour of overtime** per day. If the planned hours of a crew-day exceed DailyCapacityHours by at most 1.0 hour, the crew-day is tolerated: its CREW_OVERBOOKED flags are false positives.
3. `ConfirmedCodes` = the confirmed codes of the case. `ReviewDecision` = `Confirmed` if at least one code is confirmed, `FalsePositive` if none is. Use `NeedsMoreInfo` only if the text really does not allow a decision.
4. `ReviewerNotes`: one sentence; for a code you do not confirm, say why (e.g. *tolerated: within the business tolerance* or *the text does not say this*).

**Rule to tune: R4 `CREW_OVERBOOKED`.** The rule in Section 6 is stricter than the business tolerance above, so some of its flags will not be confirmed. After the review, measure the precision of every rule, analyse the reviewed R4 flags, and choose a new threshold for R4 from the data: it must remove the flags the reviewers did not confirm and keep every confirmed one. The threshold of Section 6 stays the default of your pipeline (so that `output/` can be compared with the reference); the tuned value is a parameter that writes `output/tuned/`.

## 11. Checklist for this project

- [ ] Rejected rows found with the right reason codes (team: 6 of 66, solo: 6 of 24).
- [ ] API data stored, R1 computed from it.
- [ ] Gemini extraction with JSON schema; accuracy on `llm_dev_set.csv` reported.
- [ ] Rules R1, R2, R3, R4, R5 (team) / R1, R2, R3 (solo), boundary cases tested.
- [ ] SQL reports Q1, Q2, Q3, Q4, Q5 (team) / Q1, Q2 (solo).
- [ ] `P02 Review Queue` list and the review app.
- [ ] Flows F1 and F2 (team: also F3).
- [ ] Team: every case reviewed by the guideline of Section 10; `reviews.csv`, rule precision, R4 tuned with a before/after comparison.
- [ ] Team: two extensions from `PROJECT_RULES.md`, Section 3.10.

The full grading checklist is in `../GRADING_CHECKLIST.md`.
