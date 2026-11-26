import os
from dotenv import load_dotenv
from django.shortcuts import render
from pathlib import Path
import sys

load_dotenv()

# ================================
# PROJECT ROOT ACCESS
# ================================
BASE_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.append(str(BASE_DIR))
# NOTE: Avoid importing ML modules at module import-time.
# They pull in heavy plotting/data dependencies and can slow/stall Django startup.


# ================================
# HOME
# ================================
from django.contrib.auth.decorators import login_required


@login_required
def home(request):
    return render(request, "home.html")


# ================================
# CSV UPLOAD + ML TRAINING
# ================================
# ================================
# UNIFIED CSV UPLOAD (INVENTORY + SALES)
# ================================
# ================================
# UNIFIED CSV UPLOAD (INVENTORY + SALES)
# ================================
def upload_csv(request):
    import pandas as pd
    import sqlite3
    from django.conf import settings
    from .ml.demand_model import train_and_predict

    message = ""

    if request.method == "POST":
        conn = sqlite3.connect(settings.BASE_DIR / "db.sqlite3")

        # Inventory upload
        if request.FILES.get("inventory_file"):
            inv_file = request.FILES["inventory_file"]
            df_inv = pd.read_csv(inv_file)
            df_inv.to_sql("inventory_data", conn, if_exists="replace", index=False)

            # Run ML after inventory upload
            try:
                predictions = train_and_predict(df_inv)

                # Fallback if ML returns nothing
                if not predictions:
                    predictions = {}
                    for _, row in df_inv.iterrows():
                        product = row.get("product_name", "Unknown")
                        qty = int(row.get("quantity", 0))
                        reorder_level = int(row.get("reorder_level", 20))

                        predicted = max(qty * 0.8, reorder_level)
                        reorder = max(int(predicted - qty), 0)

                        predictions[product] = {
                            "predicted_demand": predicted,
                            "recommended_reorder": reorder
                        }

                save_predictions(predictions)

            except Exception as e:
                print("ML error:", e)

        # Sales upload
        if request.FILES.get("sales_file"):
            sales_file = request.FILES["sales_file"]
            df_sales = pd.read_csv(sales_file)
            df_sales.to_sql("sales_data", conn, if_exists="replace", index=False)

        conn.close()
        message = "Data uploaded successfully."

    return render(
        request,
        "upload.html",
        {
            "message": message
        }
    )

# ================================
# UNIFIED DATA IMPORT (NEW)
# ================================
def data_import(request):
    import pandas as pd
    import sqlite3
    from django.conf import settings
    from .ml.demand_model import train_and_predict

    message = None

    if request.method == "POST":
        conn = sqlite3.connect(settings.BASE_DIR / "db.sqlite3")

        # Inventory upload
        if request.FILES.get("inventory_file"):
            inv_file = request.FILES["inventory_file"]
            df_inv = pd.read_csv(inv_file)

            # Save as standard inventory table
            df_inv.to_sql("inventory_data", conn, if_exists="replace", index=False)

            # Run ML
            try:
                predictions = train_and_predict("inventory_data")
                save_predictions(predictions)
            except Exception as e:
                print("ML error:", e)

        # Sales upload
        if request.FILES.get("sales_file"):
            sales_file = request.FILES["sales_file"]
            df_sales = pd.read_csv(sales_file)
            df_sales.to_sql("sales_data", conn, if_exists="replace", index=False)

        conn.close()
        message = "Data imported successfully."

    return render(request, "data_import.html", {"message": message})


# ================================
# INVENTORY VIEW
# ================================
def inventory_view(request):
    import sqlite3
    from datetime import datetime, timedelta
    from django.conf import settings

    db_path = settings.BASE_DIR / "db.sqlite3"
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [
        row[0] for row in cursor.fetchall()
        if row[0].startswith("inventory_")
    ]

    inventory = []

    if tables:
        table = tables[-1]
        cursor.execute(f'SELECT * FROM "{table}"')
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]

        for row in rows:
            data = dict(zip(columns, row))
            status = "OK"

            qty = int(data.get("quantity", 0))
            if qty < 10:
                status = "LOW STOCK"

            if "expiry_date" in data and data["expiry_date"]:
                try:
                    expiry = datetime.strptime(data["expiry_date"], "%Y-%m-%d")
                    if expiry < datetime.now() + timedelta(days=7):
                        status = "EXPIRING SOON"
                except ValueError:
                    pass

            data["status"] = status
            inventory.append(data)

    conn.close()
    return render(request, "inventory.html", {"inventory": inventory})


