# HEB Shopping Agent Testing Guide

## Overview

This guide covers testing strategies and procedures for the HEB Shopping Agent, including unit tests, integration tests, and end-to-end workflow validation.

## Test Structure

```
heb_shopping_agent/tests/
├── __init__.py
├── test_models.py           # Pydantic model validation tests
├── test_graphql_client.py   # GraphQL client tests
├── test_search_discovery.py # Search functionality tests
├── test_cart_manager.py     # Cart management tests
├── test_agent.py           # Agent orchestration tests
├── integration/
│   ├── test_end_to_end.py  # Full workflow tests
│   └── test_authentication.py # Auth flow tests
└── fixtures/
    ├── sample_plans/       # Test grocery plans
    ├── mock_responses/     # Mock API responses
    └── test_data.py       # Test data generators
```

## Running Tests

### Basic Test Execution

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=heb_shopping_agent

# Run specific test module
pytest heb_shopping_agent/tests/test_models.py

# Run with verbose output
pytest -v

# Run integration tests only
pytest heb_shopping_agent/tests/integration/
```

### Test Categories

#### Unit Tests
```bash
# Model validation tests
pytest heb_shopping_agent/tests/test_models.py

# GraphQL client tests (mocked)
pytest heb_shopping_agent/tests/test_graphql_client.py

# Search discovery tests (mocked)
pytest heb_shopping_agent/tests/test_search_discovery.py

# Cart manager tests (mocked)
pytest heb_shopping_agent/tests/test_cart_manager.py
```

#### Integration Tests
```bash
# End-to-end workflow tests (requires authentication)
pytest heb_shopping_agent/tests/integration/test_end_to_end.py

# Authentication flow tests
pytest heb_shopping_agent/tests/integration/test_authentication.py
```

## Test Configuration

### Environment Variables

```bash
# Optional: Real HEB authentication for integration tests
export HEB_TEST_COOKIES="HEB_AMP_DEVICE_ID=...; sst=...; JSESSIONID=..."
export HEB_TEST_DEVICE_ID="h-a4918af9-e190-4139-b294-5c6f007f76bb"

# Optional: AWS credentials for Bedrock tests
export AWS_ACCESS_KEY_ID=your_access_key
export AWS_SECRET_ACCESS_KEY=your_secret_key
export AWS_DEFAULT_REGION=us-east-1

# Test configuration
export PYTEST_TIMEOUT=30
export PYTEST_VERBOSE=1
```

### Test Data

#### Sample Grocery Plans

Create test grocery plans in `tests/fixtures/sample_plans/`:

```json
// minimal_plan.json
{
  "plan_version": "1.0",
  "merchant": "HEB",
  "fulfillment": {
    "type": "curbside_or_delivery",
    "store_selection": "auto",
    "zip_fallback": "78701"
  },
  "preferences": {
    "prefer_store_brands": true,
    "budget_mode": "good_value_not_ultra_premium",
    "require_human_approval_before_checkout": false,
    "units": "US"
  },
  "substitutions_policy": {
    "allow_brand_subs": true,
    "allow_size_subs_within_percent": 25,
    "must_confirm_alcohol_or_age_restricted": false,
    "must_confirm_price_delta_percent": 50
  },
  "items": [
    {
      "category": "produce",
      "name": "Bananas",
      "query": "bananas",
      "target_size": "bunch",
      "quantity": 1
    }
  ],
  "post_processing": {
    "human_checkpoints": [],
    "artifacts": ["csv_line_items"]
  }
}
```

#### Mock API Responses

Create mock responses in `tests/fixtures/mock_responses/`:

```python
# graphql_responses.py
SHOP_NAVIGATION_RESPONSE = {
    "data": {
        "shopNavigation": {
            "categories": [
                {
                    "id": "490020",
                    "name": "Fruit & vegetables",
                    "subcategories": [...]
                }
            ]
        }
    }
}

