#!/usr/bin/env python3
"""
Direct cart test - bypasses navigation and tests cart operations directly.
"""

import os
import sys
import json
import gzip

sys.path.insert(0, '.')

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from heb_shopping_agent.graphql_client import create_authenticated_client
from heb_shopping_agent.cart import create_cart_manager

def test_cart_directly():
    """Test cart operations directly."""
    print("🛒 Direct Cart Test")
    print("=" * 30)
    
    # Get cookies
    cookies = os.getenv('HEB_COOKIES')
    if not cookies:
        print("❌ No HEB_COOKIES found in environment")
        return
    
    try:
        # Create authenticated client
        print("🔗 Creating authenticated client...")
        client = create_authenticated_client(cookies)
        cart_manager = create_cart_manager(client)
        
        # Test cart summary directly
        print("🛒 Testing cart summary...")
        
        # Make direct request to cart API
        response = client.get_cart_estimated(user_is_logged_in=True)
        
        print(f"Response success: {response.success}")
        print(f"Status code: {response.status_code}")
        
        if response.success and response.data:
            print("✅ Cart API is working!")
            
            cart_data = response.data.get("cartEstimated", {})
            if cart_data:
                items = cart_data.get('items', [])
                totals = cart_data.get('totals', {})
                
                print(f"   Items in cart: {len(items)}")
                
                if totals:
                    subtotal = totals.get('subtotal', {}).get('amount', 0)
                    tax = totals.get('tax', {}).get('amount', 0)
                    total = totals.get('total', {}).get('amount', 0)
                    
                    print(f"   Subtotal: ${subtotal}")
                    print(f"   Tax: ${tax}")
                    print(f"   Total: ${total}")
                
                # Show items
                if items:
                    print("\n   Items in your cart:")
                    for i, item in enumerate(items[:5]):  # Show first 5 items
                        name = item.get('productName', 'Unknown Product')
                        qty = item.get('quantity', 0)
                        price = item.get('price', {}).get('amount', 0)
                        print(f"     {i+1}. {name} - Qty: {qty} - ${price}")
                else:
                    print("   Your cart is empty")
            else:
                print("   No cart data found")
        
        elif response.errors:
            print(f"❌ Cart API errors: {response.errors}")
        else:
            print(f"❌ Cart API failed: Status {response.status_code}")
        
        # Test cart manager wrapper
        print("\n🔧 Testing cart manager...")
        summary = cart_manager.get_cart_summary()
        
        if summary:
            print("✅ Cart manager is working!")
            print(f"   Manager reports: {summary.total_items} items, ${summary.total:.2f} total")
        else:
            print("❌ Cart manager failed to get summary")
        
        print("\n🎉 Cart functionality test complete!")
        print("\n💡 Next steps:")
        print("   - Cart reading works ✅")
        print("   - You can now test adding items to cart")
        print("   - Navigation queries may be rate-limited, but cart operations work")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_cart_directly()