from enum import Enum
from pathlib import Path
import pandas as pd
import pytest
from src import rule_asserter as mod
from pandas.testinpythg import assert_frame_equal

class DummyAttr(Enum):
    VAL = "VAL"


class DummyWrapper:
    def __init__(self, df: pd.DataFrame, id_col: str):
        self.df = df
        self.id = df[id_col]


def make_work_orders(rows):
    return pd.DataFrame(rows)


def make_crews(rows):
    df = pd.DataFrame(rows)
    return DummyWrapper(df, mod.CrewsCols.ID.value if hasattr(mod.CrewsCols, "ID") else "CrewID")


def make_sites(rows):
    df = pd.DataFrame(rows)
    return DummyWrapper(df, mod.SiteCols.ID.value if hasattr(mod.SiteCols, "ID") else "SiteID")


def make_weather(rows):
    return pd.DataFrame(rows)


def base_wo(**overrides):
    data = {
        mod.WorkOrderCols.ID.value: "WO-1",
        mod.WorkOrderCols.CREWID.value: "C-1",
        mod.WorkOrderCols.SITEID.value: "S-1",
        mod.WorkOrderCols.DATE.value: "2026-05-01",
        mod.WorkOrderCols.PLANNEDHOURS.value: 3.0,
        mod.WorkOrderCols.OUTDOOR.value: False,
        mod.WorkOrderCols.WAH.value: False,
        mod.WorkOrderCols.HM.value: False,
    }
    data.update(overrides)
    return data


def base_crew(**overrides):
    data = {
        "CrewID": "C-1",
        mod.CrewsCols.NAME.value: "Alpha Crew",
        mod.CrewsCols.LIFTCERT.value: True,
        mod.CrewsCols.DAILYCAPHRS.value: 8.0,
    }
    data.update(overrides)
    return data


def base_site(**overrides):
    data = {
        "SiteID": "S-1",
        mod.SiteCols.NAME.value: "North Plant",
        mod.SiteCols.MAXHRSPERJOB.value: 5.0,
    }
    data.update(overrides)
    return data


def base_weather(**overrides):
    data = {
        mod.WeatherCols.Date.value: "2026-05-01",
        mod.WeatherCols.SiteID.value: "S-1",
        mod.WeatherCols.PrecipMM.value: 0.0,
        mod.WeatherCols.WindMax.value: 5.0,
    }
    data.update(overrides)
    return data


def patch_assert_rules_env(monkeypatch, tmp_path, weather_df):
    """Mocks DB session, weather loader, OUTPUT_DIR, and captures CSV outputs."""
    captured_csvs = {}

    monkeypatch.setattr(mod, "get_sqlite_session", lambda: object())
    monkeypatch.setattr(mod, "get_weather_data", lambda session: weather_df)
    monkeypatch.setattr(mod, "OUTPUT_DIR", tmp_path)

    def fake_to_csv(df_self, path, *args, **kwargs):
        captured_csvs[Path(path).name] = (Path(path), df_self.copy())

    monkeypatch.setattr(pd.DataFrame, "to_csv", fake_to_csv)
    return captured_csvs


def test_get_attr_from_dataframe_returns_first_row_value():
    df = pd.DataFrame({"VAL": ["first", "second"]})
    assert mod._get_attr(df, DummyAttr.VAL) == "first"


def test_get_attr_from_series_returns_scalar_value():
    series = pd.Series({"VAL": 42})
    assert mod._get_attr(series, DummyAttr.VAL) == 42


@pytest.mark.parametrize(
    "outdoor,precip,wind",
    [
        (True, 5.0, 0.0),      # exact precip boundary with bool
        ("TRUE", 0.0, 30.0),   # exact wind boundary with string 'TRUE'
        (True, 12.0, 45.0),    # both exceeded
    ],
)
def test_add_r1_flag_triggers_on_precip_and_wind_boundaries(outdoor, precip, wind):
    flags = []
    row = pd.Series(base_wo(Outdoor=outdoor))
    weather = make_weather([base_weather(**{
        mod.WeatherCols.PrecipMM.value: precip,
        mod.WeatherCols.WindMax.value: wind,
    })])

    mod._add_R1_flag(flags, row, weather)

    assert flags == [{
        "RecordID": "WO-1",
        "RuleID": "R1",
        "ReasonCode": "BAD_WEATHER",
        "Severity": "High",
        "RiskScore": 0.9,
    }]


