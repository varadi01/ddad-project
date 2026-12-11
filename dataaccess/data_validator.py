import numpy
import pandas
import pandas as pd

from dataaccess.bo import WorkOrderWrapper, CrewsWrapper, SiteWrapper, DataFrameWrapper
from dataaccess.enumeration import WorkOrderCols, CrewsCols, SiteCols, CommonCols

DATA_DIR = "../data/" #TODO to envs
from .bo import WorkOrderWrapper, CrewsWrapper, SiteWrapper, DataFrameWrapper
from .enumeration import WorkOrderCols, CrewsCols, SiteCols, CommonCols

def filter_and_extract_invalid(wo_wrapper):
    recejcted_df = pd.DataFrame()
    FILE_ROOT = "../output/rejected_rows.csv"

    mask = wo_wrapper.rejres != ''
    recejcted_df["SourceRow"] = wo_wrapper.sr[mask]
    recejcted_df["RecordID"] = wo_wrapper.id[mask]
    recejcted_df["ReasonCode"] = wo_wrapper.rejres[mask]

    recejcted_df.to_csv(FILE_ROOT, mode="w")
    wo_wrapper.df = wo_wrapper.df[~mask]

def flag_invalid(wo_wrapper: WorkOrderWrapper, crews_wrapper: CrewsWrapper, site_wrapper: SiteWrapper):
    for w in [site_wrapper, crews_wrapper, wo_wrapper]:
        flag_missing_id(w)
        flag_duplicate_id(w)

    flag_unknown_references(wo_wrapper, crews_wrapper, site_wrapper)
    flag_invalid_wow(wo_wrapper)
    flag_invalid_crew(crews_wrapper)
    flag_invalid_site(site_wrapper)


def _iterate_without_flag(w):
    if isinstance(w, DataFrameWrapper):
        asd = w.rejres
        return w.df[w.rejres == ""].iterrows()
    asd = w[CommonCols.RR.value]
    return w[w[CommonCols.RR.value] == ""].iterrows()

def flag_missing_id(wrapper: DataFrameWrapper):
    missing = wrapper.df[pandas.isna(wrapper.id)]
    for index, _ in _iterate_without_flag(missing):
        wrapper.df.loc[index, CommonCols.RR.value] = "MISSING_ID"

def flag_duplicate_id(w):
    seen_ids = set()
    for index, _ in _iterate_without_flag(w):
        if w.id[index] not in seen_ids:
            seen_ids.add(w.id[index])
        else:
            w.df.loc[index, CommonCols.RR.value] = "DUPLICATE_ID"

def flag_unknown_references(wow: WorkOrderWrapper, cw: CrewsWrapper, sw: SiteWrapper):
    for index, _ in _iterate_without_flag(wow):
        if wow.crewid[index] not in cw.id.values or wow.siteId[index] not in sw.id.values:
            wow.df.loc[index, CommonCols.RR.value] = "UNKNOWN_REFERENCE"

def flag_invalid_wow(wow: WorkOrderWrapper):
    for index, _ in _iterate_without_flag(wow):
        element = wow.df.loc[index]
        failed = False
        if not isinstance(element[WorkOrderCols.ID.value], str):
            failed = True
        if not is_real(element[WorkOrderCols.PLANNEDHOURS.value], .5, 12):
            failed = True
        if element[WorkOrderCols.OUTDOOR.value]  not in ('TRUE', 'FALSE', True, False):
            failed = True

        if pandas.isna(pandas.to_datetime(element[WorkOrderCols.DATE.value], format="%Y-%m-%d", errors="coerce")):
            failed = True
            wow.df.loc[index, CommonCols.RR.value] = "INVALID_DATE"
            continue

        if failed:
            wow.df.loc[index, CommonCols.RR.value] = "INVALID_VALUE"

def flag_invalid_crew(crew: CrewsWrapper):
    for index, _ in _iterate_without_flag(crew):
        element = crew.df.loc[index]
        failed = False
        if not isinstance(element[CrewsCols.ID.value], str):
            failed = True
        if not isinstance(element[CrewsCols.NAME.value], str):
            failed = True
        if not is_real(element[CrewsCols.DAILYCAPHRS.value]):
            failed = True
        if element[CrewsCols.LIFTCERT.value] not in ('TRUE', 'FALSE', True, False):
            failed = True

        if failed:
            crew.df.loc[index, CommonCols.RR.value] = "INVALID_VALUE"


def flag_invalid_site(site: SiteWrapper):
    for index, _ in _iterate_without_flag(site):
        element = site.df.loc[index]
        failed = False
        if not isinstance(element[SiteCols.ID.value], str):
            failed = True
        if not isinstance(element[SiteCols.NAME.value], str):
            failed = True
        if not isinstance(element[SiteCols.CITY.value], str):
            failed = True
        if not is_real(element[SiteCols.LAT.value]):
            failed = True
        if not is_real(element[SiteCols.LON.value]):
            failed = True
        if not is_real(element[SiteCols.MAXHRSPERJOB.value]):
            failed = True

        if failed:
            site.df.loc[index, CommonCols.RR.value] = "INVALID_VALUE"

def is_real(num, lowerb = None, upperb = None):
    try:
        numb = float(num)
        res = numpy.isreal(numb)
    except ValueError:
        return False

    if lowerb is not None and upperb is not None:
        return lowerb <= numb <= upperb

    return res