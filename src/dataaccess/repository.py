import sqlite3
import pandas
from src.file_service import OUTPUT_DIR

db_path = OUTPUT_DIR / "project.sqlite"

def _dict_factory(cursor, row):
    d = {}
    for idx, col in enumerate(cursor.description):
        d[col[0]] = row[idx]
    return d

def get_sqlite_session() -> tuple[sqlite3.Connection, sqlite3.Cursor]:
    connect = sqlite3.connect(db_path)
    connect.row_factory = _dict_factory
    cursor = connect.cursor()
    return connect, cursor

#---

def get_weather_data(session):
    connect, cursor = session
    cursor.execute("SELECT * FROM api_weather")
    data = cursor.fetchall()
    return pandas.DataFrame(data)

def get_site_data(session):
    connect, cursor = session
    cursor.execute("SELECT * FROM sites")
    data = cursor.fetchall()
    return pandas.DataFrame(data)

def get_crew_data(session):
    connect, cursor = session
    cursor.execute("SELECT * FROM crew")
    data = cursor.fetchall()
    return pandas.DataFrame(data)

def get_work_order_data(session):
    connect, cursor = session
    cursor.execute("SELECT * FROM work_orders")
    data = cursor.fetchall()
    return pandas.DataFrame(data)

def get_classified_work_order_data(session):
    connect, cursor = session
    cursor.execute("SELECT * FROM classified_work_orders")
    data = cursor.fetchall()
    return pandas.DataFrame(data)

def get_severity_data(session):
    _, cursor = session
    cursor.execute("SELECT Severity, COUNT(*) as Count FROM cases GROUP BY Severity")
    data = cursor.fetchall()
    return pandas.DataFrame(data)

#---

def insert_weather(session: tuple[sqlite3.Connection, sqlite3.Cursor], weather_tuple):
    site_id, date, prec, wsmax = weather_tuple
    connect, cursor = session
    sql = """INSERT INTO api_weather(SiteID, WeatherDate, PrecipitationMM, WindMaxKmh) VALUES(?,?,?,?)"""
    cursor.execute(sql, (site_id, date, prec, wsmax))
    connect.commit()

def insert_sites(session, df):
    for stup in df.serialize_to_tuples():
        insert_site(session, stup)

def insert_site(session: tuple[sqlite3.Connection, sqlite3.Cursor], site_tuple):
    SiteID, SiteName, City, Latitude, Longitude, MaxHoursPerJob, _, _ = site_tuple
    connect, cursor = session
    sql = """INSERT INTO sites(SiteID,SiteName,City,Latitude,Longitude,MaxHoursPerJob) VALUES(?,?,?,?,?,?)"""
    cursor.execute(sql, (SiteID,SiteName,City,Latitude,Longitude,MaxHoursPerJob))
    connect.commit()

def insert_crews(session, df):
    for ctup in df.serialize_to_tuples():
        insert_crew(session, ctup)

def insert_crew(session: tuple[sqlite3.Connection, sqlite3.Cursor], crew_tuple):
    CrewID, CrewName, DailyCapacityHours, HasLiftCertificate, _, _ = crew_tuple
    connect, cursor = session
    sql = """INSERT INTO crews(CrewID,CrewName,DailyCapacityHours,HasLiftCertificate) VALUES(?,?,?,?)"""
    cursor.execute(sql, (CrewID,CrewName,DailyCapacityHours,HasLiftCertificate))
    connect.commit()

def insert_work_orders(session, df):
    for tup in df.serialize_to_tuples():
        insert_work_order(session, tup)

def insert_work_order(session: tuple[sqlite3.Connection, sqlite3.Cursor],wo_tuple):
    WorkOrderID, SiteID, CrewID, WorkDate, PlannedHours, Outdoor, RequestText, _, _ = wo_tuple
    connect, cursor = session
    sql = """INSERT INTO work_orders(WorkOrderID,SiteID,CrewID,WorkDate,PlannedHours,Outdoor,RequestText) VALUES(?,?,?,?,?,?,?)"""
    cursor.execute(sql, (WorkOrderID,SiteID,CrewID,WorkDate,PlannedHours,Outdoor,RequestText))
    connect.commit()

def insert_classified_work_orders(session, df):
    for tup in df.serialize_to_tuples():
        insert_classified_work_order(session, tup)

def insert_classified_work_order(session: tuple[sqlite3.Connection, sqlite3.Cursor],cwo_tuple):
    WorkOrderID, SiteID, CrewID, WorkDate, PlannedHours, Outdoor, RequestText, _, _, work_at_height, hazard_mentioned, task_type = cwo_tuple
    connect, cursor = session
    sql = """INSERT INTO classified_work_orders(WorkOrderID,SiteID,CrewID,WorkDate,PlannedHours,Outdoor,RequestText,work_at_height, hazard_mentioned, task_type) VALUES(?,?,?,?,?,?,?,?,?,?)"""
    cursor.execute(sql, (WorkOrderID,SiteID,CrewID,WorkDate,PlannedHours,Outdoor,RequestText,work_at_height, hazard_mentioned, task_type))
    connect.commit()

#---

def recreate_database(session: tuple[sqlite3.Connection, sqlite3.Cursor]):
    connect, cursor = session
    cursor.execute('''
        DROP TABLE IF EXISTS api_weather;
    ''')
    cursor.execute('''
                   DROP TABLE IF EXISTS crews;
                   ''')
    cursor.execute('''
                   DROP TABLE IF EXISTS sites;
                   ''')
    cursor.execute('''
                   DROP TABLE IF EXISTS work_orders;
                   ''')
    cursor.execute('''
                   DROP TABLE IF EXISTS classified_work_orders;
                   ''')
    cursor.execute("""
                    CREATE TABLE api_weather
                    (
                        SiteID          TEXT,
                        WeatherDate     TEXT,
                        PrecipitationMM REAL,
                        WindMaxKmh      REAL,
                        PRIMARY KEY (SiteID, WeatherDate)
                    )
                """)
    cursor.execute("""
                   CREATE TABLE sites
                   (
                       SiteID       TEXT,
                       SiteName     TEXT,
                       City         TEXT,
                       Latitude     REAL,
                       Longitude    REAL,
                       MaxHoursPerJob   REAL,
                       PRIMARY KEY (SiteID)
                   )
                   """)
    cursor.execute("""
                   CREATE TABLE crews
                   (
                       CrewID         TEXT,
                       CrewName       TEXT,
                       DailyCapacityHours   REAL,
                       HasLiftCertificate BOOLEAN,
                       PRIMARY KEY (CrewID)
                   )
                   """)
    cursor.execute("""
                   CREATE TABLE work_orders
                   (
                       WorkOrderID  TEXT,
                       SiteID       TEXT,
                       CrewID         TEXT,
                       WorkDate           DATE,
                       PlannedHours REAL,
                       Outdoor BOOLEAN,
                       RequestText TEXT,
                       PRIMARY KEY (WorkOrderID)
                   )
                   """)
    cursor.execute("""
                   CREATE TABLE classified_work_orders
                   (
                       WorkOrderID  TEXT,
                       SiteID       TEXT,
                       CrewID       TEXT,
                       WorkDate     DATE,
                       PlannedHours REAL,
                       Outdoor      BOOLEAN,
                       RequestText  TEXT,
                       work_at_height BOOLEAN,
                       hazard_mentioned BOOLEAN,
                       task_type TEXT,
                       PRIMARY KEY (WorkOrderID)
                   )
                   """)
    connect.commit()
