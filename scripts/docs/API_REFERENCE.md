# HEB Shopping Agent API Reference

## Overview

The HEB Shopping Agent provides a comprehensive API for automated grocery shopping on HEB.com using a hybrid Python agent + browser extension architecture. The Python agent handles AI orchestration and product discovery using the Strands SDK, while the browser extension manages authentication, user confirmations, and cart operations in a real browser context to avoid bot detection.

## Architecture Overview

The HEB Shopping Agent uses a hybrid architecture:

- **Python Agent**: Handles AI orchestration, product discovery, and decision-making
- **Browser Extension**: Manages authentication, user confirmations, and cart operations
- **Communication Bridge**: HTTP API or WebSocket connection between agent and extension

## Core Components

### HEBShoppingAgent

The main agent class that orchestrates the entire shopping workflow.

```python
from heb_shopping_agent import HEBShoppingAgent
from strands.models import BedrockModel

# Initialize with Bedrock model
model = BedrockModel(
    model_id="us.amazon.nova-pro-v1:0",
    temperature=0.3,
    streaming=True
)
agent = HEBShoppingAgent(model_provider=model)
```

#### Methods

##### `execute_shopping_plan(plan_path: str, extension_port: Optional[int] = 8080) -> Dict[str, Any]`

Execute a complete shopping workflow for a grocery plan using browser extension integration.

**Parameters:**

- `plan_path`: Path to grocery plan JSON file
- `extension_port`: Port for communication with browser extension (default: 8080)

**Returns:** Dictionary containing session results and artifacts

**Example:**

```python
# Browser extension handles authentication automatically
result = agent.execute_shopping_plan(
    plan_path="examples/grocery.json",
    extension_port=8080
)
```

### Agent Tools

The agent exposes functionality through @tool decorators for use with Strands SDK:

#### `load_grocery_plan(plan_path: str) -> Dict[str, Any]`

Load and validate grocery plan from JSON file.

#### `initialize_session(plan_path: str) -> Dict[str, Any]`

Initialize a new shopping session with the loaded grocery plan.

#### `set_auth_context(cookies_string: str, device_id: Optional[str] = None) -> Dict[str, Any]`

Set authentication context for HEB API operations.

#### `search_products_by_query(query: str, max_pages: int = 3) -> Dict[str, Any]`

Search for products using URL-based search with HTML parsing.

#### `add_item_to_cart(product_id: str, sku_id: str, quantity: int = 1, product_name: Optional[str] = None) -> Dict[str, Any]`

Add item to HEB cart with comprehensive error handling.

#### `generate_shopping_report() -> Dict[str, Any]`

Generate comprehensive shopping report with all artifacts.

## GraphQL Client

### HEBGraphQLClient

GraphQL client for HEB API operations with authentication and session management.

```python
from heb_shopping_agent import create_authenticated_client

client = create_authenticated_client(cookies_string, device_id)
```

#### Methods

##### `execute_query(query: GraphQLQuery, timeout: int = 30) -> GraphQLResponse`

Execute a GraphQL query against HEB's API.

##### `get_shop_navigation() -> GraphQLResponse`

Get shop navigation data including category hierarchy.

##### `add_to_cart(product_id: str, sku_id: str, quantity: int = 1, user_is_logged_in: bool = True) -> GraphQLResponse`

Add item to cart using GraphQL mutation.

##### `get_cart_estimated(user_is_logged_in: bool = True) -> GraphQLResponse`

Get estimated cart information.

## Search Discovery

### HEBSearchDiscovery

Search-based product discovery using HEB's search URLs and HTML parsing.

```python
from heb_shopping_agent import create_search_discovery

search = create_search_discovery()
```

#### Methods

##### `search_products(query: str, max_pages: int = 3, filters: Optional[Dict[str, str]] = None) -> ProductDiscoveryResult`

Search for products using URL-based search with HTML parsing.

**Parameters:**

- `query`: Search query string
- `max_pages`: Maximum number of pages to search
- `filters`: Optional search filters

**Returns:** ProductDiscoveryResult with discovered products

##### `search_with_category_filter(query: str, category: str) -> ProductDiscoveryResult`

Search for products with category filtering.

##### `get_product_suggestions(partial_query: str) -> List[str]`

Get product search suggestions for partial queries.

## Cart Management

### CartManager

Manages HEB cart operations with error handling and retry logic.

```python
from heb_shopping_agent import create_cart_manager

cart = create_cart_manager(graphql_client)
```

#### Methods

##### `add_to_cart(product_id: str, sku_id: str, quantity: int = 1, product_name: Optional[str] = None) -> CartResult`

Add item to HEB cart with comprehensive error handling.

##### `update_cart_item(product_id: str, sku_id: str, quantity: int) -> CartResult`

