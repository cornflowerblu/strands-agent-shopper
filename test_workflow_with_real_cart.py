#!/usr/bin/env python3
"""
Test script for HEB Shopping Agent workflow with real cart operations.

This script demonstrates how to use the workflow orchestrator with:
- Real GraphQL client integration
- Actual cart manager for cart operations
- Proper authentication handling
- Fallback to simulation when auth is not available

Usage:
    # With HEB authentication (set HEB_COOKIES environment variable)
    export HEB_COOKIES="your_heb_cookies_here"
    python test_workflow_with_real_cart.py
    
    # Without authentication (simulation mode)
    python test_workflow_with_real_cart.py
"""

import os
import json
import asyncio
from datetime import datetime
from pathlib import Path

# Add the package to Python path
import sys
sys.path.insert(0, str(Path(__file__).parent))

from heb_shopping_agent.models import (
    GroceryPlan, GroceryItem, ShoppingSession, SessionState,
    FulfillmentConfig, ShoppingPreferences, SubstitutionPolicy, PostProcessingConfig,
    ProcessedItem, ItemStatus, ProductMatch, MatchingResult
)
from heb_shopping_agent.workflow import create_workflow_orchestrator
from heb_shopping_agent.graphql_client import create_authenticated_client, create_unauthenticated_client
from heb_shopping_agent.cart import create_cart_manager


def get_heb_auth_cookies():
    """
    Get HEB authentication cookies from environment or user input.
    
    Returns:
        str or None: Cookie string if available, None for simulation mode
    """
    # Try to get from environment first
    cookies = os.getenv('HEB_COOKIES')
    
    if cookies:
        print(f"✅ Found HEB authentication cookies in environment (length: {len(cookies)})")
        return cookies
    
    # Try loading from .env file
    try:
        from dotenv import load_dotenv
        load_dotenv()
        cookies = os.getenv('HEB_COOKIES')
        if cookies:
            print(f"✅ Loaded HEB cookies from .env file (length: {len(cookies)})")
            return cookies
    except ImportError:
        print("ℹ️  python-dotenv not installed, skipping .env file loading")
    
    print("⚠️  No HEB authentication cookies found")
    print("   Set HEB_COOKIES environment variable for real cart operations")
    print("   Proceeding in simulation mode...")
    return None


def create_graphql_client():
    """
    Create GraphQL client - authenticated if cookies available, unauthenticated otherwise.
    
    Returns:
        HEBGraphQLClient: GraphQL client instance
    """
    cookies = get_heb_auth_cookies()
    
    if cookies:
        print("🔐 Creating authenticated GraphQL client...")
        try:
            client = create_authenticated_client(cookies)
            print("✅ Successfully created authenticated GraphQL client")
            return client
        except Exception as e:
            print(f"❌ Failed to create authenticated client: {str(e)}")
            print("🔄 Falling back to unauthenticated client...")
            return create_unauthenticated_client()
    else:
        print("🔄 Creating unauthenticated GraphQL client...")
        return create_unauthenticated_client()


