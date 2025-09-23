#!/usr/bin/env python3
"""
Example script showing how to use the workflow orchestrator with real cart operations.

This demonstrates the two usage patterns:

1. With real cart operations:
   graphql_client = HEBGraphQLClient(...)
   orchestrator = create_workflow_orchestrator(session, graphql_client=graphql_client)

2. Fallback mode (simulation):
   orchestrator = create_workflow_orchestrator(session)
"""

import asyncio
import os
from datetime import datetime

from heb_shopping_agent.models import (
    GroceryPlan, GroceryItem, ShoppingSession, SessionState,
    FulfillmentConfig, ShoppingPreferences, SubstitutionPolicy, PostProcessingConfig
)
from heb_shopping_agent.workflow import create_workflow_orchestrator
from heb_shopping_agent.graphql_client import create_authenticated_client, create_unauthenticated_client


def create_sample_session():
    """Create a sample shopping session for testing."""
    
    # Sample grocery items
    items = [
        GroceryItem(
            name="Organic Bananas",
            category="Produce",
            quantity=1,
            target_size="1 bunch",
            query="organic bananas"
        ),
        GroceryItem(
            name="2% Milk",
            category="Dairy",
            quantity=1,
            target_size="1/2 gallon",
            query="2% milk half gallon"
        )
    ]
    
    # Required configurations
    fulfillment = FulfillmentConfig(
        type="curbside_or_delivery",
        store_selection="auto",
        zip_fallback="78701"
    )
    
    preferences = ShoppingPreferences()
    substitutions_policy = SubstitutionPolicy()
    post_processing = PostProcessingConfig()
    
    # Create plan
    plan = GroceryPlan(
        plan_version="1.0",
        merchant="HEB",
        fulfillment=fulfillment,
        preferences=preferences,
        substitutions_policy=substitutions_policy,
        items=items,
        post_processing=post_processing
    )
    
    # Create session
    session = ShoppingSession(
        session_id=f"example-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
        plan=plan,
        state=SessionState()
    )
    
    return session


async def example_with_real_cart_operations():
    """Example: Using workflow orchestrator with real cart operations."""
    
    print("🛒 Example: Workflow with REAL cart operations")
    print("=" * 50)
    
    # Get HEB authentication cookies (you would set this in your environment)
    heb_cookies = os.getenv('HEB_COOKIES')
    
    if not heb_cookies:
        print("❌ No HEB_COOKIES environment variable found")
        print("   Set HEB_COOKIES='your_cookies_here' to test real cart operations")
        return False
    
    try:
        # Create authenticated GraphQL client
        print("1. Creating authenticated GraphQL client...")
        graphql_client = create_authenticated_client(heb_cookies)
        print("   ✅ Authenticated GraphQL client created")
        
        # Create session
        print("2. Creating shopping session...")
        session = create_sample_session()
        print(f"   ✅ Session created: {session.session_id}")
        
        # Create workflow orchestrator with GraphQL client for REAL cart operations
        print("3. Creating workflow orchestrator with real cart operations...")
        orchestrator = create_workflow_orchestrator(
            session,
            graphql_client=graphql_client
        )
        
        # Verify cart manager was created
        if orchestrator.cart_manager:
            print("   ✅ Real cart manager initialized")
            print("   🔥 Cart operations will use actual HEB cart API")
        else:
            print("   ❌ Cart manager not initialized")
            return False
        
        # Execute workflow
        print("4. Executing workflow...")
        result = await orchestrator.execute_workflow()
        
        print("   ✅ Workflow completed successfully")
        print(f"   📊 Session: {result.get('session_id', 'Unknown')}")
        print(f"   📊 Completion rate: {result.get('session_summary', {}).get('completion_rate', 0):.1f}%")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Error: {str(e)}")
        return False