@pytest.mark.parametrize(
    "outdoor,precip,wind",
    [
        (False, 20.0, 50.0),   # indoor ignores bad weather
        ("FALSE", 20.0, 50.0),
        (True, 4.9, 29.9),     # just below thresholds
    ],
)
def test_add_r1_flag_skips_indoor_or_mild_weather(outdoor, precip, wind):
    flags = []
    row = pd.Series(base_wo(OUTDOOR=outdoor))
    weather = make_weather([base_weather(**{
        mod.WeatherCols.PrecipMM.value: precip,
        mod.WeatherCols.WindMax.value: wind,
    })])

    mod._add_R1_flag(flags, row, weather)
    assert flags == []


def test_add_r2_flag_triggers_without_cert_and_skips_with_cert():
    row = pd.Series(base_wo(**{mod.WorkOrderCols.WAH.value: "TRUE"}))
    uncertified = make_crews([base_crew(**{mod.CrewsCols.LIFTCERT.value: "FALSE"})]).df
    certified = make_crews([base_crew(**{mod.CrewsCols.LIFTCERT.value: True})]).df

    flags_uncert = []
    mod._add_R2_flag(flags_uncert, row, uncertified)
    assert flags_uncert == [{
        "RecordID": "WO-1",
        "RuleID": "R2",
        "ReasonCode": "HEIGHT_WITHOUT_CERTIFICATE",
        "Severity": "High",
        "RiskScore": 0.9,
    }]

    flags_cert = []
    mod._add_R2_flag(flags_cert, row, certified)
    assert flags_cert == []


def test_add_r3_flag_triggers_over_limit_and_skips_at_limit():
    site = make_sites([base_site(**{mod.SiteCols.MAXHRSPERJOB.value: 5.0})]).df

    flags_over = []
    mod._add_R3_flag(flags_over, pd.Series(base_wo(**{mod.WorkOrderCols.PLANNEDHOURS.value: 5.1})), site)
    assert flags_over == [{
        "RecordID": "WO-1",
        "RuleID": "R3",
        "ReasonCode": "OVER_SITE_LIMIT",
        "Severity": "Medium",
        "RiskScore": 0.6,
    }]

    flags_equal = []
    mod._add_R3_flag(flags_equal, pd.Series(base_wo(**{mod.WorkOrderCols.PLANNEDHOURS.value: 5.0})), site)
    assert flags_equal == []


def test_add_r4_flag_triggers_over_daily_cap_and_skips_at_cap():
    crew = make_crews([base_crew(**{mod.CrewsCols.DAILYCAPHRS.value: 8.0})]).df
    row = pd.Series(base_wo(**{mod.WorkOrderCols.PLANNEDHOURS.value: 4.0}))

    over_orders = make_work_orders([
        base_wo(**{mod.WorkOrderCols.ID.value: "WO-1", mod.WorkOrderCols.PLANNEDHOURS.value: 4.0}),
        base_wo(**{mod.WorkOrderCols.ID.value: "WO-2", mod.WorkOrderCols.PLANNEDHOURS.value: 4.5}),
    ])
    flags_over = []
    mod._add_R4_flag(flags_over, row, crew, over_orders)
    assert flags_over == [{
        "RecordID": "WO-1",
        "RuleID": "R4",
        "ReasonCode": "CREW_OVERBOOKED",
        "Severity": "High",
        "RiskScore": 0.9,
    }]

    exact_orders = make_work_orders([
        base_wo(**{mod.WorkOrderCols.ID.value: "WO-1", mod.WorkOrderCols.PLANNEDHOURS.value: 4.0}),
        base_wo(**{mod.WorkOrderCols.ID.value: "WO-2", mod.WorkOrderCols.PLANNEDHOURS.value: 4.0}),
    ])
    flags_exact = []
    mod._add_R4_flag(flags_exact, row, crew, exact_orders)
    assert flags_exact == []


