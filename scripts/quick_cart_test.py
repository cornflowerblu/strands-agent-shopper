#!/usr/bin/env python3
"""
Quick cart test - minimal script to test cart functionality.

This is a simplified version that focuses on the core cart operations.
"""

import os
import sys
sys.path.insert(0, '.')

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from heb_shopping_agent.graphql_client import create_authenticated_client
from heb_shopping_agent.cart import create_cart_manager


def quick_test():
    """Quick test of cart functionality."""
    print("🧪 Quick Cart Test")
    print("=" * 30)
    
    # Try to get cookies from environment first
    cookies = os.getenv('HEB_COOKIES')
    
    if not cookies:
        print("Enter your HEB cookies (HEB_AMP_DEVICE_ID=...; sst=...; JSESSIONID=...):")
        cookies = input().strip()
    else:
        print("✅ Using cookies from .env file")
    
    if not cookies:
        print("❌ No cookies provided")
        return
    
    try:
        # Create clients
        print("🔗 Creating authenticated client...")
        client = create_authenticated_client(cookies)
        cart_manager = create_cart_manager(client)
        
        # Test connection
        print("🔍 Testing connection...")
        response = client.get_shop_navigation()
        
        if response.success:
            print("✅ Connection successful!")
        else:
            print(f"❌ Connection failed: {response.errors}")
            return
        
        # Test cart summary
        print("🛒 Getting cart summary...")
        summary = cart_manager.get_cart_summary()
        
        if summary:
            print(f"✅ Cart has {summary.total_items} items, total: ${summary.total:.2f}")
        else:
            print("⚠️  Could not get cart summary")
        
        print("\n✅ Basic cart functionality is working!")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")


if __name__ == "__main__":
    quick_test()