# Project Structure & Organization

## Directory Layout

```
heb_shopping_agent/
├── .git/                    # Git repository
├── .kiro/                   # Kiro IDE configuration
│   ├── specs/               # Feature specifications
│   └── steering/            # AI assistant guidance rules
├── heb_shopping_agent/      # Main package directory
│   ├── __init__.py          # Package exports and version info
│   ├── models.py            # Comprehensive Pydantic data models
│   ├── agent.py             # Main Strands agent implementation
│   └── __pycache__/         # Python bytecode cache
├── examples/                # Example files and usage patterns
│   ├── grocery.json         # Sample grocery plan JSON
│   ├── grocery.md           # Sample grocery list in markdown
│   ├── HEB-JSON.md          # Documentation for JSON format
│   ├── md_to_json.py        # Markdown to JSON conversion script
│   └── parse_markdown_list.py # Markdown parsing utilities
├── README.md                # Project documentation
├── setup.py                 # Package configuration
├── requirements.txt         # Production dependencies
├── example_usage.py         # Usage examples
└── test_models.py           # Model validation tests
```

## Code Organization Principles

### Package Structure
- **Single package design**: All core functionality in `heb_shopping_agent/` package
- **Model-first approach**: Comprehensive Pydantic models define all data structures
- **Agent-centric**: Main logic orchestrated through Strands agent with tool decorators
- **Future modularity**: Placeholder modules for discovery, matching, cart, utils

### File Naming Conventions
- **Snake_case**: All Python files use snake_case naming
- **Descriptive names**: File names clearly indicate their purpose
- **Model separation**: Data models isolated in dedicated `models.py`
- **Agent separation**: Core agent logic in dedicated `agent.py`

### Import Organization
- **Package-level exports**: Key classes exported from `__init__.py`
- **Relative imports**: Internal package imports use relative syntax
- **Graceful fallbacks**: Strands SDK imports with fallback handling for development

### Data Model Architecture
- **Comprehensive models**: 25+ Pydantic models covering all domains
- **Hierarchical structures**: Complex nested models (GroceryPlan → GroceryItem → ProductMatch)
- **Enum usage**: String enums for controlled vocabularies (ItemStatus, ConfirmationType, CartOperationType)
- **Type safety**: Full type hints and validation throughout
- **Domain separation**: Models organized by functional domain (grocery planning, HEB API, workflow, cart operations)
- **Timestamps**: Automatic timestamp tracking on all state changes

### Example Files Structure
- **JSON examples**: Complete grocery plans showing full schema usage
- **Markdown examples**: Human-readable grocery lists for conversion
- **Conversion scripts**: Utilities for transforming between formats
- **Documentation**: Format specifications and usage guides

### Implemented Module Organization
Current modules follow single-responsibility principle:
- `graphql_client.py`: HEB GraphQL API client with authentication and session management
- `search_discovery.py`: URL-based product search with HTML parsing and multi-page support
- `cart.py`: Comprehensive cart management with retry logic and error recovery
- `agent.py`: Strands agent orchestration with @tool decorators and AI integration

### Configuration Management
- **Environment-based**: Use python-dotenv for configuration
- **Cookie-based auth**: HEB authentication via browser cookies
- **Flexible models**: Support multiple LLM providers (Bedrock, OpenAI)