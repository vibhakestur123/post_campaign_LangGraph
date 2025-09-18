"""
Streamlit App with Direct Databricks Integration - Fixed Version
Simplified frontend using direct API calls instead of MCP
"""
import streamlit as st
import pandas as pd
from datetime import datetime
import json
import requests
import logging
import matplotlib.pyplot as plt
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from natural_language_interface import NaturalLanguageInterface
from hybrid_orchestrator import HybridOrchestrator
from databricks_chat_storage import DatabricksChatStorage

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Page configuration
st.set_page_config(
    page_title="Marketing Analytics Platform",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

def initialize_session_state():
    """Initialize session state variables"""
    if 'messages' not in st.session_state:
        st.session_state.messages = []
    if 'show_data' not in st.session_state:
        st.session_state.show_data = None
    if 'sql_query' not in st.session_state:
        st.session_state.sql_query = None
    if 'charts' not in st.session_state:
        st.session_state.charts = None
    if 'pending_consent' not in st.session_state:
        st.session_state.pending_consent = None
    if 'user_id' not in st.session_state:
        st.session_state.user_id = "default_user"
    if 'api_backend_url' not in st.session_state:
        st.session_state.api_backend_url = "http://localhost:8000"
    if 'charts_generated' not in st.session_state:
        st.session_state.charts_generated = False
    if 'nl_interface' not in st.session_state:
        st.session_state.nl_interface = NaturalLanguageInterface()
    if 'hybrid_orchestrator' not in st.session_state:
        st.session_state.hybrid_orchestrator = HybridOrchestrator()
    if 'query_mode' not in st.session_state:
        st.session_state.query_mode = "nl"  # "api" or "nl" for natural language
    
    # Chat session management
    if 'session_id' not in st.session_state:
        st.session_state.chat_storage = DatabricksChatStorage()
        st.session_state.session_id = st.session_state.chat_storage.start_session(st.session_state.user_id)
        st.session_state.interaction_count = 0
    if 'session_started' not in st.session_state:
        st.session_state.session_started = True

def check_api_health():
    """Check if the API backend is healthy"""
    try:
        response = requests.get(f"{st.session_state.api_backend_url}/health", timeout=5)
        return response.status_code == 200, response.json() if response.status_code == 200 else None
    except Exception as e:
        return False, None

def send_chat_message(message, user_id):
    """Send chat message to API backend"""
    try:
        response = requests.post(
            f"{st.session_state.api_backend_url}/chat",
            json={
                "message": message,
                "user_id": user_id
            },
            timeout=30
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            return {
                "response": f"API Error: {response.status_code}",
                "agent": "error",
                "consent_required": False
            }
    except Exception as e:
        return {
            "response": f"Connection Error: {str(e)}",
            "agent": "error", 
            "consent_required": False
        }

def process_natural_language_query(message, consent_given=False):
    """Process natural language query using the hybrid orchestrator"""
    try:
        # Store the query for visualization context
        st.session_state.last_query = message
        
        # Log user message to chat history
        st.session_state.interaction_count += 1
        st.session_state.chat_storage.store_user_message(
            st.session_state.user_id,
            st.session_state.session_id,
            message,
            st.session_state.interaction_count
        )
        
        result = st.session_state.hybrid_orchestrator.process_query(message, consent_given)
        
        if result.get('consent_required'):
            return {
                "response": result['message'],
                "agent": result.get('agent', 'hybrid_orchestrator'),
                "consent_required": True,
                "consent_id": result['consent_id'],
                "query_type": result.get('query_type', 'unknown'),
                "function_name": result.get('function_name'),
                "parameters": result.get('parameters'),
                "original_query": result['original_query'],
                "processing_method": result.get('processing_method', 'unknown')
            }
        elif result.get('success', True):  # Default to True if success key doesn't exist
            # Convert DataFrame to list of dicts for display
            data = result.get('data')
            if data is not None:
                if hasattr(data, 'to_dict'):  # It's a pandas DataFrame
                    data = data.to_dict('records')
                elif isinstance(data, list):
                    data = data
                else:
                    data = [data] if data is not None else []
            else:
                data = []
            
            # Log agent response to chat history
            agent_response = f"✅ {result.get('message', 'Query executed successfully')}"
            st.session_state.chat_storage.store_agent_response(
                st.session_state.user_id,
                st.session_state.session_id,
                agent_response,
                st.session_state.interaction_count,
                result.get('sql_query'),
                result.get('tool_used')
            )
            
            return {
                "response": agent_response,
                "agent": result.get('agent', 'hybrid_orchestrator'),
                "consent_required": False,
                "data": data,
                "query_type": result.get('query_type', 'unknown'),
                "sql_query": result.get('sql_query'),
                "success": True,
                "processing_method": result.get('processing_method', 'unknown')
            }
        else:
            return {
                "response": f"❌ Error: {result.get('message', 'Unknown error')}",
                "agent": result.get('agent', 'hybrid_orchestrator'),
                "consent_required": False,
                "processing_method": result.get('processing_method', 'unknown')
            }
    except Exception as e:
        return {
            "response": f"❌ Natural Language Processing Error: {str(e)}",
            "agent": "hybrid_orchestrator",
            "consent_required": False
        }


def generate_smart_visualization(df, query=""):
    """Generate smart visualizations based on query type and data"""
    if df.empty:
        return
    
    query_lower = query.lower()
    
    # Top Performers Query
    if any(keyword in query_lower for keyword in ['top', 'perform', 'best', 'highest']):
        if 'campaign_name' in df.columns and len(df) > 0:
            # Bar chart for top performers
            if 'total_conversions' in df.columns:
                # Sort by conversions for top performers
                df_sorted = df.sort_values('total_conversions', ascending=True)
                fig = px.bar(
                    df_sorted,
                    x='total_conversions',
                    y='campaign_name',
                    orientation='h',
                    title="🏆 Top Campaign Performers by Conversions",
                    color='total_conversions',
                    color_continuous_scale='Viridis'
                )
                fig.update_layout(showlegend=False, height=400)
                st.plotly_chart(fig, use_container_width=True)
            
            elif 'roi' in df.columns:
                # Sort by ROI for top performers
                df_sorted = df.sort_values('roi', ascending=True)
                fig = px.bar(
                    df_sorted,
                    x='roi',
                    y='campaign_name',
                    orientation='h',
                    title="💰 Top Campaign Performers by ROI",
                    color='roi',
                    color_continuous_scale='RdYlGn'
                )
                fig.update_layout(showlegend=False, height=400)
                st.plotly_chart(fig, use_container_width=True)
            
            elif 'avg_ctr' in df.columns:
                # Sort by CTR for top performers
                df_sorted = df.sort_values('avg_ctr', ascending=True)
                fig = px.bar(
                    df_sorted,
                    x='avg_ctr',
                    y='campaign_name',
                    orientation='h',
                    title="🎯 Top Campaign Performers by CTR",
                    color='avg_ctr',
                    color_continuous_scale='Blues'
                )
                fig.update_layout(showlegend=False, height=400)
                st.plotly_chart(fig, use_container_width=True)
    
    # Campaign Status Query
    elif any(keyword in query_lower for keyword in ['status', 'active', 'paused', 'completed']):
        if 'status' in df.columns:
            status_counts = df['status'].value_counts()
            col1, col2 = st.columns(2)
            
            with col1:
                fig_pie = px.pie(
                    values=status_counts.values,
                    names=status_counts.index,
                    title="📊 Campaign Status Distribution",
                    color_discrete_sequence=px.colors.qualitative.Set2
                )
                st.plotly_chart(fig_pie, use_container_width=True)
            
            with col2:
                fig_bar = px.bar(
                    x=status_counts.index,
                    y=status_counts.values,
                    title="📊 Campaign Status (Bar Chart)",
                    color=status_counts.index,
                    color_discrete_sequence=px.colors.qualitative.Set2
                )
                fig_bar.update_layout(showlegend=False)
                st.plotly_chart(fig_bar, use_container_width=True)
    
    # Channel Analysis Query
    elif any(keyword in query_lower for keyword in ['channel', 'platform', 'medium']):
        if 'channel' in df.columns:
            channel_counts = df['channel'].value_counts()
            col1, col2 = st.columns(2)
            
            with col1:
                fig_pie = px.pie(
                    values=channel_counts.values,
                    names=channel_counts.index,
                    title="📺 Channel Distribution",
                    color_discrete_sequence=px.colors.qualitative.Set3
                )
                st.plotly_chart(fig_pie, use_container_width=True)
            
            with col2:
                fig_bar = px.bar(
                    x=channel_counts.index,
                    y=channel_counts.values,
                    title="📺 Channel Distribution (Bar Chart)",
                    color=channel_counts.index,
                    color_discrete_sequence=px.colors.qualitative.Set3
                )
                fig_bar.update_layout(showlegend=False)
                st.plotly_chart(fig_bar, use_container_width=True)
    
    # Budget Analysis Query
    elif any(keyword in query_lower for keyword in ['budget', 'cost', 'spend']):
        if 'budget' in df.columns:
            fig_hist = px.histogram(
                df,
                x='budget',
                title="💰 Budget Distribution Across Campaigns",
                color_discrete_sequence=['#1f77b4']
            )
            fig_hist.update_xaxes(tickformat='$,.0f')
            st.plotly_chart(fig_hist, use_container_width=True)
            
            if 'channel' in df.columns:
                budget_by_channel = df.groupby('channel')['budget'].sum().reset_index()
                budget_by_channel = budget_by_channel.sort_values('budget', ascending=False)
                
                fig_channel = px.bar(
                    budget_by_channel,
                    x='channel',
                    y='budget',
                    title="💰 Total Budget by Channel",
                    color='channel',
                    color_discrete_sequence=px.colors.qualitative.Set3
                )
                fig_channel.update_layout(showlegend=False)
                fig_channel.update_yaxes(tickformat='$,.0f')
                st.plotly_chart(fig_channel, use_container_width=True)
    
    # Performance Analysis Query
    elif any(keyword in query_lower for keyword in ['performance', 'metrics', 'ctr', 'cvr', 'conversion']):
        if 'CTR' in df.columns and 'CVR' in df.columns:
            fig_scatter = px.scatter(
                df,
                x='CTR',
                y='CVR',
                title="🎯 CTR vs CVR Performance Correlation",
                color_discrete_sequence=['#ff7f0e'],
                hover_data=['report_date', 'impressions', 'clicks', 'conversions'] if 'report_date' in df.columns else None
            )
            fig_scatter.update_xaxes(title="Click-Through Rate (CTR)")
            fig_scatter.update_yaxes(title="Conversion Rate (CVR)")
            st.plotly_chart(fig_scatter, use_container_width=True)
    
    # Default: Show basic data distribution
    else:
        if len(df) > 1:
            # Show first numeric column as bar chart
            numeric_cols = df.select_dtypes(include=['number']).columns
            if len(numeric_cols) > 0:
                col_name = numeric_cols[0]
                if 'campaign_name' in df.columns:
                    # Use campaign name as y-axis
                    df_sorted = df.sort_values(col_name, ascending=True)
                    fig = px.bar(
                        df_sorted,
                        x=col_name,
                        y='campaign_name',
                        orientation='h',
                        title=f"📊 {col_name.replace('_', ' ').title()} by Campaign",
                        color=col_name,
                        color_continuous_scale='Viridis'
                    )
                    fig.update_layout(showlegend=False, height=400)
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    # Simple bar chart
                    fig = px.bar(
                        df,
                        x=df.index,
                        y=col_name,
                        title=f"📊 {col_name.replace('_', ' ').title()} Distribution",
                        color=col_name,
                        color_continuous_scale='Viridis'
                    )
                    fig.update_layout(showlegend=False)
                    st.plotly_chart(fig, use_container_width=True)

def display_chat_message(content, is_user):
    """Display a chat message"""
    if is_user:
        st.markdown(f"**You:** {content}")
    else:
        st.markdown(f"**Bot:** {content}")

def main():
    """Main Streamlit application"""
    initialize_session_state()
    
    # Header
    st.title("📊 Marketing Analytics Platform")
    
    # Project Overview
    st.info("Build a comprehensive marketing analytics platform that connects to Databricks for intelligent data querying and visualization using direct API calls.")
    
    # Core Workflow
    st.subheader("🔄 Core Workflow")
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        **1. Direct Databricks Connection**
        - Establish secure connection to Databricks workspace
        - Access raw data directly through API integration
        - Real-time data processing capabilities
        """)
        
        st.markdown("""
        **2. User Consent Management**
        - Streamlit UI requests user permission before data access
        - Provides approve/deny/cancel options for data queries
        - Granular permission control for different data types
        """)
    
    with col2:
        st.markdown("""
        **3. Intelligent Query System**
        - **Predefined Queries:** Check catalog for existing queries
        - **Dynamic Creation:** Generate new queries if no match exists
        - **Direct Execution:** Execute queries against Databricks automatically
        """)
        
        st.markdown("""
        **4. Automated Report Generation**
        - Streamlit UI generates visual reports
        - Multiple visualization types based on query results
        - Interactive dashboards for data exploration
        """)
    
    # Sidebar
    with st.sidebar:
        st.header("⚙️ System Configuration")
        
        # Query Mode Selection
        st.subheader("🔧 Query Mode")
        query_mode = st.radio(
            "Choose how to process your queries:",
            ["🤖 Natural Language", "🔌 API Backend"],
            index=0 if st.session_state.query_mode == "nl" else 1,
            help="Natural Language mode processes queries directly with Databricks. API Backend mode uses the FastAPI service."
        )
        
        if query_mode == "🤖 Natural Language":
            st.session_state.query_mode = "nl"
            st.info("💡 **Natural Language Mode**\n\nAsk questions in plain English like:\n- 'show my campaigns'\n- 'top 5 performers'\n- 'recent activity'")
        else:
            st.session_state.query_mode = "api"
            st.info("🔌 **API Backend Mode**\n\nUses the FastAPI service for advanced processing and consent management.")
        
        st.markdown("---")
        
        # API Backend URL (only show in API mode)
        if st.session_state.query_mode == "api":
            api_url = st.text_input(
                "API Backend URL",
                value=st.session_state.api_backend_url,
                help="URL of the FastAPI backend with direct Databricks integration"
            )
            if api_url != st.session_state.api_backend_url:
                st.session_state.api_backend_url = api_url
                st.rerun()
            
            # API Health Check
            is_healthy, health_data = check_api_health()
            if is_healthy:
                st.success("✅ API Connected")
                if health_data:
                    st.write(f"**Integration:** {health_data.get('integration', 'Unknown')}")
                    st.write(f"**Features:** {health_data.get('features', 'Unknown')}")
            else:
                st.error("❌ API Disconnected")
                st.write("Please ensure the API backend is running on port 8000")
        
        # User ID
        user_id = st.text_input("User ID", value=st.session_state.user_id)
        if user_id != st.session_state.user_id:
            st.session_state.user_id = user_id
            st.rerun()
        
        # Chat Analytics
        st.subheader("📊 Chat Analytics")
        try:
            analytics = st.session_state.chat_storage.get_analytics()
            col1, col2 = st.columns(2)
            with col1:
                st.metric("Total Sessions", analytics['total_sessions'])
            with col2:
                st.metric("Total Messages", analytics['total_messages'])
            st.metric("Avg Interactions/Session", analytics['avg_interactions_per_session'])
        except Exception as e:
            st.error(f"Error loading analytics: {str(e)}")
        
        # Session Info
        st.subheader("🔍 Current Session")
        st.write(f"**Session ID:** `{st.session_state.session_id[:8]}...`")
        st.write(f"**User ID:** `{st.session_state.user_id}`")
        st.write(f"**Interactions:** {st.session_state.interaction_count}")
        
        # Clear chat
        if st.button("🗑️ Clear Chat"):
            st.session_state.messages = []
            st.session_state.show_data = None
            st.session_state.pending_consent = None
            st.rerun()
        
        # End Session
        if st.button("🔚 End Session"):
            st.session_state.chat_storage.end_session(
                st.session_state.user_id,
                st.session_state.session_id
            )
            st.success("Session ended successfully!")
            st.rerun()
        
        # Sample queries
        st.header("💡 Sample Queries")
        
        if st.session_state.query_mode == "nl":
            sample_queries = [
                "show my campaigns",
                "show top 5 campaign performers", 
                "give me the campaigns report",
                "what's the recent activity",
                "show campaigns by status",
                "list all reports",
                "show monthly trends",
                "search for campaign named test",
                "campaigns with budget > 30000",
                "active campaigns this year",
                "highest CTR campaigns"
            ]
        else:
            sample_queries = [
                "What is CTR?",
                "Show me my campaigns",
                "Analyze my performance",
                "What's my budget allocation?",
                "Show me trends over time"
            ]
        
        for query in sample_queries:
            if st.button(f"💬 {query}", key=f"sample_{query}"):
                st.session_state.messages.append({"content": query, "is_user": True})
                st.rerun()
    
    # Main chat interface
    st.subheader("💬 Chat Interface")
    
    # Display chat messages
    for message in st.session_state.messages:
        display_chat_message(message["content"], message["is_user"])
    
    # Display data if available
    if hasattr(st.session_state, 'show_data') and st.session_state.show_data:
        st.subheader("📊 Data Analysis Results")
        data_info = st.session_state.show_data
        
        # Display SQL Query if available
        if hasattr(st.session_state, 'sql_query') and st.session_state.sql_query:
            with st.expander("🔍 Generated SQL Query", expanded=False):
                st.code(st.session_state.sql_query, language='sql')
        
        if isinstance(data_info, dict) and 'data' in data_info:
            data = data_info['data']
            
            if isinstance(data, list) and data:
                # Convert list of dicts to DataFrame
                df = pd.DataFrame(data)
                
                # Data overview
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Total Records", len(df))
                with col2:
                    st.metric("Columns", len(df.columns))
                with col3:
                    if not df.empty:
                        st.metric("Data Types", len(df.dtypes.unique()))
                
                # Enhanced Raw Data Display
                st.subheader("📋 Raw Data Table")
                st.dataframe(df, use_container_width=True, height=400)
                
                # Smart Query-Based Visualization
                st.subheader("📊 Query-Specific Analysis")
                generate_smart_visualization(df, st.session_state.get('last_query', ''))
                
                # Auto-generated Charts from Backend
                if hasattr(st.session_state, 'charts') and st.session_state.charts:
                    st.subheader("🤖 AI-Generated Visualizations")
                    for i, chart in enumerate(st.session_state.charts):
                        if chart.get('figure_json'):
                            try:
                                # Parse JSON string back to dictionary
                                import json
                                fig_dict = json.loads(chart['figure_json'])
                                fig = go.Figure(fig_dict)
                                st.plotly_chart(fig, use_container_width=True, key=f"ai_chart_{i}")
                            except Exception as e:
                                st.error(f"Error displaying chart {i+1}: {str(e)}")
                                st.json(chart.get('figure_json', 'No chart data'))
        
        # Enhanced Data Visualizations - Analyzing both Campaigns and Reports tables
        if not df.empty and len(df) > 1:
            st.subheader("📊 Comprehensive Data Analysis")
            st.info("Analyzing both campaigns and reports data for complete insights")
            
            # Get reports data for comprehensive analysis
            try:
                from example_queries import DatabricksQueries
                db_queries = DatabricksQueries()
                reports_data = db_queries.get_all_reports()
                
                if reports_data is not None and not reports_data.empty:
                    reports_df = pd.DataFrame(reports_data)
                    
                    # 1. Campaign Status Distribution (from campaigns table)
                    if 'status' in df.columns:
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            # Status Pie Chart
                            status_counts = df['status'].value_counts()
                            fig_status_pie = px.pie(
                                values=status_counts.values,
                                names=status_counts.index,
                                title="Campaign Status Distribution",
                                color_discrete_sequence=px.colors.qualitative.Set2
                            )
                            st.plotly_chart(fig_status_pie, use_container_width=True)
                        
                        with col2:
                            # Status Bar Chart
                            fig_status_bar = px.bar(
                                x=status_counts.index,
                                y=status_counts.values,
                                title="Campaign Status (Bar Chart)",
                                color=status_counts.index,
                                color_discrete_sequence=px.colors.qualitative.Set2
                            )
                            fig_status_bar.update_layout(showlegend=False)
                            st.plotly_chart(fig_status_bar, use_container_width=True)
                    
                    # 2. Channel Distribution (from campaigns table)
                    if 'channel' in df.columns:
                        st.subheader("📺 Channel Analysis")
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            # Channel Pie Chart
                            channel_counts = df['channel'].value_counts()
                            fig_channel_pie = px.pie(
                                values=channel_counts.values,
                                names=channel_counts.index,
                                title="Channel Distribution",
                                color_discrete_sequence=px.colors.qualitative.Set3
                            )
                            st.plotly_chart(fig_channel_pie, use_container_width=True)
                        
                        with col2:
                            # Channel Bar Chart
                            fig_channel_bar = px.bar(
                                x=channel_counts.index,
                                y=channel_counts.values,
                                title="Channel Distribution (Bar Chart)",
                                color=channel_counts.index,
                                color_discrete_sequence=px.colors.qualitative.Set3
                            )
                            fig_channel_bar.update_layout(showlegend=False)
                            st.plotly_chart(fig_channel_bar, use_container_width=True)
                    
                    # 3. Budget Analysis (from campaigns table)
                    if 'budget' in df.columns:
                        st.subheader("💰 Budget Analysis")
                        
                        # Budget Distribution Histogram
                        fig_budget_hist = px.histogram(
                            df,
                            x='budget',
                            title="Budget Distribution Across Campaigns",
                            color_discrete_sequence=['#1f77b4']
                        )
                        fig_budget_hist.update_xaxes(tickformat='$,.0f')
                        st.plotly_chart(fig_budget_hist, use_container_width=True)
                        
                        # Budget by Channel
                        if 'channel' in df.columns:
                            budget_by_channel = df.groupby('channel')['budget'].sum().reset_index()
                            budget_by_channel = budget_by_channel.sort_values('budget', ascending=False)
                            
                            fig_budget_channel = px.bar(
                                budget_by_channel,
                                x='channel',
                                y='budget',
                                title="Total Budget by Channel",
                                color='channel',
                                color_discrete_sequence=px.colors.qualitative.Set3
                            )
                            fig_budget_channel.update_layout(showlegend=False)
                            fig_budget_channel.update_yaxes(tickformat='$,.0f')
                            st.plotly_chart(fig_budget_channel, use_container_width=True)
                    
                    # 4. Performance Analysis (from reports table) - REMOVED
                    # This section has been removed as requested
                    
                    # 5. CTR vs CVR Analysis (from reports table)
                    if 'CTR' in reports_df.columns and 'CVR' in reports_df.columns:
                        st.subheader("🎯 Performance Correlation Analysis")
                        
                        fig_scatter = px.scatter(
                            reports_df,
                            x='CTR',
                            y='CVR',
                            title="CTR vs CVR Performance Correlation",
                            color_discrete_sequence=['#ff7f0e'],
                            hover_data=['report_date', 'impressions', 'clicks', 'conversions']
                        )
                        fig_scatter.update_xaxes(title="Click-Through Rate (CTR)")
                        fig_scatter.update_yaxes(title="Conversion Rate (CVR)")
                        st.plotly_chart(fig_scatter, use_container_width=True)
                    
                    # 6. Campaign Performance Summary (Combined Analysis)
                    st.subheader("🏆 Campaign Performance Summary")
                    
                    # Get campaign performance data
                    try:
                        campaign_performance = db_queries.get_campaign_performance()
                        if campaign_performance is not None and not campaign_performance.empty:
                            perf_df = pd.DataFrame(campaign_performance)
                            
                            # Top performing campaigns
                            if 'total_conversions' in perf_df.columns:
                                top_campaigns = perf_df.nlargest(10, 'total_conversions')
                                
                                fig_top_campaigns = px.bar(
                                    top_campaigns,
                                    x='total_conversions',
                                    y='campaign_name',
                                    orientation='h',
                                    title="Top 10 Campaigns by Conversions",
                                    color='total_conversions',
                                    color_continuous_scale='Viridis'
                                )
                                fig_top_campaigns.update_layout(showlegend=False)
                                st.plotly_chart(fig_top_campaigns, use_container_width=True)
                            
                            # ROI Analysis
                            if 'roi' in perf_df.columns:
                                roi_campaigns = perf_df.nlargest(10, 'roi')
                                
                                fig_roi = px.bar(
                                    roi_campaigns,
                                    x='roi',
                                    y='campaign_name',
                                    orientation='h',
                                    title="Top 10 Campaigns by ROI",
                                    color='roi',
                                    color_continuous_scale='RdYlGn'
                                )
                                fig_roi.update_layout(showlegend=False)
                                fig_roi.update_xaxes(title="ROI (%)")
                                st.plotly_chart(fig_roi, use_container_width=True)
                    
                    except Exception as e:
                        st.warning(f"Could not load campaign performance data: {str(e)}")
                
                else:
                    st.warning("No reports data available for analysis")
                    
            except Exception as e:
                st.error(f"Error loading reports data: {str(e)}")
                st.info("Showing campaigns data only")
        
        # Original Data Visualizations - Optimized to reduce redundancy (OUTSIDE the AI charts loop)
        if not df.empty and len(df) > 1:
            # Check if charts have already been generated for this data
            data_hash = hash(str(df.values.tobytes()))
            if not hasattr(st.session_state, 'last_data_hash') or st.session_state.last_data_hash != data_hash:
                st.session_state.last_data_hash = data_hash
                st.session_state.charts_generated = False
            
            if not st.session_state.get('charts_generated', False):
                st.subheader("📈 Data Visualizations")
                
                # Initialize chart counter with timestamp for uniqueness
                import time
                base_time = int(time.time() * 1000)  # milliseconds
                chart_counter = 0
            
            # Check if this is a comprehensive campaign report (has both campaign and report data)
            is_comprehensive_report = all(col in df.columns for col in ['campaign_name', 'status', 'budget', 'CTR', 'CVR'])
            
            if is_comprehensive_report:
                # Comprehensive campaign report with JOIN data
                st.info("📊 Comprehensive Campaign Report - Data from both campaigns and reports tables")
                
                # 1. Status Distribution (Pie Chart)
                if 'status' in df.columns:
                    status_counts = df['status'].value_counts()
                    st.subheader("📊 Campaign Status Distribution")
                    fig = px.pie(values=status_counts.values, names=status_counts.index, title="Status Distribution")
                    st.plotly_chart(fig, use_container_width=True, key=f"status_pie_{base_time}_{chart_counter}")
                    chart_counter += 1
                
                # 2. Performance Analysis (Bar Chart) - removed budget focus
                if 'CTR' in df.columns and 'CVR' in df.columns:
                    st.subheader("📈 Performance Analysis")
                    # Create a combined metric for better visualization
                    df_viz = df[['campaign_name', 'CTR', 'CVR']].head(10)
                    df_viz['Performance_Score'] = (df_viz['CTR'] * 1000 + df_viz['CVR'] * 100).round(2)
                    
                    fig = px.bar(df_viz, x='campaign_name', y='Performance_Score', 
                                title="Campaign Performance Score (CTR*1000 + CVR*100)", 
                                hover_data=['CTR', 'CVR'])
                    fig.update_xaxes(tickangle=45)
                    st.plotly_chart(fig, use_container_width=True, key=f"performance_bar_{base_time}_{chart_counter}")
                    chart_counter += 1
                
                # 3. Performance Trends (Line Chart)
                if 'date' in df.columns or 'report_date' in df.columns:
                    date_col = 'date' if 'date' in df.columns else 'report_date'
                    st.subheader("📈 Performance Trends Over Time")
                    df[date_col] = pd.to_datetime(df[date_col])
                    trend_data = df[[date_col, 'CTR', 'CVR', 'impressions']].head(20)
                    fig = px.line(trend_data, x=date_col, y=['CTR', 'CVR'], 
                                title="CTR and CVR Trends Over Time")
                    st.plotly_chart(fig, use_container_width=True, key=f"trend_line_{base_time}_{chart_counter}")
                    chart_counter += 1
            
            elif 'campaign_id' in df.columns and 'campaign_name' in df.columns:
                # Campaign-only data visualizations
                st.info("📊 Campaign Data Analysis")
                
                # Only show Status Distribution (Pie Chart) - removed Channel Distribution and Budget Analysis
                if 'status' in df.columns:
                    status_counts = df['status'].value_counts()
                    st.subheader("📊 Campaign Status Distribution")
                    fig = px.pie(values=status_counts.values, names=status_counts.index, title="Status Distribution")
                    st.plotly_chart(fig, use_container_width=True, key=f"status_pie_{base_time}_{chart_counter}")
                    chart_counter += 1
            
            elif 'report_id' in df.columns and 'campaign_id' in df.columns:
                # Reports-only data visualizations
                st.info("📊 Performance Metrics Analysis")
                
                # 1. Performance Distribution (Pie Chart)
                if 'CTR' in df.columns:
                    # Create performance categories
                    df['Performance_Category'] = pd.cut(df['CTR'], 
                                                      bins=[0, 0.01, 0.03, 0.05, 1.0], 
                                                      labels=['Low', 'Medium', 'High', 'Very High'])
                    perf_counts = df['Performance_Category'].value_counts()
                    st.subheader("📊 Performance Distribution")
                    fig = px.pie(values=perf_counts.values, names=perf_counts.index, title="CTR Performance Distribution")
                    st.plotly_chart(fig, use_container_width=True, key=f"performance_pie_{base_time}_{chart_counter}")
                    chart_counter += 1
                
                # 2. CTR vs CVR Analysis (Bar Chart)
                if 'CTR' in df.columns and 'CVR' in df.columns:
                    st.subheader("📈 CTR vs CVR Analysis")
                    perf_data = df[['campaign_id', 'CTR', 'CVR']].head(10)
                    fig = px.bar(perf_data, x='campaign_id', y=['CTR', 'CVR'], 
                                title="CTR and CVR by Campaign", barmode='group')
                    fig.update_xaxes(tickangle=45)
                    st.plotly_chart(fig, use_container_width=True, key=f"ctr_cvr_bar_{base_time}_{chart_counter}")
                    chart_counter += 1
                
                # 3. Performance Trends (Line Chart)
                if 'date' in df.columns or 'report_date' in df.columns:
                    date_col = 'date' if 'date' in df.columns else 'report_date'
                    st.subheader("📈 Performance Trends Over Time")
                    df[date_col] = pd.to_datetime(df[date_col])
                    trend_data = df[[date_col, 'impressions', 'clicks', 'conversions']].head(20)
                    fig = px.line(trend_data, x=date_col, y=['impressions', 'clicks', 'conversions'], 
                                title="Performance Metrics Over Time")
                    st.plotly_chart(fig, use_container_width=True, key=f"trend_line_{base_time}_{chart_counter}")
                    chart_counter += 1
            
                # Mark charts as generated
                st.session_state.charts_generated = True
                
                # Download options
                csv = df.to_csv(index=False)
                st.download_button(
                    label="📥 Download as CSV",
                    data=csv,
                    file_name=f"marketing_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv",
                    key=f"csv_download_{base_time}"
                )
    
    # Handle pending consent requests
    if st.session_state.pending_consent:
        st.markdown("---")
        st.warning("🔐 Data Access Consent Required")
        
        consent_info = st.session_state.pending_consent
        st.write(f"**Your Query:** {consent_info['original_query']}")
        
        col1, col2, col3 = st.columns([1, 1, 2])
        
        with col1:
            if st.button("✅ Approve", type="primary", use_container_width=True):
                # Handle approval based on query mode
                try:
                    if st.session_state.query_mode == "nl":
                        # Handle natural language consent approval
                        result = process_natural_language_query(
                            consent_info['original_query'], 
                            consent_given=True
                        )
                        
                        if result.get('success', False):
                            st.success("✅ Consent approved! Processing your request...")
                            
                            # Add the response to chat
                            st.session_state.messages.append({"content": result["response"], "is_user": False})
                            
                            # Store the data for display
                            if result.get("data"):
                                st.session_state.show_data = {"data": result["data"], "agent": result["agent"]}
                                # Reset charts generated flag for new data
                                st.session_state.charts_generated = False
                            
                            st.session_state.pending_consent = None
                            st.rerun()
                        else:
                            st.error(f"❌ Error processing query: {result.get('response', 'Unknown error')}")
                    else:
                        # Handle API backend consent approval
                        response = requests.post(
                            f"{st.session_state.api_backend_url}/consent",
                            json={
                                "consent_id": consent_info['consent_id'],
                                "approved": True
                            },
                            timeout=30
                        )
                        
                        if response.status_code == 200:
                            result = response.json()
                            st.success("✅ Consent approved! Processing your request...")
                            
                            # Add the response to chat
                            st.session_state.messages.append({"content": result["response"], "is_user": False})
                            
                            # Store the data for display
                            if result.get("data"):
                                st.session_state.show_data = {"data": result["data"], "agent": result["agent"]}
                                # Reset charts generated flag for new data
                                st.session_state.charts_generated = False
                            
                            # Store SQL query and charts
                            if result.get("sql_query"):
                                st.session_state.sql_query = result["sql_query"]
                            if result.get("charts"):
                                st.session_state.charts = result["charts"]
                            
                            st.session_state.pending_consent = None
                            st.rerun()
                        else:
                            st.error(f"❌ Error approving consent: {response.status_code}")
                except Exception as e:
                    st.error(f"❌ Error approving consent: {str(e)}")
        
        with col2:
            if st.button("❌ Deny", type="secondary", use_container_width=True):
                # Handle denial by calling the API
                try:
                    response = requests.post(
                        f"{st.session_state.api_backend_url}/consent",
                        json={
                            "consent_id": consent_info['consent_id'],
                            "approved": False
                        },
                        timeout=30
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        st.info("❌ Consent denied. Your data remains protected.")
                        st.session_state.messages.append({"content": result["response"], "is_user": False})
                    else:
                        st.info("❌ Consent denied. Your data remains protected.")
                    
                    st.session_state.pending_consent = None
                    st.rerun()
                except Exception as e:
                    st.info("❌ Consent denied. Your data remains protected.")
                    st.session_state.pending_consent = None
                    st.rerun()
        
        with col3:
            if st.button("🔄 Cancel Request", use_container_width=True):
                st.session_state.pending_consent = None
                st.info("🔄 Request cancelled. You can ask a different question.")
                st.rerun()
    
    # Chat input form
    with st.form(key="chat_form", clear_on_submit=True):
        if st.session_state.query_mode == "nl":
            placeholder_text = "e.g., 'show my campaigns', 'top 5 performers', 'recent activity'"
            label_text = "Ask me about your marketing data in natural language:"
        else:
            placeholder_text = "e.g., 'Show me my top performing campaigns' or 'What is CTR?'"
            label_text = "Ask me about your marketing data:"
            
        user_input = st.text_area(
            label_text,
            placeholder=placeholder_text,
            height=100
        )
        
        col1, col2 = st.columns([1, 4])
        with col1:
            submit_button = st.form_submit_button("Send", type="primary", use_container_width=True)
        
        if submit_button and user_input:
            # Add user message
            st.session_state.messages.append({"content": user_input, "is_user": True})
            
            # Process based on selected mode
            with st.spinner("Processing your request..."):
                if st.session_state.query_mode == "nl":
                    # Use natural language interface
                    result = process_natural_language_query(user_input)
                else:
                    # Use API backend
                    result = send_chat_message(user_input, st.session_state.user_id)
            
            # Handle response
            if result.get("consent_required") and result.get("consent_id"):
                # Store consent request
                st.session_state.pending_consent = {
                    "consent_id": result["consent_id"],
                    "original_query": user_input
                }
                st.session_state.messages.append({"content": result["response"], "is_user": False})
            else:
                # Direct response
                st.session_state.messages.append({"content": result["response"], "is_user": False})
                if result.get("data"):
                    st.session_state.show_data = {"data": result["data"], "agent": result["agent"]}
                    # Reset charts generated flag for new data
                    st.session_state.charts_generated = False
                
                # Store SQL query and charts for direct responses too
                if result.get("sql_query"):
                    st.session_state.sql_query = result["sql_query"]
                if result.get("charts"):
                    st.session_state.charts = result["charts"]
            
            st.rerun()

if __name__ == "__main__":
    main()