async def example_with_fallback_mode():
    """Example: Using workflow orchestrator in fallback (simulation) mode."""
    
    print("\\n🔄 Example: Workflow in FALLBACK mode (simulation)")
    print("=" * 50)
    
    try:
        # Create session
        print("1. Creating shopping session...")
        session = create_sample_session()
        print(f"   ✅ Session created: {session.session_id}")
        
        # Create workflow orchestrator WITHOUT GraphQL client for simulation mode
        print("2. Creating workflow orchestrator in fallback mode...")
        orchestrator = create_workflow_orchestrator(session)
        
        # Verify no cart manager (simulation mode)
        if not orchestrator.cart_manager:
            print("   ✅ No cart manager (simulation mode)")
            print("   🔄 Cart operations will be SIMULATED")
        else:
            print("   ⚠️  Unexpected: Cart manager was created")
        
        # Execute workflow
        print("3. Executing workflow...")
        result = await orchestrator.execute_workflow()
        
        print("   ✅ Workflow completed successfully")
        print(f"   📊 Session: {result.get('session_id', 'Unknown')}")
        print(f"   📊 Completion rate: {result.get('session_summary', {}).get('completion_rate', 0):.1f}%")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Error: {str(e)}")
        return False


async def example_with_unauthenticated_client():
    """Example: Using workflow orchestrator with unauthenticated client."""
    
    print("\\n🔓 Example: Workflow with UNAUTHENTICATED client")
    print("=" * 50)
    
    try:
        # Create unauthenticated GraphQL client
        print("1. Creating unauthenticated GraphQL client...")
        graphql_client = create_unauthenticated_client()
        print("   ✅ Unauthenticated GraphQL client created")
        
        # Create session
        print("2. Creating shopping session...")
        session = create_sample_session()
        print(f"   ✅ Session created: {session.session_id}")
        
        # Create workflow orchestrator with unauthenticated client
        print("3. Creating workflow orchestrator with unauthenticated client...")
        orchestrator = create_workflow_orchestrator(
            session,
            graphql_client=graphql_client
        )
        
        # Verify cart manager behavior with unauthenticated client
        if orchestrator.cart_manager:
            print("   ✅ Cart manager created with unauthenticated client")
            print("   ⚠️  Cart operations will likely fail without authentication")
        else:
            print("   ❌ Cart manager not initialized")
        
        # Execute workflow
        print("4. Executing workflow...")
        result = await orchestrator.execute_workflow()
        
        print("   ✅ Workflow completed successfully")
        print(f"   📊 Session: {result.get('session_id', 'Unknown')}")
        print(f"   📊 Completion rate: {result.get('session_summary', {}).get('completion_rate', 0):.1f}%")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Error: {str(e)}")
        return False


async def main():
    """Run all examples."""
    
    print("🧪 HEB Shopping Agent - Workflow Cart Integration Examples")
    print("=" * 65)
    
    # Example 1: Try real cart operations (if authentication available)
    real_cart_success = await example_with_real_cart_operations()
    
    # Example 2: Fallback mode (simulation)
    fallback_success = await example_with_fallback_mode()
    
    # Example 3: Unauthenticated client
    unauth_success = await example_with_unauthenticated_client()
    
    # Summary
    print("\\n📋 Examples Summary:")
    print("=" * 30)
    print("✅ Real cart operations: PASSED" if real_cart_success else "❌ Real cart operations: FAILED (expected without HEB_COOKIES)")
    print("✅ Fallback mode: PASSED" if fallback_success else "❌ Fallback mode: FAILED")
    print("✅ Unauthenticated client: PASSED" if unauth_success else "❌ Unauthenticated client: FAILED")
    
    print("\\n💡 Usage Patterns Demonstrated:")
    print("   1. With real cart operations:")
    print("      graphql_client = create_authenticated_client(cookies)")
    print("      orchestrator = create_workflow_orchestrator(session, graphql_client=graphql_client)")
    print()
    print("   2. Fallback mode (simulation):")
    print("      orchestrator = create_workflow_orchestrator(session)")
    print()
    print("   3. With unauthenticated client:")
    print("      graphql_client = create_unauthenticated_client()")
    print("      orchestrator = create_workflow_orchestrator(session, graphql_client=graphql_client)")
    
    print("\\n🔐 To test real cart operations:")
    print("   export HEB_COOKIES='your_heb_authentication_cookies_here'")
    print("   python example_workflow_cart_integration.py")
    
    return 0 if (fallback_success and unauth_success) else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    exit(exit_code)