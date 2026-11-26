from .base_agent import BaseAgent
from django.db import connection


class ReorderAgent(BaseAgent):
    """
    Agent to determine reorder quantities based on predictions
    """

    def load_data(self):
        """
        Load prediction data from ml_predictions table
        """
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT product_name, predicted_demand, recommended_reorder
                FROM ml_predictions
            """)
            columns = [col[0] for col in cursor.description]
            self.data = [
                dict(zip(columns, row))
                for row in cursor.fetchall()
            ]

    def analyze(self):
        """
        Filter reorder recommendations
        """
        reorder_list = []

        for item in self.data:
            reorder_qty = item.get("recommended_reorder", 0)

            if reorder_qty and reorder_qty > 0:
                reorder_list.append({
                    "product_name": item["product_name"],
                    "predicted_demand": item["predicted_demand"],
                    "reorder_quantity": reorder_qty
                })

        return reorder_list


def run_reorder_agent():
    """
    Entry point for management command
    """
    print("Running Reorder Agent...")

    agent = ReorderAgent()
    agent.load_data()

    results = agent.analyze()

    print(f"Reorder recommendations generated: {len(results)}")
    print("DEBUG results:", results)

    # create table if not exists
    with connection.cursor() as cursor:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS agent_reorder (
                product_name TEXT,
                predicted_demand REAL,
                reorder_quantity INTEGER
            )
        """)

        # clear old data
        cursor.execute("DELETE FROM agent_reorder")

        # insert new data
        for r in results:
            cursor.execute("""
                INSERT INTO agent_reorder 
                (product_name, predicted_demand, reorder_quantity)
                VALUES (%s, %s, %s)
                           
            """, (
                r["product_name"],
                r["predicted_demand"],
                r["reorder_quantity"]
            ))

    print("Reorder results saved to agent_reorder table")

    return results