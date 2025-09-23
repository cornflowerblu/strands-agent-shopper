#!/usr/bin/env python3
"""
Test script for the HEB Shopping Agent extension integration.
"""

import asyncio
import json
from fastapi.testclient import TestClient
from server import app

def test_server_endpoints():
    """Test all server endpoints."""
    print("🧪 Testing Server Endpoints")
    print("-" * 40)
    
    # Use requests to test the running server instead of TestClient
    import requests
    
    base_url = "http://localhost:8000"
    
    try:
        # Test health endpoint
        print("1. Testing health endpoint...")
        response = requests.get(f"{base_url}/health")
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.json()}")
        
        # Test search endpoint
        print("\n2. Testing search endpoint...")
        search_data = {"query": "eggs", "max_results": 5}
        response = requests.post(f"{base_url}/api/search", json=search_data)
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            result = response.json()
            print(f"   Products found: {result.get('products_found', 0)}")
            print(f"   Source: {result.get('source', 'unknown')}")
            if result.get('products'):
                print(f"   First product: {result['products'][0].get('name', 'Unknown')}")
        else:
            print(f"   Error: {response.text}")
        
        # Test process item endpoint
        print("\n3. Testing process item endpoint...")
        item_data = {
            "item_name": "English cucumbers",
            "category": "produce",
            "quantity": 1,
            "target_size": "each",
            "products": [
                {
                    "id": "123456",
                    "name": "English Cucumber",
                    "price": 1.99,
                    "brand": "Fresh",
                    "category": "Produce",
                    "in_stock": True,
                    "product_url": "/product-detail/english-cucumber/123456"
                }
            ]
        }
        response = requests.post(f"{base_url}/api/process-item", json=item_data)
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            result = response.json()
            print(f"   Best match: {result.get('best_match', {}).get('name', 'None')}")
            print(f"   Requires confirmation: {result.get('requires_confirmation', False)}")
            print(f"   Preference applied: {result.get('preference_applied', False)}")
        else:
            print(f"   Error: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to server. Make sure it's running on localhost:8000")
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")

def create_test_extension_message():
    """Create test messages that the extension would send."""
    print("\n📱 Extension Message Examples")
    print("-" * 40)
    
    messages = {
        "search_request": {
            "action": "searchProducts",
            "query": "organic eggs",
            "maxResults": 20
        },
        "process_item_request": {
            "action": "processItem",
            "itemName": "English cucumbers",
            "category": "produce",
            "quantity": 3,
            "targetSize": "each",
            "products": [
                {
                    "id": "123456",
                    "name": "English Cucumber",
                    "price": 1.99,
                    "brand": "Fresh",
                    "category": "Produce > Fresh Vegetables",
                    "in_stock": True,
                    "product_url": "/product-detail/english-cucumber/123456"
                }
            ]
        },
        "load_plan_request": {
            "action": "loadPlan",
            "planPath": "examples/grocery.json"
        }
    }
    
    for name, message in messages.items():
        print(f"\n{name}:")
        print(json.dumps(message, indent=2))

def test_extension_debugging():
    """Provide debugging tips for the extension."""
    print("\n🔧 Extension Debugging Tips")
    print("-" * 40)
    
    print("1. Check Extension Console:")
    print("   - Open Chrome DevTools on HEB.com")
    print("   - Look for 'HEB Shopping Agent' messages")
    print("   - Check for JavaScript errors")
    
    print("\n2. Check Background Script:")
    print("   - Go to chrome://extensions/")
    print("   - Click 'Inspect views: background page'")
    print("   - Look for server communication errors")
    
    print("\n3. Test Server Connection:")
    print("   - Open http://localhost:8000/health in browser")
    print("   - Should show server status")
    
    print("\n4. Common Issues:")
    print("   - Multiple content script injections")
    print("   - CORS errors (check server logs)")
    print("   - Extension permissions")
    print("   - Server not running")
    
    print("\n5. Manual Test Commands:")
    print("   # In browser console on HEB.com:")
    print("   console.log('Agent exists:', !!window.hebAgent);")
    print("   console.log('Agent methods:', Object.getOwnPropertyNames(Object.getPrototypeOf(window.hebAgent)));")
    print("   window.hebAgent.extractProducts();")

def main():
    """Run all tests."""
    print("🧪 HEB Shopping Agent - Extension Integration Tests")
    print("=" * 60)
    
    try:
        test_server_endpoints()
        create_test_extension_message()
        test_extension_debugging()
        
        print("\n✅ Tests completed!")
        print("\nNext steps:")
        print("1. Start server: python server.py")
        print("2. Reload extension in Chrome")
        print("3. Go to HEB.com and test")
        print("4. Check browser console for errors")
        
    except Exception as e:
        print(f"\n❌ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()