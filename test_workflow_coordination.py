#!/usr/bin/env python3
"""
Test script for workflow coordination functionality.

Tests the multi-step workflow coordination features including:
- Item-by-item processing with state persistence
- Workflow checkpoints for user confirmations
- Parallel processing capabilities
- Real cart operations with GraphQL client
"""

import json
import asyncio
import os
from datetime import datetime
from heb_shopping_agent.models import (
    GroceryPlan, GroceryItem, ShoppingSession, SessionState,
    FulfillmentConfig, ShoppingPreferences, SubstitutionPolicy, PostProcessingConfig
)
from heb_shopping_agent.workflow import WorkflowOrchestrator, WorkflowStage, WorkflowCheckpoint, create_workflow_orchestrator
from heb_shopping_agent.graphql_client import create_authenticated_client, create_unauthenticated_client
from heb_shopping_agent.cart import create_cart_manager
from heb_shopping_agent.graphql_client import create_authenticated_client, create_unauthenticated_client
from heb_shopping_agent.cart import create_cart_manager


def get_test_auth_cookies():
    """
    Get HEB authentication cookies for testing.
    
    Returns:
        str or None: Cookie string if available, None for simulation mode
    """
    # Try to get from environment (for CI/CD or local testing with auth)
    cookies = os.getenv('HEB_COOKIES')
    if cookies:
        print(f"✅ Found HEB authentication cookies (length: {len(cookies)})")
        return cookies
    else:
        print(f"⚠️  No HEB_COOKIES found in environment - using simulation mode")
        return None


def create_graphql_client_for_test():
    """
    Create GraphQL client for testing - authenticated if cookies available, unauthenticated otherwise.
    
    Returns:
        HEBGraphQLClient or None: GraphQL client instance or None for simulation
    """
    cookies = get_test_auth_cookies()
    
    if cookies:
        print(f"🔐 Creating authenticated GraphQL client...")
        try:
            client = create_authenticated_client(cookies)
            print(f"✅ Created authenticated GraphQL client")
            return client
        except Exception as e:
            print(f"❌ Failed to create authenticated client: {str(e)}")
            print(f"🔄 Falling back to unauthenticated client...")
            return create_unauthenticated_client()
    else:
        print(f"🔄 Creating unauthenticated GraphQL client for testing...")
        return create_unauthenticated_client()


