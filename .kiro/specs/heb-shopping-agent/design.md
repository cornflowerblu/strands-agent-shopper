# Design Document

## Overview

The HEB Shopping Agent is a semi-autonomous system built on the Strands SDK that processes comprehensive grocery plans and executes shopping workflows through HEB's GraphQL API and web scraping capabilities. The system handles complex decision-making around product matching, substitutions, pricing, and user confirmations while maintaining state throughout multi-step shopping sessions.

The agent operates in a hybrid mode, combining automated product discovery and matching with strategic human checkpoints for high-value decisions. It supports multiple discovery pathways (GraphQL navigation, URL-based search, HTML parsing) to ensure robust product finding even when primary APIs are restricted.

## Architecture

### High-Level Components

```mermaid
graph TB
    A[Grocery Plan Input] --> B[Plan Parser & Validator]
    B --> C[Strands Agent Orchestrator]
    C --> D[Product Discovery Engine]
    C --> E[Matching & Substitution Engine]
    C --> F[Confirmation Manager]
    C --> G[Cart Manager]
    
    D --> H[GraphQL Client]
    D --> I[HTML Parser]
    D --> J[Search Engine]
    
    H --> K[HEB GraphQL API]
    I --> L[HEB Web Pages]
    J --> L
    
    E --> M[Product Evaluator]
    E --> N[Price Analyzer]
    
    F --> O[User Interface]
    G --> K
    
    C --> P[Session State Manager]
    C --> Q[Artifact Generator]
```

### Core Architecture Principles

1. **Agent-Driven Workflow**: Strands SDK manages the overall shopping workflow with autonomous decision-making and strategic human checkpoints
2. **Multi-Path Discovery**: Multiple product discovery methods ensure resilience against API limitations
3. **Intelligent Matching**: Context-aware product matching considers preferences, substitutions, and constraints
4. **State Persistence**: Comprehensive session state management enables pause/resume and error recovery
5. **Artifact Generation**: Rich output artifacts support human review and shopping completion

## Components and Interfaces

### 1. Plan Parser & Validator

**Purpose**: Parse and validate grocery plan JSON, convert markdown to JSON when needed

**Key Interfaces**:
```python
from dataclasses import dataclass
from typing import List, Optional, Dict, Any
from pydantic import BaseModel

class GroceryPlan(BaseModel):
    plan_version: str
    merchant: str
    fulfillment: Dict[str, Any]
    preferences: Dict[str, Any]
    substitutions_policy: Dict[str, Any]
    items: List['GroceryItem']
    recipes_map: Optional[Dict[str, Any]] = None
    post_processing: Dict[str, Any]

class GroceryItem(BaseModel):
    category: str
    name: str
    query: str
    target_size: str
    quantity: int
    notes: Optional[str] = None
    acceptable_subs: Optional[List[str]] = None
    optional: Optional[bool] = False
    require_confirm: Optional[bool] = False
```

**Responsibilities**:
- Validate JSON schema compliance
- Convert markdown lists to structured JSON using existing Python scripts
- Extract and normalize item specifications
- Validate recipe mappings and dependencies

### 2. Strands Agent Orchestrator

**Purpose**: Main agent controller using Strands SDK for workflow management

**Key Interfaces**:
```python
from strands import Agent, tool
from dataclasses import dataclass
from typing import List, Dict, Any, Optional

@dataclass
class ShoppingSession:
    session_id: str
    plan: GroceryPlan
    state: 'SessionState'
    progress: Dict[str, Any]
    pending_confirmations: List['ConfirmationRequest']

@dataclass
class SessionState:
    current_item: int
    completed_items: List[Dict[str, Any]]
    failed_items: List[Dict[str, Any]]
    cart_items: List[Dict[str, Any]]
    auth_context: Dict[str, str]

# Strands Agent Implementation
class HEBShoppingAgent:
    def __init__(self, model_provider=None):
        self.agent = Agent(
            tools=[
                self.parse_grocery_plan,
                self.discover_products,
                self.match_products,
                self.add_to_cart,
                self.generate_artifacts
            ],
            model=model_provider
        )
        self.session: Optional[ShoppingSession] = None
```

