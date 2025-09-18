"""
Dynamic AI Agent for Natural Language to SQL Conversion
Handles complex queries that don't match static patterns
"""

import re
import json
from typing import Dict, List, Any, Optional, Tuple
from databricks_connector import DatabricksConnection
from sql_generator import SQLGenerator
from config import DATABRICKS_CONFIG


class DatabaseExplorer:
    """
    Tools for exploring database structure and content
    """
    
    def __init__(self):
        self.catalog = DATABRICKS_CONFIG["catalog"]
        self.schema = DATABRICKS_CONFIG["schema"]
    
    def get_available_tables(self) -> List[Dict[str, Any]]:
        """Get list of all available tables with basic info"""
        with DatabricksConnection() as db:
            query = f"""
            SHOW TABLES IN {self.catalog}.{self.schema}
            """
            result = db.execute_query(query)
            
            tables = []
            if result is not None and not result.empty:
                for _, row in result.iterrows():
                    tables.append({
                        'table_name': row['tableName'],
                        'database': row['database'],
                        'is_temporary': row.get('isTemporary', False)
                    })
            
            return tables
    
    def get_table_schema(self, table_name: str) -> Dict[str, Any]:
        """Get detailed schema information for a table"""
        with DatabricksConnection() as db:
            query = f"""
            DESCRIBE TABLE {self.catalog}.{self.schema}.{table_name}
            """
            result = db.execute_query(query)
            
            schema_info = {
                'table_name': table_name,
                'columns': [],
                'primary_keys': [],
                'foreign_keys': []
            }
            
            if result is not None and not result.empty:
                for _, row in result.iterrows():
                    column_info = {
                        'name': row['col_name'],
                        'type': row['data_type'],
                        'comment': row.get('comment', ''),
                        'nullable': 'YES' if row.get('null', 'YES') == 'YES' else 'NO'
                    }
                    schema_info['columns'].append(column_info)
            
            return schema_info
    
    def get_sample_data(self, table_name: str, limit: int = 5) -> Dict[str, Any]:
        """Get sample data from a table"""
        with DatabricksConnection() as db:
            query = f"""
            SELECT * FROM {self.catalog}.{self.schema}.{table_name}
            LIMIT {limit}
            """
            result = db.execute_query(query)
            
            sample_data = {
                'table_name': table_name,
                'row_count': len(result) if result is not None else 0,
                'data': result.to_dict('records') if result is not None else []
            }
            
            return sample_data
    
    def get_table_relationships(self) -> Dict[str, Any]:
        """Get relationships between tables (if any)"""
        # For now, return basic relationships based on common patterns
        relationships = {
            'campaigns': {
                'primary_key': 'campaign_id',
                'related_tables': ['reports'],
                'foreign_keys': []
            },
            'reports': {
                'primary_key': 'report_id',
                'related_tables': ['campaigns'],
                'foreign_keys': ['campaign_id']
            }
        }
        return relationships


class QueryValidator:
    """
    Validates SQL queries for safety and correctness
    """
    
    def __init__(self, db_explorer: DatabaseExplorer):
        self.db_explorer = db_explorer
        self.dangerous_keywords = [
            'DROP', 'DELETE', 'UPDATE', 'INSERT', 'ALTER', 'CREATE', 'TRUNCATE',
            'EXEC', 'EXECUTE', 'CALL', 'GRANT', 'REVOKE', 'SHUTDOWN'
        ]
    
    def validate_sql(self, sql_query: str) -> Dict[str, Any]:
        """Validate SQL query for safety and syntax"""
        validation_result = {
            'is_valid': True,
            'is_safe': True,
            'errors': [],
            'warnings': [],
            'suggestions': []
        }
        
        # Check for dangerous keywords
        sql_upper = sql_query.upper()
        for keyword in self.dangerous_keywords:
            if keyword in sql_upper:
                validation_result['is_safe'] = False
                validation_result['errors'].append(f"Dangerous keyword '{keyword}' detected")
        
        # Basic syntax validation
        if not sql_query.strip().upper().startswith('SELECT'):
            validation_result['is_valid'] = False
            validation_result['errors'].append("Only SELECT queries are allowed")
        
        # Check for balanced parentheses
        if sql_query.count('(') != sql_query.count(')'):
            validation_result['is_valid'] = False
            validation_result['errors'].append("Unbalanced parentheses in SQL query")
        
        # Check for table existence (basic check)
        tables = self.db_explorer.get_available_tables()
        table_names = [t['table_name'] for t in tables]
        
        # Extract table names from SQL (basic regex)
        table_pattern = r'FROM\s+(\w+)\.(\w+)\.(\w+)'
        matches = re.findall(table_pattern, sql_query, re.IGNORECASE)
        
        for match in matches:
            catalog, schema, table = match
            if table not in table_names:
                validation_result['warnings'].append(f"Table '{table}' not found in available tables")
        
        return validation_result


