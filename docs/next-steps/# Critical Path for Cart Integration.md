# Critical Path for Cart Integration

## Phase 1: Quick Win - Fix Direct Mode (1-2 hours)

**Impact: Immediate cart functionality for testing**

### Tasks from List:

- **2.1** Wire GraphQL Client Through Workflow
  - Update create_workflow_orchestrator() in agent.py to pass self.graphql_client
  - Modify workflow.py create_workflow_orchestrator() to accept graphql_client parameter

### Implementation:

```python
# In agent.py, line ~2631
self.workflow_orchestrator = create_workflow_orchestrator(
    session=self.session,
    confirmation_handler=self._handle_workflow_confirmation,
    max_parallel_items=max_parallel_items,
    graphql_client=self.graphql_client  # ADD THIS LINE
)
```

### Validation:

- **2.3** Create quick_test.py diagnostic script
- Run test_workflow_with_real_cart.py to verify cart operations work

**Why First**: This unblocks immediate testing and validates the existing cart infrastructure works before migrating to payload architecture.

---

## Phase 2: Core Payload Architecture (4-6 hours)

**Impact: Enables browser-based cart operations without auth in Python**

### Tasks from List:

- **1.1** Create CartPayloadGenerator Class

  - Implement generate_add_to_cart_payload() method
  - Implement \_get_add_to_cart_mutation() template
  - Add create_cart_payload_generator() factory

- **1.2** Update WorkflowOrchestrator for Payload Generation
  - Replace CartManager with CartPayloadGenerator
  - Modify \_add_item_to_cart() to generate payloads
  - Add get_cart_payloads_for_extension() method

### Implementation Priority:

1. Start with CartPayloadGenerator class (standalone, testable)
2. Update workflow to use it
3. Test payload generation without breaking existing direct mode

**Why Second**: This creates the foundation for the new architecture while keeping direct mode working.

---

## Phase 3: Agent Export Tools (2-3 hours)

**Impact: Makes payloads accessible to browser extension**

### Tasks from List:

- **1.3** Add Agent Export Tools
  - Implement get_cart_payloads_for_extension() tool
  - Implement export_extension_manifest() tool
  - Create artifacts directory structure

### Implementation:

```python
@tool
def get_cart_payloads_for_extension(self) -> Dict[str, Any]:
    """Export cart payloads for browser execution."""
    # Save to ./artifacts/{session_id}/cart_payloads.json
```

**Why Third**: Makes the payload system usable end-to-end, enabling manual testing with browser.

---

## Phase 4: Configuration & Mode Switching (1-2 hours)

**Impact: Clean separation between direct and payload modes**

### Tasks from List:

- **1.4** Implement Configuration Mode System
  - Add SHOPPING_CART_MODE environment variable
  - Update workflow initialization to respect mode
  - Add mode detection logging

### Implementation:

```python
# In workflow.py
cart_mode = os.getenv('SHOPPING_CART_MODE', 'payload')
if cart_mode == 'direct' and graphql_client:
    self.cart_manager = create_stateful_cart_manager(...)
else:
    self.cart_payload_generator = CartPayloadGenerator()
```

**Why Fourth**: Allows safe switching between modes for testing and gradual rollout.

---

## Phase 5: SKU Extraction & Matching Improvements (2-3 hours)

**Impact: Ensures payloads have correct product data**

### Tasks from List:

- **3.1** Robust SKU Extraction
  - Implement extract_best_sku_for_cart(product) with fallbacks
  - Handle list/dict price_info structures

### Implementation:

```python
def extract_best_sku_for_cart(product: Product) -> Optional[Dict[str, Any]]:
    """Extract SKU with multiple fallback strategies."""
    # Try skus[0].id first
    # Fallback to contextPrices[0].skuId
    # Fallback to product.id + "_sku"
```

**Why Fifth**: Without proper SKU extraction, payloads won't work in browser.

---

## Phase 6: Browser Extension MVP (4-6 hours)

**Impact: Completes the end-to-end flow**

### Tasks from List:

- **4.1** Payload File Communication

  - Design payload format specification
  - Implement file watching in extension

- **4.2** Browser-Side Cart Execution
  - Implement HEBCartExecutor class
  - Add GraphQL mutation execution

### Minimal Implementation:

```javascript
// Simple payload executor
async function executePayload(payload) {
  return fetch("https://www.heb.com/graphql", {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload.graphql),
  });
}
```

**Why Sixth**: Completes the MVP loop - agent generates payloads, browser executes them.

---

## Phase 7: Testing & Documentation (2-3 hours)

**Impact: Ensures reliability and usability**

### Tasks from List:

- **5.1** Payload Generation Testing

  - Unit tests for CartPayloadGenerator
  - Integration test for full workflow

- **6.1** Update Documentation
  - Update README with new architecture
  - Document both modes and when to use each

**Why Seventh**: Stabilizes the implementation and makes it maintainable.

---

## Deferred Tasks (Post-MVP)

### Nice-to-Have:

- **4.3** Result Feedback Loop (browser → agent communication)
- **7.1-7.3** Advanced monitoring and observability
- **8.1-8.3** Major refactoring

### Why Deferred:

- MVP works without bidirectional communication
- Monitoring can be added incrementally
- Refactoring should wait until architecture proves stable

---

## Success Metrics

### Phase 1 Success:

- Direct mode cart operations work with cookies

### Phase 3 Success:

- Agent generates valid cart_payloads.json file

### Phase 6 Success:

- Browser extension adds items to real HEB cart

### Overall Success:

- Complete grocery plan → cart payloads → items in HEB cart

---

## Time Estimate: 16-25 hours total

### Week 1 Focus:

- Phase 1-4: Get payload generation working (8-13 hours)

### Week 2 Focus:

- Phase 5-7: Complete browser integration (8-12 hours)

This critical path prioritizes:

1. **Immediate functionality** (fix direct mode)
2. **Core architecture** (payload generation)
3. **End-to-end capability** (browser execution)
4. **Stability** (testing and docs)

Everything else can be added incrementally after MVP success.