**Responsibilities**:
- Orchestrate multi-step shopping workflow
- Manage session state and persistence
- Handle error recovery and retry logic
- Coordinate between discovery, matching, and cart operations
- Implement human checkpoint workflows

### 3. Product Discovery Engine

**Purpose**: Multi-pathway product discovery using GraphQL, search, and HTML parsing

**Key Interfaces**:
```python
from strands import tool
import requests
from bs4 import BeautifulSoup
import json

@dataclass
class ProductDiscoveryResult:
    products: List['HEBProduct']
    source: str  # 'graphql' | 'search' | 'html'
    confidence: float
    search_query: str

@dataclass
class HEBProduct:
    id: str
    store_id: int
    display_name: str
    full_display_name: str
    brand: Dict[str, Any]
    skus: List[Dict[str, Any]]
    product_page_url: str
    product_image_urls: List[Dict[str, str]]
    inventory: Dict[str, Any]
    context_prices: List[Dict[str, Any]]

@tool
def discover_products_graphql(query: str, category: str = None) -> ProductDiscoveryResult:
    """Discover products using HEB's GraphQL API with ShopNavigation and category exploration."""
    # Implementation using GraphQL queries from examples
    pass

@tool
def discover_products_search(query: str) -> ProductDiscoveryResult:
    """Discover products using HEB's search URL and HTML parsing."""
    # Implementation using search URLs and HTML parsing
    pass
```

**Discovery Pathways**:

1. **GraphQL Navigation**:
   - Use ShopNavigation query to explore category hierarchy
   - Navigate to relevant categories based on item category
   - Extract product arrays from GraphQL responses

2. **URL-Based Search**:
   - Construct search URLs using item query strings
   - Parse HTML responses to extract embedded JSON product arrays
   - Handle pagination and result filtering

3. **HTML Category Parsing**:
   - Navigate to category pages via URLs
   - Parse HTML blocks to extract product links and basic info
   - Follow product page links for detailed information

### 4. Matching & Substitution Engine

**Purpose**: Intelligent product matching against grocery plan specifications

**Key Interfaces**:
```python
@dataclass
class MatchingResult:
    item: GroceryItem
    matches: List['ProductMatch']
    recommended_match: Optional['ProductMatch'] = None
    substitution_required: bool = False
    confirmation_required: bool = False

@dataclass
class ProductMatch:
    product: HEBProduct
    sku: Dict[str, Any]
    match_score: float
    match_reasons: List[str]
    price_context: Dict[str, Any]
    substitution_type: Optional[str] = None  # 'brand' | 'size' | 'none'
    price_delta: Optional[float] = None

@tool
def match_products(item: GroceryItem, discovered_products: List[HEBProduct], 
                  preferences: Dict[str, Any]) -> MatchingResult:
    """Match discovered products against grocery item specifications with substitution logic."""
    # Implementation of intelligent matching algorithm
    pass

@tool
def evaluate_substitutions(item: GroceryItem, matches: List[ProductMatch], 
                         substitution_policy: Dict[str, Any]) -> MatchingResult:
    """Evaluate substitution options and determine confirmation requirements."""
    # Implementation of substitution evaluation logic
    pass
```

**Matching Logic**:
- **Exact Matching**: Direct name and size matching
- **Brand Substitution**: Apply store brand preferences and allowed brand substitutions
- **Size Variation**: Handle size substitutions within configured percentage limits
- **Price Analysis**: Calculate price deltas and flag items exceeding thresholds
- **Availability Check**: Verify inventory status and fulfillment compatibility

### 5. Confirmation Manager

**Purpose**: Handle user confirmation workflows for high-value decisions

