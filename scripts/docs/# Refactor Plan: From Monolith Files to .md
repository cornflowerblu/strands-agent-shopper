# Refactor Plan: From Monolith Files to Maintainable Modules

Goal

- Reduce cognitive load by decomposing giant files into cohesive modules.
- Stabilize contracts/interfaces first, then move implementations.
- Keep the app running at every step (strangler-fig approach).
- Improve IDE performance and contributor velocity.

Milestones (High-Level)

1. Define boundaries and contracts (week 0–1)
2. Extract domain models and contracts (week 1)
3. Carve adapters and workflow engine (week 1–2)
4. Move agent/tools into modules (week 2)
5. Introduce DI/config and facades (week 2–3)
6. Hardening: tests, logging, CI, docs (week 3)

---

## 1) Define Boundaries and Contracts

What to decide now

- Domains: models, matching, workflow, cart (direct/payload), discovery/search.
- Interfaces: cart operations (payload contract), browser manifest, GraphQL operations.
- API surface: what other modules call.

Actions

- Lock schemas for cross-boundary contracts (agent ↔ extension).
- Pin GraphQL operation docs for cart.

Artifacts

- schemas/cart-payload.v1.schema.json
- schemas/extension-manifest.v1.schema.json
- contracts/addItemsToCart.graphql

Add the schemas now (used by tests, generator, and extension).

```json
// filepath: /Users/rourich/Development/strands-shopping-agent/schemas/cart-payload.v1.schema.json
{
  "$id": "https://schemas.strands.dev/heb/cart-payload.v1.schema.json",
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "Cart Operation Payload (v1)",
  "type": "object",
  "additionalProperties": false,
  "required": [
    "payloadSchemaVersion",
    "operation",
    "timestamp",
    "payload",
    "graphql"
  ],
  "properties": {
    "payloadSchemaVersion": { "type": "string", "const": "v1" },
    "operation": { "type": "string", "enum": ["ADD_TO_CART"] },
    "timestamp": { "type": "string", "format": "date-time" },
    "payload": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "productId",
        "upc",
        "quantity",
        "storeId",
        "fulfillmentType"
      ],
      "properties": {
        "productId": { "type": "string" },
        "upc": { "type": "string" },
        "quantity": { "type": "integer", "minimum": 1 },
        "storeId": { "type": "string" },
        "fulfillmentType": {
          "type": "string",
          "enum": ["CURBSIDE", "DELIVERY", "SHIP"]
        }
      }
    },
    "graphql": {
      "type": "object",
      "additionalProperties": false,
      "required": ["operationName", "query", "variables"],
      "properties": {
        "operationName": { "type": "string", "const": "AddItemsToCart" },
        "query": {
          "type": "string",
          "minLength": 20,
          "pattern": "mutation\\s+AddItemsToCart"
        },
        "variables": {
          "type": "object",
          "additionalProperties": false,
          "required": ["input", "storeId"],
          "properties": {
            "storeId": { "type": "string" },
            "input": {
              "type": "object",
              "additionalProperties": false,
              "required": ["items"],
              "properties": {
                "cartId": { "type": ["string", "null"] },
                "items": {
                  "type": "array",
                  "minItems": 1,
                  "items": {
                    "type": "object",
                    "additionalProperties": false,
                    "required": ["productId", "upc", "quantity"],
                    "properties": {
                      "productId": { "type": "string" },
                      "upc": { "type": "string" },
                      "quantity": { "type": "integer", "minimum": 1 }
                    }
                  }
                }
              }
            }
          }
        }
      }
    }
  }
}
```