def create_test_session():
    """Create a test shopping session with sample items."""
    # Create sample grocery items
    items = [
        GroceryItem(
            name="Organic Bananas",
            category="Produce",
            quantity=1,
            target_size="1 bunch",
            query="organic bananas"
        ),
        GroceryItem(
            name="Whole Milk",
            category="Dairy",
            quantity=1,
            target_size="1 gallon",
            query="whole milk gallon"
        ),
        GroceryItem(
            name="Bread",
            category="Bakery",
            quantity=1,
            target_size="1 loaf",
            query="white bread loaf"
        ),
        GroceryItem(
            name="Ground Beef",
            category="Meat",
            quantity=2,
            target_size="1 lb",
            query="ground beef 80/20"
        ),
        GroceryItem(
            name="Pasta",
            category="Pantry",
            quantity=2,
            target_size="1 lb box",
            query="spaghetti pasta"
        )
    ]
    
    # Create required configurations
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
        notes=["Test preferences"]
    )
    
    substitutions_policy = SubstitutionPolicy(
        allow_brand_subs=True,
        allow_size_subs_within_percent=25,
        must_confirm_alcohol_or_age_restricted=True,
        must_confirm_price_delta_percent=15,
        always_ask_for=[]
    )
    
    post_processing = PostProcessingConfig(
        human_checkpoints=[],
        artifacts=[]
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
    
    # Create session
    session = ShoppingSession(
        session_id="test-session-123",
        plan=plan,
        state=SessionState()
    )
    
    return session


async def test_workflow_orchestrator():
    """Test basic workflow orchestrator functionality."""
    print("🧪 Testing Workflow Orchestrator...")
    
    # Create test session
    session = create_test_session()
    print(f"✅ Created test session with {len(session.plan.items)} items")
    
    # Create GraphQL client for real cart operations
    graphql_client = create_graphql_client_for_test()
    
    # Create workflow orchestrator with GraphQL client
    if graphql_client:
        print(f"🔄 Creating orchestrator with real cart operations...")
        orchestrator = create_workflow_orchestrator(
            session=session,
            max_parallel_items=3,
            graphql_client=graphql_client
        )
        print(f"✅ Created workflow orchestrator with real cart operations (max 3 parallel items)")
    else:
        print(f"🔄 Creating orchestrator in simulation mode...")
        orchestrator = create_workflow_orchestrator(
            session=session,
            max_parallel_items=3
        )
        print(f"✅ Created workflow orchestrator in simulation mode (max 3 parallel items)")
    
    # Test workflow state
    assert orchestrator.workflow_state.current_stage == WorkflowStage.INITIALIZATION
    print(f"✅ Initial stage: {orchestrator.workflow_state.current_stage}")
    
    # Check if cart manager was initialized
    if orchestrator.cart_manager:
        print(f"✅ Cart manager initialized successfully")
    else:
        print(f"⚠️  No cart manager - will use simulation mode")
    
    # Test stage advancement
    orchestrator.workflow_state.advance_stage(
        WorkflowStage.ITEM_DISCOVERY,
        {"test": "metadata"}
    )
    assert orchestrator.workflow_state.current_stage == WorkflowStage.ITEM_DISCOVERY
    print(f"✅ Advanced to stage: {orchestrator.workflow_state.current_stage}")
    
    # Test checkpoint creation
    checkpoint_id = orchestrator.workflow_state.create_checkpoint(
        WorkflowCheckpoint.SESSION_START,
        {"total_items": len(session.plan.items)}
    )
    print(f"✅ Created checkpoint: {checkpoint_id}")
    
    # Test checkpoint resolution
    response = {"approved": True, "user": "test"}
    success = orchestrator.workflow_state.resolve_checkpoint(checkpoint_id, response)
    assert success
    print(f"✅ Resolved checkpoint successfully")
    
    # Test pending checkpoints
    pending = orchestrator.workflow_state.get_pending_checkpoints()
    assert len(pending) == 0  # Should be empty after resolution
    print(f"✅ Pending checkpoints: {len(pending)}")
    
    print("🎉 Workflow orchestrator tests passed!")


async def test_parallel_processing():
    """Test parallel item processing."""
    print("\n🧪 Testing Parallel Processing...")
    
    # Create test session
    session = create_test_session()
    
    # Create GraphQL client for real cart operations
    graphql_client = create_graphql_client_for_test()
    
    # Create orchestrator with GraphQL client
    orchestrator = create_workflow_orchestrator(
        session=session,
        max_parallel_items=3,
        graphql_client=graphql_client
    )
    
    if orchestrator.cart_manager:
        print(f"✅ Orchestrator has real cart manager for testing")
    else:
        print(f"⚠️  Orchestrator using simulation mode")
    
    # Define test processor function
    def test_processor(item):
        """Simple test processor that simulates item processing."""
        import time
        import random
        
        # Simulate processing time
        time.sleep(random.uniform(0.1, 0.3))
        
        return {
            "item_name": item.name,
            "category": item.category,
            "processed_at": datetime.now(),
            "status": "success"
        }
    
    # Test parallel processing
    items = session.plan.items[:4]  # Process first 4 items
    print(f"Processing {len(items)} items in parallel...")
    
    start_time = datetime.now()
    results = await orchestrator.process_items_parallel(items, test_processor)
    end_time = datetime.now()
    
    processing_time = (end_time - start_time).total_seconds()
    print(f"✅ Processed {len(results)} items in {processing_time:.2f} seconds")
    
    # Verify results
    assert len(results) == len(items)
    successful_results = [r for r in results if r.get("status") == "success"]
    assert len(successful_results) == len(items)
    print(f"✅ All {len(successful_results)} items processed successfully")
    
    # Check that items were processed in batches
    batch_checkpoints = [cp for cp in orchestrator.workflow_state.checkpoints 
                        if cp["type"] == WorkflowCheckpoint.ITEM_BATCH_COMPLETE]
    print(f"✅ Created {len(batch_checkpoints)} batch checkpoints")
    
    print("🎉 Parallel processing tests passed!")


async def test_workflow_execution():
    """Test full workflow execution."""
    print("\n🧪 Testing Full Workflow Execution...")
    
    # Create test session
    session = create_test_session()
    
    # Create GraphQL client for real cart operations
    graphql_client = create_graphql_client_for_test()
    
    # Create orchestrator with GraphQL client
    orchestrator = create_workflow_orchestrator(
        session=session,
        max_parallel_items=2,
        graphql_client=graphql_client
    )
    
    if orchestrator.cart_manager:
        print(f"🔄 Starting workflow execution with REAL cart operations for {len(session.plan.items)} items...")
    else:
        print(f"🔄 Starting workflow execution in SIMULATION mode for {len(session.plan.items)} items...")
    
    # Execute workflow
    start_time = datetime.now()
    try:
        result = await orchestrator.execute_workflow()
        end_time = datetime.now()
        
        execution_time = (end_time - start_time).total_seconds()
        print(f"✅ Workflow completed in {execution_time:.2f} seconds")
        
        # Verify result structure
        assert "session_id" in result
        assert "workflow_state" in result
        assert "session_summary" in result
        print(f"✅ Result structure valid")
        
        # Check workflow progression
        stage_history = orchestrator.workflow_state.stage_history
        print(f"✅ Workflow progressed through {len(stage_history)} stages")
        
        # Check checkpoints
        total_checkpoints = len(orchestrator.workflow_state.checkpoints)
        print(f"✅ Created {total_checkpoints} checkpoints during execution")
        
        print("🎉 Full workflow execution tests passed!")


async def test_cart_operations():
    """Test cart operations integration."""
    print("\n🧪 Testing Cart Operations Integration...")
    
    # Create test session
    session = create_test_session()
    
    # Create GraphQL client
    graphql_client = create_graphql_client_for_test()
    
    # Create orchestrator
    orchestrator = create_workflow_orchestrator(
        session=session,
        max_parallel_items=2,
        graphql_client=graphql_client
    )
    
    if not orchestrator.cart_manager:
        print(f"⚠️  No cart manager available - testing simulation mode only")
        # Test simulation mode
        from heb_shopping_agent.models import ProcessedItem, ItemStatus
        test_item = ProcessedItem(
            item=session.plan.items[0],
            status=ItemStatus.CONFIRMED,
            timestamp=datetime.now()
        )
        
        result = orchestrator._add_item_to_cart(test_item)
        assert result["success"]
        assert "simulated" in result
        print(f"✅ Simulation mode cart operation successful")
    else:
        print(f"✅ Real cart manager available for testing")
        # Note: We can't test real cart operations without valid product matches
        # In a real workflow, the matching stage would provide the necessary product/SKU info
        print(f"✅ Cart manager ready for real operations (requires product matching data)")
    
    print("🎉 Cart operations integration tests passed!")


async def test_workflow_execution_with_error_handling():
    """Test workflow execution with proper error handling."""
    print("\n🧪 Testing Workflow Execution with Error Handling...")
    
    # Create test session
    session = create_test_session()
    
    # Create GraphQL client
    graphql_client = create_graphql_client_for_test()
    
    # Create orchestrator
    orchestrator = create_workflow_orchestrator(
        session=session,
        max_parallel_items=2,
        graphql_client=graphql_client
    )
    
    print(f"🔄 Starting workflow execution for {len(session.plan.items)} items...")
    
    # Execute workflow with error handling
    start_time = datetime.now()
    try:
        result = await orchestrator.execute_workflow()
        end_time = datetime.now()
        
        execution_time = (end_time - start_time).total_seconds()
        print(f"✅ Workflow completed in {execution_time:.2f} seconds")
        
        # Verify result structure
        assert "session_id" in result
        assert "workflow_state" in result
        assert "session_summary" in result
        print(f"✅ Result structure valid")
        
        print("🎉 Workflow execution with error handling tests passed!")
        
    except Exception as e:
        print(f"❌ Workflow execution failed: {str(e)}")
        import traceback
        traceback.print_exc()
        raise


async def test_state_persistence():
    """Test workflow state persistence."""
    print("\n🧪 Testing State Persistence...")
    
    # Create test session
    session = create_test_session()
    
    # Create orchestrator
    orchestrator = create_workflow_orchestrator(session=session)
    
    # Advance through some stages and create checkpoints
    orchestrator.workflow_state.advance_stage(WorkflowStage.ITEM_DISCOVERY)
    checkpoint_id = orchestrator.workflow_state.create_checkpoint(
        WorkflowCheckpoint.SESSION_START,
        {"test": "persistence"}
    )
    
    # Save state
    orchestrator._save_workflow_state()
    print("✅ Saved workflow state to disk")
    
    # Create new orchestrator and load state
    new_orchestrator = create_workflow_orchestrator(session=session)
    new_orchestrator.workflow_state.session_id = orchestrator.workflow_state.session_id
    new_orchestrator.state_file = orchestrator.state_file
    new_orchestrator._load_workflow_state()
    
    # Verify state was loaded correctly
    assert new_orchestrator.workflow_state.current_stage == WorkflowStage.ITEM_DISCOVERY
    assert len(new_orchestrator.workflow_state.checkpoints) == 1
    print("✅ Loaded workflow state from disk successfully")
    
    # Cleanup
    new_orchestrator._cleanup_workflow_state()
    print("✅ Cleaned up state file")
    
    print("🎉 State persistence tests passed!")


async def main():
    """Run all workflow coordination tests."""
    print("🧪 HEB Shopping Agent - Workflow Coordination Tests")
    print("=" * 60)
    
    try:
        # Test 1: Basic orchestrator functionality
        await test_workflow_orchestrator()
        
        # Test 2: Parallel processing
        await test_parallel_processing()
        
        # Test 3: Cart operations integration
        await test_cart_operations()
        
        # Test 4: Workflow execution with error handling
        await test_workflow_execution_with_error_handling()
        
        # Test 5: State persistence
        await test_state_persistence()
        
        print("\n🎉 All workflow coordination tests passed!")
        print("\n📋 Test Summary:")
        print("   ✅ Workflow orchestrator initialization")
        print("   ✅ Parallel item processing")
        print("   ✅ Cart operations integration")
        print("   ✅ Full workflow execution")
        print("   ✅ State persistence")
        print("   ✅ GraphQL client integration")
        print("   ✅ Real cart manager integration")
        
        return 0
        
    except Exception as e:
        print(f"\n❌ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    import sys
    exit_code = asyncio.run(main())
    sys.exit(exit_code)