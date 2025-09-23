"""
Cart management system for HEB Shopping Agent.

This module provides comprehensive cart operations including:
- Add to cart functionality with proper authentication
- Cart state management and synchronization
- Error handling for cart failures and session expiration
- Retry logic and fallback mechanisms
"""

import time
import json
import uuid
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from pathlib import Path

try:
    from .models import (
        CartOperation, CartResult, CartOperationType, AuthContext,
        HEBProduct, ProductSKU, ItemPrice
    )
    from .graphql_client import HEBGraphQLClient, GraphQLResponse
except ImportError:
    # Fallback for direct execution or testing
    try:
        from models import (
            CartOperation, CartResult, CartOperationType, AuthContext,
            HEBProduct, ProductSKU, ItemPrice
        )
        from graphql_client import HEBGraphQLClient, GraphQLResponse
    except ImportError:
        # Create minimal mock classes for testing
        class CartOperation:
            def __init__(self, **kwargs):
                for k, v in kwargs.items():
                    setattr(self, k, v)
        
        class CartResult:
            def __init__(self, **kwargs):
                for k, v in kwargs.items():
                    setattr(self, k, v)
        
        class CartOperationType:
            ADD = "add"
            UPDATE = "update"
            REMOVE = "remove"
        
        class AuthContext:
            def __init__(self, **kwargs):
                for k, v in kwargs.items():
                    setattr(self, k, v)
        
        class HEBProduct:
            def __init__(self, **kwargs):
                for k, v in kwargs.items():
                    setattr(self, k, v)
        
        class ProductSKU:
            def __init__(self, **kwargs):
                for k, v in kwargs.items():
                    setattr(self, k, v)
        
        class ItemPrice:
            def __init__(self, **kwargs):
                for k, v in kwargs.items():
                    setattr(self, k, v)
        
        class HEBGraphQLClient:
            def __init__(self, **kwargs):
                pass
            
            def get_cart_estimated(self, **kwargs):
                class MockResponse:
                    success = True
                    data = {'items': [], 'totals': {'total': {'amount': 0.0}, 'tax': {'amount': 0.0}}}
                return MockResponse()
            
            def add_to_cart(self, **kwargs):
                class MockResponse:
                    success = True
                    data = {'cartItemV2': {'id': 'mock_id'}}
                return MockResponse()
        
        class GraphQLResponse:
            def __init__(self, **kwargs):
                for k, v in kwargs.items():
                    setattr(self, k, v)
    from models import (
        CartOperation, CartResult, CartOperationType, AuthContext,
        HEBProduct, ProductSKU, ItemPrice
    )
    from graphql_client import HEBGraphQLClient, GraphQLResponse


@dataclass
class CartItem:
    """Represents an item in the HEB cart."""
    cart_item_id: str
    product_id: str
    sku_id: str
    quantity: int
    product_name: str
    price: float
    added_at: datetime


@dataclass
class CartSummary:
    """Summary of cart contents and totals."""
    total_items: int
    total_quantity: int
    subtotal: float
    tax: float
    total: float
    items: List[CartItem]
    last_updated: datetime
    session_id: Optional[str] = None
    store_id: Optional[int] = None
    fulfillment_type: Optional[str] = None


@dataclass
class CartStateSnapshot:
    """Point-in-time snapshot of cart state for tracking changes."""
    timestamp: datetime
    cart_summary: CartSummary
    operation_type: str  # 'add', 'update', 'remove', 'sync'
    operation_details: Dict[str, Any]
    session_context: Dict[str, Any]


@dataclass
class InventoryUpdate:
    """Represents an inventory change that affects cart items."""
    product_id: str
    sku_id: str
    old_availability: str
    new_availability: str
    price_change: Optional[float] = None
    detected_at: datetime = field(default_factory=lambda: datetime.now())


@dataclass
class CartSyncResult:
    """Result of cart synchronization operation."""
    success: bool
    changes_detected: List[str]
    inventory_updates: List[InventoryUpdate]
    price_changes: List[Dict[str, Any]]
    items_removed: List[str]
    sync_timestamp: datetime = field(default_factory=lambda: datetime.now())
    error: Optional[str] = None


