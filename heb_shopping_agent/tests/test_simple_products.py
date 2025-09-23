#!/usr/bin/env python3
"""
Test the simplified product approach.
"""

import os
import json
from heb_shopping_agent.search_discovery import HEBSearchDiscovery

def test_simple_product_conversion():
    """Test converting HEB data to SimpleProduct."""
    print("🔄 Testing Simple Product Conversion")
    print("-" * 50)
    
    # Load real search props
    with open('examples/search-props.json', 'r') as f:
        search_props = json.load(f)
    
    # Create search discovery
    discovery = HEBSearchDiscovery()
    
    # Simulate HTML extraction
    html_content = f'''
    <script id="__NEXT_DATA__" type="application/json">{json.dumps(search_props)}</script>
    '''
    
    # Extract products
    products_data, metadata = discovery.extract_products_from_html(html_content)
    print(f"✅ Extracted {len(products_data)} raw products")
    
    # Convert to SimpleProduct
    simple_products = []
    for product_data in products_data[:5]:  # Test first 5
        try:
            simple_data = discovery._convert_to_simple_product(product_data)
            print(f"\n📦 Simple Product:")
            print(f"   ID: {simple_data.get('id')}")
            print(f"   Name: {simple_data.get('name')}")
            print(f"   Brand: {simple_data.get('brand')}")
            print(f"   Price: ${simple_data.get('price', 'N/A')}")
            print(f"   Size: {simple_data.get('size')}")
            print(f"   In Stock: {simple_data.get('in_stock')}")
            print(f"   Image: {simple_data.get('image_url', 'N/A')[:50]}...")
            print(f"   SKU: {simple_data.get('sku_id')}")
            
            # Test creating SimpleProduct object
            from heb_shopping_agent.models import SimpleProduct
            simple_product = SimpleProduct(**simple_data)
            simple_products.append(simple_product)
            print(f"   ✅ SimpleProduct created successfully")
            
        except Exception as e:
            print(f"   ❌ Failed: {str(e)}")
    
    print(f"\n✅ Successfully created {len(simple_products)} SimpleProduct objects")
    return len(simple_products) > 0

def test_simple_search_workflow():
    """Test the complete simple search workflow."""
    print(f"\n🔍 Testing Simple Search Workflow")
    print("-" * 50)
    
    os.environ['HEB_IGNORE_ROBOTS'] = 'true'
    os.environ['USE_TEST_SEARCH_DATA'] = 'true'  # Use test data instead of real HTTP
    
    try:
        from heb_shopping_agent import HEBShoppingAgent
        
        agent = HEBShoppingAgent()
        
        # Test search with simple products
        result = agent.search_products_by_query("eggs", max_pages=1)
        
        print(f"   Status: {result.get('status')}")
        print(f"   Products found: {result.get('products_found', 0)}")
        print(f"   Source: {result.get('source')}")
        
        if result.get('products'):
            print(f"\n   Sample products:")
            for i, product in enumerate(result['products'][:3]):
                print(f"   {i+1}. {product.get('name')}")
                print(f"      Brand: {product.get('brand')}")
                print(f"      Price: ${product.get('price', 'N/A')}")
                print(f"      Size: {product.get('size')}")
                print(f"      In Stock: {product.get('in_stock')}")
                print(f"      Image: {'Yes' if product.get('image_url') else 'No'}")
        
        return result.get('status') == 'success' and result.get('products_found', 0) > 0
        
    except Exception as e:
        print(f"❌ Workflow failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        os.environ.pop('HEB_IGNORE_ROBOTS', None)
        os.environ.pop('USE_TEST_SEARCH_DATA', None)

def main():
    """Run all tests."""
    print("🧪 Simple Product Test")
    print("=" * 60)
    
    # Test 1: Simple product conversion
    conversion_success = test_simple_product_conversion()
    
    # Test 2: Full workflow
    workflow_success = test_simple_search_workflow()
    
    print(f"\n🎯 Results:")
    print(f"   Conversion test: {'✅ PASS' if conversion_success else '❌ FAIL'}")
    print(f"   Workflow test: {'✅ PASS' if workflow_success else '❌ FAIL'}")
    
    if conversion_success and workflow_success:
        print(f"\n🎉 Success! The agent now has:")
        print(f"   - Clean, simple product data")
        print(f"   - Product images for the extension UI")
        print(f"   - All the info needed for AI decisions")
        print(f"   - No complex Pydantic validation issues")
    else:
        print(f"\n  Some tests failed. Check output above.")

if __name__ == "__main__":
    main()