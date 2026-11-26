from .base_agent import BaseAgent
from django.db import connection
from collections import defaultdict
import numpy as np


class TrendAgent(BaseAgent):
    """
    Agent to detect trends using linear regression
    """

    def load_data(self):
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT product, quantity
                FROM sales_data
            """)
            rows = cursor.fetchall()

        sales_map = defaultdict(list)

        for product, qty in rows:
            sales_map[product].append(qty)

        self.data = sales_map

    def analyze(self):
        trends = []

        for product, values in self.data.items():
            if len(values) < 3:
                continue

            x = np.arange(len(values))
            y = np.array(values)

            slope = np.polyfit(x, y, 1)[0]

            if slope > 0.5:
                trends.append((product, "Upward", round(slope, 2)))
            elif slope < -0.5:
                trends.append((product, "Downward", round(slope, 2)))

        return trends


def run_trend_agent():
    print("Running Trend Agent...")

    agent = TrendAgent()
    agent.load_data()
    results = agent.analyze()

    with connection.cursor() as cursor:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS agent_trends (
                product_name TEXT,
                trend TEXT,
                slope REAL
            )
        """)

        cursor.execute("DELETE FROM agent_trends")

        for r in results:
            cursor.execute("""
                INSERT INTO agent_trends
                (product_name, trend, slope)
                VALUES (%s, %s, %s)
            """, r)

    print(f"Trend results saved: {len(results)}")

    return results