def test_add_r5_flag_triggers_at_boundary_and_skips_below():
    flags_trigger = []
    row_trigger = pd.Series(base_wo(**{
        mod.WorkOrderCols.OUTDOOR.value: True,
        mod.WorkOrderCols.PLANNEDHOURS.value: 4.0,
        mod.WorkOrderCols.HM.value: "TRUE",
    }))
    mod._add_R5_flag(flags_trigger, row_trigger)
    assert flags_trigger == [{
        "RecordID": "WO-1",
        "RuleID": "R5",
        "ReasonCode": "LONG_HAZARDOUS_JOB",
        "Severity": "Medium",
        "RiskScore": 0.6,
    }]

    flags_skip = []
    row_short = pd.Series(base_wo(**{
        mod.WorkOrderCols.OUTDOOR.value: True,
        mod.WorkOrderCols.PLANNEDHOURS.value: 3.9,
        mod.WorkOrderCols.HM.value: True,
    }))
    mod._add_R5_flag(flags_skip, row_short)
    assert flags_skip == []


def test_sort_flags_orders_by_risk_desc_then_record_id_asc():
    flags = [
        {"RecordID": "WO-2", "RiskScore": 0.6},
        {"RecordID": "WO-3", "RiskScore": 0.9},
        {"RecordID": "WO-1", "RiskScore": 0.9},
        {"RecordID": "WO-1", "RiskScore": 0.6},
    ]
    mod._sort_flags(flags)
    assert [(f["RecordID"], f["RiskScore"]) for f in flags] == [
        ("WO-1", 0.9),
        ("WO-3", 0.9),
        ("WO-1", 0.6),
        ("WO-2", 0.6),
    ]


def test_get_aggregations_for_case_high_vs_medium():
    high_df = pd.DataFrame([{"Severity": "Medium"}, {"Severity": "High"}])
    med_df = pd.DataFrame([{"Severity": "Medium"}, {"Severity": "Medium"}])

    assert mod._get_aggregations_for_case(high_df) == ("High", 0.9)
    assert mod._get_aggregations_for_case(med_df) == ("Medium", 0.6)


# ===========================================================================
# NEGATIVE TESTS (11 - 18)
# ===========================================================================

def test_get_attr_missing_column_raises_key_error():
    df = pd.DataFrame({"OTHER": [1]})
    with pytest.raises(KeyError):
        mod._get_attr(df, DummyAttr.VAL)


def test_get_attr_empty_dataframe_raises_index_error():
    empty_df = pd.DataFrame({"VAL": []})
    with pytest.raises(IndexError):
        mod._get_attr(empty_df, DummyAttr.VAL)


def test_get_attr_none_raises_type_error():
    with pytest.raises(TypeError):
        mod._get_attr(None, DummyAttr.VAL)


def test_add_r1_flag_empty_weather_raises_index_error():
    row = pd.Series(base_wo(**{mod.WorkOrderCols.OUTDOOR.value: True}))
    empty_weather = pd.DataFrame(columns=[
        mod.WeatherCols.Date.value,
        mod.WeatherCols.SiteID.value,
        mod.WeatherCols.PrecipMM.value,
        mod.WeatherCols.WindMax.value,
    ])
    with pytest.raises(IndexError):
        mod._add_R1_flag([], row, empty_weather)


def test_add_r3_flag_invalid_hours_type_raises_type_error():
    row = pd.Series(base_wo(**{mod.WorkOrderCols.PLANNEDHOURS.value: None}))
    site = make_sites([base_site(**{mod.SiteCols.MAXHRSPERJOB.value: 5.0})]).df
    with pytest.raises(TypeError):
        mod._add_R3_flag([], row, site)


def test_assert_rules_empty_work_orders_raises_key_error(monkeypatch, tmp_path):
    patch_assert_rules_env(monkeypatch, tmp_path, make_weather([base_weather()]))
    empty_wos = make_work_orders([])
    crews = make_crews([base_crew()])
    sites = make_sites([base_site()])

    with pytest.raises(KeyError, match="RecordID"):
        mod.assert_rules(empty_wos, crews, sites)


def test_assert_rules_no_flags_triggered_raises_key_error(monkeypatch, tmp_path):
    patch_assert_rules_env(monkeypatch, tmp_path, make_weather([base_weather()]))
    wos = make_work_orders([base_wo(**{mod.WorkOrderCols.PLANNEDHOURS.value: 2.0})])
    crews = make_crews([base_crew()])
    sites = make_sites([base_site()])

    with pytest.raises(KeyError, match="RecordID"):
        mod.assert_rules(wos, crews, sites)