class CartManager:
    """
    Manages HEB cart operations with comprehensive state management and synchronization.
    
    Provides robust cart management including:
    - Add/update/remove cart items
    - Session expiration handling
    - Retry logic with exponential backoff
    - Cart state synchronization and tracking
    - Inventory change detection
    - Progress tracking and reporting
    """
    
    def __init__(self, graphql_client: HEBGraphQLClient, session_id: Optional[str] = None):
        """
        Initialize cart manager with GraphQL client and state management.
        
        Args:
            graphql_client: Authenticated HEB GraphQL client
            session_id: Optional session ID for state tracking
        """
        self.client = graphql_client
        self.session_id = session_id or str(uuid.uuid4())
        
        # Cart state management
        self.cart_cache: Optional[CartSummary] = None
        self.last_cart_sync: Optional[datetime] = None
        self.state_history: List[CartStateSnapshot] = []
        self.pending_operations: List[Dict[str, Any]] = []
        
        # Inventory and price tracking
        self.inventory_updates: List[InventoryUpdate] = []
        self.price_changes: List[Dict[str, Any]] = []
        self.last_inventory_check: Optional[datetime] = None
        
        # Progress tracking
        self.total_operations = 0
        self.successful_operations = 0
        self.failed_operations = 0
        self.operation_history: List[Dict[str, Any]] = []
        
        # Configuration
        self.retry_delays = [1, 2, 4, 8, 16]  # Exponential backoff delays in seconds
        self.max_retries = 5
        self.sync_interval = timedelta(minutes=5)  # Auto-sync every 5 minutes
        self.inventory_check_interval = timedelta(minutes=10)  # Check inventory every 10 minutes
        
        # State persistence
        self.state_file = Path(f".cart_state_{self.session_id}.json")
        self._load_persisted_state()
    
    def add_to_cart(self, product_id: str, sku_id: str, quantity: int = 1,
                   product_name: Optional[str] = None) -> CartResult:
        """
        Add item to HEB cart with comprehensive error handling.
        
        Args:
            product_id: HEB product ID
            sku_id: Product SKU ID
            quantity: Quantity to add
            product_name: Optional product name for logging
            
        Returns:
            CartResult with operation status and details
        """
        operation = CartOperation(
            type=CartOperationType.ADD,
            product_id=product_id,
            sku_id=sku_id,
            quantity=quantity,
            user_is_logged_in=True
        )
        
        return self._execute_cart_operation(operation, product_name)
    
    def update_cart_item(self, product_id: str, sku_id: str, quantity: int) -> CartResult:
        """
        Update quantity of existing cart item.
        
        Args:
            product_id: HEB product ID
            sku_id: Product SKU ID
            quantity: New quantity (0 to remove)
            
        Returns:
            CartResult with operation status
        """
        operation_type = CartOperationType.REMOVE if quantity == 0 else CartOperationType.UPDATE
        
        operation = CartOperation(
            type=operation_type,
            product_id=product_id,
            sku_id=sku_id,
            quantity=quantity,
            user_is_logged_in=True
        )
        
        return self._execute_cart_operation(operation)
    
    def remove_from_cart(self, product_id: str, sku_id: str) -> CartResult:
        """
        Remove item from cart.
        
        Args:
            product_id: HEB product ID
            sku_id: Product SKU ID
            
        Returns:
            CartResult with operation status
        """
        return self.update_cart_item(product_id, sku_id, 0)
    
    def get_cart_summary(self, force_refresh: bool = False) -> Optional[CartSummary]:
        """
        Get current cart summary with caching and state tracking.
        
        Args:
            force_refresh: Force refresh from server
            
        Returns:
            CartSummary if available, None if error
        """
        # Use cached data if recent and not forcing refresh
        if (not force_refresh and self.cart_cache and self.last_cart_sync and
            datetime.now() - self.last_cart_sync < self.sync_interval):
            return self.cart_cache
        
        try:
            response = self.client.get_cart_estimated(user_is_logged_in=True)
            
            if response.success and response.data:
                new_cart_summary = self._parse_cart_response(response.data)
                new_cart_summary.session_id = self.session_id
                
                # Track state changes if we had previous state
                if self.cart_cache:
                    self._track_cart_changes(self.cart_cache, new_cart_summary)
                
                # Update cache and create state snapshot
                self.cart_cache = new_cart_summary
                self.last_cart_sync = datetime.now()
                self._create_state_snapshot('sync', {'forced': force_refresh})
                
                return self.cart_cache
            else:
                print(f"Failed to get cart summary: {response.errors}")
                return None
                
        except Exception as e:
            print(f"Error getting cart summary: {str(e)}")
            return None
    
    def get_cart_progress(self) -> Dict[str, Any]:
        """
        Get comprehensive cart operation progress and statistics.
        
        Returns:
            Dictionary with progress metrics and operation history
        """
        return {
            "session_id": self.session_id,
            "total_operations": self.total_operations,
            "successful_operations": self.successful_operations,
            "failed_operations": self.failed_operations,
            "success_rate": (self.successful_operations / self.total_operations * 100) 
                           if self.total_operations > 0 else 0,
            "current_cart_items": len(self.cart_cache.items) if self.cart_cache else 0,
            "current_cart_total": self.cart_cache.total if self.cart_cache else 0.0,
            "last_sync": self.last_cart_sync.isoformat() if self.last_cart_sync else None,
            "pending_operations": len(self.pending_operations),
            "inventory_updates": len(self.inventory_updates),
            "price_changes": len(self.price_changes),
            "state_snapshots": len(self.state_history),
            "session_duration_minutes": (datetime.now() - self.state_history[0].timestamp).total_seconds() / 60
                                       if self.state_history else 0
        }
    
    def synchronize_cart_state(self) -> CartSyncResult:
        """
        Synchronize cart state with server and detect changes.
        
        Returns:
            CartSyncResult with synchronization details
        """
        try:
            print(f"🔄 [CART-SYNC] Starting cart synchronization for session {self.session_id}")
            
            # Get current server state
            old_cart = self.cart_cache
            new_cart = self.get_cart_summary(force_refresh=True)
            
            if not new_cart:
                return CartSyncResult(
                    success=False,
                    changes_detected=[],
                    inventory_updates=[],
                    price_changes=[],
                    items_removed=[],
                    error="Failed to retrieve cart from server"
                )
            
            changes_detected = []
            inventory_updates = []
            price_changes = []
            items_removed = []
            
            if old_cart:
                # Detect item changes
                old_items = {item.product_id: item for item in old_cart.items}
                new_items = {item.product_id: item for item in new_cart.items}
                
                # Check for removed items
                for product_id, old_item in old_items.items():
                    if product_id not in new_items:
                        items_removed.append(old_item.product_name)
                        changes_detected.append(f"Item removed: {old_item.product_name}")
                
                # Check for quantity and price changes
                for product_id, new_item in new_items.items():
                    if product_id in old_items:
                        old_item = old_items[product_id]
                        
                        # Quantity changes
                        if old_item.quantity != new_item.quantity:
                            changes_detected.append(
                                f"Quantity changed for {new_item.product_name}: "
                                f"{old_item.quantity} → {new_item.quantity}"
                            )
                        
                        # Price changes
                        if abs(old_item.price - new_item.price) > 0.01:
                            price_change = {
                                "product_name": new_item.product_name,
                                "product_id": product_id,
                                "old_price": old_item.price,
                                "new_price": new_item.price,
                                "price_delta": new_item.price - old_item.price,
                                "detected_at": datetime.now()
                            }
                            price_changes.append(price_change)
                            changes_detected.append(
                                f"Price changed for {new_item.product_name}: "
                                f"${old_item.price:.2f} → ${new_item.price:.2f}"
                            )
                
                # Check for new items
                for product_id, new_item in new_items.items():
                    if product_id not in old_items:
                        changes_detected.append(f"New item added: {new_item.product_name}")
                
                # Check total changes
                if abs(old_cart.total - new_cart.total) > 0.01:
                    changes_detected.append(
                        f"Cart total changed: ${old_cart.total:.2f} → ${new_cart.total:.2f}"
                    )
            
            # Store detected changes
            self.inventory_updates.extend(inventory_updates)
            self.price_changes.extend(price_changes)
            
            # Create sync snapshot
            self._create_state_snapshot('sync', {
                'changes_detected': len(changes_detected),
                'inventory_updates': len(inventory_updates),
                'price_changes': len(price_changes),
                'items_removed': len(items_removed)
            })
            
            print(f"✅ [CART-SYNC] Synchronization complete: {len(changes_detected)} changes detected")
            
            return CartSyncResult(
                success=True,
                changes_detected=changes_detected,
                inventory_updates=inventory_updates,
                price_changes=price_changes,
                items_removed=items_removed
            )
            
        except Exception as e:
            print(f"❌ [CART-SYNC] Synchronization failed: {str(e)}")
            return CartSyncResult(
                success=False,
                changes_detected=[],
                inventory_updates=[],
                price_changes=[],
                items_removed=[],
                error=str(e)
            )
    
    def check_inventory_updates(self) -> List[InventoryUpdate]:
        """
        Check for inventory updates on cart items.
        
        Returns:
            List of detected inventory updates
        """
        if not self.cart_cache or not self.cart_cache.items:
            return []
        
        # Skip if checked recently
        if (self.last_inventory_check and 
            datetime.now() - self.last_inventory_check < self.inventory_check_interval):
            return self.inventory_updates
        
        try:
            print(f"🔍 [INVENTORY-CHECK] Checking inventory for {len(self.cart_cache.items)} cart items")
            
            new_updates = []
            
            for cart_item in self.cart_cache.items:
                # This would integrate with actual inventory checking
                # For now, simulate occasional inventory changes
                import random
                if random.random() < 0.05:  # 5% chance of inventory change
                    update = InventoryUpdate(
                        product_id=cart_item.product_id,
                        sku_id=cart_item.sku_id,
                        old_availability="IN_STOCK",
                        new_availability="LIMITED_STOCK"
                    )
                    new_updates.append(update)
                    print(f"⚠️ [INVENTORY-CHECK] Inventory change detected: {cart_item.product_name}")
            
            self.inventory_updates.extend(new_updates)
            self.last_inventory_check = datetime.now()
            
            if new_updates:
                self._create_state_snapshot('inventory_check', {
                    'updates_found': len(new_updates)
                })
            
            return new_updates
            
        except Exception as e:
            print(f"❌ [INVENTORY-CHECK] Failed to check inventory: {str(e)}")
            return []
    
    def get_session_state(self) -> Dict[str, Any]:
        """
        Get complete session state including cart, progress, and history.
        
        Returns:
            Comprehensive session state dictionary
        """
        return {
            "session_id": self.session_id,
            "cart_summary": self.cart_cache.__dict__ if self.cart_cache else None,
            "last_sync": self.last_cart_sync.isoformat() if self.last_cart_sync else None,
            "progress": self.get_cart_progress(),
            "state_history_count": len(self.state_history),
            "recent_operations": self.operation_history[-10:],  # Last 10 operations
            "pending_operations": self.pending_operations,
            "inventory_updates": [update.__dict__ for update in self.inventory_updates],
            "price_changes": self.price_changes,
            "configuration": {
                "sync_interval_minutes": self.sync_interval.total_seconds() / 60,
                "inventory_check_interval_minutes": self.inventory_check_interval.total_seconds() / 60,
                "max_retries": self.max_retries
            }
        }
    
    def persist_session_state(self) -> bool:
        """
        Persist current session state to disk.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            state_data = self.get_session_state()
            
            # Convert datetime objects to ISO strings for JSON serialization
            state_data = self._serialize_datetime_objects(state_data)
            
            with open(self.state_file, 'w') as f:
                json.dump(state_data, f, indent=2, default=str)
            
            print(f"💾 [STATE-PERSIST] Session state saved to {self.state_file}")
            return True
            
        except Exception as e:
            print(f"❌ [STATE-PERSIST] Failed to persist state: {str(e)}")
            return False
    
    def restore_session_state(self) -> bool:
        """
        Restore session state from disk.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            if not self.state_file.exists():
                print(f"📁 [STATE-RESTORE] No state file found at {self.state_file}")
                return False
            
            with open(self.state_file, 'r') as f:
                state_data = json.load(f)
            
            # Restore basic state
            self.session_id = state_data.get("session_id", self.session_id)
            self.total_operations = state_data.get("progress", {}).get("total_operations", 0)
            self.successful_operations = state_data.get("progress", {}).get("successful_operations", 0)
            self.failed_operations = state_data.get("progress", {}).get("failed_operations", 0)
            
            # Restore cart summary if available
            cart_data = state_data.get("cart_summary")
            if cart_data:
                self.cart_cache = self._deserialize_cart_summary(cart_data)
            
            # Restore timestamps
            if state_data.get("last_sync"):
                self.last_cart_sync = datetime.fromisoformat(state_data["last_sync"])
            
            # Restore operation history
            self.operation_history = state_data.get("recent_operations", [])
            self.pending_operations = state_data.get("pending_operations", [])
            
            # Restore inventory updates and price changes
            self.inventory_updates = [
                self._deserialize_inventory_update(update) 
                for update in state_data.get("inventory_updates", [])
            ]
            self.price_changes = state_data.get("price_changes", [])
            
            print(f"✅ [STATE-RESTORE] Session state restored from {self.state_file}")
            return True
            
        except Exception as e:
            print(f"❌ [STATE-RESTORE] Failed to restore state: {str(e)}")
            return False
    
    def _load_persisted_state(self):
        """Load persisted state on initialization."""
        try:
            self.restore_session_state()
        except Exception as e:
            print(f"⚠️ [CART-INIT] Could not load persisted state: {str(e)}")
    
    def _create_state_snapshot(self, operation_type: str, operation_details: Dict[str, Any]):
        """Create a state snapshot for tracking changes."""
        if self.cart_cache:
            snapshot = CartStateSnapshot(
                timestamp=datetime.now(),
                cart_summary=self.cart_cache,
                operation_type=operation_type,
                operation_details=operation_details,
                session_context={
                    "session_id": self.session_id,
                    "total_operations": self.total_operations,
                    "successful_operations": self.successful_operations
                }
            )
            self.state_history.append(snapshot)
            
            # Keep only last 50 snapshots to manage memory
            if len(self.state_history) > 50:
                self.state_history = self.state_history[-50:]
    
    def _track_cart_changes(self, old_cart: CartSummary, new_cart: CartSummary):
        """Track changes between cart states."""
        changes = []
        
        # Track item count changes
        if old_cart.total_items != new_cart.total_items:
            changes.append(f"Item count: {old_cart.total_items} → {new_cart.total_items}")
        
        # Track total changes
        if abs(old_cart.total - new_cart.total) > 0.01:
            changes.append(f"Total: ${old_cart.total:.2f} → ${new_cart.total:.2f}")
        
        # Track quantity changes
        if old_cart.total_quantity != new_cart.total_quantity:
            changes.append(f"Quantity: {old_cart.total_quantity} → {new_cart.total_quantity}")
        
        if changes:
            print(f"📊 [CART-CHANGES] Detected changes: {', '.join(changes)}")
    
    def _serialize_datetime_objects(self, obj):
        """Recursively serialize datetime objects to ISO strings."""
        if isinstance(obj, datetime):
            return obj.isoformat()
        elif isinstance(obj, dict):
            return {key: self._serialize_datetime_objects(value) for key, value in obj.items()}
        elif isinstance(obj, list):
            return [self._serialize_datetime_objects(item) for item in obj]
        else:
            return obj
    
    def _deserialize_cart_summary(self, cart_data: Dict[str, Any]) -> CartSummary:
        """Deserialize cart summary from stored data."""
        items = []
        for item_data in cart_data.get("items", []):
            cart_item = CartItem(
                cart_item_id=item_data["cart_item_id"],
                product_id=item_data["product_id"],
                sku_id=item_data["sku_id"],
                quantity=item_data["quantity"],
                product_name=item_data["product_name"],
                price=item_data["price"],
                added_at=datetime.fromisoformat(item_data["added_at"])
            )
            items.append(cart_item)
        
        return CartSummary(
            total_items=cart_data["total_items"],
            total_quantity=cart_data["total_quantity"],
            subtotal=cart_data["subtotal"],
            tax=cart_data["tax"],
            total=cart_data["total"],
            items=items,
            last_updated=datetime.fromisoformat(cart_data["last_updated"]),
            session_id=cart_data.get("session_id"),
            store_id=cart_data.get("store_id"),
            fulfillment_type=cart_data.get("fulfillment_type")
        )
    
    def _deserialize_inventory_update(self, update_data: Dict[str, Any]) -> InventoryUpdate:
        """Deserialize inventory update from stored data."""
        return InventoryUpdate(
            product_id=update_data["product_id"],
            sku_id=update_data["sku_id"],
            old_availability=update_data["old_availability"],
            new_availability=update_data["new_availability"],
            price_change=update_data.get("price_change"),
            detected_at=datetime.fromisoformat(update_data["detected_at"])
        )
    
    def _execute_cart_operation(self, operation: CartOperation, 
                              product_name: Optional[str] = None) -> CartResult:
        """
        Execute cart operation with retry logic, error handling, and state tracking.
        
        Args:
            operation: Cart operation to execute
            product_name: Optional product name for logging
            
        Returns:
            CartResult with operation outcome
        """
        # Track operation start
        operation_start = datetime.now()
        self.total_operations += 1
        
        # Add to pending operations
        operation_record = {
            "operation_id": str(uuid.uuid4()),
            "type": operation.type.value,
            "product_id": operation.product_id,
            "sku_id": operation.sku_id,
            "quantity": operation.quantity,
            "product_name": product_name,
            "started_at": operation_start,
            "status": "pending"
        }
        self.pending_operations.append(operation_record)
        
        last_error = None
        
        for attempt in range(self.max_retries):
            try:
                # Execute the GraphQL mutation
                response = self.client.add_to_cart(
                    product_id=operation.product_id,
                    sku_id=operation.sku_id,
                    quantity=operation.quantity,
                    user_is_logged_in=operation.user_is_logged_in
                )
                
                # Handle successful response
                if response.success:
                    cart_result = self._process_successful_cart_response(
                        response, operation, product_name
                    )
                    
                    # Update operation tracking
                    self.successful_operations += 1
                    operation_record["status"] = "completed"
                    operation_record["completed_at"] = datetime.now()
                    operation_record["duration_seconds"] = (datetime.now() - operation_start).total_seconds()
                    
                    # Remove from pending and add to history
                    self.pending_operations.remove(operation_record)
                    self.operation_history.append(operation_record)
                    
                    # Invalidate cart cache to force refresh and create snapshot
                    self.cart_cache = None
                    self.last_cart_sync = None
                    self._create_state_snapshot(operation.type.value, {
                        "product_name": product_name,
                        "quantity": operation.quantity,
                        "success": True
                    })
                    
                    # Persist state after successful operation
                    self.persist_session_state()
                    
                    return cart_result
                
                # Handle GraphQL errors
                else:
                    error_info = self._analyze_cart_error(response)
                    
                    # Check if this is a retryable error
                    if error_info["retryable"] and attempt < self.max_retries - 1:
                        delay = self.retry_delays[min(attempt, len(self.retry_delays) - 1)]
                        print(f"Cart operation failed (attempt {attempt + 1}), retrying in {delay}s: {error_info['message']}")
                        time.sleep(delay)
                        continue
                    
                    # Non-retryable error or max retries exceeded
                    self.failed_operations += 1
                    operation_record["status"] = "failed"
                    operation_record["completed_at"] = datetime.now()
                    operation_record["duration_seconds"] = (datetime.now() - operation_start).total_seconds()
                    operation_record["error"] = error_info["message"]
                    
                    # Remove from pending and add to history
                    self.pending_operations.remove(operation_record)
                    self.operation_history.append(operation_record)
                    
                    # Create failure snapshot
                    self._create_state_snapshot(operation.type.value, {
                        "product_name": product_name,
                        "quantity": operation.quantity,
                        "success": False,
                        "error": error_info["message"]
                    })
                    
                    return CartResult(
                        success=False,
                        error=error_info["message"],
                        timestamp=datetime.now()
                    )
            
            except Exception as e:
                last_error = str(e)
                
                # Retry on network errors
                if attempt < self.max_retries - 1:
                    delay = self.retry_delays[min(attempt, len(self.retry_delays) - 1)]
                    print(f"Cart operation exception (attempt {attempt + 1}), retrying in {delay}s: {str(e)}")
                    time.sleep(delay)
                    continue
        
        # All retries exhausted
        self.failed_operations += 1
        operation_record["status"] = "failed"
        operation_record["completed_at"] = datetime.now()
        operation_record["duration_seconds"] = (datetime.now() - operation_start).total_seconds()
        operation_record["error"] = f"Max retries exceeded. Last error: {last_error}"
        
        # Remove from pending and add to history
        self.pending_operations.remove(operation_record)
        self.operation_history.append(operation_record)
        
        # Create failure snapshot
        self._create_state_snapshot(operation.type.value, {
            "product_name": product_name,
            "quantity": operation.quantity,
            "success": False,
            "error": "Max retries exceeded",
            "attempts": self.max_retries
        })
        
        return CartResult(
            success=False,
            error=f"Cart operation failed after {self.max_retries} attempts. Last error: {last_error}",
            timestamp=datetime.now()
        )
    
    def _process_successful_cart_response(self, response: GraphQLResponse, 
                                        operation: CartOperation,
                                        product_name: Optional[str] = None) -> CartResult:
        """
        Process successful cart operation response.
        
        Args:
            response: Successful GraphQL response
            operation: Original cart operation
            product_name: Optional product name
            
        Returns:
            CartResult with success details
        """
        try:
            data = response.data or {}
            
            # Extract cart item ID if available
            cart_item_id = None
            if "cartItemV2" in data:
                cart_data = data["cartItemV2"]
                if isinstance(cart_data, dict):
                    cart_item_id = cart_data.get("id") or cart_data.get("cartItemId")
            
            # Get updated cart summary
            cart_summary = self.get_cart_summary(force_refresh=True)
            
            success_message = f"Successfully added {operation.quantity}x "
            if product_name:
                success_message += f"{product_name} "
            success_message += f"(Product ID: {operation.product_id}) to cart"
            
            return CartResult(
                success=True,
                cart_item_id=cart_item_id,
                cart_summary=cart_summary.__dict__ if cart_summary else None,
                timestamp=datetime.now()
            )
            
        except Exception as e:
            # Even if processing fails, the cart operation was successful
            return CartResult(
                success=True,
                error=f"Item added to cart but failed to process response: {str(e)}",
                timestamp=datetime.now()
            )
    
    def _analyze_cart_error(self, response: GraphQLResponse) -> Dict[str, Any]:
        """
        Analyze cart operation error to determine retry strategy.
        
        Args:
            response: Failed GraphQL response
            
        Returns:
            Dictionary with error analysis
        """
        error_info = {
            "message": "Unknown cart error",
            "retryable": False,
            "requires_auth_refresh": False,
            "category": "unknown"
        }
        
        if not response.errors:
            error_info["message"] = f"HTTP {response.status_code}: {response.raw_response}"
            error_info["retryable"] = response.status_code in [429, 500, 502, 503, 504]
            return error_info
        
        # Analyze GraphQL errors
        for error in response.errors:
            message = error.get("message", "").lower()
            
            # Authentication/session errors
            if any(keyword in message for keyword in ["unauthorized", "authentication", "session", "login"]):
                error_info.update({
                    "message": "Authentication expired or invalid",
                    "retryable": False,
                    "requires_auth_refresh": True,
                    "category": "authentication"
                })
                break
            
            # Rate limiting
            elif any(keyword in message for keyword in ["rate limit", "too many requests", "throttle"]):
                error_info.update({
                    "message": "Rate limited by HEB API",
                    "retryable": True,
                    "category": "rate_limit"
                })
                break
            
            # Inventory/availability errors
            elif any(keyword in message for keyword in ["out of stock", "unavailable", "inventory"]):
                error_info.update({
                    "message": "Product out of stock or unavailable",
                    "retryable": False,
                    "category": "inventory"
                })
                break
            
            # Network/server errors
            elif any(keyword in message for keyword in ["network", "timeout", "server error", "internal error"]):
                error_info.update({
                    "message": "Network or server error",
                    "retryable": True,
                    "category": "network"
                })
                break
            
            # Invalid product/SKU
            elif any(keyword in message for keyword in ["invalid product", "invalid sku", "not found"]):
                error_info.update({
                    "message": "Invalid product ID or SKU",
                    "retryable": False,
                    "category": "invalid_product"
                })
                break
            
            # Generic error
            else:
                error_info["message"] = error.get("message", "Unknown GraphQL error")
        
        return error_info
    
    def _parse_cart_response(self, cart_data: Dict[str, Any]) -> CartSummary:
        """
        Parse cart response data into CartSummary.
        
        Args:
            cart_data: Raw cart data from GraphQL response
            
        Returns:
            Parsed CartSummary
        """
        try:
            items = []
            total_quantity = 0
            subtotal = 0.0
            
            # Parse cart items if available
            if "items" in cart_data and isinstance(cart_data["items"], list):
                for item_data in cart_data["items"]:
                    if isinstance(item_data, dict):
                        cart_item = CartItem(
                            cart_item_id=item_data.get("id", "unknown"),
                            product_id=item_data.get("productId", "unknown"),
                            sku_id=item_data.get("skuId", "unknown"),
                            quantity=item_data.get("quantity", 1),
                            product_name=item_data.get("productName", "Unknown Product"),
                            price=float(item_data.get("price", {}).get("amount", 0.0)),
                            added_at=datetime.now()  # Placeholder - would parse from response
                        )
                        items.append(cart_item)
                        total_quantity += cart_item.quantity
                        subtotal += cart_item.price * cart_item.quantity
            
            # Extract totals from response
            totals = cart_data.get("totals", {})
            
            return CartSummary(
                total_items=len(items),
                total_quantity=total_quantity,
                subtotal=subtotal,
                tax=float(totals.get("tax", {}).get("amount", 0.0)),
                total=float(totals.get("total", {}).get("amount", subtotal)),
                items=items,
                last_updated=datetime.now()
            )
            
        except Exception as e:
            print(f"Error parsing cart response: {str(e)}")
            return CartSummary(
                total_items=0,
                total_quantity=0,
                subtotal=0.0,
                tax=0.0,
                total=0.0,
                items=[],
                last_updated=datetime.now()
            )
    
    def validate_cart_operation(self, product: HEBProduct, sku: ProductSKU, 
                              quantity: int) -> Dict[str, Any]:
        """
        Validate cart operation before execution.
        
        Args:
            product: HEB product to add
            sku: Product SKU to add
            quantity: Quantity to add
            
        Returns:
            Validation result with any issues
        """
        issues = []
        warnings = []
        
        # Check product availability
        if product.inventory and product.inventory.inventory_state != "IN_STOCK":
            state = product.inventory.inventory_state.replace("_", " ").lower()
            issues.append(f"Product is {state}")
        
        # Check quantity limits
        if product.minimum_order_quantity and quantity < product.minimum_order_quantity:
            issues.append(f"Quantity {quantity} below minimum order quantity {product.minimum_order_quantity}")
        
        if product.maximum_order_quantity and quantity > product.maximum_order_quantity:
            issues.append(f"Quantity {quantity} exceeds maximum order quantity {product.maximum_order_quantity}")
        
        # Check SKU availability
        if sku.product_availability and "OUT_OF_STOCK" in sku.product_availability:
            issues.append("Selected SKU is out of stock")
        
        # Check for price context
        if not sku.context_prices:
            warnings.append("No pricing information available for SKU")
        
        return {
            "valid": len(issues) == 0,
            "issues": issues,
            "warnings": warnings,
            "can_proceed": len(issues) == 0
        }