PRODUCT_SEARCH_RESPONSE = {
    "items": [
        {
            "id": "1234567",
            "displayName": "H-E-B Bananas",
            "brand": {"name": "H-E-B", "isOwnBrand": True},
            "SKUs": [
                {
                    "id": "sku123",
                    "contextPrices": [
                        {
                            "context": "CURBSIDE",
                            "listPrice": {"amount": 1.99, "formattedAmount": "$1.99"}
                        }
                    ]
                }
            ]
        }
    ]
}
```

## Test Implementation Examples

### Model Validation Tests

```python
# test_models.py
import pytest
from pydantic import ValidationError
from heb_shopping_agent.models import GroceryPlan, GroceryItem, HEBProduct

class TestGroceryPlan:
    def test_valid_grocery_plan(self):
        """Test valid grocery plan creation."""
        plan_data = {
            "plan_version": "1.0",
            "merchant": "HEB",
            "fulfillment": {
                "type": "curbside_or_delivery",
                "store_selection": "auto",
                "zip_fallback": "78701"
            },
            "preferences": {
                "prefer_store_brands": True,
                "budget_mode": "good_value_not_ultra_premium",
                "require_human_approval_before_checkout": False,
                "units": "US"
            },
            "substitutions_policy": {
                "allow_brand_subs": True,
                "allow_size_subs_within_percent": 25,
                "must_confirm_alcohol_or_age_restricted": False,
                "must_confirm_price_delta_percent": 15
            },
            "items": [],
            "post_processing": {
                "human_checkpoints": [],
                "artifacts": []
            }
        }
        
        plan = GroceryPlan(**plan_data)
        assert plan.plan_version == "1.0"
        assert plan.merchant == "HEB"
    
    def test_invalid_fulfillment_type(self):
        """Test invalid fulfillment type raises validation error."""
        plan_data = {
            "plan_version": "1.0",
            "merchant": "HEB",
            "fulfillment": {
                "type": "invalid_type",  # Invalid
                "store_selection": "auto",
                "zip_fallback": "78701"
            },
            # ... other required fields
        }
        
        with pytest.raises(ValidationError):
            GroceryPlan(**plan_data)

class TestGroceryItem:
    def test_valid_grocery_item(self):
        """Test valid grocery item creation."""
        item = GroceryItem(
            category="produce",
            name="Bananas",
            query="bananas",
            target_size="bunch",
            quantity=1
        )
        
        assert item.category == "produce"
        assert item.quantity == 1
        assert item.optional is False  # Default value
    
    def test_in_store_preference(self):
        """Test in-store preference flag."""
        item = GroceryItem(
            category="meat",
            name="Ribeye Steak",
            query="ribeye steak",
            target_size="1 lb",
            quantity=1,
            in_store_preference=True
        )
        
        assert item.in_store_preference is True
```

### GraphQL Client Tests

```python
# test_graphql_client.py
import pytest
from unittest.mock import Mock, patch
from heb_shopping_agent.graphql_client import HEBGraphQLClient, AuthContext

class TestHEBGraphQLClient:
    @pytest.fixture
    def auth_context(self):
        return AuthContext(
            device_id="test-device-id",
            cookies={"HEB_AMP_DEVICE_ID": "test-device-id"},
            headers={}
        )
    
    @pytest.fixture
    def client(self, auth_context):
        return HEBGraphQLClient(auth_context)
    
    @patch('requests.Session.post')
    def test_successful_navigation_query(self, mock_post, client):
        """Test successful shop navigation query."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": {"shopNavigation": {"categories": []}}
        }
        mock_post.return_value = mock_response
        
        response = client.get_shop_navigation()
        
        assert response.success is True
        assert response.data is not None
        mock_post.assert_called_once()
    
    @patch('requests.Session.post')
    def test_authentication_error(self, mock_post, client):
        """Test authentication error handling."""
        mock_response = Mock()
        mock_response.status_code = 401
        mock_response.reason = "Unauthorized"
        mock_response.text = "Authentication required"
        mock_post.return_value = mock_response
        
        response = client.get_shop_navigation()
        
        assert response.success is False
        assert response.status_code == 401
    
    @patch('requests.Session.post')
    def test_add_to_cart_success(self, mock_post, client):
        """Test successful add to cart operation."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = [{
            "data": {"cartItemV2": {"id": "cart123"}}
        }]
        mock_post.return_value = mock_response
        
        response = client.add_to_cart("product123", "sku456", 2)
        
        assert response.success is True
        assert response.data["cartItemV2"]["id"] == "cart123"
