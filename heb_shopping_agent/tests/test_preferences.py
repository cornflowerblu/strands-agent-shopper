#!/usr/bin/env python3
"""
Test script for HEB Shopping Agent preferences and substitution policies.

This script tests how the agent applies shopping preferences and policies
during product matching and confirmation workflows.
"""

import json
from heb_shopping_agent import HEBShoppingAgent

def test_preferences_application():
    """Test how preferences and policies are applied during shopping."""
    
    print("🎯 Testing Preferences and Substitution Policies")
    print("=" * 130)
    
    # Create agent
    agent = HEBShoppingAgent()
    
    # Test with the full grocery.json that has rich preferences
    print("\n1. Loading grocery plan with preferences...")
    load_result = agent.load_grocery_plan("examples/grocery.json")
    print(f"   Result: {load_result}")
    
    # Initialize session
    print("\n2. Initializing session...")
    session_result = agent.initialize_session("examples/grocery.json")
    print(f"   Result: {session_result}")
    
    # Explain preferences and policies
    print("\n3. Explaining preferences and policies...")
    prefs_result = agent.explain_preferences_and_policies()
    if prefs_result.get('status') == 'success':
        explanation = prefs_result['explanation']
        
        print("   Shopping Preferences:")
        print(f"     - Store brands: {explanation['shopping_preferences']['store_brands']}")
        print(f"     - Budget mode: {explanation['shopping_preferences']['budget_mode']}")
        print(f"     - Human approval: {explanation['shopping_preferences']['human_approval']}")
        print(f"     - Special notes: {len(explanation['shopping_preferences']['special_notes'])} notes")
        
        print("   Substitution Policies:")
        print(f"     - Brand substitutions: {explanation['substitution_policies']['brand_substitutions']}")
        print(f"     - Size variation limit: {explanation['substitution_policies']['size_variation_limit']}")
        print(f"     - Always confirm: {explanation['substitution_policies']['always_confirm_items']}")
        
        print("   Special Notes:")
        for note in explanation['shopping_preferences']['special_notes']:
            print(f"     - {note}")
    
    # Test item matching with preferences (using exact names from grocery.json)
    test_items = ["English cucumbers", "Salmon fillets (skin-on)", "Feta cheese (block)", "Greek dressing (backup)"]
    
    for item_name in test_items:
        print(f"\n4. Testing item matching for '{item_name}'...")
        preview_result = agent.preview_item_matching(item_name)
        
        if preview_result.get('status') == 'success':
            print(f"   Search query: {preview_result['search_query']}")
            print(f"   Products found: {preview_result['products_found']}")
            
            best_match = preview_result['best_match']
            if best_match['name']:
                print(f"   Best match: {best_match['name']}")
                print(f"   Brand: {best_match['brand']}")
                print(f"   Preference bonus: {best_match['preference_bonus']}")
            
            print(f"   Requires confirmation: {preview_result['requires_confirmation']}")
            if preview_result['confirmation_reasons']:
                print(f"   Confirmation reasons:")
                for reason in preview_result['confirmation_reasons']:
                    print(f"     - {reason}")
            
            # Show relevant preference notes
            relevant_notes = preview_result['preference_application']['relevant_notes']
            if relevant_notes:
                print(f"   Relevant preference notes:")
                for note in relevant_notes:
                    print(f"     - {note}")
        else:
            print(f"   Error: {preview_result.get('error', 'Unknown error')}")
    
    print("\n" + "=" * 60)
    print("✅ Preferences and policies test completed!")
    
    return prefs_result

def test_confirmation_logic():
    """Test confirmation requirement logic."""
    
    print("\n🔍 Testing Confirmation Logic")
    print("-" * 40)
    
    agent = HEBShoppingAgent()
    
    # Initialize with grocery plan
    agent.initialize_session("examples/grocery.json")
    
    # Test items that should require confirmation (using exact names from grocery.json)
    high_value_items = ["Salmon fillets (skin-on)", "Ribeye or Strip Steaks", "Shrimp (precooked ok)"]
    
    for item_name in high_value_items:
        print(f"\n   Testing confirmation for '{item_name}'...")
        preview_result = agent.preview_item_matching(item_name)
        
        if preview_result.get('status') == 'success':
            requires_confirmation = preview_result['requires_confirmation']
            reasons = preview_result['confirmation_reasons']
            
            print(f"     Requires confirmation: {'✅' if requires_confirmation else '❌'}")
            if reasons:
                print(f"     Reasons: {', '.join(reasons)}")
        else:
            print(f"     Could not test (item not found in plan)")
    
    print("\n✅ Confirmation logic test completed!")

def test_preference_notes_application():
    """Test how specific preference notes are applied."""
    
    print("\n📝 Testing Preference Notes Application")
    print("-" * 40)
    
    agent = HEBShoppingAgent()
    agent.initialize_session("examples/grocery.json")
    
    # Test specific preference scenarios (using exact names from grocery.json)
    preference_scenarios = [
        ("Feta cheese (block)", "Should prefer block over crumbled"),
        ("Salmon fillets (skin-on)", "Should prefer skin-on"),
        ("Greek dressing (backup)", "Should consider backup size preferences")
    ]
    
    for item_keyword, expectation in preference_scenarios:
        print(f"\n   Testing '{item_keyword}' preferences...")
        print(f"   Expectation: {expectation}")
        
        # Find matching item in plan (exact match)
        matching_items = []
        if agent.session:
            for item in agent.session.plan.items:
                if item.name == item_keyword:
                    matching_items.append(item.name)
        
        if matching_items:
            for item_name in matching_items[:1]:  # Test first match
                preview_result = agent.preview_item_matching(item_name)
                if preview_result.get('status') == 'success':
                    relevant_notes = preview_result['preference_application']['relevant_notes']
                    preference_bonus = preview_result['best_match']['preference_bonus']
                    
                    print(f"     Item: {item_name}")
                    print(f"     Preference bonus: {preference_bonus}")
                    print(f"     Relevant notes: {relevant_notes}")
        else:
            print(f"     No items found matching '{item_keyword}'")
    
    print("\n✅ Preference notes test completed!")

def main():
    """Run all preference and policy tests."""
    try:
        # Test basic preferences application
        prefs_result = test_preferences_application()
        
        # Test confirmation logic
        test_confirmation_logic()
        
        # Test preference notes application
        test_preference_notes_application()
        
        # Summary
        print(f"\n🎯 Final Summary:")
        print(f"   Preferences loaded: {'✅' if prefs_result.get('status') == 'success' else '❌'}")
        print(f"   Active preference notes: {prefs_result.get('active_preferences_count', 0)}")
        print(f"   Confirmation triggers: {prefs_result.get('confirmation_triggers', 0)}")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)