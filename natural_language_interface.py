"""
Natural Language Query Interface for Databricks Campaign Data
Maps user's natural language questions to appropriate database queries
"""
import re
from typing import Dict, List, Any, Optional, Tuple
from databricks_connector import DatabricksConnection
from example_queries import DatabricksQueries

class NaturalLanguageQueryParser:
    """Parses natural language queries and maps them to appropriate database operations"""
    
    def __init__(self):
        self.db_queries = DatabricksQueries()
        
        # Define query patterns and their corresponding functions
        self.query_patterns = {
            # Campaign queries
            r'(?i).*show.*campaigns?.*': ('all_campaigns', 'get_all_campaigns'),
            r'(?i).*list.*campaigns?.*': ('all_campaigns', 'get_all_campaigns'),
            r'(?i).*my campaigns?.*': ('all_campaigns', 'get_all_campaigns'),
            r'(?i).*all campaigns?.*': ('all_campaigns', 'get_all_campaigns'),
            
            # Top performers - more specific patterns first
            r'(?i).*top.*\d+.*perform.*': ('top_performers', 'get_top_performing_campaigns'),
            r'(?i).*top.*perform.*': ('top_performers', 'get_top_performing_campaigns'),
            r'(?i).*best.*campaign.*': ('top_performers', 'get_top_performing_campaigns'),
            r'(?i).*highest.*campaign.*': ('top_performers', 'get_top_performing_campaigns'),
            r'(?i).*campaign.*perform.*': ('campaign_performance', 'get_campaign_performance'),
            
            # Reports queries
            r'(?i).*show.*reports?.*': ('reports_overview', 'get_reports_overview'),
            r'(?i).*list.*reports?.*': ('all_reports', 'get_all_reports'),
            r'(?i).*campaigns? report.*': ('reports_overview', 'get_reports_overview'),
            r'(?i).*give.*report.*': ('reports_overview', 'get_reports_overview'),
            r'(?i).*my reports?.*': ('all_reports', 'get_all_reports'),
            r'(?i).*all reports?.*': ('all_reports', 'get_all_reports'),
            r'(?i).*reports? data.*': ('all_reports', 'get_all_reports'),
            
            # Status-based queries
            r'(?i).*campaigns? by status.*': ('campaigns_by_status', 'get_campaigns_by_status'),
            r'(?i).*campaign status.*': ('campaigns_by_status', 'get_campaigns_by_status'),
            r'(?i).*active campaigns?.*': ('campaigns_by_status', 'get_campaigns_by_status'),
            
            # Type-based queries
            r'(?i).*reports? by type.*': ('reports_by_type', 'get_reports_by_type'),
            r'(?i).*report types?.*': ('reports_by_type', 'get_reports_by_type'),
            
            # Recent activity
            r'(?i).*recent.*activity.*': ('recent_activity', 'get_recent_activity'),
            r'(?i).*latest.*activity.*': ('recent_activity', 'get_recent_activity'),
            r'(?i).*what.*happening.*': ('recent_activity', 'get_recent_activity'),
            
            # Trends
            r'(?i).*trends?.*': ('monthly_trends', 'get_monthly_trends'),
            r'(?i).*monthly.*': ('monthly_trends', 'get_monthly_trends'),
            r'(?i).*performance.*trend.*': ('monthly_trends', 'get_monthly_trends'),
            
            # Search queries
            r'(?i).*search.*campaign.*': ('search_campaigns', 'search_campaigns'),
            r'(?i).*find.*campaign.*': ('search_campaigns', 'search_campaigns'),
            r'(?i).*campaign.*named.*': ('search_campaigns', 'search_campaigns')
        }
    
    def parse_query(self, user_input: str) -> Tuple[str, str, Optional[Dict]]:
        """
        Parse natural language query and return query type, function name, and parameters
        
        Args:
            user_input: Natural language query from user
            
        Returns:
            Tuple of (query_type, function_name, parameters)
        """
        user_input = user_input.strip()
        
        # Check for patterns
        for pattern, (query_type, function_name) in self.query_patterns.items():
            if re.match(pattern, user_input):
                parameters = self._extract_parameters(user_input, query_type)
                return query_type, function_name, parameters
        
        # Default fallback
        return 'all_campaigns', 'get_all_campaigns', None
    
    def _extract_parameters(self, user_input: str, query_type: str) -> Optional[Dict]:
        """Extract parameters from user input based on query type"""
        parameters = {}
        
        # Extract numbers for limits/counts
        numbers = re.findall(r'\b(\d+)\b', user_input)
        
        if query_type == 'top_performers' and numbers:
            parameters['limit'] = int(numbers[0])
        elif query_type == 'recent_activity' and numbers:
            parameters['days'] = int(numbers[0])
        elif query_type == 'search_campaigns':
            # Extract search term (words after "named", "called", or quoted text)
            search_patterns = [
                r'named\s+["\']?([^"\']+)["\']?',
                r'called\s+["\']?([^"\']+)["\']?',
                r'["\']([^"\']+)["\']'
            ]
            for pattern in search_patterns:
                match = re.search(pattern, user_input, re.IGNORECASE)
                if match:
                    parameters['search_term'] = match.group(1).strip()
                    break
        
        return parameters if parameters else None

