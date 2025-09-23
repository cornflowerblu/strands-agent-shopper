"""
Core data models for the HEB Shopping Agent.

This module defines Pydantic models for:
- Grocery plan schema and items
- HEB API response structures
- Shopping session state management
- Product matching and evaluation results
"""

from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any, Literal, Union
from datetime import datetime
from enum import Enum


# Grocery Plan Models
class FulfillmentConfig(BaseModel):
    """Configuration for order fulfillment preferences."""
    type: Literal['curbside_or_delivery', 'pickup', 'delivery']
    store_selection: Literal['ask_user_first', 'auto', 'fixed']
    zip_fallback: str


class ShoppingPreferences(BaseModel):
    """User shopping preferences and constraints."""
    prefer_store_brands: bool = True
    budget_mode: Literal['good_value_not_ultra_premium', 'premium', 'budget'] = 'good_value_not_ultra_premium'
    require_human_approval_before_checkout: bool = True
    units: Literal['US', 'metric'] = 'US'
    notes: List[str] = Field(default_factory=list)


class SubstitutionPolicy(BaseModel):
    """Policy configuration for product substitutions."""
    allow_brand_subs: bool = True
    allow_size_subs_within_percent: int = 25
    must_confirm_alcohol_or_age_restricted: bool = True
    must_confirm_price_delta_percent: int = 15
    always_ask_for: List[str] = Field(default_factory=list)


class PostProcessingConfig(BaseModel):
    """Configuration for post-processing artifacts and checkpoints."""
    human_checkpoints: List[str] = Field(default_factory=list)
    artifacts: List[str] = Field(default_factory=list)


class GroceryItem(BaseModel):
    """Individual grocery item specification."""
    category: str
    name: str
    query: str
    target_size: str
    quantity: int
    notes: Optional[str] = None
    acceptable_subs: Optional[List[str]] = None
    optional: Optional[bool] = False
    require_confirm: Optional[bool] = False
    pack_size: Optional[str] = None
    in_store_preference: Optional[bool] = False  # True if user prefers to shop for this in-store


class RecipeMapping(BaseModel):
    """Recipe to grocery item mapping."""
    key_items: List[str]


class GroceryPlan(BaseModel):
    """Complete grocery shopping plan with metadata."""
    plan_version: str
    merchant: str
    fulfillment: FulfillmentConfig
    preferences: ShoppingPreferences
    substitutions_policy: SubstitutionPolicy
    items: List[GroceryItem]
    recipes_map: Optional[Dict[str, RecipeMapping]] = None
    post_processing: PostProcessingConfig


# HEB API Response Models
class DisplayPrice(BaseModel):
    """Price display information from HEB API."""
    unit: str
    formatted_amount: str
    amount: float


class ItemPrice(BaseModel):
    """Pricing context for different fulfillment types."""
    context: Literal['ONLINE', 'CURBSIDE']
    is_on_sale: bool
    is_price_cut: Optional[bool] = False
    price_type: Literal['EACH', 'WEIGHT']
    list_price: DisplayPrice
    sale_price: DisplayPrice
    unit_list_price: DisplayPrice
    unit_sale_price: DisplayPrice


class ProductSKU(BaseModel):
    """Product SKU information from HEB API."""
    id: str
    context_prices: List[ItemPrice]
    product_availability: List[str]
    customer_friendly_size: str
    weight_selection_increments: Optional[List[Any]] = Field(default_factory=list)


class ProductBrand(BaseModel):
    """Product brand information."""
    name: str
    is_own_brand: bool


class ProductCategory(BaseModel):
    """Product category information."""
    id: str
    name: str


class ProductLocation(BaseModel):
    """Physical location of product in store."""
    location: str


class Inventory(BaseModel):
    """Product inventory status."""
    inventory_state: Literal['IN_STOCK', 'OUT_OF_STOCK', 'LIMITED_STOCK']


class ProductImage(BaseModel):
    """Product image URL and size information."""
    url: str
    size: Literal['SMALL', 'MEDIUM', 'LARGE']


class Availability(BaseModel):
    """Product availability information."""
    schedule: Optional[Any] = None
    unavailability_reasons: List[str] = Field(default_factory=list)


class AnalyticsProductProperties(BaseModel):
    """Analytics properties for product tracking."""
    is_cross_sell: bool = False
    is_every_day_low_price: bool = False
    is_limited_time_offer: bool = False
    is_own_brand_upsell: bool = False