# ================================
# DASHBOARD VIEW
# ================================
def dashboard_view(request):
    import sqlite3
    from datetime import datetime, timedelta
    from django.conf import settings
    from collections import defaultdict

    db_path = settings.BASE_DIR / "db.sqlite3"
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [
        row[0] for row in cursor.fetchall()
        if row[0].startswith("inventory_")
    ]

    total_products = 0
    total_stock = 0
    low_stock = 0
    expiring_soon = 0
    product_stock = defaultdict(int)

    if tables:
        table = tables[-1]
        cursor.execute(f'SELECT * FROM "{table}"')
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]

        for row in rows:
            data = dict(zip(columns, row))
            product = data.get("product_name", "Unknown")

            qty = int(
                data.get("quantity")
                or data.get("quantity_sold")
                or 0
            )

            product_stock[product] += qty
            total_stock += qty

            if qty < 10:
                low_stock += 1

            if "expiry_date" in data and data["expiry_date"]:
                try:
                    expiry = datetime.strptime(data["expiry_date"], "%Y-%m-%d")
                    if expiry < datetime.now() + timedelta(days=7):
                        expiring_soon += 1
                except ValueError:
                    pass

        total_products = len(product_stock)

    product_names = list(product_stock.keys())
    product_quantities = list(product_stock.values())

    # ML predictions
    ml_products, ml_predicted, ml_reorder = [], [], []
    low_stock_count = 0

    try:
        cursor.execute("""
            SELECT product_name, predicted_demand, recommended_reorder
            FROM ml_predictions
        """)
        for p, d, r in cursor.fetchall():
            ml_products.append(p)
            ml_predicted.append(round(d, 2))
            ml_reorder.append(r)
            if r > 0:
                low_stock_count += 1
    except sqlite3.OperationalError:
        pass

    reorder_table = list(zip(ml_products, ml_predicted, ml_reorder))

    # anomaly agent data
    agent_anomalies = []
    try:
        cursor.execute("""
            SELECT product_name, anomaly_type, sales, average
            FROM agent_anomalies
        """)
        agent_anomalies = cursor.fetchall()
    except sqlite3.OperationalError:
        pass

    # reorder agent data
    agent_reorder = []
    try:
        cursor.execute("""
            SELECT product_name, predicted_demand, reorder_quantity
            FROM agent_reorder
        """)
        agent_reorder = cursor.fetchall()
    except sqlite3.OperationalError:
        pass

    # insight agent data
    agent_insights = []
    try:
        cursor.execute("""
            SELECT insight
            FROM agent_insights
        """)
        agent_insights = [row[0] for row in cursor.fetchall()]
    except sqlite3.OperationalError:
        pass

    # trend agent data (NEW)
    agent_trends = []
    try:
        cursor.execute("""
            SELECT product_name, trend, slope
            FROM agent_trends
        """)
        agent_trends = cursor.fetchall()
    except sqlite3.OperationalError:
        pass

    conn.close()

    context = {
        "total_products": total_products,
        "total_stock": total_stock,
        "low_stock": low_stock,
        "expiring_soon": expiring_soon,
        "product_names": product_names,
        "product_quantities": product_quantities,
        "ml_products": ml_products,
        "ml_predicted": ml_predicted,
        "ml_reorder": ml_reorder,
        "reorder_table": reorder_table,
        "low_stock_count": low_stock_count,

        # agent data
        "context_agent_reorder": agent_reorder,
        "context_agent_anomalies": agent_anomalies,
        "context_agent_insights": agent_insights,
        "context_agent_trends": agent_trends,
    }

    # store analytics for chatbot
    request.session["reorder_data"] = agent_reorder
    request.session["anomalies_data"] = agent_anomalies
    request.session["insights_data"] = agent_insights
    request.session["trends_data"] = agent_trends
    request.session["low_stock_data"] = low_stock

    return render(request, "dashboard.html", context)
    
