#!/usr/bin/env python3
"""
Test search functionality with robots.txt bypass for development.
"""

import os
import requests

def test_search_with_bypass():
    """Test search with robots.txt bypass enabled."""
    print("🔍 Testing Search with Robots.txt Bypass")
    print("-" * 50)
    
    # Enable robots.txt bypass
    os.environ['HEB_IGNORE_ROBOTS'] = 'true'
    
    base_url = "http://localhost:8000"
    
    try:
        # Test search endpoint
        print("1. Testing search with bypass enabled...")
        search_data = {"query": "eggs", "max_results": 10}
        response = requests.post(f"{base_url}/api/search", json=search_data)
        
        print(f"   Status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"   ✅ Search successful!")
            print(f"   Products found: {result.get('products_found', 0)}")
            print(f"   Source: {result.get('source', 'unknown')}")
            
            if result.get('products'):
                print(f"   Sample products:")
                for i, product in enumerate(result['products'][:3]):
                    print(f"     {i+1}. {product.get('name', 'Unknown')}")
                    print(f"        Brand: {product.get('brand', 'N/A')}")
                    print(f"        In Stock: {product.get('in_stock', 'Unknown')}")
        else:
            print(f"   ❌ Search failed: {response.text}")
            
        # Test with different queries
        test_queries = ["organic milk", "english cucumber", "bread"]
        
        for query in test_queries:
            print(f"\n2. Testing query: '{query}'...")
            search_data = {"query": query, "max_results": 5}
            response = requests.post(f"{base_url}/api/search", json=search_data)
            
            if response.status_code == 200:
                result = response.json()
                print(f"   Found: {result.get('products_found', 0)} products")
                print(f"   Source: {result.get('source', 'unknown')}")
            else:
                print(f"   Failed: {response.status_code}")
                
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to server. Make sure it's running on localhost:8000")
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
    finally:
        # Clean up environment variable
        os.environ.pop('HEB_IGNORE_ROBOTS', None)

def test_extension_product_extraction():
    """Test what the extension should do for product extraction."""
    print("\n📦 Extension Product Extraction Guide")
    print("-" * 50)
    
    print("The extension should extract products from HEB.com pages by:")
    print("1. Looking for __NEXT_DATA__ script tag")
    print("2. Parsing the JSON to find product arrays")
    print("3. Sending extracted data to the server for AI processing")
    print("4. Displaying AI recommendations back to the user")
    
    print("\nExample extraction code for extension:")
    print("""
    // In content.js
    const nextDataScript = document.getElementById('__NEXT_DATA__');
    if (nextDataScript) {
        const nextData = JSON.parse(nextDataScript.textContent);
        const products = nextData.props?.pageProps?.initialData?.items || [];
        
        // Send to server for AI processing
        const response = await fetch('http://localhost:8000/api/process-item', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                item_name: 'eggs',
                category: 'dairy',
                quantity: 1,
                target_size: 'dozen',
                products: products.slice(0, 10) // Send top 10 products
            })
        });
    }
    """)

def main():
    """Run search tests."""
    print("🧪 HEB Search Testing with Bypass")
    print("=" * 60)
    
    test_search_with_bypass()
    test_extension_product_extraction()
    
    print(f"\n🎯 Summary:")
    print(f"   - Set HEB_IGNORE_ROBOTS=true to bypass robots.txt")
    print(f"   - Extension should extract products from DOM")
    print(f"   - Server provides AI-powered product analysis")
    print(f"   - Smart search = AI + preferences + substitution policies")

if __name__ == "__main__":
    main()