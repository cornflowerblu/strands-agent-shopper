#!/usr/bin/env python3
"""
HEB Shopping Agent Usage Examples

This file demonstrates various ways to use the HEB Shopping Agent
for different shopping scenarios and use cases.
"""

import json
from datetime import datetime
from heb_shopping_agent import (
    HEBShoppingAgent,
    create_authenticated_client,
    create_search_discovery,
    create_cart_manager,
    GroceryPlan,
    HEBGraphQLClient
)

# Example 1: Basic Agent Usage with Browser Extension
def example_basic_agent_usage():
    """Basic usage of the HEB Shopping Agent with browser extension integration."""
    
    try:
        from strands.models import BedrockModel
        
        # Create Bedrock model (default configuration)
        model = BedrockModel(
            model_id="us.amazon.nova-pro-v1:0",
            temperature=0.3,
            streaming=True
        )
        
        # Initialize agent
        agent = HEBShoppingAgent(model_provider=model)
        
        print("Make sure the HEB Shopping Agent browser extension is installed and running!")
        print("The extension will handle authentication and cart operations automatically.")
        
        # Execute shopping plan (extension handles authentication)
        result = agent.execute_shopping_plan(
            plan_path="examples/grocery.json",
            extension_port=8080  # Default port for extension communication
        )
        
        print("Shopping workflow completed:")
        print(json.dumps(result, indent=2, default=str))
        
    except ImportError:
        print("Strands SDK not available. Install with: pip install strands-sdk")
    except ConnectionError:
        print("Could not connect to browser extension. Make sure it's installed and running.")
    except Exception as e:
        print(f"Error in basic agent usage: {e}")


# Example 2: Product Discovery (No Authentication Needed)
def example_component_usage():
    """Using individual components for product discovery without authentication."""
    
    try:
        # Create search discovery client (no authentication needed)
        search = create_search_discovery()
        
        # Search for products
        search_results = search.search_products("organic bananas", max_pages=2)
        print(f"Found {len(search_results.products)} products")
        print(f"Search confidence: {search_results.confidence:.2f}")
        print(f"Search source: {search_results.source}")
        
        if search_results.products:
            product = search_results.products[0]
            print(f"\nFirst product: {product.display_name}")
            print(f"Product URL: {product.product_page_url}")
            
            if product.brand:
                print(f"Brand: {product.brand.name}")
            
            if product.skus and product.skus[0].context_prices:
                price = product.skus[0].context_prices[0]
                print(f"Price: {price.list_price.formatted_amount}")
        
        print("\nNote: For cart operations, use the browser extension integration!")
        print("The extension handles authentication and cart operations automatically.")
        
    except Exception as e:
        print(f"Error in component usage: {e}")


# Example 3: Search and Discovery
def example_search_discovery():
    """Demonstrate product search and discovery capabilities."""
    
    # Create search client (no authentication needed for search)
    search = create_search_discovery()
    
    # Example searches
    search_queries = [
        "organic milk",
        "ribeye steak",
        "fresh basil",
        "greek yogurt",
        "sourdough bread"
    ]
    
    for query in search_queries:
        try:
            results = search.search_products(query, max_pages=1)
            print(f"\nSearch: '{query}'")
            print(f"Found: {len(results.products)} products")
            print(f"Confidence: {results.confidence:.2f}")
            print(f"Source: {results.source}")
            
            # Show top 3 results
            for i, product in enumerate(results.products[:3]):
                print(f"  {i+1}. {product.display_name}")
                if product.brand:
                    print(f"     Brand: {product.brand.name}")
                if product.skus and product.skus[0].context_prices:
                    price = product.skus[0].context_prices[0]
                    print(f"     Price: {price.list_price.formatted_amount}")
                
        except Exception as e:
            print(f"Error searching for '{query}': {e}")


# Example 4: Browser Extension Communication
def example_extension_communication():
    """Demonstrate communication with browser extension."""
    
    import requests
    import json
    
    try:
        # Check if extension is running
        try:
            response = requests.get("http://localhost:8080/api/status", timeout=2)
            if response.status_code == 200:
                print("✓ Browser extension is running and accessible")
                extension_info = response.json()
                print(f"Extension version: {extension_info.get('version', 'unknown')}")
                print(f"HEB session active: {extension_info.get('heb_logged_in', False)}")
            else:
                print("✗ Extension responded but with error status")
                return
        except requests.exceptions.RequestException:
            print("✗ Browser extension not accessible")
            print("Make sure the HEB Shopping Agent extension is installed and running")
            return
        
        # Send a test grocery plan
        test_plan = {
            "plan_version": "1.0",
            "merchant": "HEB",
            "items": [
                {
                    "category": "produce",
                    "name": "Bananas",
                    "query": "bananas",
                    "target_size": "bunch",
                    "quantity": 1
                }
            ]
        }
        
        print("\nSending test grocery plan to extension...")
        response = requests.post(
            "http://localhost:8080/api/shopping-plan",
            json=test_plan,
            timeout=5
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"✓ Extension accepted grocery plan")
            print(f"Session ID: {result.get('session_id', 'unknown')}")
        else:
            print(f"✗ Extension rejected grocery plan: {response.status_code}")
        
        print("\nNote: Full cart operations require user confirmation through the extension UI")
        
    except Exception as e:
        print(f"Error communicating with extension: {e}")