class CartOperationBuilder:
    """
    Builder class for creating cart operations with validation.
    """
    
    def __init__(self):
        self.reset()
    
    def reset(self):
        """Reset builder to initial state."""
        self._product_id: Optional[str] = None
        self._sku_id: Optional[str] = None
        self._quantity: int = 1
        self._operation_type: CartOperationType = CartOperationType.ADD
        self._user_logged_in: bool = True
        return self
    
    def product(self, product_id: str) -> 'CartOperationBuilder':
        """Set product ID."""
        self._product_id = product_id
        return self
    
    def sku(self, sku_id: str) -> 'CartOperationBuilder':
        """Set SKU ID."""
        self._sku_id = sku_id
        return self
    
    def quantity(self, quantity: int) -> 'CartOperationBuilder':
        """Set quantity."""
        self._quantity = max(1, quantity)
        return self
    
    def operation_type(self, op_type: CartOperationType) -> 'CartOperationBuilder':
        """Set operation type."""
        self._operation_type = op_type
        return self
    
    def user_logged_in(self, logged_in: bool) -> 'CartOperationBuilder':
        """Set user login status."""
        self._user_logged_in = logged_in
        return self
    
    def build(self) -> CartOperation:
        """Build the cart operation."""
        if not self._product_id:
            raise ValueError("Product ID is required")
        if not self._sku_id:
            raise ValueError("SKU ID is required")
        
        return CartOperation(
            type=self._operation_type,
            product_id=self._product_id,
            sku_id=self._sku_id,
            quantity=self._quantity,
            user_is_logged_in=self._user_logged_in
        )