Update quantity of existing cart item.

##### `remove_from_cart(product_id: str, sku_id: str) -> CartResult`

Remove item from cart.

##### `get_cart_summary(force_refresh: bool = False) -> Optional[CartSummary]`

Get current cart summary with caching.

##### `validate_cart_operation(product: HEBProduct, sku: ProductSKU, quantity: int) -> Dict[str, Any]`

Validate cart operation before execution.

## Data Models

### Core Models

#### GroceryPlan

Complete grocery shopping plan with metadata.

```python
from heb_shopping_agent import GroceryPlan

plan = GroceryPlan(
    plan_version="1.0",
    merchant="HEB",
    fulfillment=FulfillmentConfig(...),
    preferences=ShoppingPreferences(...),
    substitutions_policy=SubstitutionPolicy(...),
    items=[GroceryItem(...)],
    recipes_map={...},
    post_processing=PostProcessingConfig(...)
)
```

#### GroceryItem

Individual grocery item specification.

```python
from heb_shopping_agent import GroceryItem

item = GroceryItem(
    category="produce",
    name="Organic Bananas",
    query="organic bananas",
    target_size="bunch",
    quantity=1,
    notes="Prefer yellow, not too ripe",
    acceptable_subs=["regular bananas"],
    optional=False,
    require_confirm=False,
    in_store_preference=False
)
```

#### HEBProduct

Complete HEB product information from API responses.

```python
from heb_shopping_agent import HEBProduct

# Typically created from API responses
product = HEBProduct(
    id="1234567",
    store_id=477,
    display_name="H-E-B Organic Bananas",
    brand=ProductBrand(name="H-E-B", is_own_brand=True),
    skus=[ProductSKU(...)],
    inventory=Inventory(inventory_state="IN_STOCK"),
    # ... other fields
)
```

### Session Management

#### ShoppingSession

Complete shopping session with state management.

```python
from heb_shopping_agent import ShoppingSession, SessionState

session = ShoppingSession(
    session_id="uuid-string",
    plan=grocery_plan,
    state=SessionState(
        current_item_index=0,
        processed_items=[],
        auth_context=AuthContext(...)
    )
)
```

#### ProcessedItem

Processed grocery item with results.

```python
from heb_shopping_agent import ProcessedItem, ItemStatus

processed = ProcessedItem(
    item=grocery_item,
    status=ItemStatus.ADDED_TO_CART,
    matching_result=MatchingResult(...),
    cart_result=CartResult(...)
)
```

### Cart Operations

#### CartResult

Result of cart operation.

```python
from heb_shopping_agent import CartResult

result = CartResult(
    success=True,
    cart_item_id="cart123",
    cart_summary={"total": 25.99},
    error=None,
    timestamp=datetime.now()
)
```

#### CartOperation

Cart operation specification.

```python
from heb_shopping_agent import CartOperation, CartOperationType

operation = CartOperation(
    type=CartOperationType.ADD,
    product_id="1234567",
    sku_id="sku123",
    quantity=2,
    user_is_logged_in=True
)
```

## Authentication

### AuthContext

Authentication context for HEB API operations.

```python
from heb_shopping_agent import AuthContext

auth = AuthContext(
    device_id="h-a4918af9-e190-4139-b294-5c6f007f76bb",
    client_version="3fcd8471541656bcf4c8a7ff278038538927acf8",
    cookies={
        "HEB_AMP_DEVICE_ID": "h-a4918af9-e190-4139-b294-5c6f007f76bb",
        "sst": "hs:sst:...",
        "JSESSIONID": "..."
    },
    headers={
        "amplitude-device-id": "h-a4918af9-e190-4139-b294-5c6f007f76bb",
        # ... other headers
    }
)
```

### Cookie Extraction

Extract authentication cookies from browser:

1. Log into HEB.com in your browser
2. Open Developer Tools (F12)
3. Go to Application/Storage → Cookies → https://www.heb.com
4. Copy the cookie values or use `document.cookie` in console

Required cookies:

- `HEB_AMP_DEVICE_ID`: Amplitude device identifier
- `sst`: Session state token
- `JSESSIONID`: Java session identifier

## Error Handling

### GraphQLResponse

GraphQL response wrapper with error handling.

```python
from heb_shopping_agent.graphql_client import GraphQLResponse

response = GraphQLResponse(
    success=True,
    data={"navigation": {...}},
    errors=None,
    status_code=200,
    raw_response="..."
)
```

### Common Error Patterns

#### Authentication Errors

```python
if not response.success and response.status_code == 401:
    print("Authentication expired. Please refresh your session.")
```

#### Rate Limiting

```python
if not response.success and response.status_code == 429:
    print("Rate limited. Please wait before retrying.")
```

