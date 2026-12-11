import pandas

from dataaccess.data_reader import get_data_from_csv
from dataaccess.data_validator import flag_invalid, filter_and_extract_invalid
from weather import get_and_save_weather
from dataaccess.repository import recreate_database, get_sqlite_session, insert_crews, insert_sites, insert_work_orders, insert_classified_work_orders
from rule_asserter import assert_rules
from dataaccess.bo import WorkOrderWrapper, CrewsWrapper, SiteWrapper
import pandas as pd
from gemini_extraction import *

def main():
    session = get_sqlite_session()
    recreate_database(session)

    word_orders, crews, sites = get_data_from_csv()
    insert_crews(session, crews)
    insert_sites(session, sites)

    get_and_save_weather()

    flag_invalid(word_orders, crews, sites)
    filter_and_extract_invalid(word_orders)
    insert_work_orders(session, word_orders)

    #TODO gemini here

    extract(word_orders.df)
    evaluation = evaluate_dev_set()
    print(evaluation)

    classified_wo = pandas.DataFrame()
    assert_rules(classified_wo, crews, sites)
    #send request

    
if __name__ == "__main__":
    main()