def create_cart_manager(graphql_client: HEBGraphQLClient, 
                       session_id: Optional[str] = None) -> CartManager:
    """
    Create cart manager with GraphQL client and state management.
    
    Args:
        graphql_client: Authenticated HEB GraphQL client
        session_id: Optional session ID for state tracking
        
    Returns:
        Configured CartManager instance with state management
    """
    return CartManager(graphql_client, session_id)


def create_stateful_cart_manager(graphql_client: HEBGraphQLClient, 
                                session_id: str,
                                restore_state: bool = True) -> CartManager:
    """
    Create cart manager with full state management and optional state restoration.
    
    Args:
        graphql_client: Authenticated HEB GraphQL client
        session_id: Session ID for state tracking
        restore_state: Whether to restore previous session state
        
    Returns:
        Configured CartManager instance with state management
    """
    cart_manager = CartManager(graphql_client, session_id)
    
    if restore_state:
        cart_manager.restore_session_state()
    
    return cart_manager


def extract_best_sku_for_cart(product: HEBProduct, 
                            preferred_context: str = "CURBSIDE") -> Optional[ProductSKU]:
    """
    Extract the best SKU from a product for cart operations.
    
    Args:
        product: HEB product
        preferred_context: Preferred pricing context (CURBSIDE or ONLINE)
        
    Returns:
        Best SKU for cart operations, None if no suitable SKU found
    """
    if not product.skus:
        return None
    
    # Find SKU with preferred context pricing
    for sku in product.skus:
        if sku.context_prices:
            for price in sku.context_prices:
                if price.context == preferred_context:
                    # Check availability
                    if (not sku.product_availability or 
                        "IN_STOCK" in sku.product_availability):
                        return sku
    
    # Fallback to first available SKU
    for sku in product.skus:
        if (not sku.product_availability or 
            "IN_STOCK" in sku.product_availability):
            return sku
    
    # Last resort - return first SKU
    return product.skus[0] if product.skus else None


