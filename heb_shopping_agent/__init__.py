"""
HEB Shopping Agent - A semi-autonomous shopping agent for HEB.com using the Strands SDK.

This package provides intelligent grocery shopping automation with support for:
- Comprehensive grocery plan processing
- Multi-pathway product discovery (GraphQL, search, HTML parsing)
- Intelligent product matching and substitution
- User confirmation workflows
- Cart management and session state
"""

__version__ = "1.0.0"
__author__ = "HEB Shopping Agent"

from .models import (
    GroceryPlan,
    GroceryItem,
    HEBProduct,
    ProductMatch,
    ShoppingSession,
    SessionState,
    AuthContext,
    CartOperation,
    CartResult
)

from .agent import HEBShoppingAgent
from .graphql_client import (
    HEBGraphQLClient,
    HEBProductDiscovery,
    create_authenticated_client,
    create_unauthenticated_client
)
from .search_discovery import (
    HEBSearchDiscovery,
    create_search_discovery,
    create_authenticated_search_discovery
)
from .cart import (
    CartManager,
    create_cart_manager,
    extract_best_sku_for_cart,
    calculate_cart_item_price
)

__all__ = [
    "GroceryPlan",
    "GroceryItem", 
    "HEBProduct",
    "ProductMatch",
    "ShoppingSession",
    "SessionState",
    "AuthContext",
    "CartOperation",
    "CartResult",
    "HEBShoppingAgent",
    "HEBGraphQLClient",
    "HEBProductDiscovery",
    "create_authenticated_client",
    "create_unauthenticated_client",
    "HEBSearchDiscovery",
    "create_search_discovery",
    "create_authenticated_search_discovery",
    "CartManager",
    "create_cart_manager",
    "extract_best_sku_for_cart",
    "calculate_cart_item_price"
]