# ================================
# REORDER VIEW
# ================================
def reorder_view(request):
    import sqlite3
    from django.conf import settings

    db_path = settings.BASE_DIR / "db.sqlite3"
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT name FROM sqlite_master
        WHERE type='table' AND name='ml_predictions'
    """)
    table_exists = cursor.fetchone()

    if not table_exists:
        conn.close()
        return render(request, "reorder.html", {"no_data": True})

    cursor.execute("""
        SELECT product_name, predicted_demand, recommended_reorder
        FROM ml_predictions
    """)
    rows = cursor.fetchall()
    conn.close()

    if not rows:
        return render(request, "reorder.html", {"no_data": True})

    predictions = []
    for row in rows:
        product, predicted, reorder = row
        status = "LOW STOCK" if reorder > 0 else "OK"

        predictions.append({
            "product": product,
            "predicted": round(predicted, 2),
            "reorder": reorder,
            "status": status
        })

    return render(request, "reorder.html", {"predictions": predictions})


# ================================
# SAVE ML PREDICTIONS
# ================================
def save_predictions(predictions):
    import sqlite3
    from django.conf import settings

    db_path = settings.BASE_DIR / "db.sqlite3"
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS ml_predictions (
            product_name TEXT,
            predicted_demand REAL,
            recommended_reorder INTEGER
        )
    """)

    cursor.execute("DELETE FROM ml_predictions")

    for product, values in predictions.items():
        cursor.execute(
            "INSERT INTO ml_predictions VALUES (?, ?, ?)",
            (
                product,
                values["predicted_demand"],
                values["recommended_reorder"]
            )
        )

    conn.commit()
    conn.close()


# ================================
# API ENDPOINTS
# ================================
from django.http import JsonResponse
from django.conf import settings
import sqlite3


def api_inventory(request):
    db_path = settings.BASE_DIR / "db.sqlite3"
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [
        row[0] for row in cursor.fetchall()
        if row[0].startswith("inventory_")
    ]

    data = []
    if tables:
        table = tables[-1]
        cursor.execute(f'SELECT * FROM "{table}"')
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]

        for row in rows:
            data.append(dict(zip(columns, row)))

    conn.close()
    return JsonResponse(data, safe=False)


def api_predictions(request):
    db_path = settings.BASE_DIR / "db.sqlite3"
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT product_name, predicted_demand, recommended_reorder
        FROM ml_predictions
    """)

    data = [
        {
            "product": row[0],
            "predicted_demand": row[1],
            "recommended_reorder": row[2]
        }
        for row in cursor.fetchall()
    ]

    conn.close()
    return JsonResponse(data, safe=False)


def api_reorder(request):
    db_path = settings.BASE_DIR / "db.sqlite3"
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT product_name, predicted_demand, recommended_reorder
        FROM ml_predictions
        WHERE recommended_reorder > 0
    """)

    data = [
        {
            "product": row[0],
            "predicted_demand": row[1],
            "recommended_reorder": row[2]
        }
        for row in cursor.fetchall()
    ]

    conn.close()
    return JsonResponse(data, safe=False)


# ================================
# EMAIL ALERT FUNCTION
# ================================
from django.core.mail import send_mail
from django.contrib.auth.decorators import login_required
from django.conf import settings
from django.shortcuts import render


def send_reorder_alert(user_email):
    import sqlite3

    db_path = settings.BASE_DIR / "db.sqlite3"
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT product_name, recommended_reorder
        FROM ml_predictions
        WHERE recommended_reorder > 0
    """)

    rows = cursor.fetchall()
    conn.close()

    if not rows:
        return "No items need reorder."

    message = "Reorder Alert:\n\nThe following items need restocking:\n\n"

    for product, reorder in rows:
        message += f"- {product}: reorder {reorder} units\n"

    send_mail(
        subject="AI Inventory Reorder Alert",
        message=message,
        from_email=settings.EMAIL_HOST_USER,
        recipient_list=[user_email],
        fail_silently=False,
    )

    return "Email sent successfully."


@login_required
def send_reorder_alert_view(request):
    user_email = request.user.email
    result = send_reorder_alert(user_email)
    return render(request, "home.html", {"message": result})

# ================================
# SALES VIEW
# ================================
def sales_view(request):
    import sqlite3
    import pandas as pd
    from django.conf import settings

    db_path = settings.BASE_DIR / "db.sqlite3"
    conn = sqlite3.connect(db_path)

    try:
        df = pd.read_sql_query("SELECT * FROM sales_data", conn)
    except:
        conn.close()
        return render(request, "sales.html", {"no_data": True})

    conn.close()

    required_cols = {"date", "product", "quantity"}
    if not required_cols.issubset(df.columns):
        return render(request, "sales.html", {"no_data": True})

    df["date"] = pd.to_datetime(df["date"])

    trend = (
        df.groupby("date")["quantity"]
        .sum()
        .reset_index()
        .sort_values("date")
    )

    trend_dates = trend["date"].dt.strftime("%Y-%m-%d").tolist()
    trend_values = trend["quantity"].tolist()

    top_products = (
        df.groupby("product")["quantity"]
        .sum()
        .sort_values(ascending=False)
        .head(5)
    )

    top_names = top_products.index.tolist()
    top_values = top_products.values.tolist()

    total_units = int(df["quantity"].sum())
    product_count = int(df["product"].nunique())
    best_product = top_names[0] if top_names else "N/A"

    context = {
        "trend_dates": trend_dates,
        "trend_values": trend_values,
        "top_names": top_names,
        "top_values": top_values,
        "total_units": total_units,
        "product_count": product_count,
        "best_product": best_product,
    }

    return render(request, "sales.html", context)

from django.http import JsonResponse
from django.db import connection


def api_anomalies(request):
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT product_name, anomaly_type, sales, average
            FROM agent_anomalies
        """)
        rows = cursor.fetchall()

    data = [
        {
            "product": r[0],
            "type": r[1],
            "sales": r[2],
            "average": r[3]
        }
        for r in rows
    ]

    return JsonResponse(data, safe=False)