def test_assert_rules_end_to_end_single_case_aggregation(monkeypatch, tmp_path):
    weather = make_weather([base_weather(**{mod.WeatherCols.PrecipMM.value: 8.0})])
    captured = patch_assert_rules_env(monkeypatch, tmp_path, weather)

    wos = make_work_orders([base_wo(**{
        mod.WorkOrderCols.ID.value: "WO-10",
        mod.WorkOrderCols.OUTDOOR.value: True,
        mod.WorkOrderCols.PLANNEDHOURS.value: 6.0,
    })])
    crews = make_crews([base_crew(**{mod.CrewsCols.DAILYCAPHRS.value: 8.0})])
    sites = make_sites([base_site(**{mod.SiteCols.MAXHRSPERJOB.value: 5.0})])

    mod.assert_rules(wos, crews, sites)

    _, flags_df = captured["flags.csv"]
    _, cases_df = captured["cases.csv"]

    # R1 (0.9) sorted before R3 (0.6)
    assert list(flags_df["RuleID"]) == ["R1", "R3"]
    assert len(cases_df) == 1
    case = cases_df.iloc[0]
    assert case["CaseID"] == "WO-10"
    assert case["Severity"] == "High"
    assert case["RiskScore"] == 0.9
    assert case["ReasonCodes"] == "BAD_WEATHER;OVER_SITE_LIMIT"
    assert case["Status"] == "New"
    assert case["SiteName"] == "North Plant"
    assert case["CrewName"] == "Alpha Crew"
    assert case["WorkDate"] == "2026-05-01"
    assert case["PlannedHours"] == 6.0


def test_assert_rules_multi_orders_global_sorting_and_distinct_cases(monkeypatch, tmp_path):
    weather = make_weather([base_weather(**{mod.WeatherCols.PrecipMM.value: 10.0})])
    captured = patch_assert_rules_env(monkeypatch, tmp_path, weather)

    wos = make_work_orders([
        base_wo(**{mod.WorkOrderCols.ID.value: "WO-B", mod.WorkOrderCols.OUTDOOR.value: False, mod.WorkOrderCols.PLANNEDHOURS.value: 6.0}),  # R3 only (0.6)
        base_wo(**{mod.WorkOrderCols.ID.value: "WO-A", mod.WorkOrderCols.OUTDOOR.value: True, mod.WorkOrderCols.PLANNEDHOURS.value: 2.0}),   # R1 only (0.9)
        base_wo(**{mod.WorkOrderCols.ID.value: "WO-C", mod.WorkOrderCols.OUTDOOR.value: False, mod.WorkOrderCols.PLANNEDHOURS.value: 1.0, mod.WorkOrderCols.DATE.value: "2026-05-02"}),  # No flags
    ])
    crews = make_crews([base_crew(**{mod.CrewsCols.DAILYCAPHRS.value: 20.0})])
    sites = make_sites([base_site(**{mod.SiteCols.MAXHRSPERJOB.value: 5.0})])

    mod.assert_rules(wos, crews, sites)

    _, flags_df = captured["flags.csv"]
    _, cases_df = captured["cases.csv"]

    assert list(flags_df["RecordID"]) == ["WO-A", "WO-B"]
    assert list(cases_df["CaseID"]) == ["WO-A", "WO-B"]
    assert "WO-C" not in set(cases_df["CaseID"])

# todo: well.. we shouldn't
def test_assert_rules_partial_row_failure_skips_bad_row_and_completes(monkeypatch, tmp_path, capsys):
    weather = make_weather([base_weather()])
    captured = patch_assert_rules_env(monkeypatch, tmp_path, weather)

    wos = make_work_orders([
        base_wo(**{mod.WorkOrderCols.ID.value: "WO-BAD", mod.WorkOrderCols.SITEID.value: "MISSING-SITE"}),
        base_wo(**{mod.WorkOrderCols.ID.value: "WO-GOOD", mod.WorkOrderCols.PLANNEDHOURS.value: 7.0}),
    ])
    crews = make_crews([base_crew(**{mod.CrewsCols.DAILYCAPHRS.value: 20.0})])
    sites = make_sites([base_site(**{mod.SiteCols.MAXHRSPERJOB.value: 5.0})])

    mod.assert_rules(wos, crews, sites)

    stdout = capsys.readouterr().out
    assert "Failed row" in stdout
    _, cases_df = captured["cases.csv"]
    assert list(cases_df["CaseID"]) == ["WO-GOOD"]


