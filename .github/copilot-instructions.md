# HEB Shopping Agent - AI Development Guide

## Architecture Overview

This is a **hybrid AI + browser extension architecture** for automated grocery shopping on HEB.com:

- **Python Agent Backend**: Uses Strands SDK for AI orchestration, product discovery, and decision-making
- **Browser Extension Frontend**: Real browser integration that bypasses bot detection and handles cart operations
- **Communication Bridge**: FastAPI server (`server.py`) connects Python agent with browser extension over HTTP

### Core Design Principle: No Bot Detection

The browser extension performs ALL HEB.com interactions (cart operations, authentication) in real browser context to avoid automation detection. The Python agent handles AI reasoning and product matching.

## Key Components

### Strands SDK Integration (`heb_shopping_agent/agent.py`)

- Uses `@tool` decorator to expose functions to AI agent
- BedrockModel with Nova Pro as default LLM provider
- Tools return structured responses for agent decision-making
- Session state managed through `ShoppingSession` model

### Pydantic Models (`heb_shopping_agent/models.py`)

- **25+ models** for type-safe data validation
- `GroceryPlan` - Complete shopping plan schema with preferences, substitution policies
- `HEBProduct` - Product data from GraphQL/HTML parsing
- `ShoppingSession` - Persistent session state with workflow tracking
- `CartOperation`/`CartResult` - Cart management abstractions

### Multi-Pathway Product Discovery

1. **GraphQL Client** (`graphql_client.py`) - HEB's GraphQL API with persisted queries
2. **Search Discovery** (`search_discovery.py`) - URL-based search with HTML parsing fallback
3. **Cart Manager** (`cart.py`) - Cart operations with retry logic and authentication

### Workflow Orchestration (`workflow.py`)

- `WorkflowStage` enum: initialization → discovery → matching → confirmation → cart → completion
- `WorkflowCheckpoint` for user interaction points
- Parallel processing support for independent operations
- Error recovery and state persistence

## Development Patterns

### Testing Strategy

- **Unit Tests**: Test individual components in isolation (`test_simple_*.py`)
- **Integration Tests**: Test with real HEB API when possible (`test_workflow_with_real_cart.py`)
- **Mock Mode**: Use `USE_TEST_SEARCH_DATA=true` environment variable for development
- **Script Testing**: Direct agent method testing (`test_workflow.py`, `debug_agent.py`)

### Authentication Handling

- Extension extracts cookies and sends to Python server
- `AuthContext` model standardizes authentication across components
- GraphQL client handles header management (`apollographql-client-name`, `amplitude-device-id`)
- Fallback patterns when authentication fails

### Error Patterns

```python
try:
    result = agent.some_operation()
    if not result.get('success'):
        # Handle business logic failure
except Exception as e:
    # Handle system/network failure
```

## Critical Development Commands

```bash
# Install in development mode
pip install -e .

# Start local server for extension communication
python server.py

# Load extension in Chrome for testing
# Use VS Code task: "open-chrome-with-extension"

# Test without browser extension
python test_workflow.py

# Debug agent tools directly
python debug_agent.py
```

## Browser Extension Development

### File Structure

- `manifest.json` - V3 manifest with HEB.com permissions
- `background.js` - Service worker for server communication
- `content.js` - DOM operations on HEB.com pages
- `popup.html/js` - Extension UI

### Communication Pattern

```javascript
// Extension → Python Server
const response = await callServer('/api/search', {query: 'apples'});

// Python Server → Extension
return {"products": [...], "next_action": "confirm_selection"}
```

## Project-Specific Conventions

### Grocery Plan Schema

JSON files in `examples/` follow rigid schema with:

- `fulfillment` - Store/delivery preferences
- `substitutions_policy` - Brand/size/price substitution rules
- `items[]` - Products with `query`, `target_size`, `acceptable_subs`
- `recipes_map` - Meal planning integration

### GraphQL Integration

- Uses persisted queries with SHA256 hashes
- Required headers: `apollographql-client-name`, `apollographql-client-version`
- Operations: `ShopNavigation`, `getSearchSuggestions`, `cartItemV2`

### State Management

- `SessionState` enum: initializing → planning → processing → confirmation → completion
- Session persistence enables pause/resume workflows
- `ProcessedItem` tracks per-item status and retry counts

### Tool Design Pattern

```python
@tool
def search_products_by_query(self, query: str, max_pages: int = 3) -> Dict[str, Any]:
    """Search for products using HEB search API."""
    # Always return Dict[str, Any] for agent consumption
    # Include 'success', 'message', and relevant data keys
```

## Integration Points

### AWS Bedrock Integration

- Default model: `us.amazon.nova-pro-v1:0`
- Profile: `rourich` (configurable)
- Streaming responses for real-time feedback

### HEB.com API Patterns

- GraphQL endpoint: `https://www.heb.com/graphql`
- Search URLs: `/search?q={query}`
- Product pages: `/product-detail/{productId}`
- Cart operations require full session context

### File Processing

- Markdown → JSON conversion via `examples/parse_markdown_list.py`
- CSV exports for shopping lists and price summaries
- Session state serialization for persistence

## Common Pitfalls

1. **Bot Detection**: Never use requests/selenium directly against HEB.com - always use browser extension
2. **Authentication**: Don't try to extract cookies in Python - let extension handle auth
3. **GraphQL Queries**: Use persisted query hashes, not raw GraphQL strings
4. **State Consistency**: Always update `ShoppingSession` state when workflow progresses
5. **Error Recovery**: Handle both API failures and business logic failures differently

This architecture enables robust, semi-autonomous grocery shopping while maintaining user control and avoiding platform restrictions.