def api_insights(request):
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT insight
            FROM agent_insights
        """)
        rows = cursor.fetchall()

    data = [r[0] for r in rows]

    return JsonResponse(data, safe=False)

from django.shortcuts import redirect
from inventory_system.agents.reorder_agent import run_reorder_agent
from inventory_system.agents.anomaly_agent import run_anomaly_agent
from inventory_system.agents.insight_agent import run_insight_agent


def run_agents_view(request):
    run_reorder_agent()
    run_anomaly_agent()
    run_insight_agent()
    return redirect("dashboard")

from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.conf import settings
import json
import requests
from django.db import connection


@csrf_exempt
def sarvam_chatbot(request):
    if request.method == "POST":
        body = json.loads(request.body)
        user_message = body.get("message", "")

        # collect context from agents
        with connection.cursor() as cursor:
            cursor.execute("SELECT product_name, reorder_quantity FROM agent_reorder")
            reorder = cursor.fetchall()

            cursor.execute("SELECT product_name, anomaly_type FROM agent_anomalies")
            anomalies = cursor.fetchall()

            cursor.execute("SELECT insight FROM agent_insights")
            insights = cursor.fetchall()

            cursor.execute("SELECT product_name, trend FROM agent_trends")
            trends = cursor.fetchall()

        context = f"""
        Reorder: {reorder}
        Anomalies: {anomalies}
        Insights: {insights}
        Trends: {trends}
        """

        payload = {
            "model": "sarvam-m",
            "messages": [
                {"role": "system", "content": "You are an AI inventory assistant."},
                {"role": "user", "content": f"{user_message}\n\nData:\n{context}"}
            ]
        }

        headers = {
            "Authorization": f"Bearer {settings.SARVAM_API_KEY}",
            "Content-Type": "application/json"
        }

        response = requests.post(
            "https://api.sarvam.ai/v1/chat/completions",
            json=payload,
            headers=headers
        )

        reply = response.json()["choices"][0]["message"]["content"]

        return JsonResponse({"response": reply})

        from django.http import JsonResponse

from django.http import JsonResponse
from groq import Groq
import os

def ai_chat(request):
    if request.method == "POST":
        user_message = request.POST.get("message")

        # Fetch analytics from session (safe defaults)
        reorder_data = request.session.get("reorder_data", [])
        anomalies = request.session.get("anomalies_data", [])
        insights = request.session.get("insights_data", [])
        trends = request.session.get("trends_data", [])
        low_stock = request.session.get("low_stock_data", [])

        # Context with REAL DATA
        context = f"""
You are an AI Inventory Assistant for a smart inventory management system.

Use ONLY the following analytics data:

LOW STOCK:
{low_stock}

REORDER SUGGESTIONS:
{reorder_data}

ANOMALIES:
{anomalies}

INSIGHTS:
{insights}

TRENDS:
{trends}

Rules:
- Do NOT invent products
- Do NOT ask for data
- Answer based only on given information
- If no data available say "No data available"
- Be concise
"""

        try:
            client = Groq(api_key=os.getenv("GROQ_API_KEY"))

            response = client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[
                    {"role": "system", "content": context},
                    {"role": "user", "content": user_message}
                ]
            )

            reply = response.choices[0].message.content

        except Exception as e:
            reply = str(e)

        return JsonResponse({"reply": reply})
    

from django.contrib.auth import logout
from django.shortcuts import redirect

def logout_view(request):
    logout(request)
    return redirect("login")