def test_assert_rules_same_day_orders_combine_to_trigger_r4(monkeypatch, tmp_path):
    weather = make_weather([base_weather()])
    captured = patch_assert_rules_env(monkeypatch, tmp_path, weather)

    wos = make_work_orders([
        base_wo(**{mod.WorkOrderCols.ID.value: "WO-1", mod.WorkOrderCols.PLANNEDHOURS.value: 5.0}),
        base_wo(**{mod.WorkOrderCols.ID.value: "WO-2", mod.WorkOrderCols.PLANNEDHOURS.value: 5.0}),
    ])
    crews = make_crews([base_crew(**{mod.CrewsCols.DAILYCAPHRS.value: 8.0})])
    sites = make_sites([base_site(**{mod.SiteCols.MAXHRSPERJOB.value: 6.0})])

    mod.assert_rules(wos, crews, sites)

    _, flags_df = captured["flags.csv"]
    assert list(flags_df["RecordID"]) == ["WO-1", "WO-2"]
    assert list(flags_df["RuleID"]) == ["R4", "R4"]


def test_assert_rules_different_dates_isolate_daily_hours_for_r4(monkeypatch, tmp_path):
    weather = make_weather([
        base_weather(**{mod.WeatherCols.Date.value: "2026-05-01"}),
        base_weather(**{mod.WeatherCols.Date.value: "2026-05-02"}),
    ])
    captured = patch_assert_rules_env(monkeypatch, tmp_path, weather)

    wos = make_work_orders([
        base_wo(**{mod.WorkOrderCols.ID.value: "WO-1", mod.WorkOrderCols.DATE.value: "2026-05-01", mod.WorkOrderCols.PLANNEDHOURS.value: 6.0}),
        base_wo(**{mod.WorkOrderCols.ID.value: "WO-2", mod.WorkOrderCols.DATE.value: "2026-05-02", mod.WorkOrderCols.PLANNEDHOURS.value: 6.0}),
    ])
    crews = make_crews([base_crew(**{mod.CrewsCols.DAILYCAPHRS.value: 8.0})])
    sites = make_sites([base_site(**{mod.SiteCols.MAXHRSPERJOB.value: 5.0})])  # R3 fires so flags isn't empty

    mod.assert_rules(wos, crews, sites)

    _, flags_df = captured["flags.csv"]
    assert set(flags_df["RuleID"]) == {"R3"}


def test_assert_rules_weather_filtering_matches_both_date_and_site(monkeypatch, tmp_path):
    weather = make_weather([
        base_weather(**{mod.WeatherCols.SiteID.value: "S-1", mod.WeatherCols.PrecipMM.value: 0.0, mod.WeatherCols.WindMax.value: 5.0}),
        base_weather(**{mod.WeatherCols.SiteID.value: "S-2", mod.WeatherCols.PrecipMM.value: 50.0, mod.WeatherCols.WindMax.value: 80.0}),
    ])
    captured = patch_assert_rules_env(monkeypatch, tmp_path, weather)

    wos = make_work_orders([
        base_wo(**{
            mod.WorkOrderCols.ID.value: "WO-1",
            mod.WorkOrderCols.SITEID.value: "S-1",
            mod.WorkOrderCols.OUTDOOR.value: True,
            mod.WorkOrderCols.PLANNEDHOURS.value: 6.0,  # R3 triggers; R1 must NOT
        }),
    ])
    crews = make_crews([base_crew(**{mod.CrewsCols.DAILYCAPHRS.value: 10.0})])
    sites = make_sites([base_site(**{mod.SiteCols.MAXHRSPERJOB.value: 5.0})])

    mod.assert_rules(wos, crews, sites)

    _, flags_df = captured["flags.csv"]
    assert list(flags_df["RuleID"]) == ["R3"]