```

### Search Discovery Tests

```python
# test_search_discovery.py
import pytest
from unittest.mock import Mock, patch
from heb_shopping_agent.search_discovery import HEBSearchDiscovery

class TestHEBSearchDiscovery:
    @pytest.fixture
    def search_client(self):
        return HEBSearchDiscovery()
    
    def test_construct_search_url(self, search_client):
        """Test search URL construction."""
        url = search_client.construct_search_url("bananas", page=1)
        
        assert "q=bananas" in url
        assert url.startswith("https://www.heb.com/search")
    
    def test_construct_search_url_with_filters(self, search_client):
        """Test search URL with filters."""
        url = search_client.construct_search_url(
            "bananas", 
            page=2, 
            filters={"category": "produce"}
        )
        
        assert "q=bananas" in url
        assert "page=2" in url
        assert "category=produce" in url
    
    @patch('requests.Session.get')
    def test_search_products_success(self, mock_get, search_client):
        """Test successful product search."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = '''
        <script type="application/json">
        {"items": [{"id": "123", "displayName": "Bananas"}]}
        </script>
        '''
        mock_get.return_value = mock_response
        
        result = search_client.search_products("bananas", max_pages=1)
        
        assert len(result.products) > 0
        assert result.confidence > 0
        assert result.source == "search"
```

### Cart Manager Tests

```python
# test_cart_manager.py
import pytest
from unittest.mock import Mock
from heb_shopping_agent.cart import CartManager
from heb_shopping_agent.graphql_client import HEBGraphQLClient, GraphQLResponse

class TestCartManager:
    @pytest.fixture
    def mock_client(self):
        return Mock(spec=HEBGraphQLClient)
    
    @pytest.fixture
    def cart_manager(self, mock_client):
        return CartManager(mock_client)
    
    def test_add_to_cart_success(self, cart_manager, mock_client):
        """Test successful add to cart operation."""
        mock_response = GraphQLResponse(
            success=True,
            data={"cartItemV2": {"id": "cart123"}},
            status_code=200
        )
        mock_client.add_to_cart.return_value = mock_response
        
        result = cart_manager.add_to_cart("product123", "sku456", 2, "Test Product")
        
        assert result.success is True
        assert result.cart_item_id == "cart123"
        mock_client.add_to_cart.assert_called_once_with(
            product_id="product123",
            sku_id="sku456", 
            quantity=2,
            user_is_logged_in=True
        )
    
    def test_add_to_cart_retry_on_failure(self, cart_manager, mock_client):
        """Test retry logic on transient failures."""
        # First call fails, second succeeds
        mock_client.add_to_cart.side_effect = [
            GraphQLResponse(success=False, errors=[{"message": "network error"}]),
            GraphQLResponse(success=True, data={"cartItemV2": {"id": "cart123"}})
        ]
        
        result = cart_manager.add_to_cart("product123", "sku456", 1)
        
        assert result.success is True
        assert mock_client.add_to_cart.call_count == 2
```

### Agent Tests

```python
# test_agent.py
import pytest
from unittest.mock import Mock, patch
from heb_shopping_agent.agent import HEBShoppingAgent

class TestHEBShoppingAgent:
    @pytest.fixture
    def mock_model(self):
        return Mock()
    
    @pytest.fixture
    def agent(self, mock_model):
        return HEBShoppingAgent(model_provider=mock_model)
    
    def test_load_grocery_plan_success(self, agent, tmp_path):
        """Test successful grocery plan loading."""
        # Create temporary plan file
        plan_data = {
            "plan_version": "1.0",
            "merchant": "HEB",
            "fulfillment": {"type": "curbside_or_delivery", "store_selection": "auto", "zip_fallback": "78701"},
            "preferences": {"prefer_store_brands": True, "budget_mode": "good_value_not_ultra_premium", "require_human_approval_before_checkout": False, "units": "US"},
            "substitutions_policy": {"allow_brand_subs": True, "allow_size_subs_within_percent": 25, "must_confirm_alcohol_or_age_restricted": False, "must_confirm_price_delta_percent": 15},
            "items": [],
            "post_processing": {"human_checkpoints": [], "artifacts": []}
        }
        
        plan_file = tmp_path / "test_plan.json"
        plan_file.write_text(json.dumps(plan_data))
        
        result = agent.load_grocery_plan(str(plan_file))
        
        assert result["status"] == "success"
        assert result["merchant"] == "HEB"
        assert result["items_count"] == 0
    
    def test_load_grocery_plan_file_not_found(self, agent):
        """Test grocery plan loading with missing file."""
        result = agent.load_grocery_plan("nonexistent.json")
        
        assert "error" in result
        assert "not found" in result["error"]
```

### Integration Tests

```python
# integration/test_end_to_end.py
import pytest
import os
from heb_shopping_agent import HEBShoppingAgent
from strands.models import BedrockModel

@pytest.mark.integration
class TestEndToEndWorkflow:
    @pytest.fixture
    def agent(self):
        """Create agent with real model provider."""
        try:
            model = BedrockModel(
                model_id="us.amazon.nova-pro-v1:0",
                temperature=0.3
            )
            return HEBShoppingAgent(model_provider=model)
        except Exception:
            pytest.skip("Bedrock not available")
    
    @pytest.fixture
    def auth_cookies(self):
        """Get authentication cookies from environment."""
        cookies = os.getenv("HEB_TEST_COOKIES")
        if not cookies:
            pytest.skip("HEB_TEST_COOKIES not set")
        return cookies
    
    def test_minimal_shopping_workflow(self, agent, auth_cookies, tmp_path):
        """Test minimal end-to-end shopping workflow."""
        # Create minimal plan
        plan_data = {
            "plan_version": "1.0",
            "merchant": "HEB",
            "fulfillment": {"type": "curbside_or_delivery", "store_selection": "auto", "zip_fallback": "78701"},
            "preferences": {"prefer_store_brands": True, "budget_mode": "good_value_not_ultra_premium", "require_human_approval_before_checkout": False, "units": "US"},
            "substitutions_policy": {"allow_brand_subs": True, "allow_size_subs_within_percent": 25, "must_confirm_alcohol_or_age_restricted": False, "must_confirm_price_delta_percent": 50},
            "items": [
                {
                    "category": "produce",
                    "name": "Bananas",
                    "query": "bananas",
                    "target_size": "bunch",
                    "quantity": 1
                }
            ],
            "post_processing": {"human_checkpoints": [], "artifacts": ["csv_line_items"]}
        }
        
        plan_file = tmp_path / "minimal_plan.json"
        plan_file.write_text(json.dumps(plan_data))
        
        # Execute workflow
        result = agent.execute_shopping_plan(
            plan_path=str(plan_file),
            auth_cookies=auth_cookies
        )
        
        # Verify results
        assert result is not None
        # Add more specific assertions based on expected result structure
    
    @pytest.mark.slow
    def test_full_grocery_plan_workflow(self, agent, auth_cookies):
        """Test full grocery plan workflow with multiple items."""
        result = agent.execute_shopping_plan(
            plan_path="examples/grocery.json",
            auth_cookies=auth_cookies
        )
        
        assert result is not None
        # Add comprehensive result validation
```

## Test Execution Strategies

### Continuous Integration

```yaml
# .github/workflows/test.yml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: [3.8, 3.9, "3.10", "3.11"]
    
    steps:
    - uses: actions/checkout@v3
    - name: Set up Python ${{ matrix.python-version }}
      uses: actions/setup-python@v3
      with:
        python-version: ${{ matrix.python-version }}
    
    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -e ".[dev]"
    
    - name: Run unit tests
      run: |
        pytest heb_shopping_agent/tests/ -v --cov=heb_shopping_agent --cov-report=xml
    
    - name: Upload coverage
      uses: codecov/codecov-action@v3
      with:
        file: ./coverage.xml
```

### Local Development

```bash
# Quick test run during development
pytest heb_shopping_agent/tests/test_models.py -v

# Test with coverage
pytest --cov=heb_shopping_agent --cov-report=html

# Integration tests (requires authentication)
HEB_TEST_COOKIES="..." pytest heb_shopping_agent/tests/integration/ -v

# Performance tests
pytest heb_shopping_agent/tests/ -k "performance" --benchmark-only
```

### Test Data Management

#### Fixtures and Factories

```python
# tests/fixtures/test_data.py
import factory
from heb_shopping_agent.models import GroceryItem, HEBProduct, ProductSKU

class GroceryItemFactory(factory.Factory):
    class Meta:
        model = GroceryItem
    
    category = "produce"
    name = factory.Sequence(lambda n: f"Test Item {n}")
    query = factory.LazyAttribute(lambda obj: obj.name.lower())
    target_size = "each"
    quantity = 1
    optional = False

class HEBProductFactory(factory.Factory):
    class Meta:
        model = HEBProduct
    
    id = factory.Sequence(lambda n: f"product_{n}")
    store_id = 477
    display_name = factory.Sequence(lambda n: f"Test Product {n}")
    skus = factory.SubFactory('tests.fixtures.test_data.ProductSKUFactory')
```

## Performance Testing

### Load Testing

```python
# test_performance.py
import pytest
import time
from concurrent.futures import ThreadPoolExecutor
from heb_shopping_agent.search_discovery import HEBSearchDiscovery

class TestPerformance:
    def test_search_performance(self):
        """Test search performance under load."""
        search = HEBSearchDiscovery()
        
        def search_task(query):
            start_time = time.time()
            result = search.search_products(query, max_pages=1)
            end_time = time.time()
            return end_time - start_time, len(result.products)
        
        queries = ["bananas", "milk", "bread", "chicken", "rice"]
        
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(search_task, query) for query in queries]
            results = [future.result() for future in futures]
        
        # Verify performance metrics
        avg_time = sum(result[0] for result in results) / len(results)
        assert avg_time < 5.0  # Average response time under 5 seconds
        
        total_products = sum(result[1] for result in results)
        assert total_products > 0  # Found products
```

## Debugging and Troubleshooting

### Test Debugging

```bash
# Run tests with debugging
pytest --pdb heb_shopping_agent/tests/test_models.py

# Run specific test with verbose output
pytest -v -s heb_shopping_agent/tests/test_agent.py::TestHEBShoppingAgent::test_load_grocery_plan_success

# Run tests with logging
pytest --log-cli-level=DEBUG heb_shopping_agent/tests/
```

### Common Test Issues

#### Authentication Failures
```python
# Mock authentication for unit tests
@patch('heb_shopping_agent.graphql_client.HEBGraphQLClient')
def test_with_mocked_auth(mock_client):
    mock_client.return_value.get_shop_navigation.return_value = GraphQLResponse(
        success=True, data={"navigation": {}}
    )
    # Test logic here
```

#### Network Timeouts
```python
# Use shorter timeouts for tests
@patch('requests.Session.post')
def test_with_timeout(mock_post):
    mock_post.side_effect = requests.exceptions.Timeout()
    # Test timeout handling
```

#### Rate Limiting
```python
# Mock rate limiting responses
@patch('requests.Session.get')
def test_rate_limiting(mock_get):
    mock_response = Mock()
    mock_response.status_code = 429
    mock_get.return_value = mock_response
    # Test rate limiting handling
```

This comprehensive testing guide ensures robust validation of all HEB Shopping Agent components while providing clear patterns for different testing scenarios.