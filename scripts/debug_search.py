#!/usr/bin/env python3
"""
Debug the search functionality step by step.
"""

import os
from heb_shopping_agent.search_discovery import create_search_discovery
from heb_shopping_agent import HEBShoppingAgent

def debug_search_discovery():
    """Debug the search discovery directly."""
    print("🔍 Debugging Search Discovery")
    print("-" * 40)
    
    # Enable robots bypass
    os.environ['HEB_IGNORE_ROBOTS'] = 'true'
    
    try:
        # Create search discovery directly
        search_discovery = create_search_discovery()
        print(f"✅ Search discovery created: {type(search_discovery)}")
        
        # Test robots compliance check
        compliance = search_discovery._check_robots_compliance()
        print(f"   Robots compliance: {compliance}")
        
        # Try a search
        print(f"\n🔍 Testing direct search for 'eggs'...")
        result = search_discovery.search_products("eggs", max_pages=1)
        
        print(f"   Result type: {type(result)}")
        print(f"   Products found: {len(result.products)}")
        print(f"   Source: {result.source}")
        print(f"   Confidence: {result.confidence}")
        print(f"   Search query: {result.search_query}")
        
        if hasattr(result, 'metadata'):
            print(f"   Metadata: {result.metadata}")
        
        # If no products, let's see what the search URL looks like
        search_url = search_discovery.construct_search_url("eggs", 1)
        print(f"   Search URL: {search_url}")
        
        # Try to make the actual HTTP request
        print(f"\n🌐 Testing HTTP request...")
        import requests
        
        response = requests.get(search_url, headers={
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
        }, timeout=10)
        
        print(f"   HTTP Status: {response.status_code}")
        print(f"   Response length: {len(response.text)} characters")
        
        # Check if we can find __NEXT_DATA__
        if '__NEXT_DATA__' in response.text:
            print(f"   ✅ Found __NEXT_DATA__ in response")
            
            # Try to extract it
            import re
            next_data_match = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', response.text, re.DOTALL)
            if next_data_match:
                print(f"   ✅ Successfully extracted __NEXT_DATA__")
                
                import json
                try:
                    next_data = json.loads(next_data_match.group(1))
                    print(f"   ✅ Successfully parsed JSON")
                    
                    # Look for products
                    page_props = next_data.get('props', {}).get('pageProps', {})
                    print(f"   PageProps keys: {list(page_props.keys())}")
                    
                    # Check different locations for products
                    locations = [
                        ('initialData.items', page_props.get('initialData', {}).get('items', [])),
                        ('searchResults.items', page_props.get('searchResults', {}).get('items', [])),
                        ('products', page_props.get('products', [])),
                        ('items', page_props.get('items', []))
                    ]
                    
                    for location_name, items in locations:
                        if items:
                            print(f"   ✅ Found {len(items)} products in {location_name}")
                            if items:
                                first_item = items[0]
                                print(f"   Sample product keys: {list(first_item.keys()) if isinstance(first_item, dict) else 'Not a dict'}")
                            break
                    else:
                        print(f"   ❌ No products found in any location")
                        
                except json.JSONDecodeError as e:
                    print(f"   ❌ JSON parse error: {e}")
            else:
                print(f"   ❌ Could not extract __NEXT_DATA__ with regex")
        else:
            print(f"   ❌ No __NEXT_DATA__ found in response")
            
            # Check for other product indicators
            if 'product' in response.text.lower():
                print(f"   ⚠️  Found 'product' text in response")
            if 'search' in response.text.lower():
                print(f"   ⚠️  Found 'search' text in response")
        
    except Exception as e:
        print(f"❌ Debug failed: {str(e)}")
        import traceback
        traceback.print_exc()
    finally:
        os.environ.pop('HEB_IGNORE_ROBOTS', None)

def debug_agent_search():
    """Debug the agent search method."""
    print(f"\n🤖 Debugging Agent Search")
    print("-" * 40)
    
    os.environ['HEB_IGNORE_ROBOTS'] = 'true'
    
    try:
        agent = HEBShoppingAgent()
        
        print(f"   Agent created: {type(agent)}")
        print(f"   Has search_discovery: {agent.search_discovery is not None}")
        print(f"   Has product_discovery: {agent.product_discovery is not None}")
        print(f"   Has session: {agent.session is not None}")
        
        # Try the agent search
        result = agent.search_products_by_query("eggs", max_pages=1)
        
        print(f"   Agent result: {result}")
        
    except Exception as e:
        print(f"❌ Agent debug failed: {str(e)}")
        import traceback
        traceback.print_exc()
    finally:
        os.environ.pop('HEB_IGNORE_ROBOTS', None)

def main():
    """Run all debug tests."""
    print("🐛 HEB Search Debug")
    print("=" * 50)
    
    debug_search_discovery()
    debug_agent_search()

if __name__ == "__main__":
    main()