**Key Interfaces**:
```python
@dataclass
class ConfirmationRequest:
    type: str  # 'substitution' | 'price_delta' | 'always_ask' | 'high_value'
    item: GroceryItem
    proposed_match: ProductMatch
    reason: str
    alternatives: Optional[List[ProductMatch]] = None

@dataclass
class ConfirmationResponse:
    approved: bool
    selected_match: Optional[ProductMatch] = None
    skip_item: Optional[bool] = False
    notes: Optional[str] = None

@tool
def request_user_confirmation(confirmation_request: ConfirmationRequest) -> ConfirmationResponse:
    """Present confirmation request to user and collect response."""
    # Implementation using Strands agent interaction patterns
    # This would integrate with the user interface for confirmations
    pass

@tool
def check_confirmation_requirements(item: GroceryItem, match: ProductMatch, 
                                  substitution_policy: Dict[str, Any]) -> bool:
    """Determine if a product match requires user confirmation."""
    # Implementation of confirmation logic based on policies
    pass
```

**Confirmation Triggers**:
- Items marked with `require_confirm: true`
- Price deltas exceeding configured threshold
- Brand or size substitutions requiring approval
- Items listed in `always_ask_for` policy
- High-value items (steaks, seafood, etc.)

### 6. Cart Manager

**Purpose**: Handle cart operations using HEB's GraphQL API

**Key Interfaces**:
```python
@dataclass
class CartOperation:
    type: str  # 'add' | 'update' | 'remove'
    product_id: str
    sku_id: str
    quantity: int
    user_is_logged_in: bool

@dataclass
class CartResult:
    success: bool
    cart_item_id: Optional[str] = None
    error: Optional[str] = None
    cart_summary: Optional[Dict[str, Any]] = None

@tool
def add_to_cart(product_id: str, sku_id: str, quantity: int, 
               auth_context: Dict[str, str]) -> CartResult:
    """Add item to HEB cart using GraphQL cartItemV2 mutation."""
    headers = {
        "accept": "*/*",
        "accept-language": "en-US,en;q=0.9",
        "amplitude-device-id": auth_context.get("device_id"),
        "apollographql-client-name": "WebPlatform-Solar (Production)",
        "apollographql-client-version": auth_context.get("client_version"),
        "content-type": "application/json",
        # Additional headers from examples
    }
    
    payload = {
        "operationName": "cartItemV2",
        "variables": {
            "userIsLoggedIn": True,
            "productId": product_id,
            "skuId": sku_id,
            "quantity": quantity
        },
        "extensions": {
            "persistedQuery": {
                "version": 1,
                "sha256Hash": "04d3d47d318eb4ea06de18b3cbc0583b6ef2ffa06ff906dfde33a8cf6bc8ad7b"
            }
        }
    }
    # Implementation using requests library
    pass
```

**Cart Operations**:
- Use `cartItemV2` GraphQL mutation for adding items
- Include proper authentication headers and cookies
- Handle cart state synchronization
- Manage quantity updates and removals

### 7. Authentication Context

**Purpose**: Manage HEB authentication and session cookies

**Key Components**:
- Cookie management for session persistence
- JWT token handling for API authentication
- Device ID and amplitude tracking
- Session validation and renewal

**Required Headers**:
```typescript
interface HEBHeaders {
  'amplitude-device-id': string;
  'apollographql-client-name': 'WebPlatform-Solar (Production)';
  'apollographql-client-version': string;
  'content-type': 'application/json';
  // Standard browser headers for stealth
}
```

## Data Models

### Core Data Structures

