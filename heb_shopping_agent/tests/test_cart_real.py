#!/usr/bin/env python3
"""
Real-world test script for HEB cart functionality.

This script tests the actual cart operations against HEB's live API.
You'll need valid HEB authentication cookies to run this test.

Usage:
    python test_cart_real.py
"""

import os
import sys
from datetime import datetime

# Add the package to Python path
sys.path.insert(0, '.')

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
    print("✅ Loaded .env file")
except ImportError:
    print("⚠️  python-dotenv not installed. Install with: pip install python-dotenv")
    print("   Or manually set HEB_COOKIES environment variable")

from heb_shopping_agent import (
    create_authenticated_client, 
    create_cart_manager,
    HEBShoppingAgent
)
from heb_shopping_agent.search_discovery import create_search_discovery
from heb_shopping_agent.workflow import create_workflow_orchestrator
from heb_shopping_agent.models import (
    GroceryPlan, GroceryItem, ShoppingSession, SessionState,
    FulfillmentConfig, ShoppingPreferences, SubstitutionPolicy, PostProcessingConfig
)


def get_auth_cookies():
    """
    Get authentication cookies from environment or user input.
    
    Returns:
        str: Cookie string for HEB authentication
    """
    # Try to get from environment first
    cookies = os.getenv('HEB_COOKIES')
    
    if not cookies:
        print("\n🔐 HEB Authentication Required")
        print("=" * 50)
        print("To test cart functionality, you need HEB authentication cookies.")
        print("\nTo get these cookies:")
        print("1. Open HEB.com in your browser and log in")
        print("2. Open Developer Tools (F12)")
        print("3. Go to Application/Storage > Cookies > https://www.heb.com")
        print("4. Copy the values for these cookies:")
        print("   - HEB_AMP_DEVICE_ID")
        print("   - sst")
        print("   - JSESSIONID")
        print("\nFormat: HEB_AMP_DEVICE_ID=value1; sst=value2; JSESSIONID=value3")
        print("\nOr set HEB_COOKIES environment variable")
        
        cookies = input("\nEnter cookies (or press Enter to skip): ").strip()
        
        if not cookies:
            return None
    
    return cookies


def test_unauthenticated_operations():
    """Test operations that don't require authentication."""
    print("\n🔍 Testing Unauthenticated Operations")
    print("=" * 50)
    
    try:
        # Test product search (doesn't require auth)
        search_client = create_search_discovery()
        print("✅ Search client created successfully")
        
        # Search for a common product
        print("🔎 Searching for 'bananas'...")
        result = search_client.search_products("bananas", max_pages=1)
        
        if result.products:
            product = result.products[0]
            print(f"✅ Found product: {product.display_name}")
            print(f"   Product ID: {product.id}")
            if product.skus:
                print(f"   SKU ID: {product.skus[0].id}")
                print(f"   Size: {product.skus[0].customer_friendly_size}")
            print(f"   In Stock: {product.inventory.inventory_state if product.inventory else 'Unknown'}")
            return product
        else:
            print("❌ No products found")
            return None
            
    except Exception as e:
        print(f"❌ Error in unauthenticated operations: {str(e)}")
        return None


def test_authenticated_operations(cookies, test_product):
    """Test operations that require authentication."""
    print("\n🔐 Testing Authenticated Operations")
    print("=" * 50)
    
    try:
        # Create authenticated clients
        graphql_client = create_authenticated_client(cookies)
        cart_manager = create_cart_manager(graphql_client)
        print("✅ Authenticated clients created successfully")
        
        # Test GraphQL connection
        print("🔗 Testing GraphQL connection...")
        nav_response = graphql_client.get_shop_navigation()
        if nav_response.success:
            print("✅ GraphQL connection successful")
        else:
            print(f"❌ GraphQL connection failed: {nav_response.errors}")
            return False
        
        # Test cart summary (read-only operation)
        print("🛒 Getting current cart summary...")
        cart_summary = cart_manager.get_cart_summary()
        if cart_summary:
            print(f"✅ Cart summary retrieved:")
            print(f"   Items: {cart_summary.total_items}")
            print(f"   Total: ${cart_summary.total:.2f}")
        else:
            print("⚠️  Could not retrieve cart summary (may be empty)")
        
        # Test cart validation (safe operation)
        if test_product and test_product.skus:
            print(f"🔍 Validating cart operation for {test_product.display_name}...")
            validation = cart_manager.validate_cart_operation(
                test_product, 
                test_product.skus[0], 
                1
            )
            print(f"✅ Validation result: {'Valid' if validation['valid'] else 'Invalid'}")
            if validation['issues']:
                print(f"   Issues: {', '.join(validation['issues'])}")
            if validation['warnings']:
                print(f"   Warnings: {', '.join(validation['warnings'])}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error in authenticated operations: {str(e)}")
        return False


