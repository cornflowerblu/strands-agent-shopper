#!/usr/bin/env python3
"""
Example usage of the HEB Shopping Agent.

This script demonstrates how to initialize and use the HEB Shopping Agent
with a grocery plan from the examples directory.
"""

import json
from pathlib import Path
from heb_shopping_agent import HEBShoppingAgent, GroceryPlan

def main():
    """Main example function."""
    print("HEB Shopping Agent - Example Usage")
    print("=" * 40)
    
    # Load example grocery plan
    plan_path = Path("examples/grocery.json")
    if not plan_path.exists():
        print(f"Error: Example grocery plan not found at {plan_path}")
        return
    
    # Validate the grocery plan
    try:
        with open(plan_path, 'r') as f:
            plan_data = json.load(f)
        
        plan = GroceryPlan(**plan_data)
        print(f"✓ Loaded grocery plan: {plan.plan_version}")
        print(f"  Merchant: {plan.merchant}")
        print(f"  Items: {len(plan.items)}")
        print(f"  Fulfillment: {plan.fulfillment.type}")
        print(f"  Recipes: {len(plan.recipes_map) if plan.recipes_map else 0}")
        
    except Exception as e:
        print(f"Error loading grocery plan: {e}")
        return
    
    # Initialize the shopping agent
    try:
        agent = HEBShoppingAgent()
        print(f"✓ Initialized HEB Shopping Agent")
        
        # Test basic agent tools
        result = agent.load_grocery_plan(str(plan_path))
        if "error" in result:
            print(f"Error: {result['error']}")
        else:
            print(f"✓ Plan loaded successfully: {result['items_count']} items")
        
        # Initialize session
        session_result = agent.initialize_session(str(plan_path))
        if "error" in session_result:
            print(f"Error: {session_result['error']}")
        else:
            print(f"✓ Session initialized: {session_result['session_id'][:8]}...")
        
        # Get session status
        status = agent.get_session_status()
        if "error" not in status:
            print(f"✓ Session status: {status['progress']['total_items']} items to process")
        
        # Example of setting auth context (with dummy data)
        auth_result = agent.set_auth_context(
            cookies_string="HEB_AMP_DEVICE_ID=example-device-id; JSESSIONID=example-session",
            device_id="example-device-id"
        )
        if "error" not in auth_result:
            print(f"✓ Auth context configured")
        
        print("\n" + "=" * 40)
        print("Basic setup completed successfully!")
        print("\nNext steps:")
        print("1. Implement product discovery engines")
        print("2. Add intelligent matching algorithms")
        print("3. Integrate HEB API for cart operations")
        print("4. Add user confirmation workflows")
        
    except Exception as e:
        print(f"Error initializing agent: {e}")
        print("Note: Strands SDK may not be available in development environment")

if __name__ == "__main__":
    main()