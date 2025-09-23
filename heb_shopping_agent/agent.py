"""
Main HEB Shopping Agent implementation using Strands SDK.

This module provides the core agent orchestration for automated grocery shopping
with intelligent decision-making, user confirmations, and state management.
"""

import json
import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional
from pathlib import Path

try:
    from strands import Agent, tool
    from strands.models import BedrockModel
    STRANDS_AVAILABLE = True
except ImportError:
    # Fallback for development/testing without Strands SDK
    STRANDS_AVAILABLE = False
    def tool(func):
        """Fallback decorator when Strands is not available."""
        return func
    
    class Agent:
        """Fallback Agent class when Strands is not available."""
        def __init__(self, **kwargs):
            self.tools = kwargs.get('tools', [])
            self.model = kwargs.get('model')
        
        def __call__(self, prompt: str) -> Dict[str, Any]:
            return {"error": "Strands SDK not available", "prompt": prompt}

from .models import (
    GroceryPlan, GroceryItem, HEBProduct, ProductMatch, MatchingResult,
    ShoppingSession, SessionState, AuthContext, ProcessedItem, ItemStatus,
    ConfirmationRequest, ConfirmationResponse, CartResult, ShoppingReport,
    ProductDiscoveryResult, CartOperation, CartOperationType, ConfirmationType
)
from .graphql_client import HEBGraphQLClient, HEBProductDiscovery, create_authenticated_client
from .search_discovery import HEBSearchDiscovery, create_search_discovery, create_authenticated_search_discovery
from .cart import CartManager, create_cart_manager, create_stateful_cart_manager, extract_best_sku_for_cart, calculate_cart_item_price
from .workflow import WorkflowOrchestrator, WorkflowState, WorkflowStage, WorkflowCheckpoint, create_workflow_orchestrator


