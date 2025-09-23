#!/usr/bin/env python3
"""
Debug authentication with HEB API.
Tests different authentication approaches to identify the issue.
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

def test_auth_approach():
    """Test different authentication approaches."""
    print("🔐 HEB Authentication Debug")
    print("=" * 40)
    
    # Get cookies
    cookie_string = os.getenv('HEB_COOKIES')
    if not cookie_string:
        print("❌ No HEB_COOKIES found in environment")
        return
    
    cookies = parse_cookies(cookie_string)
    device_id = cookies.get('HEB_AMP_DEVICE_ID', 'unknown')
    
    print(f"📱 Device ID: {device_id[:20]}...")
    print(f"🍪 Cookies: {len(cookies)} found")
    
    # Test 1: Simple navigation query
    print("\n🧪 Test 1: Shop Navigation Query")
    print("-" * 30)
    
    url = "https://www.heb.com/graphql"
    
    # Exact headers from a working browser request
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36",
        "accept": "*/*",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": "en-US,en;q=0.9",
        "amplitude-device-id": device_id,
        "apollographql-client-name": "WebPlatform-Solar (Production)",
        "apollographql-client-version": "3fcd8471541656bcf4c8a7ff278038538927acf8",
        "content-type": "application/json",
        "origin": "https://www.heb.com",
        "referer": "https://www.heb.com/",
        "sec-ch-ua": '"Chromium";v="140", "Not=A?Brand";v="24", "Google Chrome";v="140"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"macOS"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-origin"
    }
    
    # Simple navigation query payload
    payload = {
        "operationName": "ShopNavigation",
        "variables": {},
        "extensions": {
            "persistedQuery": {
                "version": 1,
                "sha256Hash": "0e669423cef683226cb8eb295664619c8e0f95945734e0a458095f51ee89efb3"
            }
        }
    }
    
    try:
        session = requests.Session()
        
        # Set cookies
        for name, value in cookies.items():
            session.cookies.set(name, value)
        
        # Make request
        response = session.post(url, json=payload, headers=headers, timeout=30)
        
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            try:
                data = response.json()
                if "errors" in data:
                    print(f"❌ GraphQL Errors: {data['errors']}")
                else:
                    print("✅ Navigation query successful!")
                    if "data" in data and data["data"]:
                        print(f"   Data keys: {list(data['data'].keys())}")
            except json.JSONDecodeError:
                print(f"❌ Invalid JSON response: {response.text[:200]}...")
        else:
            print(f"❌ HTTP Error: {response.status_code}")
            print(f"   Response: {response.text[:200]}...")
            
            # Check if it's a redirect
            if response.status_code in [301, 302, 303, 307, 308]:
                print(f"   Redirect to: {response.headers.get('Location', 'Unknown')}")
    
    except Exception as e:
        print(f"❌ Request failed: {str(e)}")
    
    # Test 2: Cart query
    print("\n🧪 Test 2: Cart Estimated Query")
    print("-" * 30)
    
    cart_payload = {
        "operationName": "cartEstimated",
        "variables": {"userIsLoggedIn": True},
        "extensions": {
            "persistedQuery": {
                "version": 1,
                "sha256Hash": "3520fb627eee75bb3af95250b9617da9276c2b5ba474259a6e6677db83bb93f0"
            }
        }
    }
    
    try:
        response = session.post(url, json=cart_payload, headers=headers, timeout=30)
        
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            try:
                # Handle gzipped response
                if response.headers.get('content-encoding') == 'gzip':
                    import gzip
                    content = gzip.decompress(response.content).decode('utf-8')
                    data = json.loads(content)
                else:
                    data = response.json()
                
                if "errors" in data:
                    print(f"❌ GraphQL Errors: {data['errors']}")
                else:
                    print("✅ Cart query successful!")
                    if "data" in data and data["data"]:
                        cart_data = data["data"].get("cartEstimated", {})
                        if cart_data:
                            items = cart_data.get('items', [])
                            print(f"   Cart items: {len(items)}")
                            totals = cart_data.get('totals', {})
                            if totals:
                                total_amount = totals.get('total', {}).get('amount', 0)
                                print(f"   Cart total: ${total_amount}")
                            
                            # Show first few items if any
                            if items:
                                print("   Sample items:")
                                for i, item in enumerate(items[:3]):
                                    name = item.get('productName', 'Unknown')
                                    qty = item.get('quantity', 0)
                                    print(f"     {i+1}. {name} (qty: {qty})")
                        else:
                            print("   Cart is empty")
            except (json.JSONDecodeError, Exception) as e:
                print(f"❌ Error parsing response: {str(e)}")
                print(f"   Raw response: {response.text[:200]}...")
        else:
            print(f"❌ HTTP Error: {response.status_code}")
            print(f"   Response: {response.text[:200]}...")
    
    except Exception as e:
        print(f"❌ Request failed: {str(e)}")
    
    # Test 3: Check cookie validity
    print("\n🧪 Test 3: Cookie Analysis")
    print("-" * 30)
    
    required_cookies = ['HEB_AMP_DEVICE_ID', 'sst', 'JSESSIONID']
    for cookie_name in required_cookies:
        if cookie_name in cookies:
            value = cookies[cookie_name]
            print(f"✅ {cookie_name}: {value[:20]}..." if len(value) > 20 else f"✅ {cookie_name}: {value}")
        else:
            print(f"❌ Missing: {cookie_name}")

if __name__ == "__main__":
    test_auth_approach()