```python
# Grocery Plan Schema (from examples/grocery.json)
from pydantic import BaseModel
from typing import List, Optional, Dict, Any, Literal

class FulfillmentConfig(BaseModel):
    type: Literal['curbside_or_delivery', 'pickup', 'delivery']
    store_selection: Literal['ask_user_first', 'auto', 'fixed']
    zip_fallback: str

class ShoppingPreferences(BaseModel):
    prefer_store_brands: bool
    budget_mode: Literal['good_value_not_ultra_premium', 'premium', 'budget']
    require_human_approval_before_checkout: bool
    units: Literal['US', 'metric']
    notes: List[str]

class SubstitutionPolicy(BaseModel):
    allow_brand_subs: bool
    allow_size_subs_within_percent: int
    must_confirm_alcohol_or_age_restricted: bool
    must_confirm_price_delta_percent: int
    always_ask_for: List[str]

# HEB API Response Models (from examples/HEB-JSON.md)
class DisplayPrice(BaseModel):
    unit: str
    formatted_amount: str
    amount: float

class ItemPrice(BaseModel):
    context: Literal['ONLINE', 'CURBSIDE']
    is_on_sale: bool
    price_type: Literal['EACH', 'WEIGHT']
    list_price: DisplayPrice
    sale_price: DisplayPrice
    unit_list_price: DisplayPrice
    unit_sale_price: DisplayPrice

class ProductSKU(BaseModel):
    id: str
    context_prices: List[ItemPrice]
    product_availability: List[str]
    customer_friendly_size: str

# Strands Agent Tools Integration
@tool
def load_grocery_plan(json_path: str) -> GroceryPlan:
    """Load and validate grocery plan from JSON file."""
    with open(json_path, 'r') as f:
        data = json.load(f)
    return GroceryPlan(**data)

@tool
def convert_markdown_to_json(md_path: str, json_path: str) -> GroceryPlan:
    """Convert markdown grocery list to structured JSON using existing Python scripts."""
    # Use existing parse_markdown_list.py and md_to_json.py
    from examples.md_to_json import write_grocery_json
    write_grocery_json(md_path, json_path)
    return load_grocery_plan(json_path)
```

### State Management

The system maintains comprehensive state throughout the shopping session:

- **Session Progress**: Current item index, completion status, timing
- **Product Cache**: Discovered products to avoid redundant API calls
- **User Decisions**: Confirmation responses and preferences
- **Cart State**: Items added, quantities, pricing
- **Error Log**: Failed operations, retry attempts, fallback actions

## Error Handling

### Error Categories and Responses

1. **API Errors**:
   - GraphQL query failures → Fallback to URL search
   - Rate limiting → Exponential backoff with jitter
   - Authentication errors → Request credential refresh

2. **Product Matching Errors**:
   - No matches found → Try acceptable substitutions
   - Multiple ambiguous matches → Present options to user
   - Price/availability changes → Re-evaluate and confirm

3. **Cart Errors**:
   - Add to cart failures → Retry with different SKU
   - Inventory changes → Update quantities or substitute
   - Session expiration → Re-authenticate and retry

4. **Network Errors**:
   - Connection timeouts → Retry with exponential backoff
   - DNS failures → Switch to alternative endpoints
   - SSL errors → Validate certificates and retry

### Resilience Patterns

- **Circuit Breaker**: Disable failing API endpoints temporarily
- **Bulkhead**: Isolate failures to prevent cascade effects
- **Timeout**: Set reasonable timeouts for all operations
- **Retry**: Implement smart retry logic with backoff
- **Fallback**: Always provide alternative pathways

## Strands Agent Implementation

### Main Agent Workflow

