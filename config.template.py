"""
Configuration template for Databricks and LangGraph Integration
Copy this file to config.py and fill in your actual values
"""
import os

# Anthropic API Configuration
ANTHROPIC_CONFIG = {
    "api_key": "YOUR_ANTHROPIC_API_KEY_HERE",
    "model": "claude-3-5-sonnet-20241022"
}

# Databricks connection settings
DATABRICKS_CONFIG = {
    "server_hostname": "YOUR_DATABRICKS_SERVER_HOSTNAME",
    "http_path": "YOUR_DATABRICKS_HTTP_PATH",
    "access_token": "YOUR_DATABRICKS_ACCESS_TOKEN",
    "catalog": "campaign",
    "schema": "silver"
}

# Table names
TABLES = {
    "campaigns": "campaign",
    "reports": "reports",
    "chat_history": "chat_history"
}

# LangGraph Configuration
LANGGRAPH_CONFIG = {
    "max_iterations": 10,
    "temperature": 0.1,
    "system_prompt": """You are a marketing analytics assistant with access to Databricks data.
You can help users analyze campaign performance, reports data, and marketing metrics.

Available data sources:
- Campaign data: campaign.silver.campaigns (campaign_id, campaign_name, status, channel, budget, start_date, end_date)
- Reports data: campaign.silver.reports (report_id, campaign_id, impressions, clicks, conversions, cost, CTR, CVR)

Always provide clear, actionable insights based on the actual data."""
}
