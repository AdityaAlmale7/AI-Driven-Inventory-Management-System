from .base_agent import BaseAgent
from django.db import connection


class InsightAgent(BaseAgent):
    """
    Agent to generate business insights
    """

    def load_data(self):
        """
        Load prediction data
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
        Generate insights
        """
        insights = []

        for item in self.data:
            predicted = item.get("predicted_demand", 0)
            reorder = item.get("recommended_reorder", 0)

            if reorder > 0 and predicted > 50:
                insights.append(
                    f"High demand expected for {item['product_name']}. Consider increasing stock."
                )

            elif reorder == 0 and predicted < 10:
                insights.append(
                    f"{item['product_name']} demand is low. Avoid overstocking."
                )

        if not insights:
            insights.append("Inventory levels look balanced.")

        return insights


def run_insight_agent():
    """
    Entry point for insight agent
    """
    print("Running Insight Agent...")

    agent = InsightAgent()
    agent.load_data()
    results = agent.analyze()

    print(f"Insights generated: {len(results)}")

    with connection.cursor() as cursor:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS agent_insights (
                insight TEXT
            )
        """)

        cursor.execute("DELETE FROM agent_insights")

        for r in results:
            cursor.execute("""
                INSERT INTO agent_insights (insight)
                VALUES (%s)
            """, (r,))

    print("Insight results saved to agent_insights")

    return results