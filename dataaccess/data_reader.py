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
    flag_invalid(wow, cw, sw)
    return wow, cw, sw

#code dupe
OUTPUT_DIR = Path("output")

def dict_factory(cursor, row):
    d = {}
    for idx, col in enumerate(cursor.description):
        d[col[0]] = row[idx]
    return d

def get_weather_data():
    db_path = OUTPUT_DIR / "project.sqlite"
    connect = sqlite3.connect(db_path)
    connect.row_factory = dict_factory
    cursor = connect.cursor()
    cursor.execute("SELECT * FROM api_weather")
    data = cursor.fetchall()
    return pandas.DataFrame(data)


if "__main__" == __name__:
    get_data_from_csv()