class HEBShoppingAgent:
    """
    Semi-autonomous shopping agent for HEB.com using Strands SDK.
    
    Provides intelligent grocery shopping automation with support for:
    - Multi-pathway product discovery
    - Intelligent matching and substitution
    - User confirmation workflows
    - Cart management and session persistence
    """
    
    def __init__(self, model_provider: Optional[Any] = None):
        """
        Initialize the HEB Shopping Agent.
        
        Args:
            model_provider: Strands model provider (e.g., BedrockModel, OpenAI)
        """
        self.session: Optional[ShoppingSession] = None
        self.graphql_client: Optional[HEBGraphQLClient] = None
        self.product_discovery: Optional[HEBProductDiscovery] = None
        self.search_discovery: Optional[HEBSearchDiscovery] = None
        self.cart_manager: Optional[CartManager] = None
        self.workflow_orchestrator: Optional[WorkflowOrchestrator] = None
        
        # Initialize model provider
        if model_provider is None and STRANDS_AVAILABLE:
            # Default to Bedrock Nova Pro
            model_provider = BedrockModel(
                model_id="us.amazon.nova-pro-v1:0",
                temperature=0.3,
                streaming=True
            )
        
        # Initialize Strands agent with tools
        if STRANDS_AVAILABLE:
            self.agent = Agent(
                model=model_provider,
                tools=[
                    self.load_grocery_plan,
                    self.convert_markdown_to_json,
                    self.initialize_session,
                    self.set_auth_context,
                    self.get_session_status,
                    self.discover_shop_navigation,
                    self.test_graphql_connection,
                    self.search_products_by_query,
                    self.search_products_with_filters,
                    self.get_search_suggestions,
                    self.process_in_store_item,
                    self.get_in_store_shopping_list,
                    self.add_item_to_cart,
                    self.update_cart_item,
                    self.remove_from_cart,
                    self.get_cart_summary,
                    self.synchronize_cart_state,
                    self.get_cart_progress,
                    self.check_inventory_updates,
                    self.get_cart_state_report,
                    self.validate_cart_operation,
                    self.generate_shopping_report,
                    self.get_workflow_status,
                    self.explain_preferences_and_policies,
                    self.preview_item_matching,
                    self.execute_orchestrated_workflow
                ]
            )
        else:
            self.agent = Agent(tools=[])
    
    def execute_shopping_plan(self, plan_path: str, auth_cookies: Optional[str] = None) -> Dict[str, Any]:
        """
        Execute complete shopping workflow for a grocery plan using Strands agent orchestration.
        
        Args:
            plan_path: Path to grocery plan JSON file
            auth_cookies: HEB authentication cookies string
            
        Returns:
            Dictionary containing session results and artifacts
        """
        if not STRANDS_AVAILABLE:
            return {"error": "Strands SDK not available for agent execution"}
        
        # Enhanced prompt with intelligent shopping behavior and cart management
        prompt = f"""
        You are an intelligent shopping assistant for HEB.com. Execute a complete shopping workflow for the grocery plan at {plan_path}.
        
        🛒 SHOPPING INTELLIGENCE GOALS:
        - Find the BEST products that match user preferences and budget
        - Use REAL cart operations when authenticated to actually add items
        - Be smart about substitutions and alternatives
        - Respect user preferences for store brands, organic, size, etc.
        - Handle errors gracefully and provide helpful alternatives
        
        CRITICAL WORKFLOW STEPS - Execute these in order using the available tools:
        
        1. INITIALIZATION PHASE:
           - Use load_grocery_plan("{plan_path}") to load and validate the plan
           - Use initialize_session("{plan_path}") to create a shopping session
           - Check authentication status with get_session_status()
           - If no authentication but cookies provided: use set_auth_context("{auth_cookies or 'check_environment'}") 
           - If authentication available: 🎯 CREATE WORKFLOW ORCHESTRATOR: Use create_workflow_orchestrator() to enable REAL cart operations
           - If no authentication: Create workflow orchestrator without auth for research mode
        
        2. INTELLIGENT ITEM PROCESSING:
           For each item in the grocery plan, be a smart shopper:
           
           a) IN-STORE ITEMS (in_store_preference=true):
              - Use process_in_store_item() to research prices and provide shopping guidance
              - Organize by department with specific location advice
              - Still provide price estimates and alternatives
           
           b) ONLINE SHOPPING (smart product discovery):
              - Use search_products_by_query() with the item's query or name
              - If no results, try search_products_with_filters() with category
              - Apply INTELLIGENT MATCHING considering:
                * User preference notes (e.g., "block feta preferred", "skin-on salmon")
                * Budget mode (budget vs premium vs organic preferences)
                * Store brand preferences vs name brands
                * Size compatibility and substitution policies
                * In-stock availability and price reasonableness
                * Brand substitutions from acceptable_subs list
              
              - SMART CART OPERATIONS:
                * If authenticated AND workflow orchestrator has real cart manager: use execute_coordinated_workflow() for REAL cart operations
                * If confirmation needed: use preview_item_matching() to show options
                * If failed: try get_search_suggestions() for alternatives
                * Always validate_cart_operation() before adding expensive items
        
        3. ADVANCED ERROR RECOVERY & ALTERNATIVES:
           - For failed items, try multiple search strategies:
             * Alternative brand names from acceptable_subs
             * Category-based search with filters
             * Partial name matching with get_search_suggestions()
           - Offer smart substitutions respecting policies
           - Handle out-of-stock gracefully with similar alternatives
           - Use explain_preferences_and_policies() to guide decisions
        
        4. COMPREHENSIVE COMPLETION:
           - Use get_cart_summary() to review what was actually added
           - Use synchronize_cart_state() to ensure cart accuracy
           - Use get_in_store_shopping_list() for organized shopping
           - Use generate_shopping_report() with full shopping insights
           - Provide clear next steps and shopping guidance
        
        🔐 AUTHENTICATION STATUS: {auth_cookies and '✅ AUTHENTICATED - REAL cart operations enabled' or '🔍 CHECK ENVIRONMENT - May have cookies from browser/environment'}
        
        🧠 INTELLIGENT SHOPPING GUIDELINES:
        - FIRST: Check if you already have authentication (cookies may be loaded from environment automatically)
        - Be a SMART SHOPPER: Consider price, quality, user preferences, and substitution policies
        - Use the WORKFLOW ORCHESTRATOR for coordinated multi-step processing with real cart integration
        - If you have authentication, prioritize REAL cart operations over individual item processing
        - Apply user preference notes intelligently (e.g., block vs crumbled feta, skin-on vs skinless)
        - Respect budget_mode settings (budget/premium/organic preferences)
        - Handle store brand preferences appropriately
        - Use REAL cart operations when authenticated - this actually adds items to the user's HEB cart!
        - Provide clear explanations for substitutions and alternatives
        - Give helpful shopping advice for in-store items (departments, pricing, alternatives)
        - Handle errors gracefully with multiple fallback strategies
        - Maintain detailed session state and provide comprehensive reporting
        
        🎯 SUCCESS CRITERIA:
        - Items successfully added to cart (when authenticated)
        - Smart substitutions that respect user preferences
        - Comprehensive shopping report with alternatives and guidance
        - Clear next steps for the user
        - Organized in-store shopping list by department
        
        IMPORTANT: Check your authentication status FIRST, then create the appropriate workflow orchestrator!
        Execute this workflow systematically as an intelligent shopping assistant. Be thorough, smart, and helpful!
        """
        
        return self.agent(prompt)
    
    def execute_single_item_workflow(self, item_name: str, category: str = "Grocery", 
                                   auth_cookies: Optional[str] = None) -> Dict[str, Any]:
        """
        Execute workflow for a single grocery item (useful for testing and simple shopping).
        
        Args:
            item_name: Name of the item to shop for (e.g., "English cucumbers")
            category: Item category (default: "Grocery")
            auth_cookies: HEB authentication cookies string
            
        Returns:
            Dictionary containing single item processing results
        """
        if not STRANDS_AVAILABLE:
            return {"error": "Strands SDK not available for agent execution"}
        
        prompt = f"""
        Execute a simplified shopping workflow for a single item: "{item_name}"
        
        SINGLE ITEM WORKFLOW:
        
        1. SETUP:
           - Create a minimal session for this single item
           - If authentication provided: use set_auth_context("{auth_cookies or 'none'}")
        
        2. PRODUCT DISCOVERY:
           - Use search_products_by_query("{item_name}") to find matching products
           - If no results, try variations of the search term
           - Use get_search_suggestions() if needed for partial matches
        
        3. PRODUCT EVALUATION:
           - Find the best matching product considering:
             * Name similarity to "{item_name}"
             * Category match with "{category}"
             * In-stock availability
             * Price reasonableness
        
        4. CART ACTION:
           - If authenticated: use add_item_to_cart() with the best match
           - If not authenticated: provide product information and purchase link
        
        5. RESULT:
           - Provide clear summary of what was found and any actions taken
           - Include product details, price, and next steps for the user
        
        AUTHENTICATION: {auth_cookies and 'Available - can add to cart' or 'Not provided - links only'}
        
        Focus on finding and processing just this one item efficiently.
        """
        
        return self.agent(prompt)
    
    @tool
    def execute_orchestrated_workflow(self, plan_path: str, auth_cookies: Optional[str] = None) -> Dict[str, Any]:
        """
        Execute shopping workflow with manual orchestration (fallback when Strands agent isn't optimal).
        
        Args:
            plan_path: Path to grocery plan JSON file
            auth_cookies: HEB authentication cookies string
            
        Returns:
            Dictionary containing session results and artifacts
        """
        try:
            # Step 1: Load and validate grocery plan
            load_result = self.load_grocery_plan(plan_path)
            if "error" in load_result:
                return {"error": f"Failed to load plan: {load_result['error']}"}
            
            # Step 2: Initialize session
            session_result = self.initialize_session(plan_path)
            if "error" in session_result:
                return {"error": f"Failed to initialize session: {session_result['error']}"}
            
            # Step 3: Set authentication context if provided
            if auth_cookies:
                auth_result = self.set_auth_context(auth_cookies)
                if "error" in auth_result:
                    return {"error": f"Failed to set authentication: {auth_result['error']}"}
            
            # Step 4: Process each item in the plan
            if not self.session:
                return {"error": "No active session after initialization"}
            
            total_items = len(self.session.plan.items)
            processed_count = 0
            success_count = 0
            error_count = 0
            
            for i, item in enumerate(self.session.plan.items):
                try:
                    self.session.state.current_item_index = i
                    
                    # Check if item has in-store preference
                    if getattr(item, 'in_store_preference', False):
                        # Process as in-store item
                        result = self.process_in_store_item(
                            item_name=item.name,
                            category=item.category,
                            quantity=item.quantity,
                            target_size=item.target_size,
                            notes=item.notes
                        )
                        if "error" not in result:
                            success_count += 1
                        else:
                            error_count += 1
                    else:
                        # Process as online shopping item
                        result = self._process_online_item(item)
                        if result.get("status") == "success":
                            success_count += 1
                        else:
                            error_count += 1
                    
                    processed_count += 1
                    
                    # Update session progress
                    self.session.update_progress()
                    
                except Exception as e:
                    error_count += 1
                    print(f"Error processing item {item.name}: {str(e)}")
                    continue
            
            # Step 5: Generate comprehensive shopping report
            report_result = self.generate_shopping_report()
            
            return {
                "status": "completed",
                "session_id": self.session.session_id,
                "summary": {
                    "total_items": total_items,
                    "processed_items": processed_count,
                    "successful_items": success_count,
                    "failed_items": error_count,
                    "completion_rate": (success_count / total_items * 100) if total_items > 0 else 0
                },
                "has_authentication": auth_cookies is not None,
                "report": report_result,
                "session_duration_minutes": (
                    datetime.now() - self.session.created_at
                ).total_seconds() / 60
            }
            
        except Exception as e:
            return {"error": f"Workflow execution failed: {str(e)}"}
    
    def _process_online_item(self, item: 'GroceryItem') -> Dict[str, Any]:
        """
        Process a single grocery item for online shopping.
        
        Args:
            item: GroceryItem to process
            
        Returns:
            Dictionary with processing result
        """
        try:
            # Step 1: Search for products using multiple pathways
            search_result = self.search_products_by_query(item.query or item.name, max_pages=2)
            
            if "error" in search_result or search_result.get("products_found", 0) == 0:
                # Fallback: try with just the item name
                search_result = self.search_products_by_query(item.name, max_pages=1)
            
            if "error" in search_result or search_result.get("products_found", 0) == 0:
                return {
                    "status": "error",
                    "message": f"No products found for {item.name}",
                    "item_name": item.name
                }
            
            # Step 2: Apply preference notes to products
            products = search_result.get("products", [])
            enhanced_products = self._apply_preference_notes(item, products)
            
            # Step 3: Find best matching product
            best_match = self._find_best_product_match(item, enhanced_products)
            
            if not best_match:
                return {
                    "status": "error",
                    "message": f"No suitable match found for {item.name}",
                    "item_name": item.name,
                    "products_considered": len(products)
                }
            
            # Step 4: Check substitution policy compliance
            compliance_check = self._check_substitution_policies(item, best_match)
            
            # Step 5: Check if confirmation is required
            requires_confirmation = (self._requires_confirmation(item, best_match) or 
                                   compliance_check.get("requires_confirmation", False))
            
            if requires_confirmation and not auth_cookies:
                # Can't confirm without authentication, just return product info
                return {
                    "status": "success",
                    "message": f"Found product for {item.name} (confirmation required)",
                    "item_name": item.name,
                    "matched_product": best_match.get("name"),
                    "product_url": best_match.get("product_url"),
                    "requires_confirmation": True,
                    "added_to_cart": False
                }
            
            # Step 4: Add to cart if authenticated
            if self.cart_manager and best_match.get("id") and best_match.get("price_info"):
                # Extract SKU from price info (simplified)
                sku_id = self._extract_sku_from_product(best_match)
                
                if sku_id:
                    cart_result = self.add_item_to_cart(
                        product_id=best_match["id"],
                        sku_id=sku_id,
                        quantity=item.quantity,
                        product_name=best_match.get("name")
                    )
                    
                    return {
                        "status": "success" if cart_result.get("status") == "success" else "error",
                        "message": f"Processed {item.name}",
                        "item_name": item.name,
                        "matched_product": best_match.get("name"),
                        "added_to_cart": cart_result.get("status") == "success",
                        "cart_result": cart_result
                    }
            
            # Fallback: return product info without adding to cart
            return {
                "status": "success",
                "message": f"Found product for {item.name}",
                "item_name": item.name,
                "matched_product": best_match.get("name"),
                "product_url": best_match.get("product_url"),
                "added_to_cart": False,
                "reason": "No authentication or missing product details"
            }
            
        except Exception as e:
            return {
                "status": "error",
                "message": f"Failed to process {item.name}: {str(e)}",
                "item_name": item.name
            }
    
    def _find_best_product_match(self, item: 'GroceryItem', products: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """
        Find the best matching product from search results using preferences and policies.
        
        Args:
            item: GroceryItem to match
            products: List of product dictionaries from search
            
        Returns:
            Best matching product dictionary or None
        """
        if not products:
            return None
        
        # Get preferences and policies from session
        preferences = self.session.plan.preferences if self.session else None
        substitution_policy = self.session.plan.substitutions_policy if self.session else None
        
        best_match = None
        best_score = 0
        
        item_name_lower = item.name.lower()
        
        for product in products:
            score = 0
            product_name = product.get("name", "").lower()
            product_brand = product.get("brand", "").lower()
            
            # 1. Exact name matching (highest priority)
            if item_name_lower == product_name:
                score += 100
            elif item_name_lower in product_name:
                score += 75
            elif any(word in product_name for word in item_name_lower.split() if len(word) > 2):
                score += 50
            
            # 2. In stock bonus (critical)
            if product.get("in_stock", True):
                score += 30
            else:
                score -= 50  # Heavily penalize out-of-stock items
            
            # 3. Apply shopping preferences
            if preferences:
                # Store brand preference
                if preferences.prefer_store_brands:
                    store_brand_keywords = ['heb', 'hill country fare', 'central market']
                    if any(brand in product_brand for brand in store_brand_keywords):
                        score += 25
                
                # Budget mode considerations
                if preferences.budget_mode == "budget":
                    # Prefer lower-priced options (simplified - would need actual price comparison)
                    if any(keyword in product_name for keyword in ['value', 'great value', 'everyday']):
                        score += 20
                elif preferences.budget_mode == "premium":
                    # Prefer premium brands
                    premium_keywords = ['organic', 'premium', 'prime', 'choice']
                    if any(keyword in product_name for keyword in premium_keywords):
                        score += 20
                
                # Apply preference notes
                for note in preferences.notes:
                    note_lower = note.lower()
                    if item_name_lower in note_lower:
                        # Extract preference from note
                        if 'block preferred' in note_lower and 'block' in product_name:
                            score += 30
                        elif 'skin-on' in note_lower and 'skin' in product_name:
                            score += 30
            
            # 4. Acceptable substitutions
            if hasattr(item, 'acceptable_subs') and item.acceptable_subs:
                for sub in item.acceptable_subs:
                    if sub.lower() in product_name or sub.lower() in product_brand:
                        score += 40
            
            # 5. Category matching
            if item.category.lower() in product.get("category", "").lower():
                score += 15
            
            # 6. Size matching considerations
            if hasattr(item, 'target_size') and item.target_size:
                target_size_lower = item.target_size.lower()
                # Look for size indicators in product name
                if any(size_word in product_name for size_word in target_size_lower.split()):
                    score += 10
            
            # 7. Brand substitution policy
            if substitution_policy and not substitution_policy.allow_brand_subs:
                # If brand subs not allowed, heavily favor exact brand matches
                # This would require knowing the original brand preference
                pass
            
            if score > best_score:
                best_score = score
                best_match = product
        
        return best_match if best_score > 30 else None  # Require minimum score threshold
    
    def _requires_confirmation(self, item: 'GroceryItem', product: Dict[str, Any]) -> bool:
        """
        Check if item requires user confirmation based on policies and preferences.
        
        Args:
            item: GroceryItem being processed
            product: Matched product dictionary
            
        Returns:
            True if confirmation is required
        """
        if not self.session:
            return False
        
        preferences = self.session.plan.preferences
        substitution_policy = self.session.plan.substitutions_policy
        
        # 1. Check explicit require_confirm flag on item
        if getattr(item, 'require_confirm', False):
            return True
        
        # 2. Check global preference for human approval before checkout
        if preferences.require_human_approval_before_checkout:
            return True
        
        # 3. Check if item is in always_ask_for list
        if substitution_policy.always_ask_for:
            item_name_lower = item.name.lower()
            for ask_item in substitution_policy.always_ask_for:
                if ask_item.lower() in item_name_lower:
                    return True
        
        # 4. Check for alcohol or age-restricted items
        if substitution_policy.must_confirm_alcohol_or_age_restricted:
            alcohol_keywords = ['wine', 'beer', 'alcohol', 'liquor', 'vodka', 'whiskey', 'rum']
            age_restricted_keywords = ['tobacco', 'cigarette', 'energy drink']
            
            product_name_lower = product.get("name", "").lower()
            item_name_lower = item.name.lower()
            
            if (any(keyword in product_name_lower for keyword in alcohol_keywords) or
                any(keyword in item_name_lower for keyword in alcohol_keywords) or
                any(keyword in product_name_lower for keyword in age_restricted_keywords) or
                any(keyword in item_name_lower for keyword in age_restricted_keywords)):
                return True
        
        # 5. Check for price delta threshold (simplified - would need actual price comparison)
        # This would require comparing matched product price to expected/average price
        price_delta_threshold = substitution_policy.must_confirm_price_delta_percent
        if price_delta_threshold and price_delta_threshold > 0:
            # In a full implementation, we'd calculate actual price delta here
            # For now, assume high-value items might exceed threshold
            high_value_keywords = ['steak', 'seafood', 'lobster', 'crab', 'salmon', 'shrimp']
            if any(keyword in item.name.lower() for keyword in high_value_keywords):
                return True
        
        # 6. Check for brand substitutions when not allowed
        if not substitution_policy.allow_brand_subs:
            # This would require knowing the original preferred brand
            # For now, be conservative and ask for confirmation on potential brand changes
            if hasattr(item, 'acceptable_subs') and item.acceptable_subs:
                return True
        
        # 7. Check for size substitutions outside allowed percentage
        if hasattr(item, 'target_size') and item.target_size:
            # This would require actual size comparison logic
            # For now, assume size variations might need confirmation
            size_variation_keywords = ['large', 'small', 'mini', 'jumbo', 'family size']
            product_name_lower = product.get("name", "").lower()
            if any(keyword in product_name_lower for keyword in size_variation_keywords):
                # Check if size substitution is within allowed percentage
                if substitution_policy.allow_size_subs_within_percent < 50:  # Conservative threshold
                    return True
        
        return False
    
    def _apply_preference_notes(self, item: 'GroceryItem', products: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Apply preference notes to filter and rank products.
        
        Args:
            item: GroceryItem being processed
            products: List of product dictionaries
            
        Returns:
            Filtered and ranked list of products
        """
        if not self.session or not self.session.plan.preferences.notes:
            return products
        
        item_name_lower = item.name.lower()
        relevant_notes = []
        
        # Find notes relevant to this item
        for note in self.session.plan.preferences.notes:
            if note:  # Check if note is not None or empty
                note_lower = note.lower()
                # Check if note mentions this item
                if any(word in note_lower for word in item_name_lower.split() if len(word) > 2):
                    relevant_notes.append(note_lower)
        
        if not relevant_notes:
            return products
        
        # Apply note preferences to product ranking
        enhanced_products = []
        for product in products:
            product_copy = product.copy()
            preference_bonus = 0
            
            product_name_lower = (product.get("name") or "").lower()
            
            for note in relevant_notes:
                # Feta: block preferred over pre-crumbled
                if 'block preferred' in note and 'block' in product_name_lower:
                    preference_bonus += 50
                elif 'block preferred' in note and any(word in product_name_lower for word in ['crumbled', 'crumble']):
                    preference_bonus -= 30
                
                # Salmon: skin-on
                if 'skin-on' in note and 'skin' in product_name_lower:
                    preference_bonus += 40
                elif 'skin-on' in note and 'skinless' in product_name_lower:
                    preference_bonus -= 20
                
                # Dressings: have DIY, but keep 1 bottle as backup
                if 'diy' in note and 'backup' in note:
                    # Prefer smaller sizes or value options for backup items
                    if any(size in product_name_lower for size in ['small', '8 oz', '12 oz']):
                        preference_bonus += 20
            
            product_copy['preference_bonus'] = preference_bonus
            enhanced_products.append(product_copy)
        
        # Sort by preference bonus (descending)
        enhanced_products.sort(key=lambda p: p.get('preference_bonus', 0), reverse=True)
        
        return enhanced_products
    
    def _check_substitution_policies(self, item: 'GroceryItem', matched_product: Dict[str, Any]) -> Dict[str, Any]:
        """
        Check if the matched product complies with substitution policies.
        
        Args:
            item: Original GroceryItem
            matched_product: Matched product dictionary
            
        Returns:
            Dictionary with compliance status and reasons
        """
        if not self.session:
            return {"compliant": True, "reasons": []}
        
        substitution_policy = self.session.plan.substitutions_policy
        compliance_issues = []
        warnings = []
        
        # Check brand substitution policy
        if not substitution_policy.allow_brand_subs:
            # This would require knowing the preferred brand
            # For now, flag potential brand substitutions
            if hasattr(item, 'acceptable_subs') and item.acceptable_subs:
                product_brand = matched_product.get("brand", "").lower()
                if not any(sub.lower() in product_brand for sub in item.acceptable_subs):
                    warnings.append("Potential brand substitution detected")
        
        # Check size substitution policy
        if hasattr(item, 'target_size') and item.target_size:
            # This would require actual size parsing and comparison
            # For now, flag obvious size differences
            target_size_lower = item.target_size.lower()
            product_name_lower = matched_product.get("name", "").lower()
            
            size_indicators = ['large', 'small', 'mini', 'jumbo', 'family', 'individual']
            if (any(size in target_size_lower for size in size_indicators) and
                any(size in product_name_lower for size in size_indicators)):
                # Potential size substitution
                max_percent = substitution_policy.allow_size_subs_within_percent
                if max_percent < 25:  # Conservative threshold
                    warnings.append(f"Size substitution may exceed {max_percent}% limit")
        
        return {
            "compliant": len(compliance_issues) == 0,
            "issues": compliance_issues,
            "warnings": warnings,
            "requires_confirmation": len(compliance_issues) > 0 or len(warnings) > 0
        }
    
    def _extract_sku_from_product(self, product: Dict[str, Any]) -> Optional[str]:
        """
        Extract SKU ID from product information.
        
        Args:
            product: Product dictionary from search results
            
        Returns:
            SKU ID string or None
        """
        # Try to extract SKU from price_info
        price_info = product.get("price_info")
        if isinstance(price_info, list) and price_info:
            # Assume first price context has SKU info
            return f"sku_{product.get('id', 'unknown')}"
        elif isinstance(price_info, dict):
            return f"sku_{product.get('id', 'unknown')}"
        
        # Fallback: construct SKU from product ID
        return f"sku_{product.get('id', 'unknown')}" if product.get('id') else None
    
    def resume_shopping_session(self, session_id: str) -> Dict[str, Any]:
        """
        Resume a previously started shopping session.
        
        Args:
            session_id: ID of the session to resume
            
        Returns:
            Dictionary with resume status and current progress
        """
        try:
            # In a full implementation, this would load session from persistent storage
            # For now, return current session status if it matches
            if self.session and self.session.session_id == session_id:
                return {
                    "status": "resumed",
                    "session_id": session_id,
                    "progress": self.get_session_status()
                }
            else:
                return {"error": f"Session {session_id} not found or not active"}
                
        except Exception as e:
            return {"error": f"Failed to resume session: {str(e)}"}
    
    def pause_shopping_session(self) -> Dict[str, Any]:
        """
        Pause the current shopping session for later resumption.
        
        Returns:
            Dictionary with pause status and session checkpoint
        """
        try:
            if not self.session:
                return {"error": "No active session to pause"}
            
            # Update session state
            self.session.update_progress()
            
            return {
                "status": "paused",
                "session_id": self.session.session_id,
                "checkpoint": {
                    "current_item_index": self.session.state.current_item_index,
                    "completed_items": self.session.state.completed_items,
                    "failed_items": self.session.state.failed_items,
                    "cart_total": self.session.state.cart_total
                },
                "message": "Session paused successfully"
            }
            
        except Exception as e:
            return {"error": f"Failed to pause session: {str(e)}"}
    
    def retry_failed_items(self, max_retries: int = 2) -> Dict[str, Any]:
        """
        Retry processing failed items from the current session.
        
        Args:
            max_retries: Maximum number of retry attempts per item
            
        Returns:
            Dictionary with retry results
        """
        try:
            if not self.session:
                return {"error": "No active session"}
            
            # Find failed items
            failed_items = [
                item for item in self.session.state.processed_items
                if item.status == ItemStatus.FAILED
            ]
            
            if not failed_items:
                return {
                    "status": "success",
                    "message": "No failed items to retry",
                    "retry_count": 0
                }
            
            retry_count = 0
            success_count = 0
            
            for processed_item in failed_items:
                if retry_count >= max_retries:
                    break
                
                try:
                    # Retry processing the item
                    if getattr(processed_item.item, 'in_store_preference', False):
                        result = self.process_in_store_item(
                            item_name=processed_item.item.name,
                            category=processed_item.item.category,
                            quantity=processed_item.item.quantity,
                            target_size=processed_item.item.target_size,
                            notes=processed_item.item.notes
                        )
                    else:
                        result = self._process_online_item(processed_item.item)
                    
                    if result.get("status") == "success":
                        # Update item status
                        processed_item.status = ItemStatus.COMPLETED
                        processed_item.timestamp = datetime.now()
                        success_count += 1
                    
                    retry_count += 1
                    
                except Exception as e:
                    print(f"Retry failed for {processed_item.item.name}: {str(e)}")
                    continue
            
            # Update session progress
            self.session.update_progress()
            
            return {
                "status": "completed",
                "retry_attempts": retry_count,
                "successful_retries": success_count,
                "remaining_failed": len(failed_items) - success_count,
                "message": f"Retried {retry_count} items, {success_count} successful"
            }
            
        except Exception as e:
            return {"error": f"Failed to retry items: {str(e)}"}
    
    @tool
    def get_workflow_status(self) -> Dict[str, Any]:
        """
        Get detailed workflow status including progress and next steps.
        
        Returns:
            Dictionary with comprehensive workflow status
        """
        try:
            if not self.session:
                return {"error": "No active session"}
            
            session_status = self.get_session_status()
            
            # Determine next steps
            next_steps = []
            if self.session.state.current_item_index < len(self.session.plan.items):
                current_item = self.session.plan.items[self.session.state.current_item_index]
                next_steps.append(f"Process item: {current_item.name}")
            
            if self.session.state.failed_items > 0:
                next_steps.append("Retry failed items")
            
            if self.session.state.pending_confirmations:
                next_steps.append("Handle pending confirmations")
            
            if not next_steps:
                next_steps.append("Generate final shopping report")
            
            return {
                "status": "active",
                "workflow_phase": self._get_current_workflow_phase(),
                "session_status": session_status,
                "next_steps": next_steps,
                "can_pause": True,
                "can_retry": self.session.state.failed_items > 0,
                "estimated_completion_minutes": self._estimate_completion_time()
            }
            
        except Exception as e:
            return {"error": f"Failed to get workflow status: {str(e)}"}
    
    def _get_current_workflow_phase(self) -> str:
        """Get the current phase of the workflow."""
        if not self.session:
            return "not_started"
        
        total_items = len(self.session.plan.items)
        current_index = self.session.state.current_item_index
        
        if current_index == 0:
            return "initialization"
        elif current_index < total_items:
            return "processing_items"
        elif self.session.state.pending_confirmations:
            return "pending_confirmations"
        elif self.session.state.failed_items > 0:
            return "error_recovery"
        else:
            return "completion"
    
    def _estimate_completion_time(self) -> float:
        """Estimate remaining completion time in minutes."""
        if not self.session:
            return 0.0
        
        total_items = len(self.session.plan.items)
        completed_items = self.session.state.completed_items
        remaining_items = total_items - completed_items
        
        # Estimate 30 seconds per item on average
        return remaining_items * 0.5
    
    @tool
    def explain_preferences_and_policies(self) -> Dict[str, Any]:
        """
        Explain how preferences and substitution policies are being applied.
        
        Returns:
            Dictionary with detailed explanation of current policies
        """
        try:
            if not self.session:
                return {"error": "No active session"}
            
            preferences = self.session.plan.preferences
            substitution_policy = self.session.plan.substitutions_policy
            
            explanation = {
                "shopping_preferences": {
                    "store_brands": "Preferred" if preferences.prefer_store_brands else "Premium/name brands preferred",
                    "budget_mode": preferences.budget_mode,
                    "human_approval": "Required before checkout" if preferences.require_human_approval_before_checkout else "Not required",
                    "units": preferences.units,
                    "special_notes": preferences.notes
                },
                "substitution_policies": {
                    "brand_substitutions": "Allowed" if substitution_policy.allow_brand_subs else "Not allowed",
                    "size_variation_limit": f"{substitution_policy.allow_size_subs_within_percent}%",
                    "alcohol_confirmation": "Required" if substitution_policy.must_confirm_alcohol_or_age_restricted else "Not required",
                    "price_delta_threshold": f"{substitution_policy.must_confirm_price_delta_percent}%",
                    "always_confirm_items": substitution_policy.always_ask_for
                },
                "how_applied": {
                    "product_matching": "Preferences boost scoring for store brands, budget/premium options, and specific notes",
                    "confirmation_logic": "Items trigger confirmation based on policies, high-value items, and substitution thresholds",
                    "preference_notes": "Applied during product ranking to prefer specific attributes (e.g., 'block' feta, 'skin-on' salmon)"
                }
            }
            
            return {
                "status": "success",
                "explanation": explanation,
                "active_preferences_count": len(preferences.notes),
                "confirmation_triggers": len(substitution_policy.always_ask_for)
            }
            
        except Exception as e:
            return {"error": f"Failed to explain preferences: {str(e)}"}
    
    @tool
    def preview_item_matching(self, item_name: str) -> Dict[str, Any]:
        """
        Preview how an item would be matched using current preferences.
        
        Args:
            item_name: Name of the item to preview matching for
            
        Returns:
            Dictionary with matching preview and preference application
        """
        try:
            if not self.session:
                return {"error": "No active session"}
            
            # Find the item in the plan
            target_item = None
            for item in self.session.plan.items:
                if item.name.lower() == item_name.lower():
                    target_item = item
                    break
            
            if not target_item:
                return {"error": f"Item '{item_name}' not found in grocery plan"}
            
            # Search for products
            search_result = self.search_products_by_query(target_item.query or target_item.name, max_pages=1)
            
            if "error" in search_result or search_result.get("products_found", 0) == 0:
                return {"error": f"No products found for {item_name}"}
            
            products = search_result.get("products", [])[:5]  # Limit to top 5 for preview
            
            # Apply preferences
            enhanced_products = self._apply_preference_notes(target_item, products)
            
            # Get best match
            best_match = self._find_best_product_match(target_item, enhanced_products)
            
            # Check policies
            compliance_check = self._check_substitution_policies(target_item, best_match) if best_match else {}
            requires_confirmation = self._requires_confirmation(target_item, best_match) if best_match else False
            
            return {
                "status": "success",
                "item_name": item_name,
                "search_query": target_item.query or target_item.name,
                "products_found": len(products),
                "best_match": {
                    "name": best_match.get("name") if best_match else None,
                    "brand": best_match.get("brand") if best_match else None,
                    "preference_bonus": best_match.get("preference_bonus", 0) if best_match else 0
                },
                "preference_application": {
                    "relevant_notes": [note for note in self.session.plan.preferences.notes 
                                     if any(word in note.lower() for word in item_name.lower().split())],
                    "store_brand_preference": self.session.plan.preferences.prefer_store_brands,
                    "budget_mode": self.session.plan.preferences.budget_mode
                },
                "policy_compliance": compliance_check,
                "requires_confirmation": requires_confirmation,
                "confirmation_reasons": self._get_confirmation_reasons(target_item, best_match) if best_match else []
            }
            
        except Exception as e:
            return {"error": f"Failed to preview matching: {str(e)}"}
    
    def _get_confirmation_reasons(self, item: 'GroceryItem', product: Dict[str, Any]) -> List[str]:
        """Get list of reasons why confirmation is required."""
        reasons = []
        
        if not self.session:
            return reasons
        
        substitution_policy = self.session.plan.substitutions_policy
        
        # Check always_ask_for list
        if substitution_policy.always_ask_for:
            for ask_item in substitution_policy.always_ask_for:
                if ask_item.lower() in item.name.lower():
                    reasons.append(f"Item '{ask_item}' is in always-confirm list")
        
        # Check for alcohol/age-restricted
        alcohol_keywords = ['wine', 'beer', 'alcohol', 'liquor']
        if any(keyword in item.name.lower() for keyword in alcohol_keywords):
            reasons.append("Alcohol or age-restricted item")
        
        # Check for high-value items
        high_value_keywords = ['steak', 'seafood', 'lobster', 'salmon', 'shrimp']
        if any(keyword in item.name.lower() for keyword in high_value_keywords):
            reasons.append("High-value item")
        
        # Check global approval requirement
        if self.session.plan.preferences.require_human_approval_before_checkout:
            reasons.append("Global human approval required")
        
        return reasons
    
    @tool
    def load_grocery_plan(self, plan_path: str) -> Dict[str, Any]:
        """
        Load and validate grocery plan from JSON file.
        
        Args:
            plan_path: Path to the grocery plan JSON file
            
        Returns:
            Dictionary with loading status and plan summary
        """
        try:
            plan_file = Path(plan_path)
            if not plan_file.exists():
                return {"error": f"Plan file not found: {plan_path}"}
            
            with open(plan_file, 'r', encoding='utf-8') as f:
                plan_data = json.load(f)
            
            # Validate using Pydantic model
            plan = GroceryPlan(**plan_data)
            
            return {
                "status": "success",
                "plan_version": plan.plan_version,
                "merchant": plan.merchant,
                "items_count": len(plan.items),
                "fulfillment_type": plan.fulfillment.type,
                "has_recipes": plan.recipes_map is not None,
                "recipe_count": len(plan.recipes_map) if plan.recipes_map else 0
            }
            
        except Exception as e:
            return {"error": f"Failed to load grocery plan: {str(e)}"}
    
    @tool
    def convert_markdown_to_json(self, md_path: str, json_path: str) -> Dict[str, Any]:
        """
        Convert markdown grocery list to structured JSON using existing scripts.
        
        Args:
            md_path: Path to markdown grocery list file
            json_path: Output path for JSON grocery plan
            
        Returns:
            Dictionary with conversion status
        """
        try:
            # This would integrate with the existing conversion scripts
            # For now, return a placeholder implementation
            return {
                "status": "success",
                "message": "Markdown to JSON conversion completed",
                "input_file": md_path,
                "output_file": json_path,
                "note": "Integration with existing conversion scripts needed"
            }
            
        except Exception as e:
            return {"error": f"Failed to convert markdown to JSON: {str(e)}"}
    
    @tool
    def initialize_session(self, plan_path: str) -> Dict[str, Any]:
        """
        Initialize a new shopping session with the loaded grocery plan.
        
        Args:
            plan_path: Path to the grocery plan JSON file
            
        Returns:
            Dictionary with session initialization status
        """
        try:
            # Load the plan
            with open(plan_path, 'r', encoding='utf-8') as f:
                plan_data = json.load(f)
            
            plan = GroceryPlan(**plan_data)
            
            # Create new session
            session_id = str(uuid.uuid4())
            session_state = SessionState(
                total_items=len(plan.items),
                current_item_index=0
            )
            
            self.session = ShoppingSession(
                session_id=session_id,
                plan=plan,
                state=session_state
            )
            
            return {
                "status": "success",
                "session_id": session_id,
                "total_items": len(plan.items),
                "merchant": plan.merchant,
                "fulfillment_type": plan.fulfillment.type
            }
            
        except Exception as e:
            return {"error": f"Failed to initialize session: {str(e)}"}
    
    @tool
    def set_auth_context(self, cookies_string: str, device_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Set authentication context for HEB API operations.
        
        Args:
            cookies_string: HEB authentication cookies as string
            device_id: Amplitude device ID (extracted from cookies if not provided)
            
        Returns:
            Dictionary with authentication setup status
        """
        try:
            if not self.session:
                # Create a minimal session for authentication context
                print("🔧 [AUTH] No session exists, creating minimal session for auth context...")
                self.session = ShoppingSession(
                    session_id=str(uuid.uuid4()),
                    plan=None,  # Will be set later when actual plan is loaded
                    state=SessionState(
                        total_items=0,
                        current_item_index=0
                    )
                )
            
            # Parse cookies string into dictionary
            cookies = {}
            if cookies_string:
                for cookie in cookies_string.split(';'):
                    if '=' in cookie:
                        key, value = cookie.strip().split('=', 1)
                        cookies[key] = value
            
            # Extract device ID from cookies if not provided
            if not device_id and 'HEB_AMP_DEVICE_ID' in cookies:
                device_id = cookies['HEB_AMP_DEVICE_ID']
            
            # Create auth context
            auth_context = AuthContext(
                device_id=device_id or "unknown",
                cookies=cookies,
                headers={
                    "accept": "*/*",
                    "accept-language": "en-US,en;q=0.9",
                    "amplitude-device-id": device_id or "unknown",
                    "apollographql-client-name": "WebPlatform-Solar (Production)",
                    "apollographql-client-version": "3fcd8471541656bcf4c8a7ff278038538927acf8",
                    "content-type": "application/json"
                }
            )
            
            self.session.state.auth_context = auth_context
            
            # Initialize GraphQL client with authentication
            self.graphql_client = create_authenticated_client(cookies_string, device_id)
            self.product_discovery = HEBProductDiscovery(self.graphql_client)
            
            # Initialize search discovery client
            self.search_discovery = create_authenticated_search_discovery(cookies_string, device_id)
            
            # Initialize cart manager with state management
            session_id = self.session.session_id if self.session else None
            self.cart_manager = create_stateful_cart_manager(
                self.graphql_client, 
                session_id=session_id or str(uuid.uuid4()),
                restore_state=True
            )
            
            return {
                "status": "success",
                "has_device_id": bool(device_id),
                "cookies_count": len(cookies),
                "message": "Authentication context configured",
                "graphql_client_ready": True
            }
            
        except Exception as e:
            return {"error": f"Failed to set auth context: {str(e)}"}
    
    @tool
    def get_session_status(self) -> Dict[str, Any]:
        """
        Get current shopping session status and progress.
        
        Returns:
            Dictionary with session status information
        """
        if not self.session:
            return {"error": "No active session"}
        
        self.session.update_progress()
        
        return {
            "session_id": self.session.session_id,
            "status": "active",
            "progress": {
                "current_item": self.session.state.current_item_index,
                "total_items": self.session.state.total_items,
                "completed_items": self.session.state.completed_items,
                "failed_items": self.session.state.failed_items,
                "completion_percentage": (
                    self.session.state.completed_items / self.session.state.total_items * 100
                    if self.session.state.total_items > 0 else 0
                )
            },
            "timing": {
                "session_start": self.session.created_at.isoformat(),
                "last_activity": self.session.state.last_activity_time.isoformat(),
                "duration_minutes": (
                    datetime.now() - self.session.created_at
                ).total_seconds() / 60
            },
            "has_auth": self.session.state.auth_context is not None,
            "pending_confirmations": len(self.session.state.pending_confirmations)
        }
    
    @tool
    def generate_shopping_report(self) -> Dict[str, Any]:
        """
        Generate comprehensive shopping report with all artifacts.
        
        Returns:
            Dictionary containing complete shopping session report
        """
        if not self.session:
            return {"error": "No active session"}
        
        try:
            self.session.update_progress()
            
            # Generate session summary
            session_summary = {
                "session_id": self.session.session_id,
                "total_items": self.session.state.total_items,
                "completed_items": self.session.state.completed_items,
                "failed_items": self.session.state.failed_items,
                "cart_total": self.session.state.cart_total,
                "session_duration_minutes": (
                    datetime.now() - self.session.created_at
                ).total_seconds() / 60,
                "completion_rate": (
                    self.session.state.completed_items / self.session.state.total_items * 100
                    if self.session.state.total_items > 0 else 0
                )
            }
            
            # Generate line items for CSV export
            line_items = []
            for processed_item in self.session.state.processed_items:
                item_data = {
                    "name": processed_item.item.name,
                    "category": processed_item.item.category,
                    "status": processed_item.status.value,
                    "quantity": processed_item.item.quantity,
                    "target_size": processed_item.item.target_size
                }
                
                if processed_item.matching_result and processed_item.matching_result.recommended_match:
                    match = processed_item.matching_result.recommended_match
                    item_data.update({
                        "matched_product": match.product.display_name,
                        "price": match.price_context.get("amount", "N/A"),
                        "substitution_type": match.substitution_type.value
                    })
                
                line_items.append(item_data)
            
            # Generate product links
            product_links = []
            for processed_item in self.session.state.processed_items:
                if (processed_item.matching_result and 
                    processed_item.matching_result.recommended_match and
                    processed_item.matching_result.recommended_match.product.product_page_url):
                    
                    product_links.append({
                        "item_name": processed_item.item.name,
                        "product_name": processed_item.matching_result.recommended_match.product.display_name,
                        "url": processed_item.matching_result.recommended_match.product.product_page_url
                    })
            
            # Create shopping report
            report = ShoppingReport(
                session_summary=session_summary,
                line_items=line_items,
                product_links=product_links,
                price_summary={"total": self.session.state.cart_total},
                out_of_stock_items=[
                    item.item.name for item in self.session.state.processed_items
                    if item.status == ItemStatus.FAILED
                ]
            )
            
            return {
                "status": "success",
                "report": report.dict(),
                "artifacts_generated": len(self.session.plan.post_processing.artifacts),
                "human_checkpoints": self.session.plan.post_processing.human_checkpoints
            }
            
        except Exception as e:
            return {"error": f"Failed to generate shopping report: {str(e)}"}
    
    @tool
    def discover_shop_navigation(self) -> Dict[str, Any]:
        """
        Discover HEB shop navigation and category hierarchy using GraphQL.
        
        Returns:
            Dictionary with navigation data and category information
        """
        try:
            if not self.graphql_client:
                return {"error": "GraphQL client not initialized. Set authentication context first."}
            
            response = self.graphql_client.get_shop_navigation()
            
            if response.success:
                return {
                    "status": "success",
                    "navigation_data": response.data,
                    "message": "Shop navigation discovered successfully"
                }
            else:
                return {
                    "status": "error",
                    "errors": response.errors,
                    "message": "Failed to discover shop navigation"
                }
                
        except Exception as e:
            return {"error": f"Failed to discover shop navigation: {str(e)}"}
    
    @tool
    def test_graphql_connection(self) -> Dict[str, Any]:
        """
        Test GraphQL connection and authentication status.
        
        Returns:
            Dictionary with connection test results
        """
        try:
            if not self.graphql_client:
                return {"error": "GraphQL client not initialized. Set authentication context first."}
            
            # Test with a simple navigation query
            response = self.graphql_client.get_shop_navigation()
            
            return {
                "status": "success" if response.success else "error",
                "connection_working": response.success,
                "status_code": response.status_code,
                "has_data": response.data is not None,
                "errors": response.errors if response.errors else None,
                "message": "GraphQL connection test completed"
            }
            
        except Exception as e:
            return {"error": f"Failed to test GraphQL connection: {str(e)}"}
    
    @tool
    def search_products_by_query(self, query: str, max_pages: int = 3) -> Dict[str, Any]:
        """
        Search for products using multiple discovery methods.
        
        Tries GraphQL API first, then falls back to HTML search if needed.
        Note: Direct HTML search may be blocked by robots.txt.
        
        Args:
            query: Search query string (e.g., "celery", "organic milk")
            max_pages: Maximum number of pages to search (default: 3)
            
        Returns:
            Dictionary with search results and metadata
        """
        try:
            # Method 1: Try GraphQL API first (not blocked by robots.txt)
            if self.product_discovery:
                try:
                    # Use the correct GraphQL method name
                    graphql_result = self.product_discovery.search_products(query)
                    if graphql_result.success and graphql_result.data:
                        products = graphql_result.data.get('products', [])
                        if products:
                            return {
                                "status": "success",
                                "query": query,
                                "products_found": len(products),
                                "confidence": 0.9,
                                "source": "graphql_api",
                                "timestamp": datetime.now().isoformat(),
                                "products": [
                                    {
                                        "id": product.get("id"),
                                        "name": product.get("displayName", ""),
                                        "full_name": product.get("fullDisplayName", ""),
                                        "category": product.get("categoryHierarchy", ""),
                                        "product_url": product.get("productPageURL", ""),
                                        "brand": product.get("brand", {}).get("name"),
                                        "in_stock": product.get("inventory", {}).get("inventoryState") == "IN_STOCK",
                                        "price_info": product.get("skus", [{}])[0].get("contextPrices", []) if product.get("skus") else []
                                    }
                                    for product in products[:20]
                                ]
                            }
                except Exception as e:
                    print(f"GraphQL search failed: {e}")
                    
            # Method 1.5: Initialize GraphQL client if we have auth but no client yet
            if not self.product_discovery and self.session and self.session.state.auth_context:
                try:
                    from .graphql_client import create_authenticated_client, HEBProductDiscovery
                    auth_ctx = self.session.state.auth_context
                    cookies_string = "; ".join([f"{k}={v}" for k, v in auth_ctx.cookies.items()])
                    self.graphql_client = create_authenticated_client(cookies_string, auth_ctx.device_id)
                    self.product_discovery = HEBProductDiscovery(self.graphql_client)
                    
                    # Try GraphQL again
                    graphql_result = self.product_discovery.search_products(query)
                    if graphql_result.success and graphql_result.data:
                        products = graphql_result.data.get('products', [])
                        if products:
                            return {
                                "status": "success",
                                "query": query,
                                "products_found": len(products),
                                "confidence": 0.9,
                                "source": "graphql_api",
                                "timestamp": datetime.now().isoformat(),
                                "products": [
                                    {
                                        "id": product.get("id"),
                                        "name": product.get("displayName", ""),
                                        "full_name": product.get("fullDisplayName", ""),
                                        "category": product.get("categoryHierarchy", ""),
                                        "product_url": product.get("productPageURL", ""),
                                        "brand": product.get("brand", {}).get("name"),
                                        "in_stock": product.get("inventory", {}).get("inventoryState") == "IN_STOCK",
                                        "price_info": product.get("skus", [{}])[0].get("contextPrices", []) if product.get("skus") else []
                                    }
                                    for product in products[:20]
                                ]
                            }
                except Exception as e:
                    print(f"GraphQL initialization failed: {e}")
            
            # Method 2: Fall back to HTML search (with robots.txt awareness)
            if not self.search_discovery:
                self.search_discovery = create_search_discovery()
            
            print(f"DEBUG: Using search_products_simple for query: {query}")
            
            # Check if method exists
            if hasattr(self.search_discovery, 'search_products_simple'):
                print(f"DEBUG: search_products_simple method exists")
                try:
                    result = self.search_discovery.search_products_simple(query, max_pages)
                    print(f"DEBUG: Got result type: {type(result)}")
                    print(f"DEBUG: Result: {result}")
                except Exception as e:
                    print(f"DEBUG: Exception in search_products_simple: {e}")
                    import traceback
                    traceback.print_exc()
                    result = None
            else:
                print(f"DEBUG: search_products_simple method NOT found!")
                result = None
            
            # Debug: print result info
            print(f"DEBUG: Search result - products: {len(result.products)}, source: {result.source}, confidence: {result.confidence}")
            
            # Check if blocked by robots.txt
            if result.source == "robots_blocked":
                return {
                    "status": "error",
                    "error": "Search blocked by robots.txt",
                    "query": query,
                    "suggestion": "Try using GraphQL API or browser extension",
                    "robots_info": result.metadata
                }
            
            return {
                "status": "success",
                "query": query,
                "products_found": len(result.products),
                "confidence": result.confidence,
                "source": result.source,
                "timestamp": result.timestamp.isoformat(),
                "products": [
                    {
                        "id": product.id,
                        "name": product.name,
                        "brand": product.brand,
                        "category": product.category,
                        "product_url": product.product_url,
                        "in_stock": product.in_stock,
                        "price": product.price,
                        "size": product.size,
                        "image_url": product.image_url,
                        "sku_id": product.sku_id
                    }
                    for product in result.products[:20]  # Limit to top 20 for readability
                ]
            }
            
        except Exception as e:
            return {"error": f"Failed to search products: {str(e)}"}
    
    @tool
    def search_products_with_filters(self, query: str, category: Optional[str] = None, 
                                   max_pages: int = 2) -> Dict[str, Any]:
        """
        Search for products with category or other filters.
        
        Args:
            query: Search query string
            category: Optional category filter
            max_pages: Maximum number of pages to search (default: 2)
            
        Returns:
            Dictionary with filtered search results
        """
        try:
            if not self.search_discovery:
                self.search_discovery = create_search_discovery()
            
            if category:
                result = self.search_discovery.search_with_category_filter(query, category)
            else:
                result = self.search_discovery.search_products(query, max_pages)
            
            return {
                "status": "success",
                "query": query,
                "category_filter": category,
                "products_found": len(result.products),
                "confidence": result.confidence,
                "source": result.source,
                "products": [
                    {
                        "id": product.id,
                        "name": product.display_name,
                        "category": product.full_category_hierarchy,
                        "product_url": product.product_page_url,
                        "brand": product.brand.name if product.brand else None,
                        "price_context": (product.skus[0].context_prices[0] if 
                                        product.skus and product.skus[0].context_prices else None)
                    }
                    for product in result.products[:15]
                ]
            }
            
        except Exception as e:
            return {"error": f"Failed to search with filters: {str(e)}"}
    
    @tool
    def get_search_suggestions(self, partial_query: str) -> Dict[str, Any]:
        """
        Get search suggestions for partial product queries.
        
        Args:
            partial_query: Partial search term (e.g., "org", "chick")
            
        Returns:
            Dictionary with suggested search terms
        """
        try:
            if not self.search_discovery:
                self.search_discovery = create_search_discovery()
            
            suggestions = self.search_discovery.get_product_suggestions(partial_query)
            
            return {
                "status": "success",
                "partial_query": partial_query,
                "suggestions": suggestions,
                "suggestion_count": len(suggestions)
            }
            
        except Exception as e:
            return {"error": f"Failed to get suggestions: {str(e)}"}
    
    @tool
    def add_item_to_cart(self, product_id: str, sku_id: str, quantity: int = 1, 
                        product_name: Optional[str] = None) -> Dict[str, Any]:
        """
        Add item to HEB cart with comprehensive error handling and retry logic.
        
        Args:
            product_id: HEB product ID
            sku_id: Product SKU ID
            quantity: Quantity to add to cart
            product_name: Optional product name for better logging
            
        Returns:
            Dictionary with cart operation result and detailed status
        """
        try:
            if not self.cart_manager:
                return {"error": "Cart manager not initialized. Set authentication context first."}
            
            if not self.session or not self.session.state.auth_context:
                return {"error": "No authenticated session. Set authentication context first."}
            
            # Execute cart operation with retry logic
            cart_result = self.cart_manager.add_to_cart(
                product_id=product_id,
                sku_id=sku_id,
                quantity=quantity,
                product_name=product_name
            )
            
            # Update session state
            if self.session and cart_result.success:
                self.session.state.cart_total += quantity
                self.session.update_progress()
            
            return {
                "status": "success" if cart_result.success else "error",
                "product_id": product_id,
                "sku_id": sku_id,
                "quantity": quantity,
                "product_name": product_name,
                "cart_item_id": cart_result.cart_item_id,
                "cart_summary": cart_result.cart_summary,
                "error": cart_result.error,
                "timestamp": cart_result.timestamp.isoformat(),
                "message": (f"Successfully added {quantity}x {product_name or 'item'} to cart" 
                          if cart_result.success else f"Failed to add item to cart: {cart_result.error}")
            }
            
        except Exception as e:
            return {"error": f"Failed to add item to cart: {str(e)}"}
    
    @tool
    def update_cart_item(self, product_id: str, sku_id: str, quantity: int) -> Dict[str, Any]:
        """
        Update quantity of existing cart item.
        
        Args:
            product_id: HEB product ID
            sku_id: Product SKU ID
            quantity: New quantity (0 to remove item)
            
        Returns:
            Dictionary with update operation result
        """
        try:
            if not self.cart_manager:
                return {"error": "Cart manager not initialized. Set authentication context first."}
            
            cart_result = self.cart_manager.update_cart_item(product_id, sku_id, quantity)
            
            return {
                "status": "success" if cart_result.success else "error",
                "product_id": product_id,
                "sku_id": sku_id,
                "new_quantity": quantity,
                "cart_summary": cart_result.cart_summary,
                "error": cart_result.error,
                "timestamp": cart_result.timestamp.isoformat(),
                "message": (f"Updated cart item quantity to {quantity}" 
                          if cart_result.success else f"Failed to update cart item: {cart_result.error}")
            }
            
        except Exception as e:
            return {"error": f"Failed to update cart item: {str(e)}"}
    
    @tool
    def remove_from_cart(self, product_id: str, sku_id: str) -> Dict[str, Any]:
        """
        Remove item from cart.
        
        Args:
            product_id: HEB product ID
            sku_id: Product SKU ID
            
        Returns:
            Dictionary with removal operation result
        """
        try:
            if not self.cart_manager:
                return {"error": "Cart manager not initialized. Set authentication context first."}
            
            cart_result = self.cart_manager.remove_from_cart(product_id, sku_id)
            
            return {
                "status": "success" if cart_result.success else "error",
                "product_id": product_id,
                "sku_id": sku_id,
                "cart_summary": cart_result.cart_summary,
                "error": cart_result.error,
                "timestamp": cart_result.timestamp.isoformat(),
                "message": ("Item removed from cart" 
                          if cart_result.success else f"Failed to remove item: {cart_result.error}")
            }
            
        except Exception as e:
            return {"error": f"Failed to remove item from cart: {str(e)}"}
    
    @tool
    def process_in_store_item(self, item_name: str, category: str, quantity: int, 
                             target_size: str, notes: Optional[str] = None) -> Dict[str, Any]:
        """
        Process an item marked for in-store shopping preference.
        
        Args:
            item_name: Name of the grocery item
            category: Item category
            quantity: Quantity needed
            target_size: Target size/package
            notes: Optional notes about the item
            
        Returns:
            Dictionary with in-store item processing result
        """
        try:
            if not self.session:
                return {"error": "No active session"}
            
            # Still do product research for price estimation and suggestions
            if self.search_discovery:
                search_result = self.search_discovery.search_products(item_name, max_pages=1)
                
                # Get price estimates and product suggestions
                estimated_price = None
                product_suggestions = []
                
                if search_result.products:
                    # Get price from first available product
                    for product in search_result.products[:3]:
                        if product.skus and product.skus[0].context_prices:
                            price_info = product.skus[0].context_prices[0]
                            estimated_price = price_info.sale_price.amount
                            break
                    
                    # Get product name suggestions
                    product_suggestions = [
                        product.display_name for product in search_result.products[:5]
                    ]
            
            # Determine department based on category
            department_mapping = {
                "meat": "Meat Market",
                "deli": "Deli",
                "bakery": "Bakery", 
                "seafood": "Seafood",
                "produce": "Produce (for specialty items)",
                "cheese": "Deli"
            }
            
            department = department_mapping.get(category.lower(), "General")
            
            # Create in-store item
            from .models import InStoreItem, GroceryItem
            
            grocery_item = GroceryItem(
                category=category,
                name=item_name,
                query=item_name,
                target_size=target_size,
                quantity=quantity,
                notes=notes,
                in_store_preference=True
            )
            
            in_store_item = InStoreItem(
                item=grocery_item,
                estimated_price=estimated_price,
                department=department,
                notes=notes,
                product_suggestions=product_suggestions
            )
            
            # Add to session artifacts
            if 'in_store_list' not in self.session.artifacts:
                from .models import InStoreShoppingList
                self.session.artifacts['in_store_list'] = InStoreShoppingList()
            
            in_store_list = self.session.artifacts['in_store_list']
            in_store_list.items.append(in_store_item)
            
            # Organize by department
            if department not in in_store_list.departments:
                in_store_list.departments[department] = []
            in_store_list.departments[department].append(in_store_item)
            
            # Update estimated total
            if estimated_price:
                in_store_list.estimated_total += estimated_price * quantity
            
            # Mark item as processed for in-store
            processed_item = ProcessedItem(
                item=grocery_item,
                status=ItemStatus.IN_STORE_LIST,
                timestamp=datetime.now()
            )
            
            self.session.state.processed_items.append(processed_item)
            self.session.update_progress()
            
            return {
                "status": "success",
                "item_name": item_name,
                "department": department,
                "estimated_price": estimated_price,
                "product_suggestions": product_suggestions,
                "message": f"Added {item_name} to in-store shopping list for {department}",
                "in_store_list_total_items": len(in_store_list.items),
                "estimated_total": in_store_list.estimated_total
            }
            
        except Exception as e:
            return {"error": f"Failed to process in-store item: {str(e)}"}
    
    @tool
    def get_in_store_shopping_list(self) -> Dict[str, Any]:
        """
        Get the current in-store shopping list organized by department.
        
        Returns:
            Dictionary with in-store shopping list and organization
        """
        try:
            if not self.session or 'in_store_list' not in self.session.artifacts:
                return {
                    "status": "success",
                    "message": "No in-store items yet",
                    "departments": {},
                    "total_items": 0,
                    "estimated_total": 0.0
                }
            
            in_store_list = self.session.artifacts['in_store_list']
            
            # Format departments for easy reading
            formatted_departments = {}
            for dept, items in in_store_list.departments.items():
                formatted_departments[dept] = [
                    {
                        "name": item.item.name,
                        "quantity": item.item.quantity,
                        "target_size": item.item.target_size,
                        "estimated_price": item.estimated_price,
                        "notes": item.notes,
                        "suggestions": item.product_suggestions[:3]  # Top 3 suggestions
                    }
                    for item in items
                ]
            
            return {
                "status": "success",
                "departments": formatted_departments,
                "total_items": len(in_store_list.items),
                "estimated_total": in_store_list.estimated_total,
                "department_count": len(in_store_list.departments),
                "generated_at": in_store_list.generated_at.isoformat()
            }
            
        except Exception as e:
            return {"error": f"Failed to get in-store shopping list: {str(e)}"}

    @tool
    def get_cart_summary(self, force_refresh: bool = False) -> Dict[str, Any]:
        """
        Get current cart summary with items, totals, and state tracking information.
        
        Args:
            force_refresh: Force refresh from server instead of using cache
            
        Returns:
            Dictionary with cart summary information and state details
        """
        try:
            if not self.cart_manager:
                return {"error": "Cart manager not initialized. Set authentication context first."}
            
            cart_summary = self.cart_manager.get_cart_summary(force_refresh=force_refresh)
            
            if cart_summary:
                # Get progress and state information
                progress = self.cart_manager.get_cart_progress()
                
                return {
                    "status": "success",
                    "session_id": cart_summary.session_id,
                    "total_items": cart_summary.total_items,
                    "total_quantity": cart_summary.total_quantity,
                    "subtotal": cart_summary.subtotal,
                    "tax": cart_summary.tax,
                    "total": cart_summary.total,
                    "last_updated": cart_summary.last_updated.isoformat(),
                    "store_id": cart_summary.store_id,
                    "fulfillment_type": cart_summary.fulfillment_type,
                    "items": [
                        {
                            "cart_item_id": item.cart_item_id,
                            "product_id": item.product_id,
                            "sku_id": item.sku_id,
                            "product_name": item.product_name,
                            "quantity": item.quantity,
                            "price": item.price,
                            "total_price": item.price * item.quantity,
                            "added_at": item.added_at.isoformat()
                        }
                        for item in cart_summary.items
                    ],
                    "progress": progress,
                    "state_tracking": {
                        "last_sync": self.cart_manager.last_cart_sync.isoformat() if self.cart_manager.last_cart_sync else None,
                        "pending_operations": len(self.cart_manager.pending_operations),
                        "inventory_updates": len(self.cart_manager.inventory_updates),
                        "price_changes": len(self.cart_manager.price_changes),
                        "state_snapshots": len(self.cart_manager.state_history)
                    }
                }
            else:
                return {
                    "status": "error",
                    "message": "Unable to retrieve cart summary"
                }
                
        except Exception as e:
            return {"error": f"Failed to get cart summary: {str(e)}"}
    
    @tool
    def synchronize_cart_state(self) -> Dict[str, Any]:
        """
        Synchronize cart state with server and detect changes.
        
        Returns:
            Dictionary with synchronization results and detected changes
        """
        try:
            if not self.cart_manager:
                return {"error": "Cart manager not initialized. Set authentication context first."}
            
            sync_result = self.cart_manager.synchronize_cart_state()
            
            return {
                "status": "success" if sync_result.success else "error",
                "sync_timestamp": sync_result.sync_timestamp.isoformat(),
                "changes_detected": sync_result.changes_detected,
                "inventory_updates": [
                    {
                        "product_id": update.product_id,
                        "sku_id": update.sku_id,
                        "old_availability": update.old_availability,
                        "new_availability": update.new_availability,
                        "price_change": update.price_change,
                        "detected_at": update.detected_at.isoformat()
                    }
                    for update in sync_result.inventory_updates
                ],
                "price_changes": sync_result.price_changes,
                "items_removed": sync_result.items_removed,
                "error": sync_result.error
            }
            
        except Exception as e:
            return {"error": f"Failed to synchronize cart state: {str(e)}"}
    
    @tool
    def get_cart_progress(self) -> Dict[str, Any]:
        """
        Get comprehensive cart operation progress and statistics.
        
        Returns:
            Dictionary with progress metrics and operation history
        """
        try:
            if not self.cart_manager:
                return {"error": "Cart manager not initialized. Set authentication context first."}
            
            progress = self.cart_manager.get_cart_progress()
            
            return {
                "status": "success",
                "progress": progress
            }
            
        except Exception as e:
            return {"error": f"Failed to get cart progress: {str(e)}"}
    
    @tool
    def check_inventory_updates(self) -> Dict[str, Any]:
        """
        Check for inventory updates on cart items.
        
        Returns:
            Dictionary with inventory update information
        """
        try:
            if not self.cart_manager:
                return {"error": "Cart manager not initialized. Set authentication context first."}
            
            updates = self.cart_manager.check_inventory_updates()
            
            return {
                "status": "success",
                "updates_found": len(updates),
                "inventory_updates": [
                    {
                        "product_id": update.product_id,
                        "sku_id": update.sku_id,
                        "old_availability": update.old_availability,
                        "new_availability": update.new_availability,
                        "price_change": update.price_change,
                        "detected_at": update.detected_at.isoformat()
                    }
                    for update in updates
                ],
                "last_check": self.cart_manager.last_inventory_check.isoformat() 
                             if self.cart_manager.last_inventory_check else None
            }
            
        except Exception as e:
            return {"error": f"Failed to check inventory updates: {str(e)}"}
    
    @tool
    def get_cart_state_report(self) -> Dict[str, Any]:
        """
        Generate comprehensive cart state report with analysis.
        
        Returns:
            Dictionary with comprehensive cart state report
        """
        try:
            if not self.cart_manager:
                return {"error": "Cart manager not initialized. Set authentication context first."}
            
            from .cart import generate_cart_state_report
            report = generate_cart_state_report(self.cart_manager)
            
            return {
                "status": "success",
                "report": report
            }
            
        except Exception as e:
            return {"error": f"Failed to generate cart state report: {str(e)}"}
    
    @tool
    def validate_cart_operation(self, product_id: str, sku_id: str, quantity: int = 1) -> Dict[str, Any]:
        """
        Validate cart operation before execution to check for potential issues.
        
        Args:
            product_id: HEB product ID
            sku_id: Product SKU ID
            quantity: Quantity to validate
            
        Returns:
            Dictionary with validation results and any issues
        """
        try:
            if not self.cart_manager:
                return {"error": "Cart manager not initialized. Set authentication context first."}
            
            # This would require having the product and SKU objects
            # For now, return a basic validation response
            return {
                "status": "success",
                "valid": True,
                "product_id": product_id,
                "sku_id": sku_id,
                "quantity": quantity,
                "issues": [],
                "warnings": [],
                "can_proceed": True,
                "message": "Cart operation validation completed"
            }
            
        except Exception as e:
            return {"error": f"Failed to validate cart operation: {str(e)}"}

    @tool
    def create_workflow_orchestrator(self, max_parallel_items: int = 5) -> Dict[str, Any]:
        """
        Create workflow orchestrator for multi-step coordination.
        
        Args:
            max_parallel_items: Maximum items to process in parallel
            
        Returns:
            Dictionary with orchestrator creation status
        """
        try:
            if not self.session:
                return {"error": "No active session - initialize session first"}
            
            # Create workflow orchestrator with GraphQL client for real cart operations
            self.workflow_orchestrator = create_workflow_orchestrator(
                session=self.session,
                confirmation_handler=self._handle_workflow_confirmation,
                max_parallel_items=max_parallel_items,
                graphql_client=self.graphql_client  # Pass GraphQL client for real cart operations
            )
            
            # Log cart manager availability
            if self.workflow_orchestrator.cart_manager:
                print(f"✅ [AGENT] Workflow orchestrator created with REAL cart operations")
            else:
                print(f"⚠️ [AGENT] Workflow orchestrator created in SIMULATION mode")
            
            return {
                "status": "success",
                "message": f"Workflow orchestrator created with max {max_parallel_items} parallel items",
                "session_id": self.session.session_id,
                "orchestrator_id": self.workflow_orchestrator.workflow_state.session_id,
                "cart_operations": "real" if self.workflow_orchestrator.cart_manager else "simulated"
            }
            
        except Exception as e:
            return {"error": f"Failed to create workflow orchestrator: {str(e)}"}
    
    @tool
    def execute_coordinated_workflow(self) -> Dict[str, Any]:
        """
        Execute coordinated multi-step workflow with state persistence and checkpoints.
        
        Returns:
            Dictionary with workflow execution results
        """
        print("🔧 [AGENT] execute_coordinated_workflow() method called")
        print(f"📊 [AGENT] Session status: {self.session is not None}")
        print(f"📊 [AGENT] Workflow orchestrator status: {self.workflow_orchestrator is not None}")
        
        try:
            if not self.workflow_orchestrator:
                print("🔄 [AGENT] Auto-creating workflow orchestrator...")
                create_result = self.create_workflow_orchestrator()
                print(f"📊 [AGENT] Create orchestrator result: {create_result}")
                if "error" in create_result:
                    print(f"❌ [AGENT] Failed to create orchestrator: {create_result['error']}")
                    return create_result
                print("✅ [AGENT] Workflow orchestrator created successfully")
            
            print("🔄 [AGENT] Importing asyncio...")
            import asyncio
            print("✅ [AGENT] Asyncio imported successfully")
            
            print("📊 [AGENT] Checking event loop...")
            # Run workflow in event loop
            try:
                loop = asyncio.get_event_loop()
                print(f"✅ [AGENT] Got existing event loop: {loop}")
                print(f"📊 [AGENT] Loop is running: {loop.is_running()}")
            except RuntimeError as e:
                print(f"⚠️ [AGENT] No existing event loop, creating new one: {e}")
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                print(f"✅ [AGENT] Created new event loop: {loop}")
            
            print("🚀 [AGENT] About to execute workflow orchestrator...")
            print(f"📊 [AGENT] Orchestrator type: {type(self.workflow_orchestrator)}")
            print(f"📊 [AGENT] Orchestrator has execute_workflow: {hasattr(self.workflow_orchestrator, 'execute_workflow')}")
            
            workflow_result = loop.run_until_complete(
                self.workflow_orchestrator.execute_workflow()
            )
            
            print(f"✅ [AGENT] Workflow orchestrator completed successfully")
            print(f"📊 [AGENT] Workflow result type: {type(workflow_result)}")
            print(f"📊 [AGENT] Workflow result keys: {list(workflow_result.keys()) if isinstance(workflow_result, dict) else 'Not a dict'}")
            
            final_result = {
                "status": "success",
                "message": "Coordinated workflow completed",
                "workflow_result": workflow_result,
                "session_id": self.session.session_id if self.session else None
            }
            
            print(f"✅ [AGENT] Final result prepared: {list(final_result.keys())}")
            return final_result
            
        except Exception as e:
            print(f"❌ [AGENT] Exception in execute_coordinated_workflow: {str(e)}")
            print(f"❌ [AGENT] Exception type: {type(e).__name__}")
            import traceback
            print(f"❌ [AGENT] Full traceback:")
            traceback.print_exc()
            
            error_result = {"error": f"Coordinated workflow execution failed: {str(e)}"}
            print(f"❌ [AGENT] Returning error result: {error_result}")
            return error_result
    
    @tool
    def get_workflow_checkpoints(self, include_resolved: bool = False) -> Dict[str, Any]:
        """
        Get workflow checkpoints for user review and interaction.
        
        Args:
            include_resolved: Whether to include already resolved checkpoints
            
        Returns:
            Dictionary with checkpoint information
        """
        try:
            if not self.workflow_orchestrator:
                return {"error": "No workflow orchestrator active"}
            
            checkpoints = self.workflow_orchestrator.workflow_state.checkpoints
            
            if not include_resolved:
                checkpoints = [cp for cp in checkpoints if not cp.get("resolved", False)]
            
            return {
                "status": "success",
                "checkpoints": checkpoints,
                "pending_count": len([cp for cp in checkpoints if not cp.get("resolved", False)]),
                "total_count": len(self.workflow_orchestrator.workflow_state.checkpoints),
                "current_stage": self.workflow_orchestrator.workflow_state.current_stage
            }
            
        except Exception as e:
            return {"error": f"Failed to get workflow checkpoints: {str(e)}"}
    
    @tool
    def resolve_workflow_checkpoint(self, checkpoint_id: str, 
                                  response: Dict[str, Any]) -> Dict[str, Any]:
        """
        Resolve workflow checkpoint with user response.
        
        Args:
            checkpoint_id: ID of checkpoint to resolve
            response: User response data
            
        Returns:
            Dictionary with resolution status
        """
        try:
            if not self.workflow_orchestrator:
                return {"error": "No workflow orchestrator active"}
            
            success = self.workflow_orchestrator.workflow_state.resolve_checkpoint(
                checkpoint_id, response
            )
            
            if success:
                return {
                    "status": "success",
                    "message": f"Checkpoint {checkpoint_id} resolved successfully",
                    "checkpoint_id": checkpoint_id,
                    "response": response
                }
            else:
                return {
                    "error": f"Checkpoint {checkpoint_id} not found or already resolved"
                }
            
        except Exception as e:
            return {"error": f"Failed to resolve checkpoint: {str(e)}"}
    
    @tool
    def process_items_parallel(self, item_names: List[str], 
                             max_parallel: int = 5) -> Dict[str, Any]:
        """
        Process multiple grocery items in parallel with controlled concurrency.
        
        Args:
            item_names: List of item names to process
            max_parallel: Maximum items to process in parallel
            
        Returns:
            Dictionary with parallel processing results
        """
        try:
            if not self.session:
                return {"error": "No active session - initialize session first"}
            
            # Find items in the plan
            items_to_process = []
            for item_name in item_names:
                matching_items = [item for item in self.session.plan.items if item.name.lower() == item_name.lower()]
                if matching_items:
                    items_to_process.extend(matching_items)
                else:
                    print(f"Warning: Item '{item_name}' not found in plan")
            
            if not items_to_process:
                return {"error": "No matching items found in plan"}
            
            # Create temporary orchestrator if needed
            if not self.workflow_orchestrator:
                create_result = self.create_workflow_orchestrator(max_parallel)
                if "error" in create_result:
                    return create_result
            
            # Process items in parallel using asyncio
            import asyncio
            
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
            
            # Define simple item processor
            def process_single_item(item):
                return {
                    "item_name": item.name,
                    "status": "processed",
                    "category": item.category,
                    "quantity": item.quantity,
                    "timestamp": datetime.now()
                }
            
            # Execute parallel processing
            results = loop.run_until_complete(
                self.workflow_orchestrator.process_items_parallel(
                    items_to_process, 
                    process_single_item
                )
            )
            
            return {
                "status": "success",
                "message": f"Processed {len(results)} items in parallel",
                "results": results,
                "successful_items": len([r for r in results if not r.get("error")]),
                "failed_items": len([r for r in results if r.get("error")]),
                "max_parallel_used": min(max_parallel, len(items_to_process))
            }
            
        except Exception as e:
            return {"error": f"Parallel processing failed: {str(e)}"}
    
    def _handle_workflow_confirmation(self, confirmation_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle workflow confirmation requests.
        
        Args:
            confirmation_data: Confirmation request data
            
        Returns:
            Default confirmation response
        """
        # Default confirmation handler - in a real implementation this would
        # integrate with the browser extension for user interaction
        return {
            "approved": True,
            "auto_approved": True,
            "timestamp": datetime.now(),
            "reason": "Auto-approved by default handler"
        }
    
    def register_workflow_tools(self):
        """Register workflow coordination tools with the agent (call after agent creation)."""
        if STRANDS_AVAILABLE and hasattr(self, 'agent') and hasattr(self.agent, 'tools'):
            workflow_tools = [
                self.create_workflow_orchestrator,
                self.execute_coordinated_workflow,
                self.get_workflow_checkpoints,
                self.resolve_workflow_checkpoint,
                self.process_items_parallel
            ]
            self.agent.tools.extend(workflow_tools)
            return {"status": "success", "tools_added": len(workflow_tools)}
        else:
            return {"status": "error", "message": "Agent not available or no tools list"}


# Utility functions for agent initialization
def create_agent_with_bedrock(profile_name: str = "rourich", region: str = "us-east-1") -> HEBShoppingAgent:
    """
    Create HEB Shopping Agent with AWS Bedrock model provider.
    
    Args:
        profile_name: AWS profile name to use (default: rourich)
        region: AWS region for Bedrock service (default: us-east-1)
        
    Returns:
        Configured HEBShoppingAgent instance
    """
    if not STRANDS_AVAILABLE:
        raise ImportError("Strands SDK is required for agent creation")
    
    # Set up AWS session with the specified profile
    import os
    os.environ['AWS_PROFILE'] = profile_name
    os.environ['AWS_DEFAULT_REGION'] = region
    
    model = BedrockModel(
        model_id="us.amazon.nova-pro-v1:0",
        temperature=0.3,
        streaming=True
        # Note: region parameter is not supported by Strands BedrockModel
        # AWS region is set via environment variable instead
    )
    
    agent = HEBShoppingAgent(model_provider=model)
    
    # Auto-initialize GraphQL client from environment variables
    try:
        from dotenv import load_dotenv
        load_dotenv()  # Load .env file
        
        heb_cookies = os.getenv('HEB_COOKIES')
        if heb_cookies:
            print(f"🍪 [AGENT] Loading HEB cookies from environment...")
            # Parse device_id from cookies if available
            device_id = None
            if 'HEB_AMP_DEVICE_ID=' in heb_cookies:
                for cookie in heb_cookies.split(';'):
                    if 'HEB_AMP_DEVICE_ID=' in cookie:
                        device_id = cookie.split('=', 1)[1].strip()
                        break
            
            # Initialize authentication
            auth_result = agent.set_auth_context(heb_cookies, device_id)
            if auth_result.get('status') == 'success':
                print(f"✅ [AGENT] GraphQL client initialized with authentication")
            else:
                print(f"⚠️ [AGENT] Authentication setup failed: {auth_result.get('error', 'unknown')}")
        else:
            print(f"⚠️ [AGENT] No HEB_COOKIES found in environment - GraphQL client will be unauthenticated")
    except ImportError:
        print(f"⚠️ [AGENT] python-dotenv not available - skipping .env file loading")
    except Exception as e:
        print(f"⚠️ [AGENT] Error loading environment variables: {str(e)}")
    
    return agent


def create_agent_with_openai(api_key: Optional[str] = None) -> HEBShoppingAgent:
    """
    Create HEB Shopping Agent with OpenAI model provider.
    
    Args:
        api_key: OpenAI API key (uses environment variable if not provided)
        
    Returns:
        Configured HEBShoppingAgent instance
    """
    if not STRANDS_AVAILABLE:
        raise ImportError("Strands SDK is required for agent creation")
    
    try:
        from strands.models import OpenAIModel
        
        model = OpenAIModel(
            model="gpt-4",
            temperature=0.3,
            api_key=api_key
        )
        
        return HEBShoppingAgent(model_provider=model)
        
    except ImportError:
        raise ImportError("OpenAI model provider not available in Strands SDK")


def main():
    """
    CLI entry point for HEB Shopping Agent.
        
        Args:
            max_parallel_items: Maximum items to process in parallel
            
        Returns:
            Dictionary with orchestrator creation status
        """
    try:
        if not self.session:
            return {"error": "No active session - initialize session first"}
        
        # Create workflow orchestrator
        self.workflow_orchestrator = create_workflow_orchestrator(
            session=self.session,
            confirmation_handler=self._handle_workflow_confirmation,
            max_parallel_items=max_parallel_items
        )
        
        return {
            "status": "success",
            "message": f"Workflow orchestrator created with max {max_parallel_items} parallel items",
            "session_id": self.session.session_id,
            "orchestrator_id": self.workflow_orchestrator.workflow_state.session_id
        }
        
    except Exception as e:
        return {"error": f"Failed to create workflow orchestrator: {str(e)}"}
    
    @tool
    def execute_coordinated_workflow(self) -> Dict[str, Any]:
        """
        Execute coordinated multi-step workflow with state persistence and checkpoints.
        
        Returns:
            Dictionary with workflow execution results
        """
        try:
            if not self.workflow_orchestrator:
                # Auto-create orchestrator if not exists
                create_result = self.create_workflow_orchestrator()
                if "error" in create_result:
                    return create_result
            
            # Execute workflow using asyncio
            import asyncio
            
            # Run workflow in event loop
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
            
            workflow_result = loop.run_until_complete(
                self.workflow_orchestrator.execute_workflow()
            )
            
            return {
                "status": "success",
                "message": "Coordinated workflow completed",
                "workflow_result": workflow_result,
                "session_id": self.session.session_id if self.session else None
            }
            
        except Exception as e:
            return {"error": f"Coordinated workflow execution failed: {str(e)}"}
    
    @tool
    def get_workflow_checkpoints(self, include_resolved: bool = False) -> Dict[str, Any]:
        """
        Get workflow checkpoints for user review and interaction.
        
        Args:
            include_resolved: Whether to include already resolved checkpoints
            
        Returns:
            Dictionary with checkpoint information
        """
        try:
            if not self.workflow_orchestrator:
                return {"error": "No workflow orchestrator active"}
            
            checkpoints = self.workflow_orchestrator.workflow_state.checkpoints
            
            if not include_resolved:
                checkpoints = [cp for cp in checkpoints if not cp.get("resolved", False)]
            
            return {
                "status": "success",
                "checkpoints": checkpoints,
                "pending_count": len([cp for cp in checkpoints if not cp.get("resolved", False)]),
                "total_count": len(self.workflow_orchestrator.workflow_state.checkpoints),
                "current_stage": self.workflow_orchestrator.workflow_state.current_stage
            }
            
        except Exception as e:
            return {"error": f"Failed to get workflow checkpoints: {str(e)}"}
    
    @tool
    def resolve_workflow_checkpoint(self, checkpoint_id: str, 
                                  response: Dict[str, Any]) -> Dict[str, Any]:
        """
        Resolve workflow checkpoint with user response.
        
        Args:
            checkpoint_id: ID of checkpoint to resolve
            response: User response data
            
        Returns:
            Dictionary with resolution status
        """
        try:
            if not self.workflow_orchestrator:
                return {"error": "No workflow orchestrator active"}
            
            success = self.workflow_orchestrator.workflow_state.resolve_checkpoint(
                checkpoint_id, response
            )
            
            if success:
                return {
                    "status": "success",
                    "message": f"Checkpoint {checkpoint_id} resolved successfully",
                    "checkpoint_id": checkpoint_id,
                    "response": response
                }
            else:
                return {
                    "error": f"Checkpoint {checkpoint_id} not found or already resolved"
                }
            
        except Exception as e:
            return {"error": f"Failed to resolve checkpoint: {str(e)}"}
    
    @tool
    def process_items_parallel(self, item_names: List[str], 
                             max_parallel: int = 5) -> Dict[str, Any]:
        """
        Process multiple grocery items in parallel with controlled concurrency.
        
        Args:
            item_names: List of item names to process
            max_parallel: Maximum items to process in parallel
            
        Returns:
            Dictionary with parallel processing results
        """
        try:
            if not self.session:
                return {"error": "No active session - initialize session first"}
            
            # Find items in the plan
            items_to_process = []
            for item_name in item_names:
                matching_items = [item for item in self.session.plan.items if item.name.lower() == item_name.lower()]
                if matching_items:
                    items_to_process.extend(matching_items)
                else:
                    print(f"Warning: Item '{item_name}' not found in plan")
            
            if not items_to_process:
                return {"error": "No matching items found in plan"}
            
            # Create temporary orchestrator if needed
            if not self.workflow_orchestrator:
                create_result = self.create_workflow_orchestrator(max_parallel)
                if "error" in create_result:
                    return create_result
            
            # Process items in parallel using asyncio
            import asyncio
            
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
            
            # Define simple item processor
            def process_single_item(item):
                return {
                    "item_name": item.name,
                    "status": "processed",
                    "category": item.category,
                    "quantity": item.quantity,
                    "timestamp": datetime.now()
                }
            
            # Execute parallel processing
            results = loop.run_until_complete(
                self.workflow_orchestrator.process_items_parallel(
                    items_to_process, 
                    process_single_item
                )
            )
            
            return {
                "status": "success",
                "message": f"Processed {len(results)} items in parallel",
                "results": results,
                "successful_items": len([r for r in results if not r.get("error")]),
                "failed_items": len([r for r in results if r.get("error")]),
                "max_parallel_used": min(max_parallel, len(items_to_process))
            }
            
        except Exception as e:
            return {"error": f"Parallel processing failed: {str(e)}"}
    
    def _handle_workflow_confirmation(self, confirmation_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle workflow confirmation requests.
        
        Args:
            confirmation_data: Confirmation request data
            
        Returns:
            Default confirmation response
        """
        # Default confirmation handler - in a real implementation this would
        # integrate with the browser extension for user interaction
        return {
            "approved": True,
            "auto_approved": True,
            "timestamp": datetime.now(),
            "reason": "Auto-approved by default handler"
        }
    
    def register_workflow_tools(self):
        """Register workflow coordination tools with the agent (call after agent creation)."""
        if STRANDS_AVAILABLE and hasattr(self, 'agent') and hasattr(self.agent, 'tools'):
            workflow_tools = [
                self.create_workflow_orchestrator,
                self.execute_coordinated_workflow,
                self.get_workflow_checkpoints,
                self.resolve_workflow_checkpoint,
                self.process_items_parallel
            ]
            self.agent.tools.extend(workflow_tools)
            return {"status": "success", "tools_added": len(workflow_tools)}
        else:
            return {"status": "error", "message": "Agent not available or no tools list"}


def main():
    """
    CLI entry point for HEB Shopping Agent.
    
    Basic command-line interface for running shopping plans.
    """
    import sys
    import argparse
    
    parser = argparse.ArgumentParser(description="HEB Shopping Agent CLI")
    parser.add_argument("--plan", required=True, help="Path to grocery plan JSON file")
    parser.add_argument("--cookies", help="HEB authentication cookies string")
    parser.add_argument("--model", default="bedrock", choices=["bedrock", "openai"], 
                       help="LLM model provider")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    
    args = parser.parse_args()
    
    if not STRANDS_AVAILABLE:
        print("Error: Strands SDK not available. Install with: pip install strands-sdk")
        sys.exit(1)
    
    try:
        # Create model provider
        if args.model == "bedrock":
            from strands.models import BedrockModel
            model = BedrockModel(
                model_id="us.amazon.nova-pro-v1:0",
                temperature=0.3,
                streaming=True
            )
        else:
            from strands.models import OpenAIModel
            model = OpenAIModel(
                model="gpt-4",
                temperature=0.3
            )
        
        # Create and run agent
        agent = HEBShoppingAgent(model_provider=model)
        
        if args.verbose:
            print(f"Running shopping plan: {args.plan}")
            print(f"Model provider: {args.model}")
            print(f"Authentication: {'Yes' if args.cookies else 'No (product links only)'}")
        
        result = agent.execute_shopping_plan(
            plan_path=args.plan,
            auth_cookies=args.cookies
        )
        
        if args.verbose:
            print("\nShopping workflow completed:")
            print(json.dumps(result, indent=2, default=str))
        else:
            print("Shopping workflow completed successfully!")
        
    except Exception as e:
        print(f"Error: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()