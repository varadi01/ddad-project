import pandas

from src.dataaccess.data_reader import get_data_from_csv
from src.dataaccess.data_validator import flag_invalid, filter_and_extract_invalid
from src.weather import get_and_save_weather
from src.dataaccess.repository import recreate_database, get_sqlite_session, insert_crews, insert_sites, insert_work_orders
from src.rule_asserter import assert_rules
from src.gemini_extraction import *
from src.flow_caller import call_flow
from src.file_service import FileService
from src.run_report import generate_run_report
from datetime import datetime
from src.run_report import generate_run_report
from src.sql_reporter import sql_query_execution

def run():
    start_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    FileService()
    session = get_sqlite_session()
    recreate_database(session)

    word_orders, crews, sites = get_data_from_csv()
    total_rows = len(word_orders.df)
    insert_crews(session, crews)
    insert_sites(session, sites)

    if input("Continue with getting weather? y : n \n") == "n":
        return

    get_and_save_weather()

    flag_invalid(word_orders, crews, sites)
    filter_and_extract_invalid(word_orders)
    insert_work_orders(session, word_orders)

    if input("Continue with gemini calls? y : n \n") == "n":
        return

    accepted_rows = len(word_orders.df)

    classified_wo = extract(word_orders.df)
    insert_classified_work_orders(classified_wo)
    evaluation = evaluate_dev_set()
    print(evaluation)

    flag_count, case_count = assert_rules(classified_wo, crews, sites)

    severity_df = get_severity_data(session)
    high_severity_count = severity_df[severity_df["Severity"] == "High"]["Count"].values[0]

    sql_query_execution()

    if input("Continue with report generating? y : n \n") == "n":
        return
    generate_run_report(start_time, total_rows, accepted_rows, flag_count, case_count, high_severity_count)


    if input("Continue with calling F1? y : n \n") == "n":
        return

    call_flow()

    
if __name__ == "__main__":
    run()