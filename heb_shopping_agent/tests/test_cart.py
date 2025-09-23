"""
Tests for cart management functionality.

This module tests the cart operations including:
- Add to cart with proper authentication
- Cart operation error handling
- Session expiration handling
- Retry logic and fallback mechanisms
"""

import pytest
import json
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta

from heb_shopping_agent.cart import (
    CartManager, CartItem, CartSummary, CartOperationBuilder,
    create_cart_manager, extract_best_sku_for_cart, calculate_cart_item_price
)
from heb_shopping_agent.models import (
    CartOperation, CartResult, CartOperationType, AuthContext,
    HEBProduct, ProductSKU, ItemPrice, DisplayPrice, Inventory
)
from heb_shopping_agent.graphql_client import HEBGraphQLClient, GraphQLResponse


class TestCartManager:
    """Test cart management operations."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.mock_client = Mock(spec=HEBGraphQLClient)
        self.cart_manager = CartManager(self.mock_client)
        
        # Sample product data
        self.sample_product = HEBProduct(
            id="12345",
            store_id=1,
            display_name="Test Product",
            skus=[
                ProductSKU(
                    id="sku-123",
                    context_prices=[
                        ItemPrice(
                            context="CURBSIDE",
                            is_on_sale=False,
                            price_type="EACH",
                            list_price=DisplayPrice(unit="each", formatted_amount="$2.99", amount=2.99),
                            sale_price=DisplayPrice(unit="each", formatted_amount="$2.99", amount=2.99),
                            unit_list_price=DisplayPrice(unit="each", formatted_amount="$2.99", amount=2.99),
                            unit_sale_price=DisplayPrice(unit="each", formatted_amount="$2.99", amount=2.99)
                        )
                    ],
                    product_availability=["IN_STOCK"],
                    customer_friendly_size="1 each"
                )
            ],
            inventory=Inventory(inventory_state="IN_STOCK"),
            minimum_order_quantity=1,
            maximum_order_quantity=10
        )
    
    def test_add_to_cart_success(self):
        """Test successful add to cart operation."""
        # Mock successful GraphQL response
        success_response = GraphQLResponse(
            success=True,
            data={"cartItemV2": {"id": "cart-item-123"}},
            status_code=200
        )
        self.mock_client.add_to_cart.return_value = success_response
        
        # Mock cart summary response
        cart_response = GraphQLResponse(
            success=True,
            data={
                "items": [
                    {
                        "id": "cart-item-123",
                        "productId": "12345",
                        "skuId": "sku-123",
                        "quantity": 2,
                        "productName": "Test Product",
                        "price": {"amount": 2.99}
                    }
                ],
                "totals": {
                    "total": {"amount": 5.98},
                    "tax": {"amount": 0.48}
                }
            },
            status_code=200
        )
        self.mock_client.get_cart_estimated.return_value = cart_response
        
        # Execute add to cart
        result = self.cart_manager.add_to_cart("12345", "sku-123", 2, "Test Product")
        
        # Verify result
        assert result.success is True
        assert result.cart_item_id == "cart-item-123"
        assert result.error is None
        
        # Verify GraphQL client was called correctly
        self.mock_client.add_to_cart.assert_called_once_with(
            product_id="12345",
            sku_id="sku-123",
            quantity=2,
            user_is_logged_in=True
        )
    
    def test_add_to_cart_authentication_error(self):
        """Test add to cart with authentication error."""
        # Mock authentication error response
        auth_error_response = GraphQLResponse(
            success=False,
            errors=[{"message": "Authentication expired"}],
            status_code=401
        )
        self.mock_client.add_to_cart.return_value = auth_error_response
        
        # Execute add to cart
        result = self.cart_manager.add_to_cart("12345", "sku-123", 1)
        
        # Verify result
        assert result.success is False
        assert "Authentication expired" in result.error
        
        # Should not retry authentication errors
        self.mock_client.add_to_cart.assert_called_once()
    
    def test_add_to_cart_out_of_stock_error(self):
        """Test add to cart with out of stock error."""
        # Mock out of stock error response
        stock_error_response = GraphQLResponse(
            success=False,
            errors=[{"message": "Product is out of stock"}],
            status_code=200
        )
        self.mock_client.add_to_cart.return_value = stock_error_response
        
        # Execute add to cart
        result = self.cart_manager.add_to_cart("12345", "sku-123", 1)
        
        # Verify result
        assert result.success is False
        assert "out of stock" in result.error.lower()
        
        # Should not retry inventory errors
        self.mock_client.add_to_cart.assert_called_once()
    
    def test_add_to_cart_retry_on_network_error(self):
        """Test add to cart retry logic on network errors."""
        # Mock network error followed by success
        network_error_response = GraphQLResponse(
            success=False,
            errors=[{"message": "Network timeout"}],
            status_code=500
        )
        success_response = GraphQLResponse(
            success=True,
            data={"cartItemV2": {"id": "cart-item-123"}},
            status_code=200
        )
        
        self.mock_client.add_to_cart.side_effect = [network_error_response, success_response]
        self.mock_client.get_cart_estimated.return_value = GraphQLResponse(
            success=True,
            data={"items": [], "totals": {"total": {"amount": 0}}},
            status_code=200
        )
        
        # Execute add to cart with shorter delays for testing
        self.cart_manager.retry_delays = [0.1, 0.2]
        result = self.cart_manager.add_to_cart("12345", "sku-123", 1)
        
        # Verify result
        assert result.success is True
        assert result.cart_item_id == "cart-item-123"
        
        # Verify retry occurred
        assert self.mock_client.add_to_cart.call_count == 2
    
    def test_update_cart_item(self):
        """Test updating cart item quantity."""
        # Mock successful update response
        success_response = GraphQLResponse(
            success=True,
            data={"cartItemV2": {"id": "cart-item-123"}},
            status_code=200
        )
        self.mock_client.add_to_cart.return_value = success_response
        
        # Execute update
        result = self.cart_manager.update_cart_item("12345", "sku-123", 3)
        
        # Verify result
        assert result.success is True
        
        # Verify GraphQL client was called with correct parameters
        self.mock_client.add_to_cart.assert_called_once_with(
            product_id="12345",
            sku_id="sku-123",
            quantity=3,
            user_is_logged_in=True
        )
    
    def test_remove_from_cart(self):
        """Test removing item from cart."""
        # Mock successful removal response
        success_response = GraphQLResponse(
            success=True,
            data={"cartItemV2": {"id": "cart-item-123"}},
            status_code=200
        )
        self.mock_client.add_to_cart.return_value = success_response
        
        # Execute removal
        result = self.cart_manager.remove_from_cart("12345", "sku-123")
        
        # Verify result
        assert result.success is True
        
        # Verify GraphQL client was called with quantity 0
        self.mock_client.add_to_cart.assert_called_once_with(
            product_id="12345",
            sku_id="sku-123",
            quantity=0,
            user_is_logged_in=True
        )
    
    def test_get_cart_summary_with_cache(self):
        """Test getting cart summary with caching."""
        # Mock cart response
        cart_response = GraphQLResponse(
            success=True,
            data={
                "items": [
                    {
                        "id": "cart-item-123",
                        "productId": "12345",
                        "skuId": "sku-123",
                        "quantity": 2,
                        "productName": "Test Product",
                        "price": {"amount": 2.99}
                    }
                ],
                "totals": {
                    "total": {"amount": 5.98},
                    "tax": {"amount": 0.48}
                }
            },
            status_code=200
        )
        self.mock_client.get_cart_estimated.return_value = cart_response
        
        # First call should hit the API
        summary1 = self.cart_manager.get_cart_summary()
        assert summary1 is not None
        assert summary1.total_items == 1
        assert summary1.total_quantity == 2
        assert summary1.total == 5.98
        
        # Second call should use cache
        summary2 = self.cart_manager.get_cart_summary()
        assert summary2 is not None
        
        # Should only call API once due to caching
        self.mock_client.get_cart_estimated.assert_called_once()
    
    def test_get_cart_summary_force_refresh(self):
        """Test getting cart summary with forced refresh."""
        # Mock cart response
        cart_response = GraphQLResponse(
            success=True,
            data={"items": [], "totals": {"total": {"amount": 0}}},
            status_code=200
        )
        self.mock_client.get_cart_estimated.return_value = cart_response
        
        # First call
        summary1 = self.cart_manager.get_cart_summary()
        assert summary1 is not None
        
        # Second call with force refresh
        summary2 = self.cart_manager.get_cart_summary(force_refresh=True)
        assert summary2 is not None
        
        # Should call API twice due to force refresh
        assert self.mock_client.get_cart_estimated.call_count == 2
    
    def test_validate_cart_operation(self):
        """Test cart operation validation."""
        # Test valid operation
        validation = self.cart_manager.validate_cart_operation(
            self.sample_product, 
            self.sample_product.skus[0], 
            2
        )
        
        assert validation["valid"] is True
        assert len(validation["issues"]) == 0
        assert validation["can_proceed"] is True
    
    def test_validate_cart_operation_out_of_stock(self):
        """Test cart operation validation with out of stock product."""
        # Create out of stock product
        out_of_stock_product = HEBProduct(
            id="12345",
            store_id=1,
            display_name="Out of Stock Product",
            skus=[self.sample_product.skus[0]],
            inventory=Inventory(inventory_state="OUT_OF_STOCK")
        )
        
        validation = self.cart_manager.validate_cart_operation(
            out_of_stock_product,
            out_of_stock_product.skus[0],
            1
        )
        
        assert validation["valid"] is False
        assert len(validation["issues"]) > 0
        assert "out of stock" in validation["issues"][0].lower()
        assert validation["can_proceed"] is False
    
    def test_validate_cart_operation_quantity_limits(self):
        """Test cart operation validation with quantity limits."""
        # Test below minimum quantity
        validation = self.cart_manager.validate_cart_operation(
            self.sample_product,
            self.sample_product.skus[0],
            0  # Below minimum of 1
        )
        
        assert validation["valid"] is False
        assert any("minimum" in issue.lower() for issue in validation["issues"])
        
        # Test above maximum quantity
        validation = self.cart_manager.validate_cart_operation(
            self.sample_product,
            self.sample_product.skus[0],
            15  # Above maximum of 10
        )
        
        assert validation["valid"] is False
        assert any("maximum" in issue.lower() for issue in validation["issues"])


class TestCartOperationBuilder:
    """Test cart operation builder."""
    
    def test_build_valid_operation(self):
        """Test building valid cart operation."""
        builder = CartOperationBuilder()
        operation = (builder
                    .product("12345")
                    .sku("sku-123")
                    .quantity(2)
                    .operation_type(CartOperationType.ADD)
                    .build())
        
        assert operation.product_id == "12345"
        assert operation.sku_id == "sku-123"
        assert operation.quantity == 2
        assert operation.type == CartOperationType.ADD
        assert operation.user_is_logged_in is True
    
    def test_build_missing_product_id(self):
        """Test building operation without product ID."""
        builder = CartOperationBuilder()
        
        with pytest.raises(ValueError, match="Product ID is required"):
            builder.sku("sku-123").build()
    
    def test_build_missing_sku_id(self):
        """Test building operation without SKU ID."""
        builder = CartOperationBuilder()
        
        with pytest.raises(ValueError, match="SKU ID is required"):
            builder.product("12345").build()


class TestCartUtilities:
    """Test cart utility functions."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.sample_product = HEBProduct(
            id="12345",
            store_id=1,
            display_name="Test Product",
            skus=[
                ProductSKU(
                    id="sku-123",
                    context_prices=[
                        ItemPrice(
                            context="CURBSIDE",
                            is_on_sale=False,
                            price_type="EACH",
                            list_price=DisplayPrice(unit="each", formatted_amount="$2.99", amount=2.99),
                            sale_price=DisplayPrice(unit="each", formatted_amount="$2.99", amount=2.99),
                            unit_list_price=DisplayPrice(unit="each", formatted_amount="$2.99", amount=2.99),
                            unit_sale_price=DisplayPrice(unit="each", formatted_amount="$2.99", amount=2.99)
                        ),
                        ItemPrice(
                            context="ONLINE",
                            is_on_sale=True,
                            price_type="EACH",
                            list_price=DisplayPrice(unit="each", formatted_amount="$3.49", amount=3.49),
                            sale_price=DisplayPrice(unit="each", formatted_amount="$2.79", amount=2.79),
                            unit_list_price=DisplayPrice(unit="each", formatted_amount="$3.49", amount=3.49),
                            unit_sale_price=DisplayPrice(unit="each", formatted_amount="$2.79", amount=2.79)
                        )
                    ],
                    product_availability=["IN_STOCK"],
                    customer_friendly_size="1 each"
                )
            ]
        )
    
    def test_extract_best_sku_for_cart(self):
        """Test extracting best SKU for cart operations."""
        # Test with preferred context
        sku = extract_best_sku_for_cart(self.sample_product, "CURBSIDE")
        assert sku is not None
        assert sku.id == "sku-123"
        
        # Test with different preferred context
        sku = extract_best_sku_for_cart(self.sample_product, "ONLINE")
        assert sku is not None
        assert sku.id == "sku-123"
    
    def test_extract_best_sku_no_skus(self):
        """Test extracting SKU from product with no SKUs."""
        empty_product = HEBProduct(
            id="12345",
            store_id=1,
            display_name="Empty Product",
            skus=[]
        )
        
        sku = extract_best_sku_for_cart(empty_product)
        assert sku is None
    
    def test_calculate_cart_item_price(self):
        """Test calculating cart item price."""
        sku = self.sample_product.skus[0]
        
        # Test with CURBSIDE context
        price = calculate_cart_item_price(sku, 2, "CURBSIDE")
        assert price == 5.98  # 2.99 * 2
        
        # Test with ONLINE context (on sale)
        price = calculate_cart_item_price(sku, 3, "ONLINE")
        assert price == 8.37  # 2.79 * 3
    
    def test_calculate_cart_item_price_no_pricing(self):
        """Test calculating price with no pricing information."""
        empty_sku = ProductSKU(
            id="empty-sku",
            context_prices=[],
            product_availability=["IN_STOCK"],
            customer_friendly_size="1 each"
        )
        
        price = calculate_cart_item_price(empty_sku, 1)
        assert price is None
    
    def test_create_cart_manager(self):
        """Test cart manager factory function."""
        mock_client = Mock(spec=HEBGraphQLClient)
        cart_manager = create_cart_manager(mock_client)
        
        assert isinstance(cart_manager, CartManager)
        assert cart_manager.client is mock_client


if __name__ == "__main__":
    pytest.main([__file__])