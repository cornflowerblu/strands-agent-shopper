#!/usr/bin/env python3
"""
Debug the differences between curl and Python requests.
"""

import os
import sys
import requests
import json
from urllib.parse import urlencode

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

def debug_request():
    """Debug the request differences."""
    print("🔍 Debugging Request Differences")
    print("=" * 50)
    
    # Get cookies
    cookie_string = os.getenv('HEB_COOKIES')
    if not cookie_string:
        print("❌ No HEB_COOKIES found in environment")
        return
    
    cookies = parse_cookies(cookie_string)
    device_id = cookies.get('HEB_AMP_DEVICE_ID', 'unknown')
    
    print(f"📱 Device ID: {device_id}")
    print(f"🍪 Total cookies: {len(cookies)}")
    
    # Print all cookies for verification
    print("\n🍪 All cookies:")
    for name, value in cookies.items():
        print(f"   {name}: {value[:30]}..." if len(value) > 30 else f"   {name}: {value}")
    
    # Test different approaches
    
    # Approach 1: Minimal cookies (just the 3 main ones)
    print("\n🧪 Test 1: Minimal cookies")
    print("-" * 30)
    
    minimal_cookies = {
        'HEB_AMP_DEVICE_ID': cookies.get('HEB_AMP_DEVICE_ID', ''),
        'sst': cookies.get('sst', ''),
        'JSESSIONID': cookies.get('JSESSIONID', '')
    }
    
    test_request(minimal_cookies, device_id, "Minimal")
    
    # Approach 2: All cookies
    print("\n🧪 Test 2: All cookies")
    print("-" * 30)
    
    test_request(cookies, device_id, "All")
    
    # Approach 3: Try with different User-Agent
    print("\n🧪 Test 3: Different User-Agent")
    print("-" * 30)
    
    test_request(cookies, device_id, "Different UA", different_ua=True)
    
    # Approach 4: Try without some headers
    print("\n🧪 Test 4: Minimal headers")
    print("-" * 30)
    
    test_request(cookies, device_id, "Minimal headers", minimal_headers=True)

def test_request(cookies, device_id, test_name, different_ua=False, minimal_headers=False):
    """Test a specific request configuration."""
    
    if minimal_headers:
        headers = {
            'accept': '*/*',
            'amplitude-device-id': device_id,
            'apollographql-client-name': 'WebPlatform-Solar (Production)',
            'apollographql-client-version': '3fcd8471541656bcf4c8a7ff278038538927acf8',
            'content-type': 'application/json',
        }
    else:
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
        }
    
    if different_ua:
        headers['user-agent'] = 'curl/7.68.0'
    else:
        headers['user-agent'] = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36'
    
    payload = [{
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
        
        # Set cookies
        for name, value in cookies.items():
            session.cookies.set(name, value)
        
        # Print what we're sending
        print(f"Headers count: {len(headers)}")
        print(f"Cookies count: {len(cookies)}")
        
        response = session.post(
            'https://www.heb.com/graphql',
            json=payload,
            headers=headers,
            timeout=30
        )
        
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ SUCCESS!")
            try:
                data = response.json()
                if isinstance(data, list) and len(data) > 0:
                    result = data[0]
                    if "data" in result:
                        cart_data = result["data"].get("cartEstimated", {})
                        items = cart_data.get('items', [])
                        print(f"   Cart items: {len(items)}")
            except:
                print("   (Response parsing failed but status was 200)")
        else:
            print(f"❌ Failed: {response.status_code}")
            if response.status_code == 403:
                print("   403 Forbidden - Authentication/authorization issue")
            
    except Exception as e:
        print(f"❌ Request error: {str(e)}")

def generate_curl_command():
    """Generate the equivalent curl command for comparison."""
    print("\n📋 Equivalent curl command:")
    print("-" * 40)
    
    cookie_string = os.getenv('HEB_COOKIES')
    cookies = parse_cookies(cookie_string)
    device_id = cookies.get('HEB_AMP_DEVICE_ID', 'unknown')
    
    # Build cookie string for curl
    cookie_header = '; '.join([f"{k}={v}" for k, v in cookies.items()])
    
    payload = [{
        "operationName": "cartEstimated",
        "variables": {"userIsLoggedIn": True},
        "extensions": {
            "persistedQuery": {
                "version": 1,
                "sha256Hash": "3520fb627eee75bb3af95250b9617da9276c2b5ba474259a6e6677db83bb93f0"
            }
        }
    }]
    
    curl_cmd = f"""curl 'https://www.heb.com/graphql' \\
  -H 'accept: */*' \\
  -H 'accept-language: en-US,en;q=0.9' \\
  -H 'amplitude-device-id: {device_id}' \\
  -H 'apollographql-client-name: WebPlatform-Solar (Production)' \\
  -H 'apollographql-client-version: 3fcd8471541656bcf4c8a7ff278038538927acf8' \\
  -H 'content-type: application/json' \\
  -b '{cookie_header}' \\
  -H 'dnt: 1' \\
  -H 'origin: https://www.heb.com' \\
  -H 'referer: https://www.heb.com/cart' \\
  --data-raw '{json.dumps(payload)}'"""
    
    print(curl_cmd)
    print("\n💡 Try running this curl command to see if it works!")

if __name__ == "__main__":
    debug_request()
    generate_curl_command()