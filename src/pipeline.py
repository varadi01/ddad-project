import pandas

from src.dataaccess.data_reader import get_data_from_csv
from src.dataaccess.data_validator import flag_invalid, filter_and_extract_invalid
from src.weather import get_and_save_weather
from src.dataaccess.repository import recreate_database, get_sqlite_session, insert_crews, insert_sites, insert_work_orders, insert_classified_work_orders, get_severity_data
from src.rule_asserter import assert_rules
from src.gemini_extraction import *
from src.file_service import FileService
from datetime import datetime
from src.run_report import generate_run_report
from src.sql_reporter import sql_query_execution

def run(scope):
    start_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    FileService()
    session = get_sqlite_session()
    recreate_database(session)

    word_orders, crews, sites = get_data_from_csv(scope)
    total_rows = len(word_orders.df)
    insert_crews(session, crews)
    insert_sites(session, sites)

    if input("Continue with getting weather? y : n \n") == "n":
        return

    get_and_save_weather()

    print("Összes sor szűrés előtt:", len(word_orders.df))
    flag_invalid(word_orders, crews, sites)
    print("Megjelölt WO sorok:", (word_orders.rejres != "").sum())
    filter_and_extract_invalid(word_orders)
    print("WO sorok szűrés után:", len(word_orders.df))
    print(word_orders.df[word_orders.df["PlannedHours"].astype(str).str.contains(",", na=False)])
    insert_work_orders(session, word_orders)

    if input("Continue with gemini calls? y : n \n") == "n":
        return

    accepted_rows = len(word_orders.df)
    rejected_rows = total_rows - accepted_rows

    classified_wo = extract(word_orders.df)
    print(classified_wo.df)
    insert_classified_work_orders(session, classified_wo)
    evaluation = evaluate_dev_set()
    print(evaluation)

    working_df = pd.merge(word_orders.df, classified_wo.df, how="inner")
    flag_count, case_count = assert_rules(working_df, crews, sites)
    

    #TODO its a csv currently, but would be cute if we mapped it 
    #Why? Beni
    # severity_df = get_severity_data(session)
    # high_rows = severity_df[severity_df["Severity"] == "High"]["Count"].values[0]
    #high_severity_count = int(high_rows) if int(high_rows) != 0 else 0
    high_severity_count = 10 #What??? 

    sql_query_execution()

    if input("Continue with report generating? y : n \n") == "n":
        return
    generate_run_report(scope, start_time, total_rows, accepted_rows, rejected_rows, case_count, high_severity_count)


    
if __name__ == "__main__":
    run()