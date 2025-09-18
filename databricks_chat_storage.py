import os
import uuid
from datetime import datetime
from databricks import sql
from typing import Dict, Any, Optional
import json
from config import DATABRICKS_CONFIG

class DatabricksChatStorage:
    def __init__(self):
        self.host = DATABRICKS_CONFIG['server_hostname']
        self.token = DATABRICKS_CONFIG['access_token'] 
        self.http_path = DATABRICKS_CONFIG['http_path']
        self.catalog = DATABRICKS_CONFIG['catalog']
        self.schema = DATABRICKS_CONFIG['schema']
        
    def get_connection(self):
        """Create database connection"""
        return sql.connect(
            server_hostname=self.host.replace('https://', ''),
            http_path=self.http_path,
            access_token=self.token
        )
    
    def start_session(self, user_id: str, session_id: str = None) -> str:
        """Start a new chat session"""
        if not session_id:
            session_id = f"sess_{uuid.uuid4().hex[:12]}"
        
        start_time = datetime.now()
        
        # Insert session start record
        query = f"""
        INSERT INTO {self.catalog}.{self.schema}.chat_history 
        (user_id, start_time, end_time, session_id, message_type, message_text, interaction_count)
        VALUES (?, ?, NULL, ?, 'session_start', 'Session started', 0)
        """
        
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query, (user_id, start_time, session_id))
            print(f"Session {session_id} started for user {user_id}")
            return session_id
        except Exception as e:
            print(f"Error starting session: {e}")
            return None
    
    def store_user_message(self, user_id: str, session_id: str, message: str, interaction_count: int):
        """Store user message to database"""
        query = f"""
        INSERT INTO {self.catalog}.{self.schema}.chat_history 
        (user_id, start_time, end_time, session_id, message_type, message_text, interaction_count)
        VALUES (?, ?, NULL, ?, 'user', ?, ?)
        """
        
        current_time = datetime.now()
        
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query, (user_id, current_time, session_id, message, interaction_count))
            print(f"User message stored for session {session_id}")
        except Exception as e:
            print(f"Error storing user message: {e}")
    
    def store_agent_response(self, user_id: str, session_id: str, response: str, 
                           interaction_count: int, sql_query: str = None, tool_used: str = None):
        """Store agent response to database"""
        query = f"""
        INSERT INTO {self.catalog}.{self.schema}.chat_history 
        (user_id, start_time, end_time, session_id, message_type, message_text, interaction_count)
        VALUES (?, ?, NULL, ?, 'agent', ?, ?)
        """
        
        current_time = datetime.now()
        
        # Add SQL query info to response if available
        if sql_query:
            response = f"{response}\n[SQL: {sql_query}]"
        if tool_used:
            response = f"{response}\n[Tool: {tool_used}]"
        
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query, (user_id, current_time, session_id, response, interaction_count))
            print(f"Agent response stored for session {session_id}")
        except Exception as e:
            print(f"Error storing agent response: {e}")
    
    def end_session(self, user_id: str, session_id: str):
        """End chat session"""
        end_time = datetime.now()
        
        # Update all records in this session with end_time
        query = f"""
        UPDATE {self.catalog}.{self.schema}.chat_history 
        SET end_time = ? 
        WHERE session_id = ? AND user_id = ?
        """
        
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query, (end_time, session_id, user_id))
            print(f"Session {session_id} ended")
        except Exception as e:
            print(f"Error ending session: {e}")
    
    def get_session_history(self, session_id: str) -> list:
        """Retrieve chat history for a session"""
        query = f"""
        SELECT message_type, message_text, interaction_count
        FROM {self.catalog}.{self.schema}.chat_history 
        WHERE session_id = ? 
        AND message_type IN ('user', 'agent')
        ORDER BY interaction_count
        """
        
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query, (session_id,))
                    results = cursor.fetchall()
                    return [{"type": row[0], "text": row[1], "interaction": row[2]} for row in results]
        except Exception as e:
            print(f"Error retrieving session history: {e}")
            return []
    
    def get_analytics(self) -> Dict[str, Any]:
        """Get chat analytics"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    # Total sessions
                    cursor.execute(f"""
                        SELECT COUNT(DISTINCT session_id) as total_sessions
                        FROM {self.catalog}.{self.schema}.chat_history 
                        WHERE message_type = 'session_start'
                    """)
                    total_sessions = cursor.fetchone()[0] or 0
                    
                    # Total messages
                    cursor.execute(f"""
                        SELECT COUNT(*) as total_messages
                        FROM {self.catalog}.{self.schema}.chat_history 
                        WHERE message_type IN ('user', 'agent')
                    """)
                    total_messages = cursor.fetchone()[0] or 0
                    
                    # Average session length
                    cursor.execute(f"""
                        SELECT AVG(interaction_count) as avg_interactions
                        FROM {self.catalog}.{self.schema}.chat_history 
                        WHERE message_type = 'session_end'
                    """)
                    avg_interactions = cursor.fetchone()[0] or 0
                    
                    return {
                        'total_sessions': total_sessions,
                        'total_messages': total_messages,
                        'avg_interactions_per_session': round(avg_interactions, 2) if avg_interactions else 0
                    }
        except Exception as e:
            print(f"Error getting analytics: {e}")
            return {
                "total_sessions": 0,
                "total_messages": 0,
                "avg_interactions_per_session": 0.0
            }