class HEBProduct(BaseModel):
    """Complete HEB product information from API responses."""
    id: str
    store_id: int
    shopping_context: Optional[str] = None
    display_name: str
    decoded_display_name: Optional[str] = None
    full_display_name: Optional[str] = None
    full_category_hierarchy: Optional[str] = None
    minimum_order_quantity: Optional[int] = 1
    maximum_order_quantity: Optional[int] = 20
    best_available: Optional[bool] = False
    on_ad: Optional[bool] = False
    is_new: Optional[bool] = False
    priced_by_weight: Optional[bool] = False
    show_coupon_flag: Optional[bool] = False
    in_assortment: Optional[bool] = True
    product_location: Optional[ProductLocation] = None
    past_purchase_info: Optional[Any] = None
    purchase_preference_list: Optional[Any] = None
    inventory: Optional[Inventory] = None
    brand: Optional[ProductBrand] = None
    product_category: Optional[ProductCategory] = None
    product_image_urls: List[ProductImage] = Field(default_factory=list)
    product_page_url: Optional[str] = None
    skus: List[ProductSKU] = Field(default_factory=list)
    product_placement_context: Optional[Any] = None
    analytics_product_properties: Optional[AnalyticsProductProperties] = None
    availability: Optional[Availability] = None
    carousel_image_urls: Optional[List[str]] = Field(default_factory=list)


# Product Discovery and Matching Models
class SimpleProduct(BaseModel):
    """Simplified product model for agent use."""
    id: str
    name: str
    brand: Optional[str] = None
    category: Optional[str] = None
    in_stock: bool = True
    price: Optional[float] = None
    size: Optional[str] = None
    product_url: Optional[str] = None
    image_url: Optional[str] = None
    sku_id: Optional[str] = None


class ProductDiscoveryResult(BaseModel):
    """Result from product discovery operations."""
    products: List[HEBProduct]
    source: Literal['graphql', 'search', 'html', 'robots_blocked', 'error']
    confidence: float
    search_query: str
    timestamp: datetime = Field(default_factory=datetime.now)


class SimpleProductDiscoveryResult(BaseModel):
    """Simplified result for agent use."""
    products: List[SimpleProduct]
    source: Literal['graphql', 'search', 'html', 'robots_blocked', 'error']
    confidence: float
    search_query: str
    timestamp: datetime = Field(default_factory=datetime.now)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class SubstitutionType(str, Enum):
    """Types of product substitutions."""
    NONE = "none"
    BRAND = "brand"
    SIZE = "size"
    BOTH = "both"


class ProductMatch(BaseModel):
    """Product match evaluation result."""
    product: HEBProduct
    sku: ProductSKU
    match_score: float = Field(ge=0.0, le=1.0)
    match_reasons: List[str] = Field(default_factory=list)
    price_context: Dict[str, Any] = Field(default_factory=dict)
    substitution_type: SubstitutionType = SubstitutionType.NONE
    price_delta: Optional[float] = None
    confirmation_required: bool = False
    confirmation_reason: Optional[str] = None


class MatchingResult(BaseModel):
    """Complete matching result for a grocery item."""
    item: GroceryItem
    matches: List[ProductMatch] = Field(default_factory=list)
    recommended_match: Optional[ProductMatch] = None
    substitution_required: bool = False
    confirmation_required: bool = False
    search_attempts: List[str] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=datetime.now)


# Confirmation and User Interaction Models
class ConfirmationType(str, Enum):
    """Types of confirmation requests."""
    SUBSTITUTION = "substitution"
    PRICE_DELTA = "price_delta"
    ALWAYS_ASK = "always_ask"
    HIGH_VALUE = "high_value"
    ALCOHOL_AGE_RESTRICTED = "alcohol_age_restricted"


class ConfirmationRequest(BaseModel):
    """Request for user confirmation."""
    type: ConfirmationType
    item: GroceryItem
    proposed_match: ProductMatch
    reason: str
    alternatives: Optional[List[ProductMatch]] = None
    timestamp: datetime = Field(default_factory=datetime.now)


class ConfirmationResponse(BaseModel):
    """User response to confirmation request."""
    approved: bool
    selected_match: Optional[ProductMatch] = None
    skip_item: Optional[bool] = False
    notes: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)


# Cart Management Models
class CartOperationType(str, Enum):
    """Types of cart operations."""
    ADD = "add"
    UPDATE = "update"
    REMOVE = "remove"