class QueryExecutor:
    """Executes parsed queries against the database"""
    
    def __init__(self):
        self.db_queries = DatabricksQueries()
    
    def execute_query(self, query_type: str, function_name: str, parameters: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Execute the mapped query function
        
        Args:
            query_type: Type of query to execute
            function_name: Name of the function to call
            parameters: Optional parameters for the query
            
        Returns:
            Dictionary with query results and metadata
        """
        try:
            # Get the function from DatabricksQueries
            query_function = getattr(self.db_queries, function_name)
            
            # Execute query with or without parameters
            if parameters:
                # Handle different parameter types
                if query_type == 'top_performers':
                    result = query_function(parameters.get('limit', 10))
                elif query_type == 'recent_activity':
                    result = query_function(parameters.get('days', 30))
                elif query_type == 'search_campaigns':
                    result = query_function(parameters.get('search_term', ''))
                else:
                    result = query_function()
            else:
                result = query_function()
            
            return {
                'success': True,
                'query_type': query_type,
                'data': result,
                'message': f'Successfully executed {query_type} query'
            }
        except Exception as e:
            return {
                'success': False,
                'query_type': query_type,
                'error': str(e),
                'message': f'Error executing {query_type} query: {str(e)}'
            }

class NaturalLanguageInterface:
    """Main interface class that combines parsing and execution"""
    
    def __init__(self):
        self.parser = NaturalLanguageQueryParser()
        self.executor = QueryExecutor()
        self.consent_required = True
    
    def process_query(self, user_input: str, consent_given: bool = False) -> Dict[str, Any]:
        """
        Process a natural language query from start to finish
        
        Args:
            user_input: Natural language query from user
            consent_given: Whether user has given consent for data access
            
        Returns:
            Dictionary with query results
        """
        # Check consent requirement
        if self.consent_required and not consent_given:
            # Parse the query to get details for consent
            query_type, function_name, parameters = self.parser.parse_query(user_input)
            return {
                'consent_required': True,
                'consent_id': f"nl_{hash(user_input)}",
                'query_type': query_type,
                'function_name': function_name,
                'parameters': parameters,
                'message': 'Please approve data access to execute this query',
                'original_query': user_input
            }
        
        # Parse the query
        query_type, function_name, parameters = self.parser.parse_query(user_input)
        print(f"Parsed query: {query_type} -> {function_name}")
        if parameters:
            print(f"Parameters: {parameters}")
        
        # Execute the query
        result = self.executor.execute_query(query_type, function_name, parameters)
        return result
    
    def format_response(self, result: Dict[str, Any]) -> str:
        """Format the query result for user-friendly display"""
        if not result['success']:
            return f"❌ Error: {result['message']}"
        
        response = f"✅ {result['message']}\n\n"
        
        # Format data based on query type
        data = result['data']
        query_type = result['query_type']
        
        if isinstance(data, list) and data:
            response += f"📊 Results ({len(data)} records):\n"
            response += "-" * 50 + "\n"
            
            # Display first few records
            for i, record in enumerate(data[:5]):  # Show first 5 records
                if isinstance(record, dict):
                    response += f"Record {i+1}:\n"
                    for key, value in record.items():
                        response += f"  {key}: {value}\n"
                    response += "\n"
                else:
                    response += f"  {record}\n"
            
            if len(data) > 5:
                response += f"... and {len(data) - 5} more records\n"
        
        elif isinstance(data, dict):
            response += "📊 Results:\n"
            response += "-" * 50 + "\n"
            for key, value in data.items():
                response += f"{key}: {value}\n"
        else:
            response += f"📊 Result: {data}\n"
        
        return response

# Example usage and testing function
def test_interface():
    """Test the natural language interface with sample queries"""
    interface = NaturalLanguageInterface()
    
    print("Testing Natural Language Interface")
    print("=" * 60)
    
    test_queries = [
        "show my campaigns",
        "show top 10 campaign performers",
        "give me the campaigns report",
        "what's the recent activity",
        "campaigns with budget > 30000"
    ]
    
    for query in test_queries:
        print(f"\n🔍 Query: '{query}'")
        print("-" * 40)
        result = interface.process_query(query, consent_given=True)
        formatted_response = interface.format_response(result)
        print(formatted_response)

if __name__ == "__main__":
    # Interactive mode
    interface = NaturalLanguageInterface()
    
    print("🤖 Databricks Natural Language Query Interface")
    print("=" * 60)
    print("Ask me about your campaigns and reports in natural language!")
    print("Examples:")
    print(" - 'show my campaigns'")
    print(" - 'show top 10 campaign performers'")
    print(" - 'give me the campaigns report'")
    print(" - 'what's the recent activity'")
    print("\nType 'quit' to exit\n")
    
    while True:
        user_query = input("💬 Your query: ").strip()
        
        if user_query.lower() in ['quit', 'exit', 'bye']:
            print("👋 Goodbye!")
            break
        
        if not user_query:
            continue
        
        print()
        result = interface.process_query(user_query, consent_given=True)
        formatted_response = interface.format_response(result)
        print(formatted_response)
        print("-" * 60)