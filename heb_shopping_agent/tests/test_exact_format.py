#!/usr/bin/env python3
"""
Test using the exact same format as the working curl request.
"""

import os
import sys
import requests
import json

sys.path.insert(0, '.')

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

def parse_cookies(cookie_string):
    """Parse cookie string into dictionary."""
    cookies = {}
    if cookie_string:
        for cookie in cookie_string.split(';'):
            if '=' in cookie:
                key, value = cookie.strip().split('=', 1)
                cookies[key] = value
    return cookies

def test_exact_cart_format():
    """Test cart operation using exact format from working curl."""
    print("🧪 Testing Exact Cart Format")
    print("=" * 40)
    
    # Get cookies
    cookie_string = os.getenv('HEB_COOKIES')
    if not cookie_string:
        print("❌ No HEB_COOKIES found in environment")
        return
    
    cookies = parse_cookies(cookie_string)
    device_id = cookies.get('HEB_AMP_DEVICE_ID', 'unknown')
    
    print(f"📱 Device ID: {device_id}")
    
    # Exact headers from your working curl
    headers = {
        'accept': '*/*',
        'accept-language': 'en-US,en;q=0.9',
        'amplitude-device-id': device_id,
        'apollographql-client-name': 'WebPlatform-Solar (Production)',
        'apollographql-client-version': '3fcd8471541656bcf4c8a7ff278038538927acf8',
        'content-type': 'application/json',
        'dnt': '1',
        'origin': 'https://www.heb.com',
        'priority': 'u=1, i',
        'referer': 'https://www.heb.com/cart',
        'sec-ch-ua': '"Chromium";v="140", "Not=A?Brand";v="24", "Google Chrome";v="140"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"macOS"',
        'sec-fetch-dest': 'empty',
        'sec-fetch-mode': 'cors',
        'sec-fetch-site': 'same-origin',
        'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36'
    }
    
    # Test 1: Cart summary (safe operation)
    print("\n🛒 Testing cart summary...")
    
    cart_payload = [{
        "operationName": "cartEstimated",
        "variables": {"userIsLoggedIn": True},
        "extensions": {
            "persistedQuery": {
                "version": 1,
                "sha256Hash": "3520fb627eee75bb3af95250b9617da9276c2b5ba474259a6e6677db83bb93f0"
            }
        }
    }]
    
    try:
        session = requests.Session()
        
        # Set all cookies
        for name, value in cookies.items():
            session.cookies.set(name, value)
        
        response = session.post(
            'https://www.heb.com/graphql',
            json=cart_payload,
            headers=headers,
            timeout=30
        )
        
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            try:
                data = response.json()
                
                if isinstance(data, list) and len(data) > 0:
                    result = data[0]
                    
                    if "errors" in result:
                        print(f"❌ GraphQL Errors: {result['errors']}")
                    else:
                        print("✅ Cart summary successful!")
                        
                        cart_data = result.get("data", {}).get("cartEstimated", {})
                        if cart_data:
                            items = cart_data.get('items', [])
                            totals = cart_data.get('totals', {})
                            
                            print(f"   Items in cart: {len(items)}")
                            
                            if totals:
                                total_amount = totals.get('total', {}).get('amount', 0)
                                print(f"   Cart total: ${total_amount}")
                            
                            if items:
                                print("   Sample items:")
                                for i, item in enumerate(items[:3]):
                                    name = item.get('productName', 'Unknown')
                                    qty = item.get('quantity', 0)
                                    print(f"     {i+1}. {name} (qty: {qty})")
                        else:
                            print("   Cart is empty")
                else:
                    print(f"❌ Unexpected response format: {data}")
                    
            except json.JSONDecodeError as e:
                print(f"❌ JSON decode error: {str(e)}")
                print(f"   Raw response: {response.text[:200]}...")
        else:
            print(f"❌ HTTP Error: {response.status_code}")
            print(f"   Response: {response.text[:200]}...")
    
    except Exception as e:
        print(f"❌ Request failed: {str(e)}")
    
    # Test 2: Test our updated GraphQL client
    print("\n🔧 Testing updated GraphQL client...")
    
    try:
        from heb_shopping_agent.graphql_client import create_authenticated_client
        from heb_shopping_agent.cart import create_cart_manager
        
        client = create_authenticated_client(cookie_string, device_id)
        cart_manager = create_cart_manager(client)
        
        print("🔗 Client created, testing cart summary...")
        
        summary = cart_manager.get_cart_summary()
        
        if summary:
            print("✅ Updated client works!")
            print(f"   Items: {summary.total_items}")
            print(f"   Total: ${summary.total:.2f}")
        else:
            print("❌ Updated client failed")
            
            # Try direct GraphQL call
            response = client.get_cart_estimated(user_is_logged_in=True)
            print(f"   Direct call success: {response.success}")
            if response.errors:
                print(f"   Errors: {response.errors}")
    
    except Exception as e:
        print(f"❌ Client test failed: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_exact_cart_format()