def test_assert_rules_writes_correct_flags_and_cases_csv(monkeypatch, tmp_path):
    # Setup: 2 work orders
    # - WO-2 triggers R1 (0.9) and R3 (0.6) -> High / 0.9
    # - WO-1 triggers R3 (0.6) only         -> Medium / 0.6
    weather_df = make_weather([
        base_weather(**{
            mod.WeatherCols.Date.value: "2026-05-01",
            mod.WeatherCols.SiteID.value: "S-1",
            mod.WeatherCols.PrecipMM.value: 7.5,  # >= 5.0 -> triggers R1 if outdoor
            mod.WeatherCols.WindMax.value: 10.0,
        }),
    ])

    monkeypatch.setattr(mod, "get_sqlite_session", lambda: object())
    monkeypatch.setattr(mod, "get_weather_data", lambda session: weather_df)
    monkeypatch.setattr(mod, "OUTPUT_DIR", tmp_path)

    wos = make_work_orders([
        base_wo(**{
            mod.WorkOrderCols.ID.value: "WO-2",
            mod.WorkOrderCols.CREWID.value: "C-1",
            mod.WorkOrderCols.SITEID.value: "S-1",
            mod.WorkOrderCols.DATE.value: "2026-05-01",
            mod.WorkOrderCols.PLANNEDHOURS.value: 6.5,  # > 5.0 -> R3
            mod.WorkOrderCols.OUTDOOR.value: True,      # + precip 7.5 -> R1
        }),
        base_wo(**{
            mod.WorkOrderCols.ID.value: "WO-1",
            mod.WorkOrderCols.CREWID.value: "C-1",
            mod.WorkOrderCols.SITEID.value: "S-1",
            mod.WorkOrderCols.DATE.value: "2026-05-01",
            mod.WorkOrderCols.PLANNEDHOURS.value: 6.0,  # > 5.0 -> R3
            mod.WorkOrderCols.OUTDOOR.value: False,
        }),
    ])
    crews = make_crews([base_crew(**{
        "CrewID": "C-1",
        mod.CrewsCols.NAME.value: "Alpha Crew",
        mod.CrewsCols.DAILYCAPHRS.value: 20.0,  # sum=12.5 <= 20 -> no R4
    })])
    sites = make_sites([base_site(**{
        "SiteID": "S-1",
        mod.SiteCols.NAME.value: "North Plant",
        mod.SiteCols.MAXHRSPERJOB.value: 5.0,
    })])

    # Act: writes real CSV files to tmp_path
    mod.assert_rules(wos, crews, sites)

    flags_path = tmp_path / "flags.csv"
    cases_path = tmp_path / "cases.csv"
    assert flags_path.exists()
    assert cases_path.exists()

    # Assert flags.csv content & sort order (RiskScore desc, RecordID asc)
    actual_flags = pd.read_csv(flags_path)
    expected_flags = pd.DataFrame([
        {"RecordID": "WO-2", "RuleID": "R1", "ReasonCode": "BAD_WEATHER",     "Severity": "High",   "RiskScore": 0.9},
        {"RecordID": "WO-1", "RuleID": "R3", "ReasonCode": "OVER_SITE_LIMIT", "Severity": "Medium", "RiskScore": 0.6},
        {"RecordID": "WO-2", "RuleID": "R3", "ReasonCode": "OVER_SITE_LIMIT", "Severity": "Medium", "RiskScore": 0.6},
    ])
    assert_frame_equal(actual_flags.reset_index(drop=True), expected_flags)

    # Assert cases.csv content (np.unique orders CaseIDs ascending: WO-1, WO-2)
    actual_cases = pd.read_csv(cases_path)
    expected_cases = pd.DataFrame([
        {
            "CaseID": "WO-1",
            "Severity": "Medium",
            "RiskScore": 0.6,
            "ReasonCodes": "OVER_SITE_LIMIT",
            "Status": "New",
            "SiteName": "North Plant",
            "CrewName": "Alpha Crew",
            "WorkDate": "2026-05-01",
            "PlannedHours": 6.0,
        },
        {
            "CaseID": "WO-2",
            "Severity": "High",
            "RiskScore": 0.9,
            "ReasonCodes": "BAD_WEATHER;OVER_SITE_LIMIT",
            "Status": "New",
            "SiteName": "North Plant",
            "CrewName": "Alpha Crew",
            "WorkDate": "2026-05-01",
            "PlannedHours": 6.5,
        },
    ])
    assert_frame_equal(actual_cases.reset_index(drop=True), expected_cases)