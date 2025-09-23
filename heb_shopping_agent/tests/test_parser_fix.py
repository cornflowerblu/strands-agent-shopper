#!/usr/bin/env python3
"""
Test the fixed HEB search parser with the actual search props.
"""

import json
import os
from heb_shopping_agent.search_discovery import HEBSearchDiscovery

def test_parser_with_real_data():
    """Test the parser with the real HEB search props."""
    print("🔍 Testing Parser with Real HEB Data")
    print("-" * 50)
    
    # Load the real search props
    with open('examples/search-props.json', 'r') as f:
        search_props = json.load(f)
    
    print(f"✅ Loaded search props from examples/search-props.json")
    
    # Create search discovery instance
    discovery = HEBSearchDiscovery()
    
    # Simulate the HTML content with __NEXT_DATA__
    html_content = f'''
    <html>
    <head><title>HEB Search</title></head>
    <body>
        <script id="__NEXT_DATA__" type="application/json">{json.dumps(search_props)}</script>
    </body>
    </html>
    '''
    
    print(f"✅ Created simulated HTML with __NEXT_DATA__")
    
    # Test the extraction
    try:
        products, metadata = discovery.extract_products_from_html(html_content)
        
        print(f"✅ Extraction completed!")
        print(f"   Products found: {len(products)}")
        print(f"   Extraction method: {metadata.get('extraction_method', 'unknown')}")
        print(f"   Total results: {metadata.get('total_results', 0)}")
        
        if products:
            print(f"\n📦 Sample Products:")
            for i, product in enumerate(products[:5]):
                print(f"   {i+1}. {product.get('displayName', 'Unknown')}")
                print(f"      ID: {product.get('id', 'N/A')}")
                print(f"      Brand: {product.get('brand', {}).get('name', 'N/A')}")
                print(f"      Category: {product.get('fullCategoryHierarchy', 'N/A')}")
                print(f"      In Stock: {product.get('inventory', {}).get('inventoryState', 'Unknown')}")
                
                # Check if we have SKUs and pricing
                skus = product.get('skus', [])
                if skus:
                    print(f"      SKUs: {len(skus)} available")
                    first_sku = skus[0]
                    context_prices = first_sku.get('contextPrices', [])
                    if context_prices:
                        price = context_prices[0].get('listPrice', {}).get('amount', 'N/A')
                        print(f"      Price: ${price}")
                print()
        
        # Test creating HEBProduct objects
        print(f"🏗️  Testing HEBProduct creation...")
        
        from heb_shopping_agent.models import HEBProduct
        
        created_products = []
        for product_data in products[:3]:  # Test first 3 products
            try:
                # Normalize the data
                normalized_data = discovery._normalize_product_data(product_data)
                
                # Create HEBProduct
                heb_product = HEBProduct(**normalized_data)
                created_products.append(heb_product)
                
                print(f"   ✅ Created HEBProduct: {heb_product.display_name}")
                
            except Exception as e:
                print(f"   ❌ Failed to create HEBProduct: {str(e)}")
                print(f"      Product data keys: {list(product_data.keys())}")
        
        print(f"\n✅ Successfully created {len(created_products)} HEBProduct objects")
        
        return True
        
    except Exception as e:
        print(f"❌ Extraction failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_full_search_workflow():
    """Test the complete search workflow."""
    print(f"\n🔄 Testing Full Search Workflow")
    print("-" * 50)
    
    os.environ['HEB_IGNORE_ROBOTS'] = 'true'
    
    try:
        from heb_shopping_agent import HEBShoppingAgent
        
        agent = HEBShoppingAgent()
        
        # Test search
        result = agent.search_products_by_query("eggs", max_pages=1)
        
        print(f"   Search status: {result.get('status', 'unknown')}")
        print(f"   Products found: {result.get('products_found', 0)}")
        print(f"   Source: {result.get('source', 'unknown')}")
        
        if result.get('products'):
            print(f"   Sample product: {result['products'][0].get('name', 'Unknown')}")
        
        return result.get('status') == 'success' and result.get('products_found', 0) > 0
        
    except Exception as e:
        print(f"❌ Full workflow failed: {str(e)}")
        return False
    finally:
        os.environ.pop('HEB_IGNORE_ROBOTS', None)

def main():
    """Run all tests."""
    print("🧪 HEB Parser Fix Test")
    print("=" * 60)
    
    # Test 1: Parser with real data
    parser_success = test_parser_with_real_data()
    
    # Test 2: Full workflow
    workflow_success = test_full_search_workflow()
    
    print(f"\n🎯 Results:")
    print(f"   Parser test: {'✅ PASS' if parser_success else '❌ FAIL'}")
    print(f"   Workflow test: {'✅ PASS' if workflow_success else '❌ FAIL'}")
    
    if parser_success and workflow_success:
        print(f"\n🎉 All tests passed! The parser is now working correctly.")
        print(f"   The agent should now find products when searching.")
    else:
        print(f"\n⚠️  Some tests failed. Check the output above for details.")

if __name__ == "__main__":
    main()