class DynamicResponseFormatter:
    """
    Formats SQL results into natural language responses
    """
    
    def __init__(self):
        pass
    
    def format_results(self, data: Any, query_type: str, original_query: str) -> str:
        """Format query results into natural language response"""
        if data is None or (hasattr(data, 'empty') and data.empty):
            return f"❌ No results found for your query: '{original_query}'"
        
        # Convert DataFrame to records if needed
        if hasattr(data, 'to_dict'):
            records = data.to_dict('records')
        elif isinstance(data, list):
            records = data
        else:
            records = [data]
        
        response = f"✅ Found {len(records)} result(s) for your query: '{original_query}'\n\n"
        
        # Add summary statistics
        if len(records) > 0:
            response += "📊 **Summary:**\n"
            response += f"- Total records: {len(records)}\n"
            
            if isinstance(records[0], dict):
                response += f"- Columns: {len(records[0].keys())}\n"
                response += f"- Fields: {', '.join(records[0].keys())}\n"
            
            response += "\n"
        
        # Add insights based on query type
        insights = self._generate_insights(records, query_type)
        if insights:
            response += f"💡 **Insights:**\n{insights}\n\n"
        
        return response
    
    def _generate_insights(self, records: List[Dict], query_type: str) -> str:
        """Generate insights from the data"""
        if not records or len(records) == 0:
            return ""
        
        insights = []
        
        # Budget insights
        if any('budget' in str(record).lower() for record in records):
            budgets = [float(record.get('budget', 0)) for record in records if 'budget' in record]
            if budgets:
                avg_budget = sum(budgets) / len(budgets)
                max_budget = max(budgets)
                insights.append(f"Average budget: ${avg_budget:,.2f}")
                insights.append(f"Highest budget: ${max_budget:,.2f}")
        
        # Status insights
        if any('status' in str(record).lower() for record in records):
            statuses = [record.get('status', '') for record in records if 'status' in record]
            if statuses:
                status_counts = {}
                for status in statuses:
                    status_counts[status] = status_counts.get(status, 0) + 1
                
                most_common = max(status_counts.items(), key=lambda x: x[1])
                insights.append(f"Most common status: {most_common[0]} ({most_common[1]} campaigns)")
        
        # Performance insights
        if any('ctr' in str(record).lower() for record in records):
            ctrs = [float(record.get('ctr', 0)) for record in records if 'ctr' in record]
            if ctrs:
                avg_ctr = sum(ctrs) / len(ctrs)
                insights.append(f"Average CTR: {avg_ctr:.2%}")
        
        return "\n".join(insights) if insights else ""


class DynamicAIAgent:
    """
    Main dynamic AI agent that orchestrates the entire process
    """
    
    def __init__(self):
        self.db_explorer = DatabaseExplorer()
        self.query_validator = QueryValidator(self.db_explorer)
        self.response_formatter = DynamicResponseFormatter()
        self.sql_generator = SQLGenerator()
    
    def process_dynamic_query(self, user_query: str) -> Dict[str, Any]:
        """
        Process a dynamic natural language query using AI
        """
        try:
            # Step 1: Get database context
            print("🔍 Getting database context...")
            tables = self.db_explorer.get_available_tables()
            table_schemas = {}
            
            for table in tables:
                table_name = table['table_name']
                table_schemas[table_name] = self.db_explorer.get_table_schema(table_name)
            
            # Step 2: Generate SQL using AI
            print("🤖 Generating SQL with AI...")
            context = {
                'tables': tables,
                'schemas': table_schemas,
                'relationships': self.db_explorer.get_table_relationships()
            }
            
            ai_result = self.sql_generator.generate_sql(user_query, context=context)
            
            if not ai_result.get('sql'):
                return {
                    'success': False,
                    'error': 'Failed to generate SQL query',
                    'message': 'AI could not generate a valid SQL query for your request'
                }
            
            sql_query = ai_result['sql']
            print(f"Generated SQL: {sql_query}")
            
            # Step 3: Validate SQL
            print("✅ Validating SQL...")
            validation = self.query_validator.validate_sql(sql_query)
            
            if not validation['is_safe']:
                return {
                    'success': False,
                    'error': 'Unsafe SQL query detected',
                    'message': f"Query rejected for safety: {', '.join(validation['errors'])}"
                }
            
            if not validation['is_valid']:
                return {
                    'success': False,
                    'error': 'Invalid SQL query',
                    'message': f"Query validation failed: {', '.join(validation['errors'])}"
                }
            
            # Step 4: Execute SQL
            print("🚀 Executing SQL...")
            with DatabricksConnection() as db:
                result = db.execute_query(sql_query)
            
            if result is None:
                return {
                    'success': False,
                    'error': 'Query execution failed',
                    'message': 'Failed to execute the generated SQL query'
                }
            
            # Step 5: Format response
            print("📝 Formatting response...")
            formatted_response = self.response_formatter.format_results(
                result, 'dynamic_query', user_query
            )
            
            return {
                'success': True,
                'data': result,
                'sql_query': sql_query,
                'message': formatted_response,
                'query_type': 'dynamic_query',
                'validation_warnings': validation.get('warnings', [])
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'message': f'Dynamic query processing failed: {str(e)}'
            }


# Test function
def test_dynamic_agent():
    """Test the dynamic agent with sample queries"""
    agent = DynamicAIAgent()
    
    test_queries = [
        "Show me campaigns with budget greater than 30000",
        "Find active campaigns that started this year",
        "Which campaigns have the highest budget?",
        "Show me performance data by channel"
    ]
    
    print("🧪 Testing Dynamic AI Agent")
    print("=" * 50)
    
    for query in test_queries:
        print(f"\n🔍 Query: '{query}'")
        result = agent.process_dynamic_query(query)
        
        if result['success']:
            print(f"✅ Success: {result['message'][:100]}...")
            if hasattr(result['data'], 'shape'):
                print(f"📊 Data shape: {result['data'].shape}")
        else:
            print(f"❌ Error: {result['message']}")


if __name__ == "__main__":
    test_dynamic_agent()
