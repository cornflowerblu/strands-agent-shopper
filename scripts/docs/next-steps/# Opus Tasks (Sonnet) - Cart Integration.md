# Opus Tasks (Sonnet) - Cart Integration Migration

## 1: Implement Browser-Based Cart Architecture

### 1.1 Create CartPayloadGenerator Class

- Implement CartPayloadGenerator class in cart.py (replaces direct GraphQL calls)
- Add generate_add_to_cart_payload(product_id, sku_id, quantity, store_id) method
- Add generate_cart_operation_batch(items: List[ProcessedItem]) method
- Implement \_get_add_to_cart_mutation() with proper GraphQL mutation template
- Add create_cart_payload_generator() factory function

### 1.2 Update WorkflowOrchestrator for Payload Generation

- Replace CartManager initialization with CartPayloadGenerator in **init**
- Add self.cart_payloads = [] list to store generated payloads
- Modify \_add_item_to_cart() to generate payloads instead of making requests
- Add get_cart_payloads_for_extension() method to return formatted payload data
- Update cart operation logging to use [CART-PAYLOAD] prefix

### 1.3 Add Agent Export Tools

- Implement get_cart_payloads_for_extension() tool in agent.py
- Implement export_extension_manifest() tool for complete session data
- Create artifacts directory structure: ./artifacts/<session_id>/
- Save cart*payloads*{session*id}.json and extension_manifest*{session_id}.json
- Add timestamping and metadata to all exported files

### 1.4 Implement Configuration Mode System

- Add SHOPPING_CART_MODE environment variable (payload|direct, default=payload)
- Update workflow initialization to respect cart mode
- Add mode detection and logging throughout cart operations
- Ensure backward compatibility for direct mode with authentication

## 2: Fix Current Direct Cart Integration (Temporary)

### 2.1 Wire GraphQL Client Through Workflow

- Update create_workflow_orchestrator() in agent.py to pass self.graphql_client
- Modify workflow.py create_workflow_orchestrator() to accept graphql_client parameter
- Ensure CartManager only initializes when graphql_client present and mode=direct
- Add proper error handling for missing GraphQL client

### 2.2 Enhance Agent Authentication Flow

- Update execute_shopping_plan() instructions to check authentication before workflow creation
- Add environment variable auto-detection for HEB_COOKIES in agent initialization
- Implement proper timing for GraphQL client readiness before workflow creation
- Add diagnostic logging for authentication status and GraphQL client availability

### 2.3 Create Diagnostic Tools

- Implement quick_test.py script for validating cookies, GraphQL client, and orchestrator
- Add strategic logging in create_workflow_orchestrator() method
- Update test_workflow_with_real_cart.py to work with current architecture
- Add connection health checks and verbose error reporting

## 3: Enhance Product Matching for Cart Operations

### 3.1 Robust SKU Extraction

- Implement extract_best_sku_for_cart(product) function with fallback logic
- Handle both list and dict price_info structures in product data
- Add validation for required cart operation fields (product_id, sku_id)
- Create unit tests for SKU extraction across different product variants

### 3.2 Improve Product Matching Quality

- Enhance \_find_best_product_match() scoring algorithm
- Add better handling for in-stock vs out-of-stock products
- Implement preference-based scoring (store brands, budget mode, organic)
- Add category and size matching improvements

### 3.3 Policy Enforcement Integration

- Ensure substitution policies gate payload generation
- Add confirmation checkpoints before expensive or restricted items
- Implement price delta threshold enforcement
- Add alcohol/age-restricted item detection and confirmation requirements

## 4: Browser Extension Integration

### 4.1 Payload File Communication

- Design file-based communication protocol between agent and extension
- Implement payload file watching/polling in browser extension
- Add session correlation and artifact management
- Create standardized payload format specification

### 4.2 Browser-Side Cart Execution

- Implement HEBCartExecutor class for browser extension
- Add fetch() calls to https://www.heb.com/graphql with credentials: 'include'
- Implement cartId discovery and refresh in browser context
- Add batch processing, rate limiting, and retry logic for cart operations

### 4.3 Result Feedback Loop

- Implement result file generation from extension back to agent
- Add per-item success/failure tracking
- Create session result aggregation and reporting
- Add error handling and diagnostic information flow

## 5: Testing and Validation

### 5.1 Payload Generation Testing

- Unit tests for CartPayloadGenerator methods
- Integration tests for workflow payload generation
- Validation tests for GraphQL mutation format and variables
- End-to-end payload export testing

### 5.2 Mode Switching Testing

- Tests for SHOPPING_CART_MODE=payload vs direct behavior
- Backward compatibility validation for existing direct mode
- Authentication flow testing in both modes
- Error handling validation for missing dependencies

### 5.3 Browser Integration Testing

- Mock browser extension for payload consumption testing
- Real browser extension testing with actual HEB.com
- Cross-browser compatibility validation
- Session correlation and artifact persistence testing

## 6: Documentation and Developer Experience

### 6.1 Update Documentation

- Update README.md with new architecture diagram
- Document browser extension setup and usage
- Add security notes about authentication separation
- Create developer setup guide for both modes

### 6.2 CLI and Tooling

- Add CLI commands for payload export and manifest generation
- Create VS Code tasks for common development workflows
- Add debugging tools and diagnostic commands
- Implement session artifact browsing tools

### 6.3 Configuration Management

- Document environment variable configuration
- Add configuration validation and health checks
- Create example .env files for different deployment scenarios
- Add runtime configuration switching capabilities

## 7: Monitoring and Observability

### 7.1 Structured Logging

- Standardize logger names across modules (CART-PAYLOAD, WORKFLOW, MATCH, EXT)
- Add correlation IDs for session tracking
- Implement structured log format with event types
- Add performance timing and operation metrics

### 7.2 Error Tracking and Diagnostics

- Comprehensive error categorization and handling
- Add diagnostic information collection for troubleshooting
- Implement health check endpoints and status reporting
- Create error recovery and retry mechanisms

### 7.3 Session and Artifact Management

- Implement session lifecycle management
- Add artifact cleanup and retention policies
- Create session browsing and replay capabilities
- Add export/import functionality for session data

## 8: Future Refactoring (Post-MVP)

### 8.1 Module Decomposition

- Extract agent tools into heb_shopping_agent/tools/ modules
- Move workflow orchestration to heb_shopping_agent/workflows/
- Separate concerns for discovery, matching, and cart operations
- Implement proper dependency injection patterns

### 8.2 State Management Improvement

- Replace ad-hoc stage handling with formal state machine
- Implement proper async context managers for resource cleanup
- Add transaction-like semantics for multi-step operations
- Create checkpoint and rollback mechanisms

### 8.3 Testing Infrastructure

- Comprehensive unit test suite for all modules
- Integration testing framework with mocked dependencies
- End-to-end testing with real browser automation
- Performance and load testing capabilities
