from src.dataaccess.repository import get_sqlite_session
import pandas as pd
import os
from src.file_service import SQL_DIR, SQL_OUTPUT_DIR

def sql_query_execution():
    session = get_sqlite_session()
    connect, cursor = session
    SQL_FILE =  SQL_DIR / "queries.sql"
    sql_statements = open(SQL_FILE, "r").read().split(";")
    for i, statement in enumerate(sql_statements):
        if statement.strip():
            cursor.execute(statement)
            connect.commit()
            result = cursor.fetchall()
            df = pd.DataFrame(result)
            if(df.empty):
                df = pd.DataFrame(columns=[desc[0] for desc in cursor.description])
                df.to_csv(os.path.join(SQL_OUTPUT_DIR, f"Q{i+1}.csv"), index=False)
            else:
                df.to_csv(os.path.join(SQL_OUTPUT_DIR, f"Q{i+1}.csv"), index=False)

    