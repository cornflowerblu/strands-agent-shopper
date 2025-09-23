# Design Document

## Overview

The Intelligent Product Selection feature transforms the HEB Shopping Agent into a conversational, butler-like personal shopper that leverages existing grocery plan preferences to make smart product recommendations. When multiple products match a grocery item, the agent curates the best 2-3 options and presents them visually for user selection, creating a natural shopping experience that feels like having a knowledgeable friend help you shop.

## Architecture

### High-Level Flow
```
Product Discovery → Preference Filtering → Quality Curation → Visual Presentation → User Selection → Learning
```

### Integration Points
- **Existing Grocery Plan**: Leverages `preferences`, `substitutions_policy`, and `budget_mode` from grocery plan JSON
- **Product Discovery**: Enhances existing search and GraphQL discovery with richer data capture
- **Browser Extension**: Extends popup UI with visual product comparison interface
- **Agent Tools**: Adds new tools for product evaluation and user confirmation

## Components and Interfaces

### 1. Product Evaluator Service

**Purpose**: Curates and ranks products based on grocery plan preferences and common sense quality indicators.

**Key Methods**:
```python
class ProductEvaluator:
    def curate_products(self, products: List[HEBProduct], grocery_item: GroceryItem, 
                       plan_preferences: ShoppingPreferences) -> List[ProductMatch]
    def apply_plan_preferences(self, products: List[HEBProduct], preferences: ShoppingPreferences) -> List[HEBProduct]
    def filter_obvious_issues(self, products: List[HEBProduct]) -> List[HEBProduct]
    def rank_by_common_sense(self, products: List[HEBProduct], grocery_item: GroceryItem) -> List[ProductMatch]
```

**Integration**: 
- Receives products from existing discovery services
- Uses grocery plan preferences as primary filtering criteria
- Returns curated ProductMatch objects with reasoning

### 2. Enhanced Product Models

**Purpose**: Extend existing product models to capture visual and quality data needed for intelligent selection.

**New Fields for HEBProduct**:
```python
class HEBProduct(BaseModel):
    # ... existing fields ...
    
    # Enhanced visual data
    primary_image_url: Optional[str] = None  # Best quality image for display
    image_urls_by_size: Dict[str, str] = Field(default_factory=dict)  # small, medium, large
    
    # Quality indicators
    customer_rating: Optional[float] = None
    review_count: Optional[int] = None
    quality_badges: List[str] = Field(default_factory=list)  # ["organic", "non-gmo", "local"]
    freshness_indicator: Optional[str] = None  # For perishables
    
    # Enhanced pricing context
    unit_price_comparison: Optional[str] = None  # "6¢ per ounce"
    sale_badge: Optional[str] = None  # "20% off this week"
```

**New Confirmation Models**:
```python
class ProductOption(BaseModel):
    product: HEBProduct
    sku: ProductSKU
    recommendation_reason: str  # "This is the store brand option you prefer"
    price_context: str  # "$3.99 for 64oz - about 6¢ per ounce"
    quality_notes: List[str] = Field(default_factory=list)  # ["Great reviews", "On sale"]

class VisualProductConfirmation(BaseModel):
    grocery_item: GroceryItem
    options: List[ProductOption]
    agent_message: str  # "I found these three milk options - which looks good?"
    auto_select_after_seconds: Optional[int] = 30  # Timeout behavior
```

### 3. Visual Confirmation Interface

**Purpose**: Browser extension UI component for displaying product options with images and natural language descriptions.

**Component Structure**:
```javascript
// ProductSelectionModal.js
class ProductSelectionModal {
    constructor(confirmationData) {
        this.options = confirmationData.options;
        this.agentMessage = confirmationData.agent_message;
        this.timeoutSeconds = confirmationData.auto_select_after_seconds;
    }
    
    render() {
        // Create modal with product cards showing:
        // - Large product image
        // - Product name and size
        // - Price with unit comparison
        // - Agent's recommendation reason
        // - Quality badges/notes
    }
    
    handleSelection(selectedOption) {
        // Send selection back to agent
        // Close modal and continue shopping
    }
}
```

**UI Design Principles**:
- **Visual First**: Large, clear product images are the primary selection mechanism
- **Conversational**: Agent message explains options in natural language
- **Quick Decision**: Easy one-click selection with clear visual feedback
- **Mobile Friendly**: Responsive design that works on different screen sizes

