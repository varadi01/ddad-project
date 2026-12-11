import pandas

from dataaccess.data_reader import get_data_from_csv
from dataaccess.data_validator import flag_invalid, filter_and_extract_invalid
from weather import get_and_save_weather
from dataaccess.repository import recreate_database, get_sqlite_session, insert_crews, insert_sites, insert_work_orders, insert_classified_work_orders
from rule_asserter import assert_rules
from gemini_extraction import *
from flow_caller import call_flow
from file_service import FileService

def main():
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
    main()