```json
// filepath: /Users/rourich/Development/strands-shopping-agent/schemas/extension-manifest.v1.schema.json
{
  "$id": "https://schemas.strands.dev/heb/extension-manifest.v1.schema.json",
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "Extension Manifest (v1)",
  "type": "object",
  "additionalProperties": false,
  "required": [
    "manifestSchemaVersion",
    "session_id",
    "timestamp",
    "cart_operations",
    "processed_items"
  ],
  "properties": {
    "manifestSchemaVersion": { "type": "string", "const": "v1" },
    "session_id": { "type": "string" },
    "timestamp": { "type": "string", "format": "date-time" },
    "cart_operations": {
      "type": "object",
      "additionalProperties": false,
      "required": ["session_id", "timestamp", "payloads", "summary"],
      "properties": {
        "session_id": { "type": "string" },
        "timestamp": { "type": "string", "format": "date-time" },
        "payloads": {
          "type": "array",
          "items": {
            "type": "object",
            "additionalProperties": false,
            "required": ["item", "payload"],
            "properties": {
              "item": { "type": "string" },
              "payload": {
                "$ref": "https://schemas.strands.dev/heb/cart-payload.v1.schema.json"
              }
            }
          }
        },
        "summary": {
          "type": "object",
          "additionalProperties": false,
          "required": ["total_items", "requires_browser_auth"],
          "properties": {
            "total_items": { "type": "integer", "minimum": 0 },
            "requires_browser_auth": { "type": "boolean", "const": true }
          }
        }
      }
    },
    "processed_items": {
      "type": "array",
      "items": {
        "type": "object",
        "additionalProperties": true,
        "required": ["name", "status"],
        "properties": {
          "name": { "type": "string" },
          "status": { "type": "string" },
          "match": { "type": ["string", "null"] }
        }
      }
    },
    "pending_confirmations": { "type": "array", "items": { "type": "object" } }
  }
}
```

```graphql
# filepath: /Users/rourich/Development/strands-shopping-agent/contracts/addItemsToCart.graphql
mutation AddItemsToCart($input: CartMutationInput!, $storeId: String!) {
  addItemsToCart(input: $input, storeId: $storeId) {
    cart {
      id
      itemCount
      items {
        id
        productId
        quantity
        price
      }
    }
    errors {
      code
      message
    }
  }
}
```

---

## 2) Establish Package Structure (create empty modules first)

Target structure (incrementally migrate into this):

```text
heb_shopping_agent/
  __init__.py
  config.py
  models/                 # domain types
    __init__.py
    product.py
    cart.py
    session.py
  matching/
    __init__.py
    scoring.py
    sku_extraction.py
  workflows/
    __init__.py
    orchestrator.py
    stages/
      __init__.py
      discovery.py
      confirmation.py
      cart_payloads.py
  adapters/
    __init__.py
    graphql_client.py      # HEB GraphQL
    browser_payloads.py    # payload generator
  tools/
    __init__.py
    agent_tools.py
  agent/
    __init__.py
    agent.py               # slim facade; delegates to tools/workflows
schemas/
contracts/
docs/
tests/
```

Why this helps

- Enforces hexagonal boundaries (domain, workflows, adapters).
- Limits cross-imports and circular dependencies.

---

## 3) Extract Domain Models and Utilities First

Actions

- Move Pydantic/dataclass models from giant files into heb_shopping_agent/models/.
- Move pure functions (SKU extraction, scoring) to matching/.
- Keep imports stable: add re-export in **init**.py if needed.

Guardrails

- Add unit tests around the extracted functions (no behavior change).
- Keep names the same; only move locations.

---

## 4) Split Workflow Orchestrator and Stages

Actions

- Move the orchestration class into workflows/orchestrator.py.
- Create explicit stage modules (discovery, confirmation, cart_payloads).
- Orchestrator composes stages; stages depend on domain + adapters only.

Short-term adapter

- Keep CartManager (direct) and CartPayloadGenerator (payload) behind a small interface; select via config mode.

---

## 5) Slim the Agent: Tools and Facade

Actions

- Move tool functions into tools/agent_tools.py (logical groups).
- Keep a slim agent/agent.py that:
  - Parses inputs
  - Wires dependencies (DI)
  - Delegates to workflows/tools
