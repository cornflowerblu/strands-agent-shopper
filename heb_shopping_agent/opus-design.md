# opus-design.md

# Cart Integration Architecture - Browser-Based Operations

## 🎯 The Correct Architecture

```
┌─────────────────────┐          ┌──────────────────┐          ┌─────────────────┐
│   Python Agent      │          │ Browser Extension│          │   HEB.com       │
│                     │          │                  │          │                 │
│ • Product Discovery │◄────────►│ • Authentication │◄────────►│ • Real Session  │
│ • Matching Logic    │   JSON   │ • Cart Operations│   HTTPS  │ • Real Cart     │
│ • Decision Making   │  Payload │ • User Interface │          │ • No Bot Detect │
│ • NO AUTH/COOKIES   │          │ • Cookie Access  │          │                 │
└─────────────────────┘          └──────────────────┘          └─────────────────┘
         │                                │
         ▼                                ▼
   Cart Payload JSON              Browser Session Cookies
   {                              (Never leaves browser)
     "operations": [...],
     "items": [...],
     "substitutions": [...]
   }
```

## 🔧 Implementation Changes Needed

### 1. Modify CartManager to Generate Payloads Instead of Making Requests

```python
class CartPayloadGenerator:
    """
    Generates cart operation payloads for browser extension execution.
    Does NOT make any authenticated requests.
    """
    
    def __init__(self):
        self.logger = setup_logging(self.__class__.__name__)
    
    def generate_add_to_cart_payload(self,
                                    product_id: str,
                                    sku_id: str,
                                    quantity: int = 1,
                                    store_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Generate payload for browser extension to add item to cart.
        
        Returns:
            Dict with all necessary data for browser to execute cart operation
        """
        return {
            "operation": "ADD_TO_CART",
            "timestamp": datetime.utcnow().isoformat(),
            "payload": {
                "productId": product_id,
                "upc": sku_id,
                "quantity": quantity,
                "storeId": store_id or "521",  # Default Austin store
                "fulfillmentType": "CURBSIDE"
            },
            "graphql": {
                "operationName": "AddItemsToCart",
                "variables": {
                    "input": {
                        "cartId": None,  # Extension will get from browser
                        "items": [{
                            "productId": product_id,
                            "upc": sku_id,
                            "quantity": quantity
                        }]
                    },
                    "storeId": store_id or "521"
                },
                "query": self._get_add_to_cart_mutation()
            }
        }
    
    def generate_cart_operation_batch(self, items: List[ProcessedItem]) -> Dict[str, Any]:
        """
        Generate a batch of cart operations for browser execution.
        """
        operations = []
        
        for item in items:
            if item.status == ItemStatus.CONFIRMED and item.matching_result:
                best_match = item.matching_result.best_match
                if best_match and best_match.product:
                    # Extract SKU for cart operation
                    sku_info = extract_best_sku_for_cart(best_match.product)
                    
                    if sku_info:
                        operations.append({
                            "item_name": item.item.name,
                            "operation": self.generate_add_to_cart_payload(
                                product_id=best_match.product.id,
                                sku_id=sku_info['sku_id'],
                                quantity=item.item.quantity or 1
                            )
                        })
        
        return {
            "batch_id": f"batch_{datetime.utcnow().timestamp()}",
            "created_at": datetime.utcnow().isoformat(),
            "operations": operations,
            "metadata": {
                "total_items": len(operations),
                "requires_auth": True,
                "extension_version": "1.0.0"
            }
        }
    
    def _get_add_to_cart_mutation(self) -> str:
        """Return the GraphQL mutation for adding items to cart."""
        return """
        mutation AddItemsToCart($input: CartMutationInput!, $storeId: String!) {
            addItemsToCart(input: $input, storeId: $storeId) {
                cart {
                    id
                    itemCount
                    totalPrice
                    items {
                        id
                        productId
                        quantity
                        price
                    }
                }
                errors {
                    message
                    code
                }
            }
        }
        """

def create_cart_payload_generator() -> CartPayloadGenerator:
    """Create a cart payload generator (no authentication needed)."""
    return CartPayloadGenerator()
```

### 2. Update Workflow to Use Payload Generator

```python
class WorkflowOrchestrator:
    def __init__(self, session: ShoppingSession,
                 confirmation_handler: Optional[Callable] = None,
                 max_parallel_items: int = 2):
        self.session = session
        self.confirmation_handler = confirmation_handler
        self.max_parallel_items = max_parallel_items
        
        # Use payload generator instead of cart manager
        self.cart_payload_generator = CartPayloadGenerator()
        self.cart_payloads = []  # Store payloads for extension
    
    async def _add_item_to_cart(self, processed_item: ProcessedItem) -> ProcessedItem:
        """
        Generate cart payload for browser extension instead of direct cart operation.
        """
        try:
            self.logger.info(f"🛒 [CART-PAYLOAD] Generating payload for: {processed_item.item.name}")
            
            # Check if item has matching result
            if not processed_item.matching_result or not processed_item.matching_result.best_match:
                self.logger.warning(f"⚠️ [CART-PAYLOAD] No match for: {processed_item.item.name}")
                return processed_item
            
            # Generate payload for browser extension
            payload = self.cart_payload_generator.generate_add_to_cart_payload(
                product_id=processed_item.matching_result.best_match.product.id,
                sku_id=extract_best_sku_for_cart(processed_item.matching_result.best_match.product)['sku_id'],
                quantity=processed_item.item.quantity or 1
            )
            
            # Store payload for extension
            self.cart_payloads.append({
                "item": processed_item.item.name,
                "payload": payload
            })
            
            # Update item status
            processed_item.cart_result = CartResult(
                success=True,  # Payload generated successfully
                operation_type=CartOperationType.ADD_ITEM,
                message="Cart payload generated for browser extension",
                metadata={"payload_generated": True}
            )
            
            self.logger.info(f"✅ [CART-PAYLOAD] Payload ready for: {processed_item.item.name}")
            return processed_item
            
        except Exception as e:
            self.logger.error(f"❌ [CART-PAYLOAD] Error: {str(e)}")
            processed_item.cart_result = CartResult(
                success=False,
                operation_type=CartOperationType.ADD_ITEM,
                message=f"Failed to generate payload: {str(e)}"
            )
            return processed_item
    
    def get_cart_payloads_for_extension(self) -> Dict[str, Any]:
        """
        Get all cart payloads for browser extension execution.
        """
        return {
            "session_id": self.session.session_id,
            "timestamp": datetime.utcnow().isoformat(),
            "payloads": self.cart_payloads,
            "summary": {
                "total_items": len(self.cart_payloads),
                "requires_browser_auth": True
            }
        }
```

### 3. Update Agent to Export Cart Payloads

```python
@tool
def get_cart_payloads_for_extension(self) -> Dict[str, Any]:
    """
    Get cart operation payloads for browser extension execution.
    
    Returns JSON payload that browser extension can use to execute
    cart operations with proper authentication.
    """
    try:
        if not self.workflow_orchestrator:
            return {"error": "No workflow orchestrator - create one first"}
        
        payloads = self.workflow_orchestrator.get_cart_payloads_for_extension()
        
        # Save to file for extension to pick up
        output_path = Path(f"cart_payloads_{self.session.session_id}.json")
        with open(output_path, 'w') as f:
            json.dump(payloads, f, indent=2)
        
        return {
            "status": "success",
            "payload_count": len(payloads['payloads']),
            "output_file": str(output_path),
            "message": "Cart payloads ready for browser extension execution"
        }
        
    except Exception as e:
        return {"error": str(e)}

@tool
def export_extension_manifest(self) -> Dict[str, Any]:
    """
    Export complete manifest for browser extension including cart payloads
    and confirmation requests.
    """
    try:
        manifest = {
            "session_id": self.session.session_id,
            "timestamp": datetime.utcnow().isoformat(),
            "cart_operations": self.workflow_orchestrator.get_cart_payloads_for_extension(),
            "pending_confirmations": [],  # Any pending user confirmations
            "processed_items": [
                {
                    "name": item.item.name,
                    "status": item.status.value,
                    "match": item.matching_result.best_match.product.display_name if item.matching_result else None
                }
                for item in self.session.processed_items
            ]
        }
        
        output_path = Path(f"extension_manifest_{self.session.session_id}.json")
        with open(output_path, 'w') as f:
            json.dump(manifest, f, indent=2)
        
        return {
            "status": "success",
            "manifest_path": str(output_path),
            "ready_for_extension": True
        }
        
    except Exception as e:
        return {"error": str(e)}
```

### 4. Browser Extension Handler (Pseudo-code)

```javascript
// Browser extension code (conceptual)
class HEBCartExecutor {
    async executeCartPayloads(payloads) {
        const results = [];
        
        for (const item of payloads.payloads) {
            try {
                // Execute GraphQL mutation using browser's authenticated session
                const response = await fetch('https://www.heb.com/graphql', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        // Browser automatically includes cookies
                    },
                    credentials: 'include',
                    body: JSON.stringify(item.payload.graphql)
                });
                
                const result = await response.json();
                results.push({
                    item: item.item,
                    success: !result.errors,
                    response: result
                });
            } catch (error) {
                results.push({
                    item: item.item,
                    success: false,
                    error: error.message
                });
            }
        }
        
        return results;
    }
}
```

## 🎯 Benefits of This Architecture

1. **Security**: Agent never handles authentication credentials
2. **Reliability**: Browser handles all authenticated operations
3. **Compliance**: No bot detection issues since browser makes requests
4. **Flexibility**: Agent can run anywhere, extension handles local auth
5. **Clean Separation**: Clear boundary between intelligence (agent) and execution (browser)

## 📋 Migration Steps

1. **Remove all GraphQL client usage** from workflow when doing cart operations
2. **Replace CartManager with CartPayloadGenerator** 
3. **Export payloads instead of executing operations**
4. **Browser extension picks up payloads and executes**

This is the RIGHT architecture for your use case! The agent becomes a pure intelligence layer that generates instructions, while the browser extension handles all the authenticated execution.