```python
from strands import Agent, tool
from strands.models import BedrockModel
import json
import requests
from typing import List, Dict, Any

class HEBShoppingAgent:
    def __init__(self):
        # Initialize with Bedrock model (or other provider)
        model = BedrockModel(
            model_id="us.amazon.nova-pro-v1:0",
            temperature=0.3,
            streaming=True
        )
        
        # Create agent with all shopping tools
        self.agent = Agent(
            model=model,
            tools=[
                self.load_grocery_plan,
                self.discover_products,
                self.match_and_evaluate,
                self.request_confirmation,
                self.add_to_cart,
                self.generate_shopping_report
            ]
        )
        
        self.session_state = {}
    
    def execute_shopping_plan(self, plan_path: str, auth_cookies: str) -> Dict[str, Any]:
        """Execute complete shopping workflow for a grocery plan."""
        prompt = f"""
        Execute a complete shopping workflow for the grocery plan at {plan_path}.
        
        Steps to follow:
        1. Load and validate the grocery plan
        2. For each item in the plan:
           - Discover products using multiple pathways (GraphQL, search, HTML)
           - Match products against item specifications
           - Apply substitution policies and preferences
           - Request user confirmation for high-value or substitution items
           - Add approved items to cart
        3. Generate comprehensive shopping report with artifacts
        
        Authentication cookies: {auth_cookies}
        
        Handle errors gracefully and provide fallback options when needed.
        """
        
        return self.agent(prompt)

    @tool
    def load_grocery_plan(self, plan_path: str) -> Dict[str, Any]:
        """Load and validate grocery plan from JSON file."""
        with open(plan_path, 'r') as f:
            plan = json.load(f)
        
        # Validate required fields
        required_fields = ['plan_version', 'merchant', 'items']
        for field in required_fields:
            if field not in plan:
                raise ValueError(f"Missing required field: {field}")
        
        self.session_state['plan'] = plan
        return {"status": "success", "items_count": len(plan['items'])}

    @tool
    def discover_products(self, item_query: str, category: str = None) -> Dict[str, Any]:
        """Discover products using multiple HEB API pathways."""
        results = []
        
        # Try GraphQL first
        try:
            graphql_results = self._discover_via_graphql(item_query, category)
            results.extend(graphql_results)
        except Exception as e:
            print(f"GraphQL discovery failed: {e}")
        
        # Fallback to search URL
        if not results:
            try:
                search_results = self._discover_via_search(item_query)
                results.extend(search_results)
            except Exception as e:
                print(f"Search discovery failed: {e}")
        
        return {
            "products": results,
            "count": len(results),
            "query": item_query
        }

    @tool
    def match_and_evaluate(self, item: Dict[str, Any], products: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Match products against item specifications and evaluate substitutions."""
        plan = self.session_state.get('plan', {})
        preferences = plan.get('preferences', {})
        substitution_policy = plan.get('substitutions_policy', {})
        
        matches = []
        for product in products:
            score = self._calculate_match_score(item, product, preferences)
            if score > 0.3:  # Minimum threshold
                match = {
                    "product": product,
                    "score": score,
                    "substitution_type": self._determine_substitution_type(item, product),
                    "price_delta": self._calculate_price_delta(item, product),
                    "confirmation_required": self._requires_confirmation(item, product, substitution_policy)
                }
                matches.append(match)
        
        # Sort by score and return best matches
        matches.sort(key=lambda x: x['score'], reverse=True)
        
        return {
            "matches": matches[:5],  # Top 5 matches
            "recommended": matches[0] if matches else None,
            "item_name": item['name']
        }

    @tool
    def request_confirmation(self, item: Dict[str, Any], match: Dict[str, Any]) -> Dict[str, Any]:
        """Request user confirmation for items requiring approval."""
        product = match['product']
        
        confirmation_prompt = f"""
        CONFIRMATION REQUIRED for: {item['name']}
        
        Proposed product: {product['displayName']}
        Price: {product.get('price', 'N/A')}
        Substitution type: {match.get('substitution_type', 'none')}
        Reason: {match.get('confirmation_reason', 'Policy requirement')}
        
        Do you approve this selection? (yes/no/skip)
        If no, would you like to see alternatives?
        """
        
        # In a real implementation, this would integrate with a user interface
        # For now, return a placeholder response
        return {
            "approved": True,  # Placeholder - would be actual user response
            "selected_match": match,
            "user_notes": None
        }

    @tool
    def add_to_cart(self, product_id: str, sku_id: str, quantity: int) -> Dict[str, Any]:
        """Add item to HEB cart using GraphQL API."""
        auth_context = self.session_state.get('auth_context', {})
        
        headers = {
            "accept": "*/*",
            "accept-language": "en-US,en;q=0.9",
            "amplitude-device-id": auth_context.get("device_id", ""),
            "apollographql-client-name": "WebPlatform-Solar (Production)",
            "apollographql-client-version": "3fcd8471541656bcf4c8a7ff278038538927acf8",
            "content-type": "application/json",
        }
        
        payload = [{
            "operationName": "cartItemV2",
            "variables": {
                "userIsLoggedIn": True,
                "productId": product_id,
                "skuId": sku_id,
                "quantity": quantity
            },
            "extensions": {
                "persistedQuery": {
                    "version": 1,
                    "sha256Hash": "04d3d47d318eb4ea06de18b3cbc0583b6ef2ffa06ff906dfde33a8cf6bc8ad7b"
                }
            }
        }]
        
        try:
            response = requests.post(
                "https://www.heb.com/graphql",
                headers=headers,
                json=payload,
                cookies=auth_context.get('cookies', {})
            )
            
            if response.status_code == 200:
                return {"success": True, "response": response.json()}
            else:
                return {"success": False, "error": f"HTTP {response.status_code}"}
                
        except Exception as e:
            return {"success": False, "error": str(e)}

    @tool
    def generate_shopping_report(self) -> Dict[str, Any]:
        """Generate comprehensive shopping report with all artifacts."""
        session = self.session_state
        plan = session.get('plan', {})
        
        report = {
            "session_summary": {
                "total_items": len(plan.get('items', [])),
                "completed_items": len(session.get('completed_items', [])),
                "failed_items": len(session.get('failed_items', [])),
                "cart_total": session.get('cart_total', 0)
            },
            "artifacts": {
                "csv_line_items": self._generate_csv_report(),
                "product_links": self._generate_product_links(),
                "price_summary": self._generate_price_summary(),
                "out_of_stock_report": self._generate_stock_report()
            },
            "human_checkpoints": plan.get('post_processing', {}).get('human_checkpoints', [])
        }
        
        return report

    # Helper methods for internal processing
    def _discover_via_graphql(self, query: str, category: str = None) -> List[Dict[str, Any]]:
        """Implement GraphQL product discovery."""
        # Implementation using HEB GraphQL API patterns from examples
        pass
    
    def _discover_via_search(self, query: str) -> List[Dict[str, Any]]:
        """Implement search URL product discovery."""
        # Implementation using search URLs and HTML parsing
        pass
    
    def _calculate_match_score(self, item: Dict[str, Any], product: Dict[str, Any], 
                             preferences: Dict[str, Any]) -> float:
        """Calculate match score between item and product."""
        # Implementation of scoring algorithm
        pass
    
    # Additional helper methods...
```

### Usage Example

```python
# Initialize the shopping agent
agent = HEBShoppingAgent()

# Execute shopping plan with authentication
auth_cookies = "HEB_AMP_DEVICE_ID=...; sst=...; JSESSIONID=..."
result = agent.execute_shopping_plan("examples/grocery.json", auth_cookies)

print("Shopping completed:", result)
```

## Testing Strategy

### Unit Testing

- **Plan Parser**: Validate JSON schema parsing and markdown conversion
- **Product Matching**: Test matching algorithms with various product scenarios
- **Price Analysis**: Verify price delta calculations and threshold logic
- **Authentication**: Mock HEB API responses and test header management

### Integration Testing

- **API Integration**: Test GraphQL queries and mutations against HEB endpoints
- **HTML Parsing**: Validate extraction logic against real HEB pages
- **Cart Operations**: Test full add-to-cart workflows with authentication
- **State Management**: Verify session persistence and recovery

### End-to-End Testing

- **Complete Shopping Flows**: Test full grocery plan processing
- **Error Recovery**: Simulate failures and verify graceful handling
- **User Confirmation Flows**: Test interactive decision-making
- **Multi-Path Discovery**: Verify fallback mechanisms work correctly

### Test Data

- **Sample Grocery Plans**: Various complexity levels and edge cases
- **Mock HEB Responses**: Cached API responses for consistent testing
- **Product Catalogs**: Representative product data for matching tests
- **Error Scenarios**: Simulated failures for resilience testing

## Performance Considerations

### Optimization Strategies

1. **Concurrent Processing**: Process multiple items in parallel where possible
2. **Caching**: Cache product discovery results and category mappings
3. **Batch Operations**: Group similar API calls to reduce overhead
4. **Smart Querying**: Use specific search terms to reduce result sets
5. **Connection Pooling**: Reuse HTTP connections for API calls

### Scalability Factors

- **Rate Limiting**: Respect HEB's API rate limits
- **Memory Management**: Efficient handling of large product catalogs
- **Session Storage**: Optimize state serialization for large shopping lists
- **Network Efficiency**: Minimize redundant API calls and data transfer

### Monitoring and Metrics

- **Success Rates**: Track successful product matches and cart additions
- **Performance Metrics**: API response times, processing duration
- **Error Rates**: Monitor failure patterns and recovery effectiveness
- **User Satisfaction**: Track confirmation rates and manual interventions