#!/usr/bin/env python3
"""
Simple test for cart module imports.
"""

import sys
from pathlib import Path

# Add the package to path
sys.path.insert(0, str(Path(__file__).parent / "heb_shopping_agent"))

print("Testing cart module imports...")

try:
    # Test individual imports
    print("1. Testing models import...")
    from heb_shopping_agent import models
    print("✅ Models imported successfully")
    
    print("2. Testing cart import...")
    from heb_shopping_agent import cart
    print("✅ Cart imported successfully")
    
    print("3. Testing cart manager creation...")
    # Create a simple mock client
    class MockClient:
        def get_cart_estimated(self, **kwargs):
            class MockResponse:
                success = True
                data = {'items': [], 'totals': {'total': {'amount': 0.0}, 'tax': {'amount': 0.0}}}
            return MockResponse()
    
    client = MockClient()
    manager = cart.CartManager(client, "test-session")
    print("✅ Cart manager created successfully")
    
    print("4. Testing progress tracking...")
    progress = manager.get_cart_progress()
    print(f"✅ Progress: {progress['total_operations']} operations")
    
    print("✅ All tests passed!")
    
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()