# Example 5: Working with Grocery Plans
def example_grocery_plan_processing():
    """Demonstrate grocery plan loading and validation."""
    
    try:
        # Load and validate grocery plan
        with open("examples/grocery.json", "r") as f:
            plan_data = json.load(f)
        
        # Create GroceryPlan object for validation
        plan = GroceryPlan(**plan_data)
        
        print(f"Grocery Plan: {plan.plan_version}")
        print(f"Merchant: {plan.merchant}")
        print(f"Items: {len(plan.items)}")
        print(f"Fulfillment: {plan.fulfillment.type}")
        print(f"Budget Mode: {plan.preferences.budget_mode}")
        
        # Analyze items by category
        categories = {}
        in_store_items = []
        
        for item in plan.items:
            category = item.category
            if category not in categories:
                categories[category] = []
            categories[category].append(item.name)
            
            if getattr(item, 'in_store_preference', False):
                in_store_items.append(item.name)
        
        print(f"\nCategories:")
        for category, items in categories.items():
            print(f"  {category}: {len(items)} items")
        
        if in_store_items:
            print(f"\nIn-store preference items: {len(in_store_items)}")
            for item in in_store_items:
                print(f"  - {item}")
        
        # Show recipe mappings
        if plan.recipes_map:
            print(f"\nRecipes: {len(plan.recipes_map)}")
            for recipe_name, recipe in plan.recipes_map.items():
                print(f"  {recipe_name}: {len(recipe.key_items)} key items")
        
    except Exception as e:
        print(f"Error processing grocery plan: {e}")


# Example 6: Error Handling and Recovery
def example_error_handling():
    """Demonstrate error handling and recovery patterns."""
    
    # Test with invalid cookies
    invalid_cookies = "invalid=cookies"
    
    try:
        client = create_authenticated_client(invalid_cookies)
        
        # This should fail gracefully
        response = client.get_shop_navigation()
        
        if not response.success:
            print("Expected authentication failure:")
            print(f"  Status: {response.status_code}")
            print(f"  Errors: {response.errors}")
        
        # Test cart operations with invalid data
        cart = create_cart_manager(client)
        
        result = cart.add_to_cart(
            product_id="invalid_id",
            sku_id="invalid_sku",
            quantity=1
        )
        
        if not result.success:
            print("\nExpected cart operation failure:")
            print(f"  Error: {result.error}")
        
    except Exception as e:
        print(f"Handled exception: {e}")


# Example 7: Agent Tools Usage
def example_agent_tools():
    """Demonstrate using agent tools individually."""
    
    try:
        from strands.models import BedrockModel
        
        # Create agent
        model = BedrockModel(model_id="us.amazon.nova-pro-v1:0")
        agent = HEBShoppingAgent(model_provider=model)
        
        # Use individual tools
        
        # 1. Load grocery plan
        load_result = agent.load_grocery_plan("examples/grocery.json")
        print("Load grocery plan:", load_result)
        
        # 2. Initialize session
        session_result = agent.initialize_session("examples/grocery.json")
        print("Initialize session:", session_result)
        
        # 3. Set authentication (with dummy cookies for demo)
        auth_result = agent.set_auth_context("HEB_AMP_DEVICE_ID=demo")
        print("Set auth context:", auth_result)
        
        # 4. Get session status
        status_result = agent.get_session_status()
        print("Session status:", status_result)
        
        # 5. Search products
        search_result = agent.search_products_by_query("bananas")
        print("Search products:", f"{search_result.get('products_found', 0)} products found")
        
    except ImportError:
        print("Strands SDK not available for agent tools demo")
    except Exception as e:
        print(f"Error in agent tools usage: {e}")


def main():
    """Run all examples."""
    
    print("HEB Shopping Agent Usage Examples")
    print("=" * 50)
    
    examples = [
        ("Basic Agent Usage", example_basic_agent_usage),
        ("Component Usage", example_component_usage),
        ("Search & Discovery", example_search_discovery),
        ("Extension Communication", example_extension_communication),
        ("Grocery Plan Processing", example_grocery_plan_processing),
        ("Error Handling", example_error_handling),
        ("Agent Tools", example_agent_tools)
    ]
    
    for name, example_func in examples:
        print(f"\n{name}")
        print("-" * len(name))
        try:
            example_func()
        except Exception as e:
            print(f"Example failed: {e}")
        print()


if __name__ == "__main__":
    main()