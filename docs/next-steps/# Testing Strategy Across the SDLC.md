# Testing Strategy Across the SDLC

Goal: Build confidence continuously, not just at the end. Each phase on the critical path gets targeted tests, fast feedback, and clear quality gates.

## SDLC Overview and Quality Gates

- Plan: Define testable requirements and acceptance criteria tied to tasks.
- Design: Establish contracts (JSON schemas, GraphQL ops) and test stubs.
- Build: TDD for core logic, unit + property tests.
- Integrate: Contract + integration tests between modules and with the extension.
- Validate: E2E dry-runs, performance, and resilience.
- Release: CI gates with coverage and mutation checks; smoke in “payload” mode.

Quality gates per PR:

- Lint/format/type: ruff + black + mypy
- Unit + contract tests: pytest + jsonschema
- Coverage: ≥80% on core modules (payload gen, workflow cart path)
- Mutation tests (weekly/nightly): mutmut on payload generator and SKU extraction

---

## Phase-by-Phase Test Plan (tied to Critical Path)

### Phase 1: Quick Win – Fix Direct Mode

Related tasks: 2.1, 2.3

- Unit
  - Agent passes graphql_client to workflow (agent.create_workflow_orchestrator)
  - Workflow initializes CartManager only when graphql_client present
- Integration (mocked GraphQL)
  - CartManager add-to-cart happy path with stubbed server
  - Mode toggle smoke: SHOPPING_CART_MODE=direct vs payload
- Diagnostics
  - Log assertions: clear indication of selected mode and availability of CartManager
    Quality gate: Direct mode smoke test green with mocked GraphQL.

### Phase 2: Core Payload Architecture

Related tasks: 1.1, 1.2

- Unit
  - CartPayloadGenerator.generate_add_to_cart_payload structure, required fields
  - \_get_add_to_cart_mutation contains required op name/vars
- Contract
  - JSON Schema for cart payloads; validate generated payloads
  - Snapshot tests for payload shape (stable across changes)
- Integration
  - Workflow \_add_item_to_cart produces payload and updates item status
  - get_cart_payloads_for_extension aggregates items correctly
    Quality gate: Payload generation passes schema + snapshots; workflow produces N payloads from N confirmed items.

### Phase 3: Agent Export Tools

Related tasks: 1.3

- Unit
  - Filesystem interactions write to ./artifacts/<session_id>/
  - Error handling: no orchestrator/session -> friendly errors
- Contract
  - Manifest JSON schema (versioned); validate file contents
- Concurrency
  - Multiple invocations don’t corrupt outputs (timestamped filenames)
    Quality gate: Exported JSON validates against schema; artifacts directory indexed.

### Phase 4: Configuration & Mode Switching

Related tasks: 1.4

- Unit
  - Mode resolver precedence (env > CLI > default)
- Integration
  - Workflow respects mode: payload mode does not create CartManager; direct mode does when client exists
- Observability
  - Logs include mode and rationale
    Quality gate: Parametrized test across modes passes; log assertions present.

### Phase 5: SKU Extraction & Matching

Related tasks: 3.1

- Unit
  - extract_best_sku_for_cart with variants: multiple SKUs, missing fields, dict/list structures
- Property-based
  - Hypothesis: random product shapes with invariants (must return None or valid sku_id/product_id)
- Golden tests
  - Realistic product fixtures (sanitized) as golden files; ensure stable output
    Quality gate: 100% branch coverage on SKU extraction; no regressions on golden fixtures.

### Phase 6: Browser Extension MVP

Related tasks: 4.1, 4.2

- Contract (cross-boundary)
  - Shared JSON schema for payloads (versioned); validated in Python and in extension tests
- Extension unit (JS/TS)
  - HEBCartExecutor consumes payload and builds fetch calls (mock fetch)
  - cartId discovery logic mocked and verified
- End-to-end dry run
  - Python generates payload file; extension test harness reads it and issues mocked network calls; asserts success per item
    Quality gate: Contract tests pass in both repos; dry-run E2E succeeds without network.

### Phase 7: Testing & Docs

Related tasks: 5.1, 6.1

- Docs tests
  - Ensure README usage snippets run (doctest or small smoke)
- Integration
  - Full flow in payload mode from plan → payloads → validated manifest
- Performance
  - Generate 1k payloads under threshold (e.g., <1s locally)
    Quality gate: E2E payload-mode test stable; performance threshold met.