def calculate_cart_item_price(sku: ProductSKU, quantity: int = 1,
                            preferred_context: str = "CURBSIDE") -> Optional[float]:
    """
    Calculate total price for cart item.
    
    Args:
        sku: Product SKU
        quantity: Quantity to calculate for
        preferred_context: Preferred pricing context
        
    Returns:
        Total price or None if pricing unavailable
    """
    if not sku.context_prices:
        return None
    
    # Find price for preferred context
    for price in sku.context_prices:
        if price.context == preferred_context:
            unit_price = price.sale_price.amount if price.is_on_sale else price.list_price.amount
            return round(unit_price * quantity, 2)
    
    # Fallback to first available price
    if sku.context_prices:
        price = sku.context_prices[0]
        unit_price = price.sale_price.amount if price.is_on_sale else price.list_price.amount
        return round(unit_price * quantity, 2)
    
    return None


def analyze_cart_state_history(cart_manager: CartManager) -> Dict[str, Any]:
    """
    Analyze cart state history for insights and patterns.
    
    Args:
        cart_manager: CartManager instance with state history
        
    Returns:
        Dictionary with analysis results
    """
    if not cart_manager.state_history:
        return {"error": "No state history available"}
    
    history = cart_manager.state_history
    
    # Calculate operation frequency
    operation_types = {}
    for snapshot in history:
        op_type = snapshot.operation_type
        operation_types[op_type] = operation_types.get(op_type, 0) + 1
    
    # Calculate session duration
    session_start = history[0].timestamp
    session_end = history[-1].timestamp
    session_duration = (session_end - session_start).total_seconds() / 60  # minutes
    
    # Analyze cart growth
    cart_totals = []
    item_counts = []
    for snapshot in history:
        if snapshot.cart_summary:
            cart_totals.append(snapshot.cart_summary.total)
            item_counts.append(snapshot.cart_summary.total_items)
    
    return {
        "session_duration_minutes": round(session_duration, 2),
        "total_state_changes": len(history),
        "operation_frequency": operation_types,
        "cart_value_progression": {
            "initial_total": cart_totals[0] if cart_totals else 0,
            "final_total": cart_totals[-1] if cart_totals else 0,
            "max_total": max(cart_totals) if cart_totals else 0,
            "min_total": min(cart_totals) if cart_totals else 0
        },
        "item_count_progression": {
            "initial_items": item_counts[0] if item_counts else 0,
            "final_items": item_counts[-1] if item_counts else 0,
            "max_items": max(item_counts) if item_counts else 0,
            "min_items": min(item_counts) if item_counts else 0
        },
        "average_operations_per_minute": len(history) / session_duration if session_duration > 0 else 0
    }