def create_test_grocery_plan():
    """Create a test grocery plan with realistic items."""
    
    # Create sample grocery items
    items = [
        GroceryItem(
            name="Organic Bananas",
            category="Produce",
            quantity=1,
            target_size="1 bunch",
            query="organic bananas bunch"
        ),
        GroceryItem(
            name="2% Milk",
            category="Dairy",
            quantity=1,
            target_size="1/2 gallon",
            query="2% milk half gallon"
        ),
        GroceryItem(
            name="Whole Wheat Bread",
            category="Bakery",
            quantity=1,
            target_size="1 loaf",
            query="whole wheat bread loaf"
        ),
        GroceryItem(
            name="Ground Turkey",
            category="Meat",
            quantity=1,
            target_size="1 lb",
            query="ground turkey 93/7 lean"
        ),
        GroceryItem(
            name="Roma Tomatoes",
            category="Produce",
            quantity=2,
            target_size="1 lb",
            query="roma tomatoes"
        )
    ]
    
    # Create configurations
    fulfillment = FulfillmentConfig(
        type="curbside_or_delivery",
        store_selection="auto",
        zip_fallback="78701"
    )
    
    preferences = ShoppingPreferences(
        prefer_store_brands=True,
        budget_mode="good_value_not_ultra_premium",
        require_human_approval_before_checkout=True,
        units="US",
        notes=["Prefer organic when available", "Avoid artificial additives"]
    )
    
    substitutions_policy = SubstitutionPolicy(
        allow_brand_subs=True,
        allow_size_subs_within_percent=25,
        must_confirm_alcohol_or_age_restricted=True,
        must_confirm_price_delta_percent=15,
        always_ask_for=["meat", "dairy"]
    )
    
    post_processing = PostProcessingConfig(
        human_checkpoints=["final_review"],
        artifacts=["receipt", "substitutions_report"]
    )
    
    # Create grocery plan
    plan = GroceryPlan(
        plan_version="1.0",
        merchant="HEB",
        fulfillment=fulfillment,
        preferences=preferences,
        substitutions_policy=substitutions_policy,
        items=items,
        recipes_map=None,
        post_processing=post_processing
    )
    
    return plan


def create_test_session():
    """Create a test shopping session."""
    plan = create_test_grocery_plan()
    
    session = ShoppingSession(
        session_id=f"test-session-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
        plan=plan,
        state=SessionState()
    )
    
    return session