---

## Cross-Cutting Test Types and Tooling

### Contracts and Schemas

- JSON Schema: cart payloads and extension manifest
- GraphQL Contract: Pin mutation name and variable structure; alert on schema drift
- Versioning: payloadSchemaVersion in manifest; extension enforces compatible versions

### Security and Privacy

- Negative tests: Agent never persists cookies/auth tokens
- Log scanning: ensure no secrets/cookies in logs/artifacts
- Artifact validator: CI job validates manifests don’t contain PII

### Resilience and Error Handling

- Network/error simulations in extension tests (timeouts, 429, partial failures)
- Workflow fallbacks: item without match → no payload; logged with reason
- Retry/backoff policy tests (extension)

### Observability

- Structured logs tests (CART-PAYLOAD, WORKFLOW, MATCH, EXT)
- Correlation IDs per session in logs and artifacts

### Performance and Scale

- Micro-benchmarks for payload generation
- Memory leak checks with large shopping lists

### Mutation Testing (nightly)

- mutmut on CartPayloadGenerator and SKU extraction to catch weak assertions

---

## Test Data and Fixtures

- Product fixtures
  - Diverse SKUs: single/multi-variant, OOS flags, missing fields
  - Stored as JSON in tests/fixtures/products/
- Session fixtures
  - Small, medium, large shopping lists (5/25/100 items)
- Golden payloads
  - Snapshot-approved examples stored under tests/golden/payloads/

---

## CI/CD Integration (GitHub Actions example)

- Jobs
  - lint-type: ruff, black --check, mypy
  - unit-contract: pytest -q; jsonschema validation
  - coverage: coverage xml; fail <80% for target modules
  - mutation (nightly): mutmut run (allow failure on PRs)
  - extension-tests: npm ci && npm test (mocked fetch, schema validation)
- Artifacts
  - Upload test reports, coverage, and example payloads for debugging

---

## Local Developer Experience

- VS Code tasks
  - Test (quick): pytest -q -k "payload or sku"
  - Test (all): pytest -q
  - Lint/type: ruff check . && mypy .
- Make targets (optional)
  - make test, make lint, make coverage, make e2e-dryrun
- Fast feedback
  - Watch mode for tests on core packages (pytest-xdist, pytest-watch)

---

## Sample Skeletons

Python unit test (payload generator):

```python
# tests/test_cart_payload_generator.py
def test_add_to_cart_payload_shape(cart_payload_gen):
    payload = cart_payload_gen.generate_add_to_cart_payload("p1", "sku1", 2, "521")
    assert payload["operation"] == "ADD_TO_CART"
    assert payload["graphql"]["operationName"] == "AddItemsToCart"
    validate(payload, CART_PAYLOAD_JSON_SCHEMA)
```

Extension unit test (TS/Jest):

```ts
it("builds authenticated fetch for payload", async () => {
  global.fetch = jest
    .fn()
    .mockResolvedValue({ json: async () => ({ data: {} }) } as any);
  const result = await exec.executeCartPayloads({
    payloads: [{ item: "Milk", payload }],
  });
  expect(fetch).toHaveBeenCalledWith(
    "https://www.heb.com/graphql",
    expect.objectContaining({ credentials: "include" })
  );
});
```

---

## Traceability Matrix (Lightweight)

- Phase 2 (1.1/1.2) → tests/test_cart_payload_generator.py, tests/test_workflow_payloads.py
- Phase 3 (1.3) → tests/test_agent_exports.py, schema: schemas/manifest.schema.json
- Phase 4 (1.4) → tests/test_modes.py (env paramization, log assertions)
- Phase 5 (3.1) → tests/test_sku_extraction.py (property + golden)
- Phase 6 (4.1/4.2) → extension tests + tests/test_contract_payload_schema.py
- Phase 1 (2.1/2.3) → tests/test_direct_mode_wiring.py, tests/test_cartmanager_mock.py

---

## Acceptance Criteria (Testable)

- Payload-only mode: No cookies or auth handled in Python; all payloads validate against schema.
- Direct mode: With cookies and SHOPPING_CART_MODE=direct, CartManager adds at least one mocked item.
- Extension end-to-end: Given manifest/payloads, extension mock executes all operations successfully and reports outcomes.
- Observability: Logs contain session correlation IDs and selected mode; no secrets present.

This plan ensures continuous confidence from design through release, prioritizing the critical path and embedding tests at each step.