#### Cart Operation Errors

```python
result = cart.add_to_cart(product_id, sku_id, quantity)
if not result.success:
    if "out of stock" in result.error.lower():
        print("Product is out of stock")
    elif "authentication" in result.error.lower():
        print("Session expired")
    else:
        print(f"Cart error: {result.error}")
```

## Browser Extension Integration

### Extension Communication

The Python agent communicates with the browser extension through a local HTTP API:

```python
import requests

# Send grocery plan to extension
response = requests.post('http://localhost:8080/api/shopping-plan', 
                        json={'plan_path': 'examples/grocery.json'})

# Get confirmation from user through extension
confirmation = requests.get('http://localhost:8080/api/confirmation/item-123')

# Execute cart operation through extension
cart_result = requests.post('http://localhost:8080/api/cart/add', 
                           json={'product_id': '123', 'sku_id': '456', 'quantity': 1})
```

### Extension API Endpoints

#### `POST /api/shopping-plan`
Start a new shopping session with a grocery plan.

#### `GET /api/confirmation/{item_id}`
Get user confirmation for a specific item requiring approval.

#### `POST /api/cart/add`
Add item to cart through browser extension.

#### `GET /api/session/status`
Get current shopping session status and progress.

### Extension Events

The extension emits events that the Python agent can listen for:

```python
import asyncio
import websockets

async def listen_for_extension_events():
    uri = "ws://localhost:8080/ws"
    async with websockets.connect(uri) as websocket:
        async for message in websocket:
            event = json.loads(message)
            if event['type'] == 'confirmation_response':
                handle_confirmation(event['data'])
            elif event['type'] == 'cart_operation_complete':
                handle_cart_result(event['data'])
```

## Utility Functions

### Product Utilities

#### `extract_best_sku_for_cart(product: HEBProduct, preferred_context: str = "CURBSIDE") -> Optional[ProductSKU]`

Extract the best SKU from a product for cart operations.

#### `calculate_cart_item_price(sku: ProductSKU, quantity: int = 1, preferred_context: str = "CURBSIDE") -> Optional[float]`

Calculate total price for cart item.

### Client Creation

#### `create_authenticated_client(cookies_string: str, device_id: Optional[str] = None) -> HEBGraphQLClient`

Create authenticated GraphQL client from cookie string.

#### `create_unauthenticated_client() -> HEBGraphQLClient`

Create unauthenticated GraphQL client for basic operations.

#### `create_search_discovery(auth_context: Optional[AuthContext] = None) -> HEBSearchDiscovery`

Create HEB search discovery client.

#### `create_cart_manager(graphql_client: HEBGraphQLClient) -> CartManager`

Create cart manager with GraphQL client.

## Configuration

### Environment Variables

```bash
# Optional: Configure AWS credentials for Bedrock
export AWS_ACCESS_KEY_ID=your_access_key
export AWS_SECRET_ACCESS_KEY=your_secret_key
export AWS_DEFAULT_REGION=us-east-1

# Optional: Configure OpenAI as alternative LLM provider
export OPENAI_API_KEY=your_openai_key
```

### Model Configuration

```python
# AWS Bedrock (default)
from strands.models import BedrockModel
model = BedrockModel(
    model_id="us.amazon.nova-pro-v1:0",
    temperature=0.3,
    streaming=True
)

# OpenAI (alternative)
from strands.models import OpenAIModel
model = OpenAIModel(
    model="gpt-4",
    temperature=0.3
)
```

## Examples

See `examples/usage_examples.py` for comprehensive usage examples covering:

1. Basic agent usage with Strands SDK
2. Individual component usage
3. Search and discovery
4. Cart management
5. Grocery plan processing
6. Error handling and recovery
7. Agent tools usage

## Best Practices

### Authentication

- Always use fresh cookies from an active HEB session
- Handle authentication errors gracefully
- Implement session refresh logic for long-running processes

### Error Handling

- Use try-catch blocks around all API calls
- Implement retry logic for transient errors
- Log errors for debugging and monitoring

### Performance

- Cache search results when appropriate
- Use batch operations for multiple cart items
- Implement rate limiting to avoid API throttling

### Security

- Never log or store authentication cookies
- Use environment variables for sensitive configuration
- Validate all input data using Pydantic models

## Troubleshooting

### Common Issues

#### "Strands SDK not available"

```bash
pip install strands-sdk
```

#### "Authentication expired"

- Extract fresh cookies from browser
- Ensure all required cookies are included
- Check cookie format and encoding

#### "Product not found"

- Verify product search queries
- Check product availability and inventory
- Use alternative search terms or fallback products

#### "Cart operation failed"

- Validate product ID and SKU ID
- Check product availability
- Ensure authentication is valid
- Implement retry logic for transient failures
