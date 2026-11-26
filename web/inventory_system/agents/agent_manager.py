from .reorder_agent import ReorderAgent
from .anomaly_agent import AnomalyAgent
from .insight_agent import InsightAgent
from .trend_agent import TrendAgent


class AgentManager:
    """
    Central manager to run all agents
    """

    def __init__(self):
        self.reorder_agent = ReorderAgent()
        self.anomaly_agent = AnomalyAgent()
        self.insight_agent = InsightAgent()
        self.trend_agent = TrendAgent()

    def run_all(self):
        """
        Execute all agents and return results
        """
        results = {
            "reorder": self.reorder_agent.run(),
            "anomalies": self.anomaly_agent.run(),
            "insights": self.insight_agent.run(),
            "trends": self.trend_agent.run()
        }

        return results