class CartOperation(BaseModel):
    """Cart operation specification."""
    type: CartOperationType
    product_id: str
    sku_id: str
    quantity: int
    user_is_logged_in: bool = True


class CartResult(BaseModel):
    """Result of cart operation."""
    success: bool
    cart_item_id: Optional[str] = None
    error: Optional[str] = None
    cart_summary: Optional[Dict[str, Any]] = None
    timestamp: datetime = Field(default_factory=datetime.now)


# Session State Management Models
class ItemStatus(str, Enum):
    """Status of individual grocery items."""
    PENDING = "pending"
    SEARCHING = "searching"
    MATCHED = "matched"
    CONFIRMED = "confirmed"
    ADDED_TO_CART = "added_to_cart"
    IN_STORE_LIST = "in_store_list"  # Item added to in-store shopping list
    FAILED = "failed"
    SKIPPED = "skipped"


class ProcessedItem(BaseModel):
    """Processed grocery item with results."""
    item: GroceryItem
    status: ItemStatus
    matching_result: Optional[MatchingResult] = None
    confirmation_request: Optional[ConfirmationRequest] = None
    confirmation_response: Optional[ConfirmationResponse] = None
    cart_result: Optional[CartResult] = None
    error_message: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)


class AuthContext(BaseModel):
    """Authentication context for HEB API."""
    device_id: str
    client_version: str = "3fcd8471541656bcf4c8a7ff278038538927acf8"
    cookies: Dict[str, str] = Field(default_factory=dict)
    headers: Dict[str, str] = Field(default_factory=dict)


class SessionState(BaseModel):
    """Shopping session state."""
    current_item_index: int = 0
    processed_items: List[ProcessedItem] = Field(default_factory=list)
    pending_confirmations: List[ConfirmationRequest] = Field(default_factory=list)
    auth_context: Optional[AuthContext] = None
    session_start_time: datetime = Field(default_factory=datetime.now)
    last_activity_time: datetime = Field(default_factory=datetime.now)
    total_items: int = 0
    completed_items: int = 0
    failed_items: int = 0
    cart_total: float = 0.0


class ShoppingSession(BaseModel):
    """Complete shopping session."""
    session_id: str
    plan: GroceryPlan
    state: SessionState
    progress: Dict[str, Any] = Field(default_factory=dict)
    artifacts: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    def update_progress(self):
        """Update session progress metrics."""
        self.state.total_items = len(self.plan.items)
        self.state.completed_items = len([
            item for item in self.state.processed_items 
            if item.status in [ItemStatus.ADDED_TO_CART, ItemStatus.CONFIRMED]
        ])
        self.state.failed_items = len([
            item for item in self.state.processed_items 
            if item.status == ItemStatus.FAILED
        ])
        self.updated_at = datetime.now()
        self.state.last_activity_time = datetime.now()


# In-Store Shopping Models
class InStoreItem(BaseModel):
    """Item for in-store shopping list."""
    item: GroceryItem
    estimated_price: Optional[float] = None
    department: Optional[str] = None  # e.g., "Deli", "Meat Market", "Bakery"
    notes: Optional[str] = None
    product_suggestions: List[str] = Field(default_factory=list)  # Suggested products to look for


class InStoreShoppingList(BaseModel):
    """Complete in-store shopping list."""
    items: List[InStoreItem] = Field(default_factory=list)
    departments: Dict[str, List[InStoreItem]] = Field(default_factory=dict)
    estimated_total: float = 0.0
    notes: List[str] = Field(default_factory=list)
    generated_at: datetime = Field(default_factory=datetime.now)


# Artifact Generation Models
class ShoppingReport(BaseModel):
    """Comprehensive shopping session report."""
    session_summary: Dict[str, Any]
    line_items: List[Dict[str, Any]] = Field(default_factory=list)
    product_links: List[Dict[str, str]] = Field(default_factory=list)
    price_summary: Dict[str, float] = Field(default_factory=dict)
    out_of_stock_items: List[str] = Field(default_factory=list)
    substitutions_made: List[Dict[str, Any]] = Field(default_factory=list)
    confirmations_required: List[Dict[str, Any]] = Field(default_factory=list)
    recipe_validation: Dict[str, Any] = Field(default_factory=dict)
    in_store_shopping_list: Optional[InStoreShoppingList] = None
    generated_at: datetime = Field(default_factory=datetime.now)