import pandas as pd
from pandas import DataFrame
from src.dataaccess.bo import CrewsWrapper, SiteWrapper
from src.dataaccess.enumeration import WorkOrderCols, WeatherCols, CrewsCols, SiteCols
import numpy as np
from src.dataaccess.repository import get_sqlite_session, get_weather_data, insert_cases, insert_flags
from src.file_service import OUTPUT_DIR
import os
from dotenv import load_dotenv

load_dotenv()

try:
    opt_overtime = float(os.environ.get("TWEAKED_R4_OVERTIME_TOLERANCE"))
    if not (type(opt_overtime) == float):
        raise ValueError()
except Exception:
    opt_overtime = 0.

def _get_attr(df_like, attr):
    try:
        res = df_like[attr.value].iloc[0]
    except AttributeError:
        res = df_like[attr.value]

    if len([res]) == 1:
        return res
    return None

def assert_rules(workOrdersDf: DataFrame, crews : CrewsWrapper, sites : SiteWrapper, is_test = False):
    session = get_sqlite_session()
    weather_data = get_weather_data(session)
    flags = []
    for i, row in workOrdersDf.iterrows():
        try:
            related_crew = _get_related_crew(row, crews)
            related_site = _get_related_site(row, sites)
            related_weather = _get_related_weather(row, weather_data)
            orders_on_day = _get_orders_on_this_day(row, workOrdersDf)
            flags.extend(_collect_flags(row, related_crew, related_site, related_weather, orders_on_day))
        except Exception as e:
            print(f"Failed rule assertion on row {row}")
            raise e

    _sort_flags(flags)

    if not flags:
        print("No cases to flag")
        return

    flags_df = pd.DataFrame(flags)
    flag_count = len(flags_df)
    flags_file_name = "flags.csv"
    if opt_overtime != 0:

        flags_file_name = "tuned/" + flags_file_name
    flags_df.to_csv(OUTPUT_DIR / flags_file_name, index=False, mode="w+")
    if not is_test:
        insert_flags(session, flags_df)

    distinct_cases = np.unique(flags_df["RecordID"])

    cases = []
    for case in distinct_cases:
        related_flags = flags_df[flags_df["RecordID"] == case]
        severity, risk_score = _get_aggregations_for_case(related_flags)
        codes = ";".join(list(related_flags["ReasonCode"]))
        related_wo = workOrdersDf[workOrdersDf[WorkOrderCols.ID.value] == case].iloc[0]
        related_crew = _get_related_crew(related_wo, crews)
        related_site = _get_related_site(related_wo, sites)
        cases.append(
            {
                "CaseID": case,
                "Severity": severity,
                "RiskScore": risk_score,
                "ReasonCodes": codes,
                "Status": "New",
                "SiteName": _get_attr(related_site, SiteCols.NAME),
                "CrewName": _get_attr(related_crew, CrewsCols.NAME),
                "WorkDate": _get_attr(related_wo, WorkOrderCols.DATE),
                "PlannedHours": _get_attr(related_wo, WorkOrderCols.PLANNEDHOURS),
                "task_type": _get_attr(related_wo, WorkOrderCols.TT),
                "Description": _get_attr(related_wo, WorkOrderCols.REQTXT)
            }
        )

    cases_df = pd.DataFrame(cases)
    cases_file_name = "cases.csv"
    if opt_overtime != 0:
        cases_file_name = "tuned/" + cases_file_name
    cases_df.to_csv(OUTPUT_DIR / cases_file_name, index=False, mode="w+")
    if not is_test:
        insert_cases(session, cases_df)
    case_count = len(cases_df)

    return flag_count, case_count

def _get_related_crew(wo, crews):
    return crews.df[crews.id == wo[WorkOrderCols.CREWID.value]]

def _get_related_site(wo, sites):
    return sites.df[sites.id == wo[WorkOrderCols.SITEID.value]]

def _get_related_weather(wo, weather_data):
    res = weather_data[weather_data[WeatherCols.Date.value] == wo[WorkOrderCols.DATE.value]]
    res = res[res[WeatherCols.SiteID.value] == wo[WorkOrderCols.SITEID.value]]
    return res

