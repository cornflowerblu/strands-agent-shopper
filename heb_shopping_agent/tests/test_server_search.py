#!/usr/bin/env python3
"""
Test the server search endpoint directly.
"""

import requests
import json

def test_server_search():
    """Test the /api/search endpoint."""
    print("🔍 Testing Server Search Endpoint")
    print("-" * 50)
    
    # First check server health
    try:
        health_response = requests.get("http://localhost:8000/health", timeout=5)
        if health_response.status_code == 200:
            health_data = health_response.json()
            print(f"Server Status: {health_data.get('server')}")
            print(f"Agent Status: {health_data.get('agent')}")
            print(f"AWS Auth: {health_data.get('aws_auth')}")
        else:
            print(f"Health check failed: {health_response.status_code}")
    except Exception as e:
        print(f"Health check error: {e}")
    
    print()
    
    # Test data
    search_data = {
        "query": "eggs",
        "max_results": 10
    }
    
    try:
        # Call the server endpoint
        response = requests.post(
            "http://localhost:8000/api/search",
            json=search_data,
            timeout=30
        )
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Search successful!")
            print(f"   Status: {result.get('status')}")
            print(f"   Products found: {result.get('products_found', 0)}")
            print(f"   Source: {result.get('source')}")
            print(f"   Confidence: {result.get('confidence', 0)}")
            
            if result.get('products'):
                print(f"\n📦 Sample products:")
                for i, product in enumerate(result['products'][:3]):
                    print(f"   {i+1}. {product.get('name')}")
                    print(f"      Brand: {product.get('brand')}")
                    print(f"      Price: ${product.get('price', 'N/A')}")
                    print(f"      In Stock: {product.get('in_stock')}")
            
            return True
        else:
            print(f"❌ Server error: {response.text}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ Server not running. Start with: python server.py")
        return False
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        return False

if __name__ == "__main__":
    test_server_search()