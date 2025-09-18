"""
Hybrid Orchestrator for Natural Language Queries
Routes between static pattern matching and dynamic AI agent
"""

from typing import Dict, Any, Optional
from natural_language_interface import NaturalLanguageInterface
from dynamic_agent import DynamicAIAgent
import logging

logger = logging.getLogger(__name__)


class HybridOrchestrator:
    """
    Orchestrates between static pattern matching and dynamic AI agent
    """
    
    def __init__(self):
        self.static_interface = NaturalLanguageInterface()
        self.dynamic_agent = DynamicAIAgent()
        
        # Define which queries should use static vs dynamic
        self.static_patterns = [
            '^show my campaigns$',
            '^list all campaigns$', 
            '^my campaigns$',
            '^all campaigns$',
            '^show top.*performers$',
            '^top.*performers$',
            '^top.*perform$',
            '^best campaigns$',
            '^highest performing campaigns$',
            '^show reports$',
            '^list all reports$',
            '^campaigns report$',
            '^give me the campaigns report$',
            '^my reports$',
            '^campaigns by status$',
            '^campaign status$',
            '^active campaigns$',
            '^recent activity$',
            '^latest activity$',
            '^what.*happening$',
            '^trends$',
            '^monthly trends$',
            '^performance trends$'
        ]
        
        # Complex query indicators that should use dynamic agent
        self.dynamic_indicators = [
            'greater than', 'less than', 'more than', 'above', 'below',
            'between', 'from', 'to', 'since', 'until',
            'where', 'having', 'filter', 'sort', 'order',
            'average', 'sum', 'count', 'max', 'min',
            'group by', 'join', 'with',
            'budget.*[0-9]', 'cost.*[0-9]', 'ctr.*[0-9]',
            'last month', 'this year', 'last week',
            'specific', 'particular', 'certain'
        ]
    
    def process_query(self, user_input: str, consent_given: bool = False) -> Dict[str, Any]:
        """
        Process natural language query using hybrid approach
        
        Args:
            user_input: Natural language query from user
            consent_given: Whether user has given consent for data access
            
        Returns:
            Dictionary with query results
        """
        user_input_lower = user_input.lower().strip()
        
        # Step 1: Check if query matches static patterns
        if self._should_use_static(user_input_lower):
            print("🔄 Using static pattern matching...")
            return self._process_static_query(user_input, consent_given)
        
        # Step 2: Check if query has dynamic indicators
        elif self._should_use_dynamic(user_input_lower):
            print("🤖 Using dynamic AI agent...")
            return self._process_dynamic_query(user_input, consent_given)
        
        # Step 3: Default to static for simple queries, dynamic for complex ones
        else:
            if self._is_simple_query(user_input_lower):
                print("🔄 Using static pattern matching (default for simple queries)...")
                return self._process_static_query(user_input, consent_given)
            else:
                print("🤖 Using dynamic AI agent (default for complex queries)...")
                return self._process_dynamic_query(user_input, consent_given)
    
    def _should_use_static(self, user_input: str) -> bool:
        """Check if query should use static pattern matching"""
        import re
        
        for pattern in self.static_patterns:
            if re.search(pattern, user_input):
                return True
        return False
    
    def _should_use_dynamic(self, user_input: str) -> bool:
        """Check if query should use dynamic AI agent"""
        import re
        
        for indicator in self.dynamic_indicators:
            if re.search(indicator, user_input):
                return True
        return False
    
    def _is_simple_query(self, user_input: str) -> bool:
        """Check if query is simple (short, basic keywords)"""
        # Simple heuristics
        words = user_input.split()
        
        # Very short queries
        if len(words) <= 3:
            return True
        
        # Basic keywords only
        basic_keywords = ['show', 'list', 'get', 'my', 'all', 'campaigns', 'reports', 'data']
        if all(word in basic_keywords for word in words if len(word) > 2):
            return True
        
        return False
    
    def _process_static_query(self, user_input: str, consent_given: bool) -> Dict[str, Any]:
        """Process query using static pattern matching"""
        try:
            result = self.static_interface.process_query(user_input, consent_given)
            
            # Add metadata to indicate static processing
            if result.get('success'):
                result['processing_method'] = 'static'
                result['agent'] = 'static_pattern_matcher'
            
            return result
            
        except Exception as e:
            logger.error(f"Static query processing failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'message': f'Static query processing failed: {str(e)}',
                'processing_method': 'static',
                'agent': 'static_pattern_matcher'
            }
    
    def _process_dynamic_query(self, user_input: str, consent_given: bool) -> Dict[str, Any]:
        """Process query using dynamic AI agent"""
        try:
            if not consent_given:
                return {
                    'success': False,
                    'consent_required': True,
                    'consent_id': f"dynamic_{hash(user_input)}",
                    'message': 'Consent required to execute dynamic AI query. This will access your Databricks data.',
                    'original_query': user_input,
                    'processing_method': 'dynamic',
                    'agent': 'dynamic_ai_agent'
                }
            
            result = self.dynamic_agent.process_dynamic_query(user_input)
            
            # Add metadata to indicate dynamic processing
            if result.get('success'):
                result['processing_method'] = 'dynamic'
                result['agent'] = 'dynamic_ai_agent'
            
            return result
            
        except Exception as e:
            logger.error(f"Dynamic query processing failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'message': f'Dynamic query processing failed: {str(e)}',
                'processing_method': 'dynamic',
                'agent': 'dynamic_ai_agent'
            }
    
    def get_processing_stats(self) -> Dict[str, Any]:
        """Get statistics about processing methods used"""
        # This would be implemented with actual tracking in a real system
        return {
            'static_queries': 0,
            'dynamic_queries': 0,
            'total_queries': 0,
            'success_rate': 0.0
        }


# Test function
def test_hybrid_orchestrator():
    """Test the hybrid orchestrator with various query types"""
    orchestrator = HybridOrchestrator()
    
    test_queries = [
        # Static queries
        "show my campaigns",
        "top 5 performers",
        "recent activity",
        "campaigns by status",
        
        # Dynamic queries
        "Show me campaigns with budget greater than 30000",
        "Find active campaigns that started this year",
        "Which campaigns have the highest CTR?",
        "Show me performance data by channel for campaigns with budget between 20000 and 50000"
    ]
    
    print("🧪 Testing Hybrid Orchestrator")
    print("=" * 60)
    
    for query in test_queries:
        print(f"\n🔍 Query: '{query}'")
        
        # Test without consent first
        result = orchestrator.process_query(query, consent_given=False)
        
        if result.get('consent_required'):
            print(f"   → Consent required: {result['message']}")
            print(f"   → Processing method: {result.get('processing_method', 'unknown')}")
        else:
            print(f"   → Success: {result.get('success', False)}")
            print(f"   → Processing method: {result.get('processing_method', 'unknown')}")
            if result.get('success'):
                print(f"   → Message: {result['message'][:100]}...")
            else:
                print(f"   → Error: {result.get('message', 'Unknown error')}")


if __name__ == "__main__":
    test_hybrid_orchestrator()