def test_cart_add_operation(cookies, test_product):
    """Test actual cart add operation (CAREFUL - this modifies your cart!)."""
    print("\n⚠️  CART MODIFICATION TEST")
    print("=" * 50)
    print("This will attempt to ADD AN ITEM to your actual HEB cart!")
    
    if not test_product or not test_product.skus:
        print("❌ No valid test product available")
        return False
    
    product_name = test_product.display_name
    product_id = test_product.id
    sku_id = test_product.skus[0].id
    
    print(f"Product: {product_name}")
    print(f"Product ID: {product_id}")
    print(f"SKU ID: {sku_id}")
    
    # Ask for explicit confirmation
    confirm = input("\nDo you want to proceed? (type 'YES' to confirm): ").strip()
    
    if confirm != 'YES':
        print("❌ Cart add test skipped")
        return False
    
    try:
        # Create cart manager
        graphql_client = create_authenticated_client(cookies)
        cart_manager = create_cart_manager(graphql_client)
        
        print(f"🛒 Adding 1x {product_name} to cart...")
        
        # Attempt to add to cart
        result = cart_manager.add_to_cart(
            product_id=product_id,
            sku_id=sku_id,
            quantity=1,
            product_name=product_name
        )
        
        if result.success:
            print("✅ Item successfully added to cart!")
            print(f"   Cart Item ID: {result.cart_item_id}")
            if result.cart_summary:
                print(f"   Updated cart total: ${result.cart_summary.get('total', 'Unknown')}")
        else:
            print(f"❌ Failed to add item to cart: {result.error}")
            
            # Analyze the error
            if "authentication" in result.error.lower():
                print("💡 Tip: Your session may have expired. Try getting fresh cookies.")
            elif "out of stock" in result.error.lower():
                print("💡 Tip: This item is currently out of stock.")
            elif "rate limit" in result.error.lower():
                print("💡 Tip: You're being rate limited. Wait a moment and try again.")
        
        return result.success
        
    except Exception as e:
        print(f"❌ Error during cart add operation: {str(e)}")
        return False


def create_test_session_for_workflow():
    """Create a test session for workflow testing."""
    
    # Create a simple grocery plan
    items = [
        GroceryItem(
            name="Bananas",
            category="Produce", 
            quantity=1,
            target_size="1 bunch",
            query="bananas"
        )
    ]
    
    fulfillment = FulfillmentConfig(
        type="curbside_or_delivery",
        store_selection="auto", 
        zip_fallback="78701"
    )
    
    preferences = ShoppingPreferences()
    substitutions_policy = SubstitutionPolicy()
    post_processing = PostProcessingConfig()
    
    plan = GroceryPlan(
        plan_version="1.0",
        merchant="HEB",
        fulfillment=fulfillment,
        preferences=preferences,
        substitutions_policy=substitutions_policy,
        items=items,
        post_processing=post_processing
    )
    
    session = ShoppingSession(
        session_id="test-workflow-session",
        plan=plan,
        state=SessionState()
    )
    
    return session


def test_workflow_with_cart_integration(cookies):
    """Test workflow orchestrator with real cart integration."""
    print("\n🔄 Testing Workflow with Cart Integration")
    print("=" * 50)
    
    try:
        # Create authenticated GraphQL client
        print("Creating authenticated GraphQL client...")
        graphql_client = create_authenticated_client(cookies)
        print("✅ GraphQL client created")
        
        # Create test session
        print("Creating test session...")
        session = create_test_session_for_workflow()
        print(f"✅ Session created with {len(session.plan.items)} items")
        
        # Create workflow orchestrator with GraphQL client
        print("Creating workflow orchestrator with cart integration...")
        orchestrator = create_workflow_orchestrator(
            session=session,
            max_parallel_items=1,
            graphql_client=graphql_client
        )
        
        if orchestrator.cart_manager:
            print("✅ Workflow orchestrator created with REAL cart manager")
            print("   Cart operations will use actual HEB cart API")
        else:
            print("⚠️  Workflow orchestrator created without cart manager")
            print("   Cart operations will be simulated")
        
        # Test the cart manager directly
        if orchestrator.cart_manager:
            print("\nTesting cart manager functionality...")
            
            # Test cart status
            cart_status = orchestrator.cart_manager.get_cart_status()
            if cart_status.success:
                print("✅ Cart status retrieved successfully")
                print(f"   Items in cart: {len(cart_status.items)}")
            else:
                print(f"⚠️  Cart status failed: {cart_status.error}")
        
        return True
        
    except Exception as e:
        print(f"❌ Workflow cart integration test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Main test function."""
    print("🛒 HEB Cart Real-World Test with Workflow Integration")
    print("=" * 60)
    
    # Get authentication cookies
    cookies = get_auth_cookies()
    if not cookies:
        print("❌ No authentication cookies available")
        return 1
    
    # Test 1: Basic unauthenticated operations  
    print("\n1️⃣ Testing unauthenticated operations...")
    test_product = test_unauthenticated_operations()
    
    # Test 2: Authenticated operations
    print("\n2️⃣ Testing authenticated operations...")
    auth_success = test_authenticated_operations(cookies, test_product)
    
    # Test 3: Workflow integration
    print("\n3️⃣ Testing workflow integration...")
    workflow_success = test_workflow_with_cart_integration(cookies)
    
    # Test 4: Cart add operation (optional)
    cart_add_success = False
    if auth_success and test_product:
        print("\n" + "=" * 50)
        add_test = input("Do you want to test ACTUAL cart addition? (y/N): ").strip().lower()
        if add_test in ['y', 'yes']:
            cart_add_success = test_cart_add_operation(cookies, test_product)
    
    # Summary
    print("\n📋 Test Summary:")
    print("=" * 30)
    print("✅ Unauthenticated operations: PASSED" if test_product else "❌ Unauthenticated operations: FAILED")
    print("✅ Authenticated operations: PASSED" if auth_success else "❌ Authenticated operations: FAILED")
    print("✅ Workflow integration: PASSED" if workflow_success else "❌ Workflow integration: FAILED")
    
    if cart_add_success is not False:
        print("✅ Cart add operation: PASSED" if cart_add_success else "❌ Cart add operation: FAILED")
    else:
        print("⏭️  Cart add operation: SKIPPED")


if __name__ == "__main__":
    main()