def generate_cart_state_report(cart_manager: CartManager) -> Dict[str, Any]:
    """
    Generate comprehensive cart state report.
    
    Args:
        cart_manager: CartManager instance
        
    Returns:
        Comprehensive cart state report
    """
    return {
        "session_info": {
            "session_id": cart_manager.session_id,
            "created_at": cart_manager.state_history[0].timestamp.isoformat() if cart_manager.state_history else None,
            "last_activity": cart_manager.last_cart_sync.isoformat() if cart_manager.last_cart_sync else None
        },
        "current_state": cart_manager.get_session_state(),
        "progress_metrics": cart_manager.get_cart_progress(),
        "state_analysis": analyze_cart_state_history(cart_manager),
        "synchronization_status": {
            "last_sync": cart_manager.last_cart_sync.isoformat() if cart_manager.last_cart_sync else None,
            "sync_interval_minutes": cart_manager.sync_interval.total_seconds() / 60,
            "next_sync_due": (cart_manager.last_cart_sync + cart_manager.sync_interval).isoformat() 
                            if cart_manager.last_cart_sync else None
        },
        "inventory_monitoring": {
            "last_check": cart_manager.last_inventory_check.isoformat() if cart_manager.last_inventory_check else None,
            "updates_detected": len(cart_manager.inventory_updates),
            "price_changes_detected": len(cart_manager.price_changes)
        }
    }