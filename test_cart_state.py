#!/usr/bin/env python3
"""
Test script for cart state management functionality.
"""

import sys
import uuid
from datetime import datetime
from pathlib import Path

# Add the package to path
sys.path.insert(0, str(Path(__file__).parent / "heb_shopping_agent"))

try:
    from cart import CartManager, create_stateful_cart_manager, generate_cart_state_report
    from models import CartSummary, CartItem
    
    print("✅ Successfully imported cart state management modules")
    
    # Create a mock GraphQL client for testing
    class MockGraphQLClient:
        def get_cart_estimated(self, user_is_logged_in=True):
            class MockResponse:
                success = True
                data = {
                    'items': [],
                    'totals': {'total': {'amount': 0.0}, 'tax': {'amount': 0.0}}
                }
            return MockResponse()
    
    # Test cart manager creation
    client = MockGraphQLClient()
    session_id = str(uuid.uuid4())
    cart_manager = create_stateful_cart_manager(client, session_id, restore_state=False)
    
    print(f"✅ Created cart manager with session ID: {session_id}")
    
    # Test progress tracking
    progress = cart_manager.get_cart_progress()
    print(f"✅ Progress tracking: {progress['total_operations']} operations")
    
    # Test state report generation
    report = generate_cart_state_report(cart_manager)
    print(f"✅ Generated state report with session info")
    
    # Test synchronization
    sync_result = cart_manager.synchronize_cart_state()
    print(f"✅ Cart synchronization: {sync_result.success}")
    
    # Test inventory checking
    inventory_updates = cart_manager.check_inventory_updates()
    print(f"✅ Inventory check: {len(inventory_updates)} updates found")
    
    print("✅ All cart state management tests passed!")
    
except ImportError as e:
    print(f"❌ Import error: {e}")
    sys.exit(1)
except Exception as e:
    print(f"❌ Test error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)