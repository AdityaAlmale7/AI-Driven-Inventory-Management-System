from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("dashboard/", views.dashboard_view, name="dashboard"),
    path("inventory/", views.inventory_view, name="inventory"),
    path("sales/", views.sales_view, name="sales"),
    path("upload/", views.upload_csv, name="upload"),
    path("run-agents/", views.run_agents_view, name="run_agents"),
    path("api/sarvam-chat/", views.sarvam_chatbot, name="sarvam_chat"),
    path("ai-chat/", views.ai_chat, name="ai_chat"),

    path("reorder/", views.reorder_view, name="reorder"),

    # API endpoints
    path("api/inventory/", views.api_inventory, name="api_inventory"),
    path("api/predictions/", views.api_predictions, name="api_predictions"),
    path("api/reorder/", views.api_reorder, name="api_reorder"),
    path("api/anomalies/", views.api_anomalies, name="api_anomalies"),
    path("api/insights/", views.api_insights, name="api_insights"),

    # Email alert trigger
    path("send-alert/", views.send_reorder_alert_view, name="send_alert"),
]