#!/usr/bin/env python3
"""
Test script for HEB Shopping Agent workflow orchestration.

This script tests the basic workflow with a single item to validate
the end-to-end orchestration capabilities.
"""

import json
from heb_shopping_agent import HEBShoppingAgent

def test_single_item_workflow():
    """Test workflow with a single item (English cucumbers)."""
    
    print("🛒 Testing HEB Shopping Agent Workflow Orchestration")
    print("=" * 60)
    
    # Create agent
    agent = HEBShoppingAgent()
    
    # Test 1: Load grocery plan
    print("\n1. Loading grocery plan...")
    load_result = agent.load_grocery_plan("examples/single_item_test.json")
    print(f"   Result: {load_result}")
    
    # Test 2: Initialize session
    print("\n2. Initializing session...")
    session_result = agent.initialize_session("examples/single_item_test.json")
    print(f"   Result: {session_result}")
    
    # Test 3: Get session status
    print("\n3. Getting session status...")
    status_result = agent.get_session_status()
    print(f"   Result: {status_result}")
    
    # Test 4: Get workflow status
    print("\n4. Getting workflow status...")
    workflow_result = agent.get_workflow_status()
    print(f"   Result: {workflow_result}")
    
    # Test 5: Search for products (without authentication)
    print("\n5. Searching for English cucumbers...")
    search_result = agent.search_products_by_query("english cucumber", max_pages=1)
    print(f"   Found {search_result.get('products_found', 0)} products")
    if search_result.get('products'):
        print(f"   First product: {search_result['products'][0].get('name', 'Unknown')}")
    
    # Test 6: Test single item workflow (new method)
    print("\n6. Testing single item workflow...")
    single_item_result = agent.execute_single_item_workflow("English cucumbers", "Produce")
    print(f"   Single item result: {single_item_result}")
    
    # Test 7: Execute complete workflow using Strands agent
    print("\n7. Executing complete workflow with Strands agent...")
    workflow_result = agent.execute_shopping_plan("examples/single_item_test.json")
    print(f"   Workflow result: {workflow_result}")
    
    # Test 8: Fallback to orchestrated workflow
    print("\n8. Testing orchestrated workflow (fallback)...")
    orchestrated_result = agent.execute_orchestrated_workflow("examples/single_item_test.json")
    print(f"   Orchestrated status: {orchestrated_result.get('status', 'unknown')}")
    print(f"   Summary: {orchestrated_result.get('summary', {})}")
    
    # Test 9: Generate shopping report
    print("\n9. Generating shopping report...")
    report_result = agent.generate_shopping_report()
    print(f"   Report status: {report_result.get('status', 'unknown')}")
    
    print("\n" + "=" * 60)
    print("✅ Workflow orchestration test completed!")
    
    return orchestrated_result

def test_workflow_error_handling():
    """Test workflow error handling with invalid inputs."""
    
    print("\n🔧 Testing Error Handling")
    print("-" * 40)
    
    agent = HEBShoppingAgent()
    
    # Test invalid plan path
    print("\n1. Testing invalid plan path...")
    result = agent.load_grocery_plan("nonexistent.json")
    print(f"   Error handling: {'✅' if 'error' in result else '❌'}")
    
    # Test session operations without initialization
    print("\n2. Testing operations without session...")
    result = agent.get_session_status()
    print(f"   Error handling: {'✅' if 'error' in result else '❌'}")
    
    print("\n✅ Error handling tests completed!")

def main():
    """Run all workflow tests."""
    try:
        # Test basic workflow
        workflow_result = test_single_item_workflow()
        
        # Test error handling
        test_workflow_error_handling()
        
        # Summary
        print(f"\n🎯 Final Result:")
        print(f"   Workflow executed: {'✅' if workflow_result.get('status') == 'completed' else '⚠️'}")
        print(f"   Items processed: {workflow_result.get('summary', {}).get('processed_items', 0)}")
        print(f"   Success rate: {workflow_result.get('summary', {}).get('completion_rate', 0):.1f}%")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {str(e)}")
        return False

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)