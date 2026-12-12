from dataaccess.repository import OUTPUT_DIR, get_sqlite_session
import pandas as pd
import os

def sql_query_execution():
    OUTPUT_DIR = "./output/sql"
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    session = get_sqlite_session()
    connect, cursor = session
    SQL_FILE = "./sql/queries.sql"
    sql_statements = open(SQL_FILE, "r").read().split(";")
    for i, statement in enumerate(sql_statements):
        if statement.strip():
            cursor.execute(statement)
            connect.commit()
            result = cursor.fetchall()
            df = pd.DataFrame(result)
            if(df.empty):
                df = pd.DataFrame(columns=[desc[0] for desc in cursor.description])
                df.to_csv(os.path.join(OUTPUT_DIR, f"Q{i+1}.csv"), index=False)
            else:
                df.to_csv(os.path.join(OUTPUT_DIR, f"Q{i+1}.csv"), index=False)

    