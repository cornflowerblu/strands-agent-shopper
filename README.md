# HEB Shopping Agent

A semi-autonomous shopping agent for HEB.com using **AI agent orchestration with Strands SDK**. This agent processes comprehensive grocery plans and executes intelligent shopping workflows with multi-pathway product discovery and user confirmation checkpoints.

## Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Python Agent │◄──►│ Browser Extension│◄──►│   HEB.com       │
│                 │    │                  │    │                 │
│ • AI Orchestration   │ • Real Browser   │    │ • Real Session  │
│ • Product Discovery  │ • User Interface │    │ • No Bot Detection│
│ • Decision Making│    │ • Cart Operations│    │ • Actual Cart   │
│ • State Management   │ • Confirmations  │    │ • Live Inventory│
└─────────────────┘    └──────────────────┘    └─────────────────┘
        │                       │
        ▼                       ▼
┌─────────────────┐    ┌──────────────────┐
│ Strands SDK     │    │  HEB GraphQL     │
│                 │    │                  │
│ • Tool Integration   │ • Product Search │
│ • Workflow Mgmt │    │ • Cart Operations│
│ • Error Recovery│    │ • Authentication │
│ • Session State │    │ • Session Sync   │
└─────────────────┘    └──────────────────┘
```

### Why Browser Extension Architecture?

- **🚫 No Bot Detection**: Real browser context avoids automation detection
- **🔐 Seamless Authentication**: Uses existing browser session, no cookie extraction needed
- **👤 User Control**: Human oversight for all cart operations through familiar browser UI
- **🔄 Real-time Sync**: Cart operations happen in real browser with immediate feedback
- **🛡️ Security**: No need to handle or store authentication credentials

## Features

- **🤖 AI Agent Backend**: Python-based intelligent product discovery, matching, and decision making using Strands SDK
- **🌐 Browser Extension Frontend**: Real browser integration that bypasses bot detection and provides seamless UX
- **📋 Comprehensive Grocery Plans**: Rich JSON schema with preferences, substitution policies, and recipe mappings
- **🔍 Multi-Pathway Discovery**: GraphQL API, URL-based search, and HTML parsing for robust product finding
- **🎯 Intelligent Matching**: Context-aware product matching with brand preferences and substitution logic
- **✅ User Confirmations**: Strategic checkpoints for high-value decisions through browser extension UI
- **🛒 Real Browser Cart Operations**: Cart management through actual browser session, no authentication needed
- **🏪 In-Store Shopping Support**: Hybrid approach supporting both online cart and in-store shopping lists
- **📊 Session State Management**: Persistent session tracking with progress monitoring
- **📄 Rich Artifacts**: CSV exports, product links, price summaries, and comprehensive shopping reports

## Installation

### Development Installation
```bash
# Clone the repository
git clone <repository-url>
cd heb-shopping-agent

# Install in development mode
pip install -e .

# Install with development dependencies
pip install -e ".[dev]"
```

### Production Installation
```bash
pip install heb-shopping-agent
```

## Requirements

### Core Dependencies
- **Python 3.8+**: Primary programming language
- **Strands SDK**: AI agent orchestration framework
- **Pydantic 2.0+**: Data validation and serialization
- **Requests**: HTTP client for API interactions
- **BeautifulSoup4 + lxml**: HTML parsing for search discovery

### Browser Extension Requirements
- **Chrome or Firefox**: Modern browser with extension support
- **HEB.com Account**: Valid HEB account (login handled by browser)
- **Browser Extension**: HEB Shopping Agent extension installed

### LLM Provider (Default: AWS Bedrock)
- **AWS Bedrock Access**: For Nova Pro model
- **Alternative**: OpenAI API key (configurable)

## Quick Start

### With Browser Extension (Recommended)

1. **Install Browser Extension**
   ```bash
   # Extension will be available from Chrome Web Store / Firefox Add-ons
   # Or load unpacked extension from extension/ directory
   ```

2. **Run Python Agent**
   ```python
   from heb_shopping_agent import HEBShoppingAgent
   from strands.models import BedrockModel

   # Create agent with Bedrock Nova Pro model
   model = BedrockModel(
       model_id="us.amazon.nova-pro-v1:0",
       temperature=0.3,
       streaming=True
   )
   agent = HEBShoppingAgent(model_provider=model)

   # Execute shopping plan (extension handles authentication)
   result = agent.execute_shopping_plan(
       plan_path="examples/grocery.json"
   )

   print("Shopping completed:", result)
   ```

3. **Browser Extension Workflow**
   - Agent discovers products and makes recommendations
   - Extension displays confirmations in browser UI
   - User approves/modifies selections through extension
   - Extension executes cart operations in real browser session

### Development/Testing Mode

```python
# For development without browser extension
from heb_shopping_agent import create_search_discovery

