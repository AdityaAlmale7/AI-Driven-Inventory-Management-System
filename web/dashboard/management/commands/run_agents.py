from django.core.management.base import BaseCommand
from inventory_system.agents.reorder_agent import run_reorder_agent
from inventory_system.agents.anomaly_agent import run_anomaly_agent
from inventory_system.agents.insight_agent import run_insight_agent
from inventory_system.agents.trend_agent import run_trend_agent

class Command(BaseCommand):
    help = "Run AI agents"

    def handle(self, *args, **kwargs):
        print("Starting agents...")

        run_reorder_agent()
        run_anomaly_agent()
        run_insight_agent()
        run_trend_agent()

        print("Agents finished.")