### 4. Enhanced Agent Tools

**Purpose**: New agent tools that integrate product evaluation and visual confirmation into the shopping workflow.

**New Tools**:
```python
@tool
def evaluate_product_options(self, products: List[Dict], grocery_item: Dict, 
                           plan_preferences: Dict) -> Dict[str, Any]:
    """Curate and rank products based on plan preferences and quality indicators."""
    
@tool  
def request_visual_product_confirmation(self, options: List[Dict], 
                                      agent_message: str) -> Dict[str, Any]:
    """Present visual product options to user for selection."""
    
@tool
def learn_from_product_selection(self, selected_option: Dict, 
                               rejected_options: List[Dict]) -> Dict[str, Any]:
    """Record user preference for future product curation."""
```

## Data Models

### Enhanced Product Discovery Result
```python
class EnhancedProductDiscoveryResult(BaseModel):
    products: List[HEBProduct]  # Now with enhanced visual/quality data
    source: Literal['graphql', 'search', 'html']
    confidence: float
    search_query: str
    curation_applied: bool = False  # Whether products were pre-filtered
    plan_preferences_used: Optional[ShoppingPreferences] = None
    timestamp: datetime = Field(default_factory=datetime.now)
```

### Product Evaluation Context
```python
class ProductEvaluationContext(BaseModel):
    grocery_item: GroceryItem
    plan_preferences: ShoppingPreferences
    substitution_policy: SubstitutionPolicy
    discovered_products: List[HEBProduct]
    evaluation_criteria: List[str] = Field(default_factory=list)  # What factors were considered
    filtered_products: List[HEBProduct] = Field(default_factory=list)  # After obvious filtering
    curated_options: List[ProductOption] = Field(default_factory=list)  # Final 2-3 options
```

## Error Handling

### Graceful Degradation Strategy

1. **Missing Images**: Use text-based descriptions with apology message
2. **No Quality Data**: Focus on price and basic product information
3. **Single Product Found**: Auto-select with explanation of why it's good
4. **All Products Poor Quality**: Expand search or suggest alternatives
5. **User Timeout**: Select reasonable default with explanation

### Error Recovery Patterns
```python
class ProductSelectionFallback:
    def handle_missing_images(self, options: List[ProductOption]) -> List[ProductOption]:
        # Add placeholder images and enhance text descriptions
        
    def handle_no_clear_winner(self, products: List[HEBProduct]) -> ProductOption:
        # Apply simple heuristics: prefer in-stock, reasonable price, known brand
        
    def handle_user_timeout(self, options: List[ProductOption]) -> ProductOption:
        # Select middle option or best value, explain choice to user
```

## Testing Strategy

### Unit Testing
- **Product Evaluator**: Test preference application, filtering logic, ranking algorithms
- **Enhanced Models**: Validate data capture and serialization
- **Agent Tools**: Mock product data and test curation logic

### Integration Testing  
- **End-to-End Flow**: Product discovery → curation → visual presentation → selection
- **Preference Application**: Test various grocery plan configurations
- **UI Integration**: Browser extension modal display and interaction

### User Experience Testing
- **Visual Design**: Test product image display, readability, mobile responsiveness
- **Conversation Flow**: Validate natural language explanations and agent messages
- **Decision Speed**: Measure time from product discovery to user selection

## Implementation Phases

### Phase 1: Enhanced Product Data Capture
- Extend HEBProduct model with visual and quality fields
- Update discovery services to capture richer product data
- Implement basic product image extraction

### Phase 2: Product Evaluation Engine
- Build ProductEvaluator service with preference-based filtering
- Implement common sense quality filtering (expired items, poor reviews)
- Create ProductOption and VisualProductConfirmation models

### Phase 3: Visual Confirmation Interface
- Design and implement browser extension modal component
- Create responsive product card layout with images
- Integrate with existing extension popup system

### Phase 4: Agent Integration
- Add new agent tools for product evaluation and confirmation
- Update main shopping workflow to use intelligent selection
- Implement user preference learning and storage

### Phase 5: Polish and Learning
- Add timeout handling and graceful degradation
- Implement preference learning from user selections
- Optimize performance and add comprehensive error handling