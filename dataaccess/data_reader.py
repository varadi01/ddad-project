import pandas
from dataaccess.data_validator import flag_invalid
from dataaccess.enumeration import WorkOrderCols
from dataaccess.bo import WorkOrderWrapper, CrewsWrapper, SiteWrapper
from pathlib import Path
import sqlite3

DATA_DIR = "./data/"

def get_data_from_csv() -> tuple[WorkOrderWrapper, CrewsWrapper, SiteWrapper]:
    try:
        wo_csv = pandas.read_csv(DATA_DIR + "work_orders_team.csv")
        wo_csv[WorkOrderCols.PLANNEDHOURS.value] = wo_csv[WorkOrderCols.PLANNEDHOURS.value].str.replace(',', '.').astype(float)
        c_csv = pandas.read_csv(DATA_DIR + "crews.csv")
        s_csv = pandas.read_csv(DATA_DIR + "sites.csv")
    except FileNotFoundError:
        raise FileNotFoundError("One or more csv files are missing or could not be read")

    wow, cw, sw = WorkOrderWrapper(wo_csv), CrewsWrapper(c_csv), SiteWrapper(s_csv)
    return wow, cw, sw


if "__main__" == __name__:
    get_data_from_csv()