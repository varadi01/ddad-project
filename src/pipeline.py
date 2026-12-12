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

def run():
    FileService()
    session = get_sqlite_session()
    recreate_database(session)

    word_orders, crews, sites = get_data_from_csv()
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

    extract(word_orders.df)
    evaluation = evaluate_dev_set()
    print(evaluation)

    classified_wo = pandas.DataFrame() #get
    assert_rules(classified_wo, crews, sites)

    if input("Continue with calling F1? y : n \n") == "n":
        return

    call_flow()

    
if __name__ == "__main__":
    run()