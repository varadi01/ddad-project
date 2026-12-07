from curses.ascii import isalnum
import numpy
import pandas

from bo import WorkOrderWrapper, CrewsWrapper, SiteWrapper, DataFrameWrapper
from enumeration import WorkOrderCols, CrewsCols, SiteCols

RR = "RejectionReason"
DATA_DIR = "../data/"

def flag_invalid(wo_wrapper: WorkOrderWrapper, crews_wrapper: CrewsWrapper, site_wrapper: SiteWrapper):
    for w in [site_wrapper, crews_wrapper, wo_wrapper]:
        flag_missing_id(w)
        flag_duplicate_id(w)

    flag_unknown_references(wo_wrapper, crews_wrapper, site_wrapper)
    flag_invalid_wow(wo_wrapper)
    flag_invalid_crew(crews_wrapper)
    flag_invalid_site(site_wrapper)


def iterate_without_flag(w):
    if isinstance(w, DataFrameWrapper):
        asd = w.df[RR]
        return w.df[w.df[RR] == ""].iterrows()
    asd = w[RR]
    return w[w[RR] == ""].iterrows()

def flag_missing_id(wrapper: DataFrameWrapper):
    missing = wrapper.df[pandas.isna(wrapper.id)]
    for index, _ in iterate_without_flag(missing):
        wrapper.df.loc[index, RR] = "MISSING_ID"

def flag_duplicate_id(w):
    seen_ids = set()
    for index, _ in iterate_without_flag(w):
        if w.id[index] not in seen_ids:
            seen_ids.add(w.id[index])
        else:
            w.df.loc[index, RR] = "DUPLICATE_ID"

def flag_unknown_references(wow: WorkOrderWrapper, cw: CrewsWrapper, sw: SiteWrapper):
    for index, _ in iterate_without_flag(wow):
        if wow.crewid[index] not in cw.id.values or wow.siteId[index] not in sw.id.values:
            wow.df.loc[index, RR] = "UNKNOWN_REFERENCE"

def flag_invalid_wow(wow: WorkOrderWrapper):
    #Majd módosítod, csak most ad hoc erre jöttem rá
    sites = pandas.read_csv(DATA_DIR + "sites.csv")
    site_u = set(sites['SiteID'])
    for index, _ in iterate_without_flag(wow):
        element = wow.df.loc[index]

        # if element[WorkOrderCols.DATE]:
        #     wow.df.loc[index, RR] = "INVALID_DATE"
        #     continue

        failed = False
        if not isinstance(element[WorkOrderCols.ID.value], str):
            failed = True
        if not is_real(element[WorkOrderCols.PLANNEDHOURS.value]):
            failed = True
        if element[WorkOrderCols.OUTDOOR.value]  not in ('TRUE', 'FALSE', True, False):
            failed = True       
            
        #Ez lemaradt 
        if pandas.isna(pandas.to_datetime(element[WorkOrderCols.DATE.value], format="%Y-%m-%d", errors="coerce")):
            failed = True
        #Ez lemaradt    
        if element[WorkOrderCols.SITEID.value] not in site_u:
            failed = True

        if failed:
            wow.df.loc[index, RR] = "INVALID_VALUE"

def flag_invalid_crew(crew: CrewsWrapper):
    for index, _ in iterate_without_flag(crew):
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
            crew.df.loc[index, RR] = "INVALID_VALUE"


def flag_invalid_site(site: SiteWrapper):
    for index, _ in iterate_without_flag(site):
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
            site.df.loc[index, RR] = "INVALID_VALUE"

def is_real(num, lowerb = None, upperb = None):
    try:
        numb = float(num)
        res = numpy.isreal(numb)
    #IndexError, tényleg?
    except ValueError:
        return False

    if lowerb is not None and upperb is not None:
        return lowerb <= numb <= upperb

    return res