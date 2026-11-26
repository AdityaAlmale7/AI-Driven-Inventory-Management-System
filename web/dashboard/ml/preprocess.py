import pandas as pd
from django.db import connection


def load_table_as_dataframe(table_name):
    """
    Loads a database table into a Pandas DataFrame.
    """
    query = f"SELECT * FROM {table_name}"

    with connection.cursor() as cursor:
        cursor.execute(query)
        columns = [col[0] for col in cursor.description]
        rows = cursor.fetchall()

    df = pd.DataFrame(rows, columns=columns)
    return df


def preprocess_data(table_name):
    """
    Main preprocessing pipeline:
    - Load data from DB
    - Clean missing values
    - Prepare features for ML
    """
    df = load_table_as_dataframe(table_name)

    if df.empty:
        return None

    # Normalize column names
    df.columns = [c.lower() for c in df.columns]

    # Drop rows with missing product name
    if "product_name" in df.columns:
        df = df.dropna(subset=["product_name"])

    # Handle quantity / sales column
    quantity_col = None
    for col in ["quantity_sold", "quantity", "units_sold"]:
        if col in df.columns:
            quantity_col = col
            break

    if quantity_col is None:
        raise ValueError("No quantity column found for ML processing")

    # Ensure numeric
    df[quantity_col] = pd.to_numeric(df[quantity_col], errors="coerce")
    df = df.dropna(subset=[quantity_col])

    return df, quantity_col
