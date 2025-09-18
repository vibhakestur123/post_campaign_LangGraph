# Natural Language Interface for Marketing Analytics Platform

## Overview

The Natural Language Interface allows users to query their marketing data using plain English instead of complex SQL queries. Users can ask questions like "show my campaigns" or "top 5 performers" and get instant results from their Databricks data warehouse.

## Features

### 🤖 Natural Language Processing
- **Pattern Matching**: Recognizes common query patterns and maps them to appropriate database functions
- **Parameter Extraction**: Automatically extracts numbers, search terms, and other parameters from queries
- **Fallback Handling**: Gracefully handles unrecognized queries with intelligent defaults

### 📊 Query Types Supported

#### Campaign Queries
- `"show my campaigns"` → Returns campaign overview
- `"list all campaigns"` → Returns campaign overview  
- `"my campaigns"` → Returns campaign overview
- `"all campaigns"` → Returns campaign overview

#### Performance Queries
- `"show top campaign performers"` → Returns top performing campaigns
- `"best campaigns"` → Returns top performing campaigns
- `"highest performing campaigns"` → Returns top performing campaigns
- `"campaign performance"` → Returns campaign performance metrics

#### Report Queries
- `"show reports"` → Returns reports overview
- `"list all reports"` → Returns reports overview
- `"campaigns report"` → Returns reports overview
- `"give me the campaigns report"` → Returns reports overview
- `"my reports"` → Returns reports overview

#### Status Queries
- `"campaigns by status"` → Groups campaigns by status
- `"campaign status"` → Groups campaigns by status
- `"active campaigns"` → Groups campaigns by status

#### Activity Queries
- `"recent activity"` → Shows recent activity (last 30 days)
- `"latest activity"` → Shows recent activity (last 30 days)
- `"what's happening"` → Shows recent activity (last 30 days)

#### Trend Queries
- `"trends"` → Shows monthly trends
- `"monthly trends"` → Shows monthly trends
- `"performance trends"` → Shows monthly trends

#### Search Queries
- `"search campaign"` → Searches campaigns by name/channel
- `"find campaign"` → Searches campaigns by name/channel
- `"campaign named [term]"` → Searches for specific campaign

### 🔧 Parameter Support

The interface automatically extracts parameters from natural language:

- **Limits**: `"show top 5 performers"` → limit=5
- **Time Ranges**: `"recent activity in last 7 days"` → days=7
- **Search Terms**: `"search for campaign named summer sale"` → search_term="summer sale"

## Architecture

### Components

1. **NaturalLanguageQueryParser**: Parses natural language and maps to query types
2. **QueryExecutor**: Executes the mapped queries against Databricks
3. **NaturalLanguageInterface**: Main interface combining parsing and execution

### Integration

The natural language interface integrates seamlessly with the existing Streamlit app:

- **Mode Selection**: Users can choose between Natural Language and API Backend modes
- **Direct Databricks Access**: Bypasses API backend for faster responses
- **Consistent UI**: Same interface and visualization capabilities

## Usage

### 1. Start the Application

```bash
streamlit run streamlit_app.py
```

### 2. Select Natural Language Mode

In the sidebar, select "🤖 Natural Language" mode.

### 3. Ask Questions

Type natural language queries in the chat interface:

```
show my campaigns
top 5 performers
recent activity
campaigns by status
```

### 4. View Results

Results are displayed in the same format as the API backend mode, with:
- Data tables
- Interactive visualizations
- Download options

## Example Queries

### Basic Campaign Queries
```
"show my campaigns"
"list all campaigns"
"my campaigns data"
```

### Performance Analysis
```
"show top 10 campaign performers"
"best performing campaigns"
"highest performing campaigns"
```

### Status Analysis
```
"show campaigns by status"
"active campaigns"
"campaign status breakdown"
```

### Recent Activity
```
"what's the recent activity"
"latest activity"
"recent activity in last 14 days"
```

### Search Functionality
```
"search for campaign named summer"
"find campaign with test"
"search campaign by name"
```

### Trend Analysis
```
"show monthly trends"
"performance trends"
"monthly performance"
```

## Technical Details

### Pattern Matching

The interface uses regex patterns to match natural language queries:

```python
query_patterns = {
    r'(?i).*show.*campaigns?.*': ('campaigns_overview', 'get_campaigns_overview'),
    r'(?i).*top.*campaign.*perform.*': ('top_performers', 'get_top_performing_campaigns'),
    # ... more patterns
}
```

### Parameter Extraction

Parameters are extracted using regex patterns:

```python
# Extract numbers for limits
numbers = re.findall(r'\b(\d+)\b', user_input)

# Extract search terms
search_patterns = [
    r'named\s+["\']?([^"\']+)["\']?',
    r'called\s+["\']?([^"\']+)["\']?',
    r'["\']([^"\']+)["\']'
]
```

### Error Handling

The interface includes comprehensive error handling:

- **Connection Errors**: Graceful handling of Databricks connection issues
- **Query Errors**: Clear error messages for failed queries
- **Fallback Queries**: Intelligent fallbacks for unrecognized patterns

## Testing

Run the test script to verify functionality:

```bash
python test_natural_language.py
```

This will test:
- Query pattern matching
- Parameter extraction
- Function mapping
- Error handling

## Customization

### Adding New Query Patterns

To add new query patterns, modify the `query_patterns` dictionary in `NaturalLanguageQueryParser`:

```python
self.query_patterns = {
    # Existing patterns...
    r'(?i).*your.*new.*pattern.*': ('query_type', 'function_name'),
}
```

### Adding New Functions

1. Add the function to `DatabricksQueries` class
2. Add corresponding pattern in `query_patterns`
3. Update parameter extraction if needed

### Modifying Response Format

Customize the response format in `format_response()` method:

```python
def format_response(self, result: Dict[str, Any]) -> str:
    # Custom formatting logic
    pass
```

## Benefits

### For Users
- **No SQL Knowledge Required**: Query data using natural language
- **Faster Queries**: Direct Databricks access without API overhead
- **Intuitive Interface**: Ask questions the way you think about them
- **Consistent Results**: Same data and visualizations as API mode

### For Developers
- **Easy to Extend**: Simple pattern-based system
- **Maintainable**: Clear separation of concerns
- **Testable**: Comprehensive test coverage
- **Integrated**: Works with existing codebase

## Troubleshooting

### Common Issues

1. **Query Not Recognized**: Check if pattern exists in `query_patterns`
2. **Parameter Not Extracted**: Verify regex patterns in `_extract_parameters`
3. **Function Not Found**: Ensure function exists in `DatabricksQueries`
4. **Connection Errors**: Check Databricks configuration

### Debug Mode

Enable debug output by setting logging level:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## Future Enhancements

- **Machine Learning**: Use ML models for better query understanding
- **Context Awareness**: Remember previous queries for better responses
- **Multi-language Support**: Support for other languages
- **Voice Interface**: Speech-to-text integration
- **Advanced Analytics**: More sophisticated query types

## Support

For issues or questions:
1. Check the test script output
2. Review the pattern matching logic
3. Verify Databricks connection
4. Check function implementations in `example_queries.py`
