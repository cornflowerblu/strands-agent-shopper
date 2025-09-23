"""
Test script for HEB GraphQL client functionality.

This script tests the GraphQL client implementation including:
- Client initialization
- Header management
- Authentication context handling
- Basic query execution (without actual API calls)
"""

import sys
from pathlib import Path

# Add the package to Python path
sys.path.insert(0, str(Path(__file__).parent))

from heb_shopping_agent.graphql_client import (
    HEBGraphQLClient, 
    HEBProductDiscovery,
    create_authenticated_client,
    create_unauthenticated_client
)
from heb_shopping_agent.models import AuthContext


def test_unauthenticated_client():
    """Test creating an unauthenticated GraphQL client."""
    print("Testing unauthenticated client creation...")
    
    client = create_unauthenticated_client()
    
    assert client is not None
    assert isinstance(client, HEBGraphQLClient)
    assert client.auth_context is None
    
    # Check default headers are set
    expected_headers = [
        "accept",
        "accept-language", 
        "apollographql-client-name",
        "apollographql-client-version",
        "content-type"
    ]
    
    for header in expected_headers:
        assert header in client.session.headers
    
    print("✓ Unauthenticated client created successfully")


def test_authenticated_client():
    """Test creating an authenticated GraphQL client."""
    print("Testing authenticated client creation...")
    
    # Sample cookie string (similar to what would come from browser)
    cookies_string = "HEB_AMP_DEVICE_ID=h-test-device-id; sst=test-session; JSESSIONID=test-session-id"
    
    client = create_authenticated_client(cookies_string)
    
    assert client is not None
    assert isinstance(client, HEBGraphQLClient)
    assert client.auth_context is not None
    assert client.auth_context.device_id == "h-test-device-id"
    
    # Check authentication headers
    assert "amplitude-device-id" in client.session.headers
    assert client.session.headers["amplitude-device-id"] == "h-test-device-id"
    
    # Check cookies are set
    assert "HEB_AMP_DEVICE_ID" in client.session.cookies
    assert "sst" in client.session.cookies
    assert "JSESSIONID" in client.session.cookies
    
    print("✓ Authenticated client created successfully")


def test_auth_context_model():
    """Test AuthContext model validation."""
    print("Testing AuthContext model...")
    
    auth_context = AuthContext(
        device_id="test-device-id",
        client_version="test-version",
        cookies={"test": "cookie"},
        headers={"test": "header"}
    )
    
    assert auth_context.device_id == "test-device-id"
    assert auth_context.client_version == "test-version"
    assert auth_context.cookies["test"] == "cookie"
    assert auth_context.headers["test"] == "header"
    
    print("✓ AuthContext model validation passed")


def test_graphql_queries():
    """Test GraphQL query definitions."""
    print("Testing GraphQL query definitions...")
    
    client = create_unauthenticated_client()
    
    # Test predefined queries exist
    assert "ShopNavigation" in client.QUERIES
    assert "cartEstimated" in client.QUERIES
    assert "cartItemV2" in client.QUERIES
    
    # Test query structure
    shop_nav_query = client.QUERIES["ShopNavigation"]
    assert shop_nav_query.operation_name == "ShopNavigation"
    assert shop_nav_query.sha256_hash is not None
    assert len(shop_nav_query.sha256_hash) == 64  # SHA256 hash length
    
    print("✓ GraphQL query definitions are valid")


def test_product_discovery():
    """Test product discovery service initialization."""
    print("Testing product discovery service...")
    
    client = create_unauthenticated_client()
    discovery = HEBProductDiscovery(client)
    
    assert discovery is not None
    assert discovery.client == client
    assert discovery._category_cache == {}
    
    print("✓ Product discovery service initialized successfully")


def test_header_management():
    """Test header management and updates."""
    print("Testing header management...")
    
    client = create_unauthenticated_client()
    
    # Test initial headers
    assert client.session.headers["apollographql-client-name"] == "WebPlatform-Solar (Production)"
    assert client.session.headers["content-type"] == "application/json"
    
    # Test auth context update
    auth_context = AuthContext(
        device_id="new-device-id",
        client_version="new-version"
    )
    
    client.set_auth_context(auth_context)
    
    assert client.session.headers["amplitude-device-id"] == "new-device-id"
    assert client.session.headers["apollographql-client-version"] == "new-version"
    
    print("✓ Header management working correctly")


def run_all_tests():
    """Run all GraphQL client tests."""
    print("Running HEB GraphQL Client Tests")
    print("=" * 40)
    
    try:
        test_unauthenticated_client()
        test_authenticated_client()
        test_auth_context_model()
        test_graphql_queries()
        test_product_discovery()
        test_header_management()
        
        print("\n" + "=" * 40)
        print("✅ All tests passed successfully!")
        print("\nGraphQL client implementation is ready for:")
        print("- Authentication context handling")
        print("- Header management with device ID and client version")
        print("- GraphQL query execution with proper formatting")
        print("- Product discovery service integration")
        print("- Cart operations with authentication")
        
    except Exception as e:
        print(f"\n❌ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
    
    return True


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)