- Expose a clean API in heb_shopping_agent/**init**.py.

---

## 6) Introduce Dependency Injection and Config

Lightweight DI

- Start with a ServiceContainer object that builds clients and services lazily.
- Pass dependencies explicitly to workflows/stages (no globals).

Config

- Centralize env/config (mode, storeId) in config.py.
- Make components read config from injected object, not os.environ.

---

## 7) Add Testing and CI from the Start

Tests to add with each extraction

- Unit tests for each moved function/class.
- Contract tests validating schemas for payloads/manifest.
- Snapshot tests for payload shapes.

CI

- Pre-commit: ruff, black, isort, mypy.
- pytest with coverage gate on core modules.
- Nightly mutation tests for matching and payload generation.

---

## 8) Editor and Workspace Performance (VS Code/Pylance)

During refactor, speed up Pylance by scoping analysis.

```json
// filepath: /Users/rourich/Development/strands-shopping-agent/.vscode/settings.json
{
  "python.analysis.exclude": [
    "**/node_modules",
    "**/__pycache__",
    ".git",
    "**/build",
    "venv/**"
  ],
  "python.analysis.include": ["heb_shopping_agent/**/*", "tests/**/*"],
  "python.analysis.indexing": false,
  "python.analysis.userFileIndexingLimit": 1000,
  "python.analysis.languageServerMode": "light",
  "python.analysis.autoImportCompletions": false,
  "python.analysis.typeCheckingMode": "basic",
  "python.analysis.extraPaths": ["./", "./heb_shopping_agent"]
}
```

Tip: Open only the heb_shopping_agent folder during heavy refactors.

---

## 9) Coding Standards and Tooling

Adopt consistent standards

- ruff + black + isort + mypy
- docstrings with concise examples
- logging: structured, namespaced (WORKFLOW, CART-PAYLOAD, MATCH, EXT)

pre-commit

```toml
// filepath: /Users/rourich/Development/strands-shopping-agent/.pre-commit-config.yaml
repos:
- repo: https://github.com/astral-sh/ruff-pre-commit
  rev: v0.6.9
  hooks:
    - id: ruff
      args: [--fix]
- repo: https://github.com/psf/black
  rev: 24.8.0
  hooks:
    - id: black
- repo: https://github.com/pycqa/isort
  rev: 5.13.2
  hooks:
    - id: isort
- repo: https://github.com/pre-commit/mirrors-mypy
  rev: v1.10.0
  hooks:
    - id: mypy
```

---

## 10) Strangler-Fig Migration Steps (Per PR)

Each PR should:

1. Move a small, cohesive piece (e.g., sku_extraction.py).
2. Add/adjust tests to preserve behavior.
3. Update imports and add temporary re-exports if needed.
4. Add logging where boundaries were created.
5. Keep coverage green.

Suggested order

- Move models
- Move matching utilities
- Introduce payload generator adapter
- Split orchestrator and stages
- Slim agent and move tools
- Add DI/config and remove remaining long imports

---

## 11) Example Interface for Cart Backends

Keep browser payload and direct cart behind a common protocol.

```python
// filepath: /Users/rourich/Development/strands-shopping-agent/heb_shopping_agent/adapters/browser_payloads.py
from typing import Protocol, Dict, Any, List, Optional
from datetime import datetime

class CartBackend(Protocol):
    def add_item(self, product_id: str, sku_id: str, quantity: int, store_id: str) -> Dict[str, Any]: ...

class CartPayloadGenerator:
    def add_item(self, product_id: str, sku_id: str, quantity: int, store_id: str) -> Dict[str, Any]:
        return {
            "payloadSchemaVersion": "v1",
            "operation": "ADD_TO_CART",
            "timestamp": datetime.utcnow().isoformat(),
            "payload": {
                "productId": product_id,
                "upc": sku_id,
                "quantity": quantity,
                "storeId": store_id,
                "fulfillmentType": "CURBSIDE"
            },
            "graphql": {
                "operationName": "AddItemsToCart",
                "query": "mutation AddItemsToCart($input: CartMutationInput!, $storeId: String!) { addItemsToCart(input: $input, storeId: $storeId) { cart { id itemCount } errors { code message } } }",
                "variables": {
                    "storeId": store_id,
                    "input": {"cartId": None, "items": [{"productId": product_id, "upc": sku_id, "quantity": quantity}]}
                }
            }
        }
```

Swap implementations at composition time based on mode (payload|direct).

---

## 12) Acceptance Criteria

- Giant files reduced to focused modules with <500 LOC each.
- Agent facade delegates to workflows/tools; no direct business logic.
- Payload and direct cart share an interface; mode-switchable.
- Contracts versioned and validated in CI.
- VS Code remains responsive during refactors.

---

## 13) Risks and Mitigations

- Risk: Circular imports during partial moves → Mitigation: move leaf utilities first and re-export from **init** temporarily.
- Risk: Behavior regressions → Mitigation: add unit tests before moving code.
- Risk: IDE slowdown → Mitigation: Pylance light mode, exclude folders, open subfolder.
- Risk: Team disruption → Mitigation: small, frequent PRs with clear module boundaries.

---

## 14) What to Tackle This Week

- Create schemas/ and contracts/ (commit now).
- Extract sku_extraction.py + tests.
- Create adapters/browser_payloads.py and wire minimal usage in workflow (behind feature flag).
- Split workflows/orchestrator.py and move cart-related stage.
- Add pre-commit and VS Code settings.

Small, safe, high-impact steps.
