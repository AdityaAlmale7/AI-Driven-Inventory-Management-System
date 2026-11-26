import numpy as np
import pandas as pd

from sklearn.linear_model import LinearRegression
from prophet import Prophet
from statsmodels.tsa.arima.model import ARIMA

from .preprocess import preprocess_data


# ----------------------------
# Feature Engineering (STEP C)
# ----------------------------
def add_time_series_features(group, quantity_col):
    """
    Adds lag + rolling features for better demand forecasting.
    Works per product.
    """

    group = group.sort_values("date").copy()

    # Lag features (previous demand values)
    group["lag_1"] = group[quantity_col].shift(1)
    group["lag_3"] = group[quantity_col].shift(3)

    # Rolling averages (smoothed demand)
    group["rolling_3"] = group[quantity_col].rolling(3).mean()
    group["rolling_7"] = group[quantity_col].rolling(7).mean()

    # Time index feature
    group["time_index"] = np.arange(len(group))

    # Drop rows with NaN caused by lag/rolling
    group = group.dropna()

    return group


# ----------------------------
# Prophet Forecast Function
# ----------------------------
def prophet_forecast(group, quantity_col, future_days=1):
    """
    Forecast demand using Prophet for a single product group.
    """

    prophet_df = group.rename(columns={
        "date": "ds",
        quantity_col: "y"
    })

    prophet_df["ds"] = pd.to_datetime(prophet_df["ds"])
    prophet_df = prophet_df[["ds", "y"]]

    model = Prophet(
        daily_seasonality=True,
        weekly_seasonality=True,
        yearly_seasonality=False
    )

    model.fit(prophet_df)

    future = model.make_future_dataframe(periods=future_days)
    forecast = model.predict(future)

    return forecast["yhat"].iloc[-1]


# ----------------------------
# ARIMA Forecast Function
# ----------------------------
def arima_forecast(group, quantity_col, order=(1, 1, 1)):
    """
    Forecast demand using ARIMA for one product.
    """

    series = group[quantity_col].values

    model = ARIMA(series, order=order)
    fitted = model.fit()

    forecast = fitted.forecast(steps=1)

    return forecast[0]


# ----------------------------
# Main Training + Prediction
# ----------------------------
def train_and_predict(table_name):
    """
    Trains demand prediction model per product.

    Model Priority:
    1. Prophet (best if date exists)
    2. ARIMA (fallback if Prophet fails)
    3. Feature-Engineered ML Regression
    4. Mean fallback

    Returns predictions per product.
    """

    result = {}

    processed = preprocess_data(table_name)
    if processed is None:
        return result

    df, quantity_col = processed

    # Ensure date exists if possible
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"])
        df = df.sort_values("date")

    # Train model per product
    for product, group in df.groupby("product_name"):

        if len(group) < 2:
            continue

        predicted_demand = None

        # ----------------------------
        # STEP C: Add Features
        # ----------------------------
        if "date" in group.columns and len(group) >= 8:
            group = add_time_series_features(group, quantity_col)

        # ----------------------------
        # 1. Prophet Model
        # ----------------------------
        if "date" in group.columns and len(group) >= 5:
            try:
                predicted_demand = prophet_forecast(group, quantity_col)
                print(f"✅ Prophet used for {product}")

            except Exception as e:
                print(f"❌ Prophet failed for {product}: {e}")
                predicted_demand = None

        # ----------------------------
        # 2. ARIMA Model
        # ----------------------------
        if predicted_demand is None and len(group) >= 5:
            try:
                predicted_demand = arima_forecast(group, quantity_col)
                print(f"✅ ARIMA used for {product}")

            except Exception as e:
                print(f"❌ ARIMA failed for {product}: {e}")
                predicted_demand = None

        # ----------------------------
        # 3. Feature-Engineered ML Backup
        # ----------------------------
        if predicted_demand is None:

            # If engineered features exist
            if "lag_1" in group.columns and len(group) >= 5:

                X = group[["time_index", "lag_1", "lag_3", "rolling_3", "rolling_7"]]
                y = group[quantity_col]

                model = LinearRegression()
                model.fit(X, y)

                # Predict next step using last known row
                last = group.iloc[-1]

                next_features = pd.DataFrame([{
                    "time_index": last["time_index"] + 1,
                    "lag_1": last[quantity_col],
                    "lag_3": last["lag_1"],
                    "rolling_3": last["rolling_3"],
                    "rolling_7": last["rolling_7"],
                }])

                predicted_demand = model.predict(next_features)[0]
                print(f"✅ Feature-ML used for {product}")

            else:
                # Final fallback: mean demand
                predicted_demand = group[quantity_col].mean()
                print(f"✅ Mean fallback used for {product}")

        # ----------------------------
        # Reorder Rule
        # ----------------------------
        reorder_qty = max(0, round(predicted_demand))

        result[product] = {
            "predicted_demand": round(float(predicted_demand), 2),
            "recommended_reorder": reorder_qty
        }

    return result
