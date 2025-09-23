#!/usr/bin/env python3
"""
Debug script for HEB connection issues.
This helps diagnose 403 Forbidden errors.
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


def test_basic_heb_request():
    """Test basic request to HEB to see what headers are needed."""
    print("🔍 Testing Basic HEB Connection")
    print("=" * 40)
    
    # Get cookies
    cookies_str = os.getenv('HEB_COOKIES')
    if not cookies_str:
        print("❌ No HEB_COOKIES found in .env file")
        return
    
    # Parse cookies
    cookies = {}
    for cookie in cookies_str.split(';'):
        if '=' in cookie:
            key, value = cookie.strip().split('=', 1)
            cookies[key] = value
    
    print(f"✅ Found {len(cookies)} cookies")
    
    # Extract device ID
    device_id = cookies.get('HEB_AMP_DEVICE_ID', 'unknown')
    print(f"📱 Device ID: {device_id[:20]}...")
    
    # Test different header combinations
    test_cases = [
        {
            "name": "Minimal Headers",
            "headers": {
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                "Accept": "*/*",
                "Content-Type": "application/json"
            }
        },
        {
            "name": "Browser-like Headers",
            "headers": {
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36",
                "Accept": "*/*",
                "Accept-Language": "en-US,en;q=0.9",
                "Content-Type": "application/json",
                "Origin": "https://www.heb.com",
                "Referer": "https://www.heb.com/",
                "Sec-Ch-Ua": '"Chromium";v="140", "Not=A?Brand";v="24", "Google Chrome";v="140"',
                "Sec-Ch-Ua-Mobile": "?0",
                "Sec-Ch-Ua-Platform": '"macOS"',
                "Sec-Fetch-Dest": "empty",
                "Sec-Fetch-Mode": "cors",
                "Sec-Fetch-Site": "same-origin"
            }
        },
        {
            "name": "Full Apollo Headers",
            "headers": {
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36",
                "Accept": "*/*",
                "Accept-Language": "en-US,en;q=0.9",
                "Content-Type": "application/json",
                "Origin": "https://www.heb.com",
                "Referer": "https://www.heb.com/",
                "apollographql-client-name": "WebPlatform-Solar (Production)",
                "apollographql-client-version": "3fcd8471541656bcf4c8a7ff278038538927acf8",
                "amplitude-device-id": device_id,
                "Sec-Ch-Ua": '"Chromium";v="140", "Not=A?Brand";v="24", "Google Chrome";v="140"',
                "Sec-Ch-Ua-Mobile": "?0",
                "Sec-Ch-Ua-Platform": '"macOS"',
                "Sec-Fetch-Dest": "empty",
                "Sec-Fetch-Mode": "cors",
                "Sec-Fetch-Site": "same-origin"
            }
        }
    ]
    
    # Simple GraphQL query
    query_payload = [{
        "operationName": "ShopNavigation",
        "variables": {},
        "extensions": {
            "persistedQuery": {
                "version": 1,
                "sha256Hash": "0e669423cef683226cb8eb295664619c8e0f95945734e0a458095f51ee89efb3"
            }
        }
    }]
    
    for test_case in test_cases:
        print(f"\n🧪 Testing: {test_case['name']}")
        print("-" * 30)
        
        try:
            response = requests.post(
                "https://www.heb.com/graphql",
                json=query_payload,
                headers=test_case['headers'],
                cookies=cookies,
                timeout=10
            )
            
            print(f"Status: {response.status_code}")
            
            if response.status_code == 200:
                print("✅ SUCCESS!")
                try:
                    data = response.json()
                    if isinstance(data, list) and len(data) > 0:
                        result = data[0]
                        if "errors" in result:
                            print(f"⚠️  GraphQL Errors: {result['errors']}")
                        else:
                            print("✅ Valid GraphQL response received")
                    break  # Success, no need to test more
                except:
                    print("⚠️  Non-JSON response")
            elif response.status_code == 403:
                print("❌ 403 Forbidden")
            elif response.status_code == 401:
                print("❌ 401 Unauthorized - Check cookies")
            else:
                print(f"❌ {response.status_code}: {response.reason}")
                
        except Exception as e:
            print(f"❌ Request failed: {str(e)}")
    
    print("\n" + "=" * 40)
    print("💡 Troubleshooting Tips:")
    print("1. Make sure cookies are fresh (log out and back in)")
    print("2. Check that all 3 cookies are present: HEB_AMP_DEVICE_ID, sst, JSESSIONID")
    print("3. Try copying cookies from a fresh browser session")
    print("4. Make sure you're logged into HEB.com in the same browser")


def test_cookie_validity():
    """Test if cookies are properly formatted."""
    print("\n🍪 Cookie Validation")
    print("=" * 25)
    
    cookies_str = os.getenv('HEB_COOKIES')
    if not cookies_str:
        print("❌ No HEB_COOKIES found")
        return
    
    required_cookies = ['HEB_AMP_DEVICE_ID', 'sst', 'JSESSIONID']
    found_cookies = []
    
    for cookie in cookies_str.split(';'):
        if '=' in cookie:
            key, value = cookie.strip().split('=', 1)
            found_cookies.append(key)
            if key in required_cookies:
                print(f"✅ {key}: {value[:20]}...")
    
    missing = set(required_cookies) - set(found_cookies)
    if missing:
        print(f"❌ Missing cookies: {', '.join(missing)}")
    else:
        print("✅ All required cookies present")


if __name__ == "__main__":
    test_cookie_validity()
    test_basic_heb_request()