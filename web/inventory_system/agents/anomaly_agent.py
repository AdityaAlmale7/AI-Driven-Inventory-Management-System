from .base_agent import BaseAgent
from django.db import connection


class AnomalyAgent(BaseAgent):
    """
    Agent to detect unusual sales patterns
    """

    def load_data(self):
        """
        Load sales data and compute averages
        """
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT product, quantity
                FROM sales_data
            """)
            rows = cursor.fetchall()

        from collections import defaultdict
        sales_map = defaultdict(list)

        for product, qty in rows:
            sales_map[product].append(qty)

        self.data = []

        for product, values in sales_map.items():
            avg = sum(values) / len(values)
            latest = values[-1]

            self.data.append({
                "product_name": product,
                "sales": latest,
                "avg_sales": avg
            })

    def analyze(self):
        """
        Detect anomalies
        """
        anomalies = []

        for item in self.data:
            sales = item.get("sales", 0)
            avg = item.get("avg_sales", 0)

            if avg == 0:
                continue

            if sales > avg * 2:
                anomalies.append({
                    "product_name": item["product_name"],
                    "type": "Spike",
                    "sales": sales,
                    "average": avg
                })

            elif sales < avg * 0.5:
                anomalies.append({
                    "product_name": item["product_name"],
                    "type": "Drop",
                    "sales": sales,
                    "average": avg
                })

        return anomalies


def run_anomaly_agent():
    """
    Entry point for anomaly agent
    """
    print("Running Anomaly Agent...")

    agent = AnomalyAgent()
    agent.load_data()
    results = agent.analyze()

    print(f"Anomalies detected: {len(results)}")

    with connection.cursor() as cursor:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS agent_anomalies (
                product_name TEXT,
                anomaly_type TEXT,
                sales REAL,
                average REAL
            )
        """)

        cursor.execute("DELETE FROM agent_anomalies")

        for r in results:
            cursor.execute("""
                INSERT INTO agent_anomalies
                (product_name, anomaly_type, sales, average)
                VALUES (%s, %s, %s, %s)
            """, (
                r["product_name"],
                r["type"],
                r["sales"],
                r["average"]
            ))

    print("Anomaly results saved to agent_anomalies")

    return results