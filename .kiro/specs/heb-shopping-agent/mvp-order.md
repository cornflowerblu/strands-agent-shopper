# MVP Implementation Order

## Critical Path Analysis

The MVP should focus on proving the core concept: **Can we successfully discover, match, and add HEB products to cart using their APIs?** This requires validating the most uncertain and critical components first.

## MVP Phase 1: Core API Validation (Highest Risk)

_Goal: Prove we can interact with HEB's APIs and extract product data_

### 1. Basic HEB API Integration (Task 3.1, 3.2)

- **Why First**: This is the highest risk - if HEB's APIs don't work as expected, the entire project fails
- **Deliverable**: Successfully query HEB GraphQL and search APIs, extract product data
- **Validation**: Can we get product lists for basic queries like "celery" or "chicken"?

### 2. Authentication and Cart Operations (Task 6.1)

- **Why Second**: Cart operations are the end goal - need to validate this works early
- **Deliverable**: Successfully add a single hardcoded product to cart using GraphQL
- **Validation**: Can we add items to cart with provided authentication cookies?

### 3. Basic Product Matching (Task 4.1)

- **Why Third**: Core intelligence - can we match discovered products to grocery items?
- **Deliverable**: Simple matching algorithm that finds products by name similarity
- **Validation**: Given "chicken breast", can we find and rank relevant HEB products?

## MVP Phase 2: End-to-End Workflow (Medium Risk)

_Goal: Create a minimal working shopping agent for simple cases_

### 4. Basic Strands Agent (Task 7.1, 7.2 simplified)

- **Why Fourth**: Minimal agent that can process one item end-to-end
- **Deliverable**: Agent that takes one grocery item, finds products, and adds to cart
- **Validation**: Can we shop for a single item like "English cucumbers" automatically?

### 5.  Grocery Plan Task 2.1

- **Why Fifth**: Test multi-item processing with just 2 items from grocery.json
- **Deliverable**: Process 20 itemsfrom example plan
- **Validation**: Can we successfully shop for 20 items end-to-end?

### 6. Simple Error Handling (Task 8.1 basic)

- **Why Sixth**: Handle common failures gracefully for our 2-item test
- **Deliverable**: Basic retry logic for API failures, fallback from GraphQL to search
- **Validation**: When one of our 2 test items fails via GraphQL, does it succeed via search?
- **Scope**: Focus only on discovery failures, not cart operation failures (those come later)

## MVP Phase 3: User Experience (Lower Risk)

_Goal: Make the MVP usable for real shopping scenarios_

### 7. Multi-Item Processing (Task 7.3 basic)

- **Why Seventh**: Process multiple items from grocery plan
- **Deliverable**: Loop through grocery plan items and process each one
- **Validation**: Can we shop for 5-10 items from the example grocery plan?

### 8. Basic Confirmation Workflow (Task 5.1 simplified)

- **Why Eighth**: Handle high-value items that need approval
- **Deliverable**: Simple confirmation for items marked with require_confirm
- **Validation**: Does the agent ask for approval on steaks and salmon?

### 9. Shopping Report (Task 9.1 basic)

- **Why Ninth**: Users need to see what happened
- **Deliverable**: Simple summary of successful/failed items
- **Validation**: Clear report of what was added to cart vs. what failed?

## MVP Phase 4: Polish and Reliability (Lowest Risk)

_Goal: Make the MVP robust enough for regular use_

### 10. Substitution Logic (Task 4.2, 4.3)

- **Why Tenth**: Handle cases where exact matches aren't available
- **Deliverable**: Basic substitution with size/brand variations
- **Validation**: Can we substitute "baby bella" for "cremini" mushrooms?

### 11. HTML Fallback (Task 3.3)

- **Why Eleventh**: Additional resilience when APIs are limited
- **Deliverable**: Parse category pages when GraphQL/search fails
- **Validation**: Can we still find products when primary methods fail?

### 12. Markdown Conversion (Task 2.2)

- **Why Twelfth**: Nice-to-have for user experience
- **Deliverable**: Convert markdown grocery lists to JSON
- **Validation**: Can we process the grocery.md example file?

## Deferred to Post-MVP

### Advanced Features (Implement Later)

- **Recipe Validation** (Task 9.3): Complex logic, not critical for basic shopping
- **Advanced Confirmation Logic** (Task 5.2): Can start with simple confirmations
- **Comprehensive Testing** (Task 10): Important but not blocking for MVP
- **Documentation** (Task 11): Can be minimal for MVP
- **Performance Optimization** (Task 8.2): Optimize after proving it works

## MVP Success Criteria

### Phase 1 Success: "API Proof of Concept"

- [ ] Successfully query HEB GraphQL API for product data
- [ ] Successfully add at least one product to cart via API
- [ ] Basic product matching works for simple queries

### Phase 2 Success: "Minimal Shopping Agent"

- [ ] Process 2 items from grocery plan end-to-end
- [ ] Successfully add both items to cart (or provide clear failure reasons)
- [ ] Handle API failures gracefully with fallbacks

### Phase 3 Success: "Usable Shopping Tool"

- [ ] Process the full example grocery plan
- [ ] Handle confirmations for high-value items
- [ ] Provide clear success/failure reporting

### Phase 4 Success: "Production-Ready MVP"

- [ ] Handle substitutions intelligently
- [ ] Work even when primary APIs are restricted
- [ ] Support both JSON and markdown input formats

## Implementation Strategy

### Week 1: API Validation (Phase 1)

Focus entirely on proving HEB API integration works. Don't build any agent framework yet - just write simple scripts that can:

- Query HEB APIs
- Add items to cart
- Match products to queries

### Week 2: Basic Agent (Phase 2)

Build minimal Strands agent that can process one item end-to-end. Focus on the happy path.

### Week 3: Multi-Item Processing (Phase 3)

Extend to handle multiple items and basic user interactions.

### Week 4: Polish and Edge Cases (Phase 4)

Add substitution logic, fallbacks, and input format flexibility.

## Risk Mitigation

### Highest Risk: HEB API Access

- **Mitigation**: Start with API validation immediately
- **Fallback**: If GraphQL is restricted, focus on search + HTML parsing
- **Test Early**: Try different product categories and edge cases

### Medium Risk: Authentication Complexity

- **Mitigation**: Test cart operations early with provided cookies
- **Fallback**: If cart operations fail, focus on product discovery and provide shopping lists
- **Test Early**: Verify authentication works across different sessions

### Lower Risk: Product Matching Accuracy

- **Mitigation**: Start with simple name matching, improve iteratively
- **Fallback**: Present multiple options to user when uncertain
- **Test Early**: Use example grocery items to validate matching logic

This MVP order ensures we validate the riskiest assumptions first while building toward a working shopping agent incrementally.
