# Technology Stack

## Core Technologies
- **Python 3.8+**: Primary programming language
- **Pydantic 2.0+**: Data validation and serialization using type hints
- **Strands SDK**: AI agent framework for orchestration and tool integration
- **AWS Bedrock**: Default LLM provider (Nova Pro model)
- **Requests**: HTTP client for API interactions
- **BeautifulSoup4 + lxml**: HTML parsing for web scraping

## Architecture Pattern
- **Hybrid AI + Browser Architecture**: Python agent backend + browser extension frontend
- **Agent-based Backend**: Uses Strands SDK for AI agent orchestration and decision making
- **Browser Extension Frontend**: Real browser integration for cart operations (bypasses bot detection)
- **Communication Bridge**: HTTP API or WebSocket between Python agent and browser extension
- **Tool-based Design**: Core functionality exposed as agent tools with `@tool` decorator
- **Pydantic Models**: Comprehensive type-safe data models for all entities
- **Session State Management**: Persistent shopping sessions with progress tracking
- **Multi-pathway Discovery**: GraphQL API, search URLs, and HTML parsing strategies
- **Real Browser Context**: All cart operations execute in real browser to avoid automation detection

## Project Structure
```
heb_shopping_agent/
├── __init__.py          # Package exports and version
├── models.py            # Comprehensive Pydantic data models (25+ models)
├── agent.py             # Main Strands agent with @tool decorators
├── graphql_client.py    # HEB GraphQL API client with authentication
├── search_discovery.py  # URL-based search with HTML parsing fallback
├── cart.py              # Cart management with retry logic and error handling
├── extension_bridge.py  # Communication bridge with browser extension
└── tests/               # Comprehensive test suite

extension/
├── manifest.json        # Browser extension manifest
├── background.js        # Extension background script
├── content.js           # Content script for HEB.com integration
├── popup.html           # Extension popup UI
├── popup.js             # Popup functionality
└── styles.css           # Extension styling
```

## Development Commands

### Installation
```bash
# Development installation
pip install -e .

# With development dependencies
pip install -e ".[dev]"
```

### Testing
```bash
# Run tests
pytest

# Run with coverage
pytest --cov=heb_shopping_agent

# Run specific test modules
pytest heb_shopping_agent/tests/
```

### Code Quality
```bash
# Format code
black heb_shopping_agent/

# Lint code
flake8 heb_shopping_agent/

# Type checking
mypy heb_shopping_agent/
```

### Usage
```bash
# Python API usage
python -c "
from heb_shopping_agent import HEBShoppingAgent
from strands.models import BedrockModel

agent = HEBShoppingAgent(BedrockModel(model_id='us.amazon.nova-pro-v1:0'))
result = agent.execute_shopping_plan('examples/grocery.json', 'cookies...')
print(result)
"

# CLI usage (future implementation)
heb-shopping-agent --plan examples/grocery.json --cookies "HEB_AMP_DEVICE_ID=..."
```

## Dependencies Management
- **requirements.txt**: Production dependencies (Pydantic 2.0+, Strands SDK, requests, BeautifulSoup4, lxml)
- **setup.py**: Package configuration with extras_require for dev dependencies
- **Strands SDK**: Core agent framework with @tool decorators and model integration
- **AWS Bedrock**: Default LLM provider (Nova Pro model) with fallback support

## Authentication Requirements
- Browser extension handles all authentication automatically
- Uses existing browser session, no manual cookie extraction needed
- Python agent communicates with extension for cart operations
- Extension executes operations in real browser context to avoid bot detection