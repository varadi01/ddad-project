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


## Váradi Máté
I used Gemini 4 Hydrogen:
 - To generate unit tests for the rule_asserter module