import sqlite3
import pandas as pd
import os

DB_NAME = "inventory.db"

def csv_to_database(csv_path):
    # Table name = CSV file name (without .csv)
    table_name = os.path.splitext(os.path.basename(csv_path))[0]

    # Read CSV
    df = pd.read_csv(csv_path)

    # Connect to SQLite
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # Build CREATE TABLE dynamically
    columns = []
    for col, dtype in zip(df.columns, df.dtypes):
        if "int" in str(dtype):
            sql_type = "INTEGER"
        elif "float" in str(dtype):
            sql_type = "REAL"
        else:
            sql_type = "TEXT"
        columns.append(f"{col} {sql_type}")

    create_table_query = f"""
    CREATE TABLE IF NOT EXISTS {table_name} (
        {", ".join(columns)}
    )
    """

    cursor.execute(create_table_query)

    # Insert data (replace if table exists)
    df.to_sql(table_name, conn, if_exists="replace", index=False)

    conn.commit()
    conn.close()

    return table_name
