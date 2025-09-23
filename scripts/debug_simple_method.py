#!/usr/bin/env python3
"""
Debug the simple search method directly.
"""

import os
from heb_shopping_agent.search_discovery import HEBSearchDiscovery

def test_method_directly():
    """Test the search_products_simple method directly."""
    print("🔍 Testing search_products_simple method directly")
    print("-" * 50)
    
    os.environ['HEB_IGNORE_ROBOTS'] = 'true'
    
    try:
        # Create discovery instance
        discovery = HEBSearchDiscovery()
        
        # Check if method exists
        print(f"Method exists: {hasattr(discovery, 'search_products_simple')}")
        
        if hasattr(discovery, 'search_products_simple'):
            print("Calling search_products_simple...")
            
            result = discovery.search_products_simple("eggs", max_pages=1)
            
            print(f"Result type: {type(result)}")
            print(f"Result: {result}")
            
            if result:
                print(f"Products: {len(result.products)}")
                print(f"Source: {result.source}")
                print(f"Confidence: {result.confidence}")
        else:
            print("Method not found!")
            
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        os.environ.pop('HEB_IGNORE_ROBOTS', None)

if __name__ == "__main__":
    test_method_directly()