def _get_orders_on_this_day(row, df):
    res = df[df[WorkOrderCols.DATE.value] == row[WorkOrderCols.DATE.value]]
    res = res[res[WorkOrderCols.CREWID.value] == row[WorkOrderCols.CREWID.value]]
    return res


def _collect_flags(row, related_crew, related_site, related_weather, orders_on_day):
    flags = []
    _add_R1_flag(flags, row, related_weather)
    _add_R2_flag(flags, row, related_crew)
    _add_R3_flag(flags, row, related_site)
    _add_R4_flag(flags, row, related_crew, orders_on_day)
    _add_R5_flag(flags, row)
    return flags


def _add_R1_flag(flags, row, related_weather):
    if (_get_attr(row, WorkOrderCols.OUTDOOR) in ('TRUE', True)
            and (_get_attr(related_weather, WeatherCols.PrecipMM) >= 5.
                 or _get_attr(related_weather, WeatherCols.WindMax) >= 30)):
        flag = {
            "RecordID": _get_attr(row, WorkOrderCols.ID),
            "RuleID": "R1",
            "ReasonCode": "BAD_WEATHER",
            "Severity": "High",
            "RiskScore": 0.9
        }
        flags.append(flag)


def _add_R2_flag(flags, row, related_crew):
    if (_get_attr(row, WorkOrderCols.WAH) in ('TRUE', True)
            and _get_attr(related_crew, CrewsCols.LIFTCERT) in ('FALSE', False)):
        flag = {
            "RecordID": _get_attr(row, WorkOrderCols.ID),
            "RuleID": "R2",
            "ReasonCode": "HEIGHT_WITHOUT_CERTIFICATE",
            "Severity": "High",
            "RiskScore": 0.9
        }
        flags.append(flag)


def _add_R3_flag(flags, row, related_site):
    if float(_get_attr(row, WorkOrderCols.PLANNEDHOURS)) > float(_get_attr(related_site, SiteCols.MAXHRSPERJOB)):
        flag = {
            "RecordID": _get_attr(row, WorkOrderCols.ID),
            "RuleID": "R3",
            "ReasonCode": "OVER_SITE_LIMIT",
            "Severity": "Medium",
            "RiskScore": 0.6
        }
        flags.append(flag)


def _add_R4_flag(flags, row, related_crew, orders_on_day):
    planned_hrs_sum = np.sum(pd.to_numeric(orders_on_day[WorkOrderCols.PLANNEDHOURS.value]))
    if planned_hrs_sum > _get_attr(related_crew, CrewsCols.DAILYCAPHRS) + opt_overtime:
        flag = {
            "RecordID": _get_attr(row, WorkOrderCols.ID),
            "RuleID": "R4",
            "ReasonCode": "CREW_OVERBOOKED",
            "Severity": "High",
            "RiskScore": 0.9
        }
        flags.append(flag)


def _add_R5_flag(flags, row):
    if (_get_attr(row, WorkOrderCols.OUTDOOR) in ('TRUE', True)
            and float(_get_attr(row, WorkOrderCols.PLANNEDHOURS)) >= 4
            and _get_attr(row, WorkOrderCols.HM) in ('TRUE', True)):
        flag = {
            "RecordID": _get_attr(row, WorkOrderCols.ID),
            "RuleID": "R5",
            "ReasonCode": "LONG_HAZARDOUS_JOB",
            "Severity": "Medium",
            "RiskScore": 0.6
        }
        flags.append(flag)

def _sort_flags(flags):
    flags.sort(key=lambda item: (1 - item["RiskScore"], item["RecordID"]))

def _get_aggregations_for_case(related_flags):
    if np.sum(np.asarray(related_flags["Severity"] == "High")) > 0:
        return "High", 0.9
    return "Medium", 0.6


# if __name__ == "__main__":
#     wo, c, s = get_data_from_csv()
#     assert_rules(wo.df[wo.df[CommonCols.RR.value] == ''], c, s)