# Search for products (no authentication needed)
search = create_search_discovery()
results = search.search_products("organic bananas")

# Generate product links for manual review
for product in results.products:
    print(f"{product.display_name}: {product.product_page_url}")
```

## Project Structure

```
heb_shopping_agent/
├── __init__.py          # Package exports and version info
├── models.py            # Comprehensive Pydantic data models
├── agent.py             # Main Strands agent with @tool decorators
├── graphql_client.py    # HEB GraphQL API client
├── search_discovery.py  # URL-based search with HTML parsing
├── cart.py              # Cart management with retry logic
└── tests/               # Test suite
```

### Key Components

- **`HEBShoppingAgent`**: Main agent class with Strands SDK integration
- **`HEBGraphQLClient`**: Authenticated GraphQL client for HEB API
- **`HEBSearchDiscovery`**: Fallback search using URL parsing
- **`CartManager`**: Robust cart operations with error handling
- **Comprehensive Models**: 25+ Pydantic models for type safety

## Data Models

The package includes 25+ comprehensive Pydantic models organized by domain:

### Grocery Planning
- **`GroceryPlan`**: Complete shopping plan with metadata
- **`GroceryItem`**: Individual item specifications
- **`FulfillmentConfig`**: Delivery/pickup preferences
- **`ShoppingPreferences`**: User preferences and constraints
- **`SubstitutionPolicy`**: Substitution rules and policies

### HEB API Integration
- **`HEBProduct`**: Complete product information from API
- **`ProductSKU`**: SKU details with pricing contexts
- **`ItemPrice`**: Pricing for different fulfillment types
- **`ProductBrand`**: Brand information and own-brand flags
- **`Inventory`**: Stock status and availability

### Shopping Workflow
- **`ShoppingSession`**: Complete session with state management
- **`ProcessedItem`**: Item processing results and status
- **`ProductMatch`**: Product matching with confidence scores
- **`ConfirmationRequest`**: User confirmation workflows
- **`CartResult`**: Cart operation results with error handling

### In-Store Shopping
- **`InStoreItem`**: Items for in-store shopping
- **`InStoreShoppingList`**: Organized by department
- **`ShoppingReport`**: Comprehensive session artifacts

## Browser Extension Integration

The HEB Shopping Agent uses a browser extension for seamless authentication and cart operations:

### How It Works
1. **Python Agent**: Handles product discovery, matching, and decision-making
2. **Browser Extension**: Manages authentication, user confirmations, and cart operations
3. **Communication**: Agent and extension communicate via local HTTP API or WebSocket

### Extension Features
- **Automatic Authentication**: Uses existing browser session, no manual cookie extraction
- **User Interface**: Clean confirmation dialogs for product selections and substitutions
- **Real Cart Operations**: Executes cart operations in real browser context
- **Progress Tracking**: Visual progress indicators and shopping status
- **Error Handling**: User-friendly error messages and retry options

### Security Benefits
- **No Credential Storage**: Agent never handles authentication cookies
- **Browser Sandbox**: All operations happen within browser security context
- **User Control**: Every cart operation requires user confirmation through extension
- **Session Isolation**: Each browser session is independent and secure

### Development Setup
```bash
# Load extension in development mode
# Chrome: chrome://extensions/ → Load unpacked
# Firefox: about:debugging → This Firefox → Load Temporary Add-on

# Extension communicates with Python agent via:
# - HTTP API on localhost:8080
# - WebSocket for real-time updates
# - Shared file system for grocery plans
```

## Development

### Current Implementation Status

✅ **Completed Features**:
- Comprehensive Pydantic data models (25+ models)
- Strands agent with @tool decorators
- HEB GraphQL client with authentication
- Multi-pathway product discovery (GraphQL + search)
- Advanced cart management with retry logic
- Session state management
- In-store shopping list generation
- Error handling and recovery patterns

🚧 **In Progress**:
- Product matching algorithms
- Substitution logic implementation
- User confirmation workflows
- Comprehensive test coverage

### Development Commands

```bash
# Run tests
pytest

# Run with coverage
pytest --cov=heb_shopping_agent

# Format code
black heb_shopping_agent/

# Type checking
mypy heb_shopping_agent/

# Lint code
flake8 heb_shopping_agent/
```

### Architecture Decisions

- **Agent-First Design**: Core logic orchestrated through Strands agent
- **Tool-Based Architecture**: Functionality exposed via @tool decorators
- **Multi-Pathway Discovery**: GraphQL primary, search fallback
- **Robust Error Handling**: Retry logic with exponential backoff
- **Type Safety**: Comprehensive Pydantic models throughout

## License

MIT License
## Fea
ture Status

### ✅ Completed Features (Python Agent Backend)

| Component | Status | Description |
|-----------|--------|-------------|
| **Data Models** | ✅ Complete | 25+ comprehensive Pydantic models with full type safety |
| **Strands Agent** | ✅ Complete | AI orchestration with @tool decorators and Bedrock integration |
| **GraphQL Client** | ✅ Complete | HEB API client with authentication capabilities |
| **Search Discovery** | ✅ Complete | Multi-page URL-based search with HTML parsing |
| **Product Matching** | ✅ Complete | Intelligent product matching with confidence scoring |
| **Session State** | ✅ Complete | Persistent session tracking with progress monitoring |
| **In-Store Lists** | ✅ Complete | Hybrid shopping with organized department lists |
| **Error Handling** | ✅ Complete | Comprehensive error recovery and retry patterns |

### 🚧 In Progress (Browser Extension Frontend)

| Component | Status | Description |
|-----------|--------|-------------|
| **Browser Extension** | 🚧 In Progress | Chrome/Firefox extension for authentication and cart operations |
| **Extension UI** | 🚧 In Progress | User interface for confirmations and progress tracking |
| **Agent-Extension Bridge** | 🚧 In Progress | HTTP API/WebSocket communication between agent and extension |
| **Cart Operations** | 🚧 In Progress | Real browser cart operations through extension |
| **User Confirmations** | 🚧 In Progress | Extension-based confirmation workflows |

### 📋 Planned Features

| Component | Priority | Description |
|-----------|----------|-------------|
| **Advanced Substitution Logic** | High | Intelligent substitution with brand preferences and policies |
| **Recipe Validation** | Medium | Validate grocery plans against recipe requirements |
| **Performance Optimization** | Medium | Caching, batch operations, and async processing |
| **Mobile Extension** | Low | Mobile browser extension support |

## Documentation

- **[API Reference](docs/API_REFERENCE.md)**: Comprehensive API documentation
- **[Testing Guide](docs/TESTING_GUIDE.md)**: Testing strategies and procedures
- **[Roadmap](docs/ROADMAP.md)**: Development roadmap and milestones
- **[Usage Examples](examples/usage_examples.py)**: Practical usage examples
- **[Grocery Plan Schema](examples/HEB-JSON.md)**: JSON schema documentation

## Contributing

### Development Setup

1. **Clone Repository**
   ```bash
   git clone <repository-url>
   cd heb-shopping-agent
   ```

2. **Install Dependencies**
   ```bash
   pip install -e ".[dev]"
   ```

3. **Run Tests**
   ```bash
   pytest
   ```

4. **Code Quality**
   ```bash
   black heb_shopping_agent/
   flake8 heb_shopping_agent/
   mypy heb_shopping_agent/
   ```

### Architecture Guidelines

- **Agent-First Design**: Core logic orchestrated through Strands agent
- **Tool-Based Architecture**: Functionality exposed via @tool decorators
- **Type Safety**: Comprehensive Pydantic models throughout
- **Error Recovery**: Robust error handling with retry logic
- **Multi-Pathway**: Primary GraphQL with search fallback

### Code Style

- **Python 3.8+** compatibility
- **Type hints** for all functions and methods
- **Docstrings** following Google/NumPy style
- **Pydantic models** for all data structures
- **Comprehensive error handling** with user-friendly messages

## Changelog

### Version 1.0.0 (Current)

#### Added
- Complete Strands SDK integration with AI agent orchestration
- Comprehensive Pydantic data models (25+ models)
- HEB GraphQL client with authentication and session management
- Multi-pathway product discovery (GraphQL + URL-based search)
- Advanced cart management with retry logic and error recovery
- In-store shopping list generation and organization
- Session state management with progress tracking
- Comprehensive error handling and recovery patterns
- CLI interface for batch processing
- Extensive documentation and usage examples

#### Technical Achievements
- **Architecture**: Agent-first design with tool-based functionality
- **Type Safety**: Full type coverage with Pydantic models
- **Reliability**: Robust error handling and retry mechanisms
- **Flexibility**: Support for both online cart and in-store shopping
- **Integration**: Seamless Strands SDK and AWS Bedrock integration

#### Performance
- **Search**: Multi-page product discovery with confidence scoring
- **Cart Operations**: Retry logic with exponential backoff
- **Session Management**: Efficient state persistence and progress tracking
- **Error Recovery**: Graceful handling of authentication and network issues

### Upcoming Releases

#### Version 1.1.0 (Planned)
- Complete product matching algorithms
- Advanced substitution logic implementation
- User confirmation workflow integration
- Comprehensive test suite completion
- Performance optimizations

#### Version 1.2.0 (Planned)
- Recipe validation and mapping
- Batch cart operations
- Enhanced CLI interface
- Web interface (optional)
- Advanced analytics and reporting