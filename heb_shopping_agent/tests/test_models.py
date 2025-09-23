#!/usr/bin/env python3
"""
Basic tests for HEB Shopping Agent models.

This script validates that the Pydantic models can correctly parse
the example grocery plan and HEB API response structures.
"""

import json
from pathlib import Path
from heb_shopping_agent.models import (
    GroceryPlan, HEBProduct, ProductMatch, ShoppingSession, 
    SessionState, AuthContext, ConfirmationRequest, CartResult
)

def test_grocery_plan_parsing():
    """Test parsing of the example grocery plan."""
    print("Testing grocery plan parsing...")
    
    plan_path = Path("examples/grocery.json")
    if not plan_path.exists():
        print("❌ Example grocery plan not found")
        return False
    
    try:
        with open(plan_path, 'r') as f:
            plan_data = json.load(f)
        
        plan = GroceryPlan(**plan_data)
        
        # Validate key fields
        assert plan.plan_version == "1.0"
        assert plan.merchant == "HEB"
        assert len(plan.items) > 0
        assert plan.fulfillment.type in ["curbside_or_delivery", "pickup", "delivery"]
        assert plan.preferences.prefer_store_brands is not None
        assert plan.substitutions_policy.allow_brand_subs is not None
        
        print(f"✓ Successfully parsed grocery plan with {len(plan.items)} items")
        return True
        
    except Exception as e:
        print(f"❌ Error parsing grocery plan: {e}")
        return False

def test_heb_product_model():
    """Test HEB product model with example data."""
    print("Testing HEB product model...")
    
    try:
        # Example product data from HEB-JSON.md
        product_data = {
            "id": "8539021",
            "store_id": 477,
            "shopping_context": "CURBSIDE_PICKUP",
            "display_name": "H-E-B Organics Fresh Celery Sticks",
            "full_display_name": "H-E-B Organics Fresh Celery Sticks, 20 oz",
            "inventory": {"inventory_state": "IN_STOCK"},
            "brand": {"name": "H-E-B Organics", "is_own_brand": True},
            "product_page_url": "/product-detail/h-e-b-organics-fresh-celery-sticks-20-oz/8539021",
            "skus": [{
                "id": "4122070757",
                "context_prices": [{
                    "context": "ONLINE",
                    "is_on_sale": False,
                    "price_type": "EACH",
                    "list_price": {"unit": "each", "formatted_amount": "$3.98", "amount": 3.98},
                    "sale_price": {"unit": "each", "formatted_amount": "$3.98", "amount": 3.98},
                    "unit_list_price": {"unit": "oz", "formatted_amount": "$0.20", "amount": 0.2},
                    "unit_sale_price": {"unit": "oz", "formatted_amount": "$0.20", "amount": 0.2}
                }],
                "product_availability": ["IN_STORE", "CURBSIDE_PICKUP"],
                "customer_friendly_size": "20 oz"
            }]
        }
        
        product = HEBProduct(**product_data)
        
        # Validate key fields
        assert product.id == "8539021"
        assert product.display_name == "H-E-B Organics Fresh Celery Sticks"
        assert len(product.skus) == 1
        assert product.skus[0].customer_friendly_size == "20 oz"
        assert product.brand.is_own_brand is True
        
        print("✓ Successfully parsed HEB product model")
        return True
        
    except Exception as e:
        print(f"❌ Error parsing HEB product: {e}")
        return False

def test_session_models():
    """Test shopping session and state models."""
    print("Testing session models...")
    
    try:
        # Create auth context
        auth_context = AuthContext(
            device_id="test-device-id",
            cookies={"HEB_AMP_DEVICE_ID": "test-device-id"},
            headers={"content-type": "application/json"}
        )
        
        # Create session state
        session_state = SessionState(
            current_item_index=0,
            total_items=10,
            auth_context=auth_context
        )
        
        # Validate
        assert session_state.current_item_index == 0
        assert session_state.total_items == 10
        assert session_state.auth_context.device_id == "test-device-id"
        
        print("✓ Successfully created session models")
        return True
        
    except Exception as e:
        print(f"❌ Error creating session models: {e}")
        return False

def test_all_models():
    """Run all model tests."""
    print("HEB Shopping Agent - Model Tests")
    print("=" * 40)
    
    tests = [
        test_grocery_plan_parsing,
        test_heb_product_model,
        test_session_models
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
        print()
    
    print("=" * 40)
    print(f"Tests passed: {passed}/{total}")
    
    if passed == total:
        print("✅ All model tests passed!")
        return True
    else:
        print("❌ Some tests failed")
        return False

if __name__ == "__main__":
    test_all_models()