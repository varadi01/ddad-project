# AI Usage Documentation



## Ferenczi Benjámin Brúnó:
I used ChatGPT 6.2 model for:
<ul>
    <li>Writing better System Instruction</li>
    <li>Gemini response caching</li>
    <li>Exception handling</li>
    <li>Collecting libraries for requirements.txt</li>
</ul>
I used Gemini 4 Hydrogen:
- to write json file from pandas DataFrame data structure properly

</ul>
Fix an AI hallucination:

```python
for i, row in sites.iterrows():
    # A zárójel önmagában tuple-t hoz létre, nem kell a tuple(())
    data = (
        int(row["SiteID"]), #It's not an integer
        str(row["City"]),
        float(row["Longitude"]),
        float(row["Latitude"]),
        int(row["MaxHoursPerJob"]),
    )
    insert_sites(session, data)
```

## Monori Imre
I used Gemini 4 Hydrogen:
 - Writing some Power Apps formulas (`OnSelect` and `OnDisplay` / `DisplayMode` logic):
   Checked & corrected: Fixed an incorrect `.Value` reference in the generated Power Fx formula to match the actual SharePoint column/control type, and tested the behavior directly in Power Apps.
 - Configuring the properties and settings of individual Power Automate actions
   Checked: Verified each step's inputs, file paths, and trigger/filter conditions with test runs.
 - Extending and refining the HTML template code for the F3 Power Automate flow:
   Checked & corrected: Verified the dynamic SharePoint field placeholders and formatting in the rendered PDF output, and adjusted minor layout details as needed.

## Váradi Máté
I used Gemini 4 Hydrogen:
 - To generate unit tests for the rule_asserter module (much of which needed to be remedied): This included actually good and valuable tests, and some which aimed to enforce antipatterns and unacceptable behavior.
 