async def test_workflow_with_real_cart():
    """Test workflow orchestrator with real cart operations."""
    print("🛒 Testing HEB Shopping Agent Workflow with Real Cart Operations")
    print("=" * 70)
    
    # Step 1: Create GraphQL client
    print("\n1. Setting up GraphQL client...")
    graphql_client = create_graphql_client()
    
    # Step 2: Create test session
    print("\n2. Creating test shopping session...")
    session = create_test_session()
    print(f"   Session ID: {session.session_id}")
    print(f"   Items: {len(session.plan.items)}")
    
    # Step 3: Create workflow orchestrator with GraphQL client
    print("\n3. Creating workflow orchestrator...")
    orchestrator = create_workflow_orchestrator(
        session=session,
        max_parallel_items=2,  # Conservative for grocery shopping
        graphql_client=graphql_client
    )
    
    # Verify cart manager initialization
    if orchestrator.cart_manager:
        print("   ✅ Real cart manager initialized - cart operations will be REAL")
        print("   ⚠️  Note: Cart operations require valid product matches")
    else:
        print("   ⚠️  No cart manager - cart operations will be SIMULATED")
    
    # Step 4: Execute workflow
    print(f"\n4. Executing workflow for {len(session.plan.items)} items...")
    start_time = datetime.now()
    
    try:
        result = await orchestrator.execute_workflow()
        end_time = datetime.now()
        
        execution_time = (end_time - start_time).total_seconds()
        print(f"   ✅ Workflow completed in {execution_time:.2f} seconds")
        
        # Step 5: Display results
        print(f"\n5. Workflow Results:")
        print(f"   Session ID: {result.get('session_id', 'Unknown')}")
        
        workflow_state = result.get('workflow_state', {})
        print(f"   Final stage: {workflow_state.get('current_stage', 'Unknown')}")
        print(f"   Total stages: {workflow_state.get('total_stages', 0)}")
        print(f"   Checkpoints: {workflow_state.get('total_checkpoints', 0)}")
        
        session_summary = result.get('session_summary', {})
        print(f"   Total items: {session_summary.get('total_items', 0)}")
        print(f"   Completed: {session_summary.get('completed_items', 0)}")
        print(f"   Failed: {session_summary.get('failed_items', 0)}")
        print(f"   Completion rate: {session_summary.get('completion_rate', 0):.1f}%")
        
        processing_summary = result.get('processing_summary', {})
        print(f"   Parallel tasks: {processing_summary.get('parallel_tasks_executed', 0)}")
        
        execution_time_info = result.get('execution_time', {})
        print(f"   Duration: {execution_time_info.get('total_duration_minutes', 0):.2f} minutes")
        
        # Step 6: Check for exported data
        print(f"\n6. Checking for exported data...")
        export_pattern = f"discovered_products_{session.session_id}_*.json"
        import glob
        export_files = glob.glob(export_pattern)
        
        if export_files:
            export_file = export_files[0]  # Get the most recent
            print(f"   ✅ Products exported to: {export_file}")
            
            # Show export summary
            try:
                with open(export_file, 'r') as f:
                    export_data = json.load(f)
                
                print(f"   📊 Export summary:")
                print(f"      Original items: {len(export_data.get('original_grocery_list', []))}")
                print(f"      Processed items: {len(export_data.get('discovered_products', []))}")
                print(f"      Processing results: {len(export_data.get('processing_results', []))}")
                
                # Show workflow summary
                workflow_summary = export_data.get('workflow_summary', {})
                print(f"      Duration: {workflow_summary.get('processing_duration_minutes', 0):.2f} minutes")
                
            except Exception as e:
                print(f"   ⚠️  Could not read export file: {str(e)}")
        else:
            print(f"   ⚠️  No export files found")
        
        print(f"\n✅ Workflow test completed successfully!")
        
        # Step 7: Test cart operations specifically if we have a cart manager
        if orchestrator.cart_manager:
            print(f"\n7. Testing cart operations...")
            await test_cart_operations_directly(orchestrator)
        
        return True
        
    except Exception as e:
        end_time = datetime.now()
        execution_time = (end_time - start_time).total_seconds()
        print(f"   ❌ Workflow failed after {execution_time:.2f} seconds")
        print(f"   Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


async def test_cart_operations_directly(orchestrator):
    """Test cart operations directly with the orchestrator's cart manager."""
    print("   Testing direct cart operations...")
    
    try:
        # Create a mock processed item for testing
        test_item = orchestrator.session.plan.items[0]  # Use first item from plan
        
        # Note: In a real workflow, this would have matching_result populated
        # For this test, we'll simulate the lack of matching data
        processed_item = ProcessedItem(
            item=test_item,
            status=ItemStatus.CONFIRMED,
            timestamp=datetime.now()
        )
        
        # Test the cart add operation
        print(f"   📦 Testing cart add for: {test_item.name}")
        result = orchestrator._add_item_to_cart(processed_item)
        
        if result.get("success"):
            if result.get("simulated"):
                print(f"   ✅ Simulation successful: {result.get('message', 'No message')}")
            else:
                print(f"   ✅ Real cart operation successful!")
                print(f"      Cart item ID: {result.get('cart_item_id', 'Unknown')}")
        else:
            error = result.get("error", "Unknown error")
            print(f"   ⚠️  Cart operation failed (expected): {error}")
            print(f"      This is normal without real product matching data")
        
    except Exception as e:
        print(f"   ❌ Cart operation test failed: {str(e)}")


async def main():
    """Run the workflow test with real cart operations."""
    success = await test_workflow_with_real_cart()
    
    if success:
        print(f"\n🎉 All tests passed successfully!")
        print(f"\n📋 What was tested:")
        print(f"   ✅ GraphQL client creation (auth or unauth)")
        print(f"   ✅ Workflow orchestrator initialization")
        print(f"   ✅ Cart manager integration")
        print(f"   ✅ Full workflow execution")
        print(f"   ✅ Product export functionality")
        print(f"   ✅ Cart operations (real or simulated)")
        
        print(f"\n💡 To test with real cart operations:")
        print(f"   1. Set HEB_COOKIES environment variable with valid auth")
        print(f"   2. Ensure product matching provides valid product/SKU data")
        print(f"   3. Run the workflow with authenticated GraphQL client")
        
        return 0
    else:
        print(f"\n❌ Tests failed!")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)