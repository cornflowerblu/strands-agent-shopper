# Opus Tasks - GPT

1: Browser-based Cart Integration (MVP)
1.1 CartPayloadGenerator (agent never touches auth)

- Implement CartPayloadGenerator class to build GraphQL add-to-cart payloads
- Implement generate_add_to_cart_payload(product_id, sku_id, quantity, store_id)
- Implement generate_cart_operation_batch(items: List[ProcessedItem])
- Provide GraphQL mutation template (\_get_add_to_cart_mutation)
  1.2 Workflow integration (payloads instead of requests)
- Inject CartPayloadGenerator into WorkflowOrchestrator
- Replace direct add-to-cart with payload generation in \_add_item_to_cart
- Maintain self.cart_payloads list and add get_cart_payloads_for_extension()
  1.3 Agent export tools
- Add get_cart_payloads_for_extension tool to dump JSON file per session
- Add export_extension_manifest tool aggregating payloads + confirmations
- Write artifacts to ./artifacts/<session_id>/ with timestamps
  1.4 Browser extension execution path
- Implement background script to load manifest/payloads and execute fetch to https://www.heb.com/graphql with credentials: 'include'
- Discover/refresh cartId in browser context before executing mutations
- Handle batching, rate limiting, retries, and response aggregation
- Emit results back to agent (file drop or local HTTP/websocket)
  1.5 Config and feature flag
- Introduce SHOPPING_CART_MODE=payload|direct (default=payload)
- Ensure agent/workflow honor mode and avoid creating CartManager in payload mode

2: Temporary direct-cart hardening (optional, for dev)
2.1 Wire GraphQL client through workflow

- Update workflow.create_workflow_orchestrator(session, ..., graphql_client)
- Pass self.graphql_client from agent.create_workflow_orchestrator
- Initialize CartManager only when graphql_client present and mode=direct
  2.2 Diagnostics and health checks
- Add verbose logs when cart manager missing and which mode is active
- Implement test_graphql_connection tool usage in agent workflows
  2.3 Smoke tests
- quick_test.py to validate cookies, graphql client, and orchestrator creation
- Fix/execute test_workflow_with_real_cart.py guarded by mode=direct

3: Product matching readiness (inputs for payloads)
3.1 Robust SKU extraction

- Implement extract_best_sku_for_cart(product) with list/dict fallback
- Ensure product discovery returns id, sku_id, and price context
- Unit tests for SKU extraction across variants
  3.2 Matching quality and policies
- Tune \_find_best_product_match scoring (stock, brand, size, price)
- Enforce substitution policy in compliance check outputs

4: Workflow checkpoints and confirmations
4.1 Confirmation gating

- Gate payload generation on requires_confirmation flag
- Create checkpoint entries and block until resolved
- Implement resolve flow to re-run payload generation for approved items
  4.2 Policy enforcement
- Enforce allow_brand_subs and size tolerance in matching decisions
- Add human_approval checkpoints before large price deltas

5: Telemetry, logging, and artifacts
5.1 Structured logging

- Standardize logger names: CART-PAYLOAD, WORKFLOW, MATCH, EXT
- Add event ids and per-session correlation ids
- Log mode (payload|direct) at startup of each action
  5.2 Artifact management
- Create ./artifacts/<session_id>/ for payloads, manifests, reports, results
- Timestamped files and index.json for quick access

6: Documentation and developer experience
6.1 Update docs

- README: new architecture diagram and run instructions (agent + extension)
- opus-design.md: keep in sync with implementation details
- Security notes: no cookies in agent; browser-only auth
  6.2 Kiro specs sync
- Update .kiro/specs/heb-shopping-agent/requirements.md and tasks.md
- Add intelligent-product-selection links to matching tasks
  6.3 Tooling/CLI
- CLI command to export payloads and manifest
- VS Code tasks/launch for “Export Cart Payloads” and “Run Orchestrated Workflow”

7: Refactor roadmap (post-MVP)
7.1 Module decomposition

- Extract agent tools into heb_shopping_agent/tools/\*
- Move workflow orchestration into heb_shopping_agent/workflows/\*
  7.2 Dependency injection
- Service container for discovery, workflow, cart (payload/direct)
- Config object injected instead of globals/env reads
  7.3 State machine
- Replace ad-hoc stage handling with a formal state machine library
  7.4 Test suite
- Unit tests for payload generation, matching, policies
- Integration tests with mocked browser executor

8: Acceptance criteria
8.1 Payload-only mode

- Agent runs without cookies; produces JSON payloads for all confirmed items
- get_cart_payloads_for_extension outputs N operations with valid mutation + variables
  8.2 Extension execution
- Running extension on payloads results in items added to real cart
- Extension returns per-item success/errors; agent records results
  8.3 Backward-compatibility (dev)
- With SHOPPING_CART_MODE=direct and cookies set, direct add-to-cart works
- Clear logs indicate which mode was used and why
