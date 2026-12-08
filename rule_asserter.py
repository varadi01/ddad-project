import pandas as pd

from dataaccess.data_reader import get_weather_data
from dataaccess.bo import WorkOrderWrapper, CrewsWrapper, SiteWrapper
from dataaccess.enumeration import WorkOrderCols, WeatherCols, CrewsCols, SiteCols
import numpy as np
from dataaccess.data_reader import get_data_from_csv

def assert_rules(workOrders: WorkOrderWrapper, crews : CrewsWrapper, sites : SiteWrapper):
    weather_data = get_weather_data() #move

    flags = []
    for i, row in workOrders.df.iterrows():
        # try:
            related_crew = _get_related_crew(row, crews)
            related_site = _get_related_site(row, sites)
            related_weather = _get_related_weather(row, weather_data)
            orders_on_day = _get_orders_on_this_day(row, workOrders.df)
            flags.extend(_collect_flags(row, related_crew, related_site, related_weather, orders_on_day))
        # except Exception:
        #     pass

    _sort_flags(flags)

    flags_df = pd.DataFrame(flags)
    flags_df.to_csv("./output/flags.csv")

    distinct_cases = np.unique(flags_df["RecordID"])

    cases = []
    for case in distinct_cases:
        related_flags = flags_df[flags_df["RecordID"] == case]
        severity, risk_score = _get_aggregations_for_case(related_flags)
        codes = ";".join(list(related_flags["ReasonCode"]))
        related_wo = workOrders.df[workOrders.df[WorkOrderCols.ID.value] == case].iloc[0]
        related_crew = _get_related_crew(related_wo, crews)
        related_site = _get_related_site(related_wo, sites)
        cases.append(
            {
                "CaseID": case,
                "Severity": severity,
                "RiskScore": risk_score,
                "ReasonCodes": codes,
                "Status": "New",
                "SiteName": related_site[SiteCols.NAME.value],
                "CrewName": related_crew[CrewsCols.NAME.value],
                "WorkDate": related_wo[WorkOrderCols.DATE.value],
                "PlannedHours": related_wo[WorkOrderCols.PLANNEDHOURS.value],
                "task_type": related_wo["task_type"]
            }
        )

    cases_df = pd.DataFrame(cases)
    cases_df.to_csv("./output/cases.csv")

def _get_related_crew(wo, crews):
    return crews.df[crews.id == wo[WorkOrderCols.CREWID.value]]

def _get_related_site(wo, sites):
    return sites.df[sites.id == wo[WorkOrderCols.SITEID.value]]

def _get_related_weather(wo, weather_data):
    res = weather_data[weather_data[WeatherCols.Date.value] == wo[WorkOrderCols.DATE.value]]
    res = res[res[WeatherCols.SiteID.value] == wo[WorkOrderCols.SITEID.value]]
    return res

def _get_orders_on_this_day(row, df):
    return df[df[WorkOrderCols.DATE.value] == row[WorkOrderCols.DATE.value]]


def _collect_flags(row, related_crew, related_site, related_weather, orders_on_day):
    flags = []
    _add_R1_flag(flags, row, related_weather)
    _add_R2_flag(flags, row, related_crew)
    _add_R3_flag(flags, row, related_site)
    _add_R4_flag(flags, row, related_crew, orders_on_day)
    _add_R5_flag(flags, row)
    return flags


def _add_R1_flag(flags, row, related_weather):
    #"TRUE"??
    if row[WorkOrderCols.OUTDOOR.value] and (related_weather[WeatherCols.PrecipMM.value] >= 5. or related_weather[WeatherCols.WindMax.value] >= 30):
        flag = {
            "RecordID": row[WorkOrderCols.ID.value],
            "RuleID": "R1",
            "ReasonCode": "BAD_WEATHER",
            "Severity": "High",
            "RiskScore": 0.9
        }
        flags.append(flag)


def _add_R2_flag(flags, row, related_crew):
    if row["work_at_height"] and not related_crew[CrewsCols.LIFTCERT.value]:
        flag = {
            "RecordID": row[WorkOrderCols.ID.value],
            "RuleID": "R2",
            "ReasonCode": "HEIGHT_WITHOUT_CERTIFICATE",
            "Severity": "High",
            "RiskScore": 0.9
        }
        flags.append(flag)


def _add_R3_flag(flags, row, related_site):
    if row[WorkOrderCols.PLANNEDHOURS.value] > related_site[SiteCols.MAXHRSPERJOB.value]:
        flag = {
            "RecordID": row[WorkOrderCols.ID.value],
            "RuleID": "R3",
            "ReasonCode": "OVER_SITE_LIMIT",
            "Severity": "Medium",
            "RiskScore": 0.6
        }
        flags.append(flag)


def _add_R4_flag(flags, row, related_crew, orders_on_day):
    planned_hrs_sum = np.sum(orders_on_day[WorkOrderCols.PLANNEDHOURS.value])
    if planned_hrs_sum > related_crew[CrewsCols.DAILYCAPHRS.value]:
        flag = {
            "RecordID": row[WorkOrderCols.ID.value],
            "RuleID": "R4",
            "ReasonCode": "CREW_OVERBOOKED",
            "Severity": "High",
            "RiskScore": 0.9
        }
        flags.append(flag)


def _add_R5_flag(flags, row):
    if row[WorkOrderCols.OUTDOOR.value] and row[WorkOrderCols.PLANNEDHOURS.value] >= 4 and row["hazard_mentioned"]:
        flag = {
            "RecordID": row[WorkOrderCols.ID.value],
            "RuleID": "R5",
            "ReasonCode": "LONG_HAZARDOUS_JOB",
            "Severity": "Medium",
            "RiskScore": 0.6
        }
        flags.append(flag)

def _sort_flags(flags):
    flags.sort(key=lambda item: (item["RiskScore"], item["RecordID"]))

def _get_aggregations_for_case(related_flags):
    if np.sum(related_flags["Severity"] == "High") > 0:
        return "High", 0,9
    return "Medium", 0.6


if __name__ == "__main__":
    wo, c, s = get_data_from_csv()
    assert_rules(wo, c, s)