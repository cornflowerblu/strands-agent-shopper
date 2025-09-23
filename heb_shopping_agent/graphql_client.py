"""
GraphQL client for HEB API integration.

This module provides GraphQL query functions for HEB's API including:
- ShopNavigation for category discovery
- Product search and discovery
- Cart operations with proper authentication
- Header management and session handling
"""

import json
import requests
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass
from datetime import datetime

from .models import AuthContext, HEBProduct, ProductDiscoveryResult


@dataclass
class GraphQLQuery:
    """GraphQL query specification."""
    operation_name: str
    variables: Dict[str, Any]
    sha256_hash: str
    query: Optional[str] = None  # For non-persisted queries


@dataclass
class GraphQLResponse:
    """GraphQL response wrapper."""
    success: bool
    data: Optional[Dict[str, Any]] = None
    errors: Optional[List[Dict[str, Any]]] = None
    status_code: Optional[int] = None
    raw_response: Optional[str] = None


class HEBGraphQLClient:
    """
    GraphQL client for HEB API operations.
    
    Handles authentication, header management, and GraphQL query execution
    for HEB's e-commerce platform.
    """
    
    BASE_URL = "https://www.heb.com/graphql"
    DEFAULT_CLIENT_VERSION = "3fcd8471541656bcf4c8a7ff278038538927acf8"
    
    # Predefined GraphQL queries with persisted query hashes
    QUERIES = {
        "ShopNavigation": GraphQLQuery(
            operation_name="ShopNavigation",
            variables={},
            sha256_hash="0e669423cef683226cb8eb295664619c8e0f95945734e0a458095f51ee89efb3"
        ),
        "cartEstimated": GraphQLQuery(
            operation_name="cartEstimated",
            variables={"userIsLoggedIn": True},
            sha256_hash="3520fb627eee75bb3af95250b9617da9276c2b5ba474259a6e6677db83bb93f0"
        ),
        "cartItemV2": GraphQLQuery(
            operation_name="cartItemV2",
            variables={
                "userIsLoggedIn": True,
                "productId": "",
                "skuId": "",
                "quantity": 1
            },
            sha256_hash="04d3d47d318eb4ea06de18b3cbc0583b6ef2ffa06ff906dfde33a8cf6bc8ad7b"
        )
    }
    
    def __init__(self, auth_context: Optional[AuthContext] = None):
        """
        Initialize GraphQL client with authentication context.
        
        Args:
            auth_context: Authentication context with cookies and device ID
        """
        self.auth_context = auth_context
        self.session = requests.Session()
        
        # Enable automatic gzip decompression
        self.session.headers.update({'Accept-Encoding': 'gzip, deflate, br, zstd'})
        
        # Set default headers and cookies
        self._update_session_headers()
        
        # Set cookies if auth context provided
        if auth_context and auth_context.cookies:
            for name, value in auth_context.cookies.items():
                self.session.cookies.set(name, value)
    
    def set_auth_context(self, auth_context: AuthContext) -> None:
        """
        Update authentication context and session headers.
        
        Args:
            auth_context: New authentication context
        """
        self.auth_context = auth_context
        self._update_session_headers()
        
        # Update session cookies
        if auth_context.cookies:
            for name, value in auth_context.cookies.items():
                self.session.cookies.set(name, value)
    
    def _update_session_headers(self) -> None:
        """Update session headers with authentication context."""
        headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36",
            "accept": "*/*",
            "accept-language": "en-US,en;q=0.9",
            "apollographql-client-name": "WebPlatform-Solar (Production)",
            "apollographql-client-version": self.DEFAULT_CLIENT_VERSION,
            "content-type": "application/json",
            "dnt": "1",
            "origin": "https://www.heb.com",
            "referer": "https://www.heb.com/",
            "sec-ch-ua": '"Chromium";v="140", "Not=A?Brand";v="24", "Google Chrome";v="140"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"macOS"',
            "sec-fetch-dest": "empty",
            "sec-fetch-mode": "cors",
            "sec-fetch-site": "same-origin"
        }
        
        # Add authentication-specific headers
        if self.auth_context:
            headers["amplitude-device-id"] = self.auth_context.device_id
            if self.auth_context.client_version:
                headers["apollographql-client-version"] = self.auth_context.client_version
            
            # Add any custom headers from auth context
            headers.update(self.auth_context.headers)
        
        self.session.headers.update(headers)
    
    def execute_query(self, query: GraphQLQuery, timeout: int = 30) -> GraphQLResponse:
        """
        Execute a GraphQL query against HEB's API.
        
        Args:
            query: GraphQL query specification
            timeout: Request timeout in seconds
            
        Returns:
            GraphQL response with data or errors
        """
        try:
            # Prepare request payload
            payload = {
                "operationName": query.operation_name,
                "variables": query.variables,
                "extensions": {
                    "persistedQuery": {
                        "version": 1,
                        "sha256Hash": query.sha256_hash
                    }
                }
            }
            
            # Add query string for non-persisted queries
            if query.query:
                payload["query"] = query.query
            
            # Execute request
            response = self.session.post(
                self.BASE_URL,
                json=payload,
                timeout=timeout
            )
            
            # Parse response
            if response.status_code == 200:
                try:
                    # Handle gzipped responses
                    if response.headers.get('content-encoding') == 'gzip':
                        import gzip
                        content = gzip.decompress(response.content).decode('utf-8')
                        data = json.loads(content)
                    else:
                        data = response.json()
                    
                    # Check for GraphQL errors
                    if "errors" in data:
                        return GraphQLResponse(
                            success=False,
                            errors=data["errors"],
                            status_code=response.status_code,
                            raw_response=response.text
                        )
                    
                    return GraphQLResponse(
                        success=True,
                        data=data.get("data"),
                        status_code=response.status_code
                    )
                    
                except (json.JSONDecodeError, Exception) as e:
                    return GraphQLResponse(
                        success=False,
                        errors=[{"message": f"JSON decode error: {str(e)}"}],
                        status_code=response.status_code,
                        raw_response=response.text
                    )
            else:
                return GraphQLResponse(
                    success=False,
                    errors=[{"message": f"HTTP {response.status_code}: {response.reason}"}],
                    status_code=response.status_code,
                    raw_response=response.text
                )
                
        except requests.exceptions.RequestException as e:
            return GraphQLResponse(
                success=False,
                errors=[{"message": f"Request error: {str(e)}"}]
            )
    
    def get_shop_navigation(self) -> GraphQLResponse:
        """
        Get shop navigation data including category hierarchy.
        
        Returns:
            GraphQL response with navigation data
        """
        query = self.QUERIES["ShopNavigation"]
        return self.execute_query(query)
    
    def get_cart_estimated(self, user_is_logged_in: bool = True) -> GraphQLResponse:
        """
        Get estimated cart information.
        
        Args:
            user_is_logged_in: Whether user is logged in
            
        Returns:
            GraphQL response with cart data
        """
        query = self.QUERIES["cartEstimated"]
        query.variables = {"userIsLoggedIn": user_is_logged_in}
        return self.execute_query(query)
    
    def add_to_cart(self, product_id: str, sku_id: str, quantity: int = 1, 
                   user_is_logged_in: bool = True) -> GraphQLResponse:
        """
        Add item to cart using GraphQL mutation with enhanced error handling.
        
        Args:
            product_id: HEB product ID
            sku_id: Product SKU ID
            quantity: Quantity to add
            user_is_logged_in: Whether user is logged in
            
        Returns:
            GraphQL response with cart operation result
        """
        # Create a copy of the query to avoid modifying the original
        query_variables = {
            "userIsLoggedIn": user_is_logged_in,
            "productId": product_id,
            "skuId": sku_id,
            "quantity": quantity
        }
        
        return self._execute_cart_mutation("cartItemV2", query_variables)
    
    def update_cart_item(self, product_id: str, sku_id: str, quantity: int,
                        user_is_logged_in: bool = True) -> GraphQLResponse:
        """
        Update cart item quantity using GraphQL mutation.
        
        Args:
            product_id: HEB product ID
            sku_id: Product SKU ID
            quantity: New quantity (0 to remove)
            user_is_logged_in: Whether user is logged in
            
        Returns:
            GraphQL response with cart operation result
        """
        query_variables = {
            "userIsLoggedIn": user_is_logged_in,
            "productId": product_id,
            "skuId": sku_id,
            "quantity": quantity
        }
        
        return self._execute_cart_mutation("cartItemV2", query_variables)
    
    def _execute_cart_mutation(self, operation_name: str, variables: Dict[str, Any]) -> GraphQLResponse:
        """
        Execute cart mutation with proper error handling and session management.
        
        Args:
            operation_name: GraphQL operation name
            variables: Operation variables
            
        Returns:
            GraphQL response with enhanced error information
        """
        if operation_name not in self.QUERIES:
            return GraphQLResponse(
                success=False,
                errors=[{"message": f"Unknown operation: {operation_name}"}]
            )
        
        query = self.QUERIES[operation_name]
        
        try:
            # Prepare payload as array for cart operations (matches HEB's expected format)
            payload = [{
                "operationName": query.operation_name,
                "variables": variables,
                "extensions": {
                    "persistedQuery": {
                        "version": 1,
                        "sha256Hash": query.sha256_hash
                    }
                }
            }]
            
            # Set cart-specific headers
            cart_headers = {
                "referer": "https://www.heb.com/cart",
                "dnt": "1",
                "priority": "u=1, i"
            }
            
            # Execute request with timeout and proper headers
            response = self.session.post(
                self.BASE_URL,
                json=payload,
                headers=cart_headers,
                timeout=30
            )
            
            # Handle response
            if response.status_code == 200:
                return self._parse_cart_response(response)
            elif response.status_code == 401:
                return GraphQLResponse(
                    success=False,
                    errors=[{"message": "Authentication expired. Please refresh your session."}],
                    status_code=response.status_code,
                    raw_response=response.text
                )
            elif response.status_code == 429:
                return GraphQLResponse(
                    success=False,
                    errors=[{"message": "Rate limited. Please wait before retrying."}],
                    status_code=response.status_code,
                    raw_response=response.text
                )
            else:
                return GraphQLResponse(
                    success=False,
                    errors=[{"message": f"HTTP {response.status_code}: {response.reason}"}],
                    status_code=response.status_code,
                    raw_response=response.text
                )
                
        except requests.exceptions.Timeout:
            return GraphQLResponse(
                success=False,
                errors=[{"message": "Request timeout. HEB servers may be slow."}]
            )
        except requests.exceptions.ConnectionError:
            return GraphQLResponse(
                success=False,
                errors=[{"message": "Connection error. Check your internet connection."}]
            )
        except requests.exceptions.RequestException as e:
            return GraphQLResponse(
                success=False,
                errors=[{"message": f"Request error: {str(e)}"}]
            )
    
    def _parse_cart_response(self, response) -> GraphQLResponse:
        """
        Parse cart operation response with enhanced error detection.
        
        Args:
            response: HTTP response object
            
        Returns:
            Parsed GraphQL response
        """
        try:
            data = response.json()
            
            # Cart operations return array response
            if isinstance(data, list) and len(data) > 0:
                result = data[0]
                
                # Check for GraphQL errors
                if "errors" in result:
                    # Enhance error messages for common cart issues
                    enhanced_errors = []
                    for error in result["errors"]:
                        enhanced_error = self._enhance_cart_error(error)
                        enhanced_errors.append(enhanced_error)
                    
                    return GraphQLResponse(
                        success=False,
                        errors=enhanced_errors,
                        status_code=response.status_code,
                        raw_response=response.text
                    )
                
                return GraphQLResponse(
                    success=True,
                    data=result.get("data"),
                    status_code=response.status_code
                )
            else:
                # Handle non-array response
                if isinstance(data, dict) and "errors" in data:
                    return GraphQLResponse(
                        success=False,
                        errors=data["errors"],
                        status_code=response.status_code,
                        raw_response=response.text
                    )
                
                return GraphQLResponse(
                    success=True,
                    data=data,
                    status_code=response.status_code
                )
                
        except json.JSONDecodeError as e:
            return GraphQLResponse(
                success=False,
                errors=[{"message": f"Invalid JSON response: {str(e)}"}],
                status_code=response.status_code,
                raw_response=response.text
            )
    
    def _enhance_cart_error(self, error: Dict[str, Any]) -> Dict[str, Any]:
        """
        Enhance cart error messages with user-friendly descriptions.
        
        Args:
            error: Original GraphQL error
            
        Returns:
            Enhanced error with better messaging
        """
        message = error.get("message", "").lower()
        enhanced_error = error.copy()
        
        # Map common error patterns to user-friendly messages
        if "out of stock" in message or "unavailable" in message:
            enhanced_error["user_message"] = "This item is currently out of stock"
            enhanced_error["category"] = "inventory"
        elif "invalid product" in message or "product not found" in message:
            enhanced_error["user_message"] = "Product not found or no longer available"
            enhanced_error["category"] = "product"
        elif "invalid sku" in message or "sku not found" in message:
            enhanced_error["user_message"] = "Selected product variant is not available"
            enhanced_error["category"] = "sku"
        elif "quantity" in message and ("minimum" in message or "maximum" in message):
            enhanced_error["user_message"] = "Invalid quantity for this product"
            enhanced_error["category"] = "quantity"
        elif "authentication" in message or "unauthorized" in message:
            enhanced_error["user_message"] = "Session expired. Please log in again"
            enhanced_error["category"] = "authentication"
        elif "rate limit" in message or "too many requests" in message:
            enhanced_error["user_message"] = "Too many requests. Please wait a moment"
            enhanced_error["category"] = "rate_limit"
        else:
            enhanced_error["user_message"] = "Unable to add item to cart"
            enhanced_error["category"] = "unknown"
        
        return enhanced_error
    
    def execute_custom_query(self, operation_name: str, variables: Dict[str, Any], 
                           sha256_hash: str, query_string: Optional[str] = None) -> GraphQLResponse:
        """
        Execute a custom GraphQL query.
        
        Args:
            operation_name: GraphQL operation name
            variables: Query variables
            sha256_hash: Persisted query hash
            query_string: Optional query string for non-persisted queries
            
        Returns:
            GraphQL response
        """
        custom_query = GraphQLQuery(
            operation_name=operation_name,
            variables=variables,
            sha256_hash=sha256_hash,
            query=query_string
        )
        
        return self.execute_query(custom_query)


class HEBProductDiscovery:
    """
    Product discovery service using HEB's GraphQL API.
    
    Provides methods for discovering products through category navigation
    and search operations.
    """
    
    def __init__(self, graphql_client: HEBGraphQLClient):
        """
        Initialize product discovery service.
        
        Args:
            graphql_client: Configured GraphQL client
        """
        self.client = graphql_client
        self._category_cache: Dict[str, Any] = {}
    
    def discover_categories(self) -> Dict[str, Any]:
        """
        Discover available product categories using ShopNavigation.
        
        Returns:
            Dictionary containing category hierarchy
        """
        if self._category_cache:
            return self._category_cache
        
        response = self.client.get_shop_navigation()
        
        if response.success and response.data:
            self._category_cache = response.data
            return response.data
        else:
            return {
                "error": "Failed to discover categories",
                "details": response.errors if response.errors else "Unknown error"
            }
    
    def find_category_by_name(self, category_name: str) -> Optional[Dict[str, Any]]:
        """
        Find category information by name.
        
        Args:
            category_name: Category name to search for
            
        Returns:
            Category information if found
        """
        categories = self.discover_categories()
        
        if "error" in categories:
            return None
        
        # This would need to be implemented based on the actual structure
        # of the ShopNavigation response
        # For now, return a placeholder
        return {
            "name": category_name,
            "id": "unknown",
            "url": f"/category/shop/{category_name.lower().replace(' ', '-')}"
        }
    
    def discover_products_by_category(self, category_id: str) -> ProductDiscoveryResult:
        """
        Discover products within a specific category.
        
        Args:
            category_id: HEB category ID
            
        Returns:
            Product discovery result
        """
        # This would require additional GraphQL queries specific to category browsing
        # For now, return a placeholder implementation
        return ProductDiscoveryResult(
            products=[],
            source="graphql",
            confidence=0.0,
            search_query=f"category:{category_id}",
            timestamp=datetime.now()
        )


def create_authenticated_client(cookies_string: str, device_id: Optional[str] = None) -> HEBGraphQLClient:
    """
    Create authenticated GraphQL client from cookie string.
    
    Args:
        cookies_string: Cookie string from browser
        device_id: Amplitude device ID (extracted from cookies if not provided)
        
    Returns:
        Configured GraphQL client
    """
    # Parse cookies string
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
        cookies=cookies
    )
    
    client = HEBGraphQLClient(auth_context)
    return client


def create_unauthenticated_client() -> HEBGraphQLClient:
    """
    Create unauthenticated GraphQL client for basic operations.
    
    Returns:
        GraphQL client without authentication
    """
    return HEBGraphQLClient()