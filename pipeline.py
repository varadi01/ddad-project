from dataaccess.data_reader import get_data_from_csv
from dataaccess.bo import WorkOrderWrapper, CrewsWrapper, SiteWrapper
import pandas as pd
from gemini_extraction import *

def main():
    wo, c, s = get_data_from_csv()
    recejcted_df = pd.DataFrame()
    FILE_ROOT = "./output/rejected_rows.csv"
    
    mask = wo.rejres != ''
    recejcted_df["SourceRow"] = wo.sr[mask]
    recejcted_df["RecordID"] = wo.id[mask]
    recejcted_df["ReasonCode"] = wo.rejres[mask]
    
    recejcted_df.to_csv(FILE_ROOT, mode="w")
    
    #3.4 és 3.5 Project Rules (Máté)
      
    extract(wo.df[wo.rejres == ''])
    evaluation = evaluate_dev_set()
    print(evaluation)
    
if __name__ == "__main__":
    main()