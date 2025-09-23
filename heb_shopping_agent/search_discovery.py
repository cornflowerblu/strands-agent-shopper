"""
Search-based product discovery for HEB.com.

This module implements URL-based search functionality that:
- Constructs search URLs with query parameters
- Parses HTML responses to extract embedded JSON product arrays
- Handles pagination and result filtering
- Provides fallback when GraphQL API is unavailable
"""

import os
import re
import json
import requests
from typing import List, Dict, Any, Optional, Tuple
from urllib.parse import quote_plus, urljoin
from bs4 import BeautifulSoup
from datetime import datetime

from .models import HEBProduct, ProductDiscoveryResult, AuthContext


class HEBSearchDiscovery:
    """
    Search-based product discovery using HEB's search URLs and HTML parsing.
    
    This class provides methods for discovering products through HEB's search
    interface when GraphQL API access is limited or unavailable.
    """
    
    BASE_URL = "https://www.heb.com"
    SEARCH_ENDPOINT = "/search"
    
    def __init__(self, auth_context: Optional[AuthContext] = None):
        """
        Initialize search discovery client.
        
        Args:
            auth_context: Optional authentication context for authenticated searches
        """
        self.auth_context = auth_context
        self.session = requests.Session()
        self._setup_session_headers()
        
        # Set cookies if auth context provided
        if auth_context and auth_context.cookies:
            for name, value in auth_context.cookies.items():
                self.session.cookies.set(name, value)
    
    def _setup_session_headers(self) -> None:
        """Setup session headers for search requests."""
        headers = {
            "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
            "accept-language": "en-US,en;q=0.9",
            "priority": "u=0, i",
            "sec-ch-ua": '"Chromium";v="140", "Not=A?Brand";v="24", "Google Chrome";v="140"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"macOS"',
            "sec-fetch-dest": "document",
            "sec-fetch-mode": "navigate",
            "sec-fetch-site": "same-origin",
            "sec-fetch-user": "?1",
            "upgrade-insecure-requests": "1",
            "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36"
        }
        
        # Add authentication-specific headers if available
        if self.auth_context:
            headers.update(self.auth_context.headers)
        
        self.session.headers.update(headers)
    
    def construct_search_url(self, query: str, page: int = 1, 
                           filters: Optional[Dict[str, str]] = None) -> str:
        """
        Construct search URL with query parameters.
        
        Args:
            query: Search query string
            page: Page number for pagination (default: 1)
            filters: Optional filters (category, brand, etc.)
            
        Returns:
            Complete search URL
        """
        # URL encode the query
        encoded_query = quote_plus(query.strip())
        
        # Build base search URL
        search_url = f"{self.BASE_URL}{self.SEARCH_ENDPOINT}?q={encoded_query}"
        
        # Add pagination if not first page
        if page > 1:
            search_url += f"&page={page}"
        
        # Add filters if provided
        if filters:
            for key, value in filters.items():
                encoded_value = quote_plus(str(value))
                search_url += f"&{key}={encoded_value}"
        
        return search_url
    
    def _check_robots_compliance(self) -> bool:
        """
        Check if we should respect robots.txt restrictions.
        
        Returns:
            True if we can proceed with search, False if blocked by robots.txt
        """
        # For now, allow search but warn about robots.txt
        # In production, this should check user consent or use alternative methods
        
        # Check if we have authentication (real user session)
        if self.auth_context and self.auth_context.cookies:
            # If we have real user cookies, we're acting on behalf of a real user
            return True
        
        # For unauthenticated requests, we should be more careful
        # but for development/testing, allow with warning
        if os.getenv('HEB_IGNORE_ROBOTS', '').lower() in ('true', '1', 'yes'):
            return True
        
        # Default: respect robots.txt
        return False
    
    def extract_products_from_html(self, html_content: str) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """
        Extract product JSON arrays from HTML search results.
        
        Args:
            html_content: Raw HTML content from search response
            
        Returns:
            Tuple of (products_list, metadata) where:
            - products_list: List of product dictionaries
            - metadata: Search metadata (total results, pagination info, etc.)
        """
        products = []
        metadata = {
            "total_results": 0,
            "current_page": 1,
            "has_next_page": False,
            "extraction_method": "unknown"
        }
        
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Method 1: Look for Next.js __NEXT_DATA__ (HEB.com uses this)
            next_data_script = soup.find('script', id='__NEXT_DATA__')
            if next_data_script and next_data_script.string:
                try:
                    next_data = json.loads(next_data_script.string)
                    
                    # Navigate through Next.js data structure to find products
                    # HEB stores products in props.pageProps.layout.visualComponents[].items[]
                    page_props = next_data.get('props', {}).get('pageProps', {})
                    
                    # Look for products in the layout structure
                    layout = page_props.get('layout', {})
                    visual_components = layout.get('visualComponents', [])
                    
                    for component in visual_components:
                        component_items = component.get('items', [])
                        if isinstance(component_items, list) and component_items:
                            # Filter for actual products (have __typename: "Product")
                            product_items = [
                                item for item in component_items 
                                if isinstance(item, dict) and item.get('__typename') == 'Product'
                            ]
                            
                            if product_items:
                                products.extend(product_items)
                                metadata['extraction_method'] = 'nextjs_layout'
                                metadata['total_results'] = len(product_items)
                                
                                # Look for pagination info in the component
                                if 'pagination' in component:
                                    pagination = component['pagination']
                                    metadata['current_page'] = pagination.get('currentPage', 1)
                                    metadata['has_next_page'] = pagination.get('hasNextPage', False)
                                    metadata['total_results'] = pagination.get('totalResults', len(product_items))
                                
                                break
                    
                    # Fallback: try old locations for backward compatibility
                    if not products:
                        product_locations = [
                            page_props.get('initialData', {}).get('items', []),
                            page_props.get('searchResults', {}).get('items', []),
                            page_props.get('products', []),
                            page_props.get('items', [])
                        ]
                        
                        for location in product_locations:
                            if isinstance(location, list) and location:
                                products.extend(location)
                                metadata['extraction_method'] = 'nextjs_fallback'
                                metadata['total_results'] = len(location)
                                break
                    
                    if products:
                        # Found products in Next.js data, skip other methods
                        pass
                    
                except (json.JSONDecodeError, KeyError, AttributeError) as e:
                    print(f"Error parsing __NEXT_DATA__: {e}")
            
            # Method 2: Look for embedded JSON in script tags (fallback)
            if not products:
                script_tags = soup.find_all('script', type='application/json')
                for script in script_tags:
                    try:
                        script_content = script.string
                        if script_content and 'items' in script_content:
                            data = json.loads(script_content)
                            if isinstance(data, dict) and 'items' in data:
                                products.extend(data['items'])
                                metadata['extraction_method'] = 'script_json'
                                metadata['total_results'] = len(data['items'])
                                break
                    except (json.JSONDecodeError, KeyError):
                        continue
            
            # Method 3: Look for inline JavaScript with product data
            if not products:
                script_tags = soup.find_all('script')
                for script in script_tags:
                    if script.string:
                        # Look for patterns like window.__INITIAL_STATE__ or similar
                        content = script.string
                        
                        # Pattern for items array in JavaScript
                        items_pattern = r'"items"\s*:\s*(\[.*?\])'
                        match = re.search(items_pattern, content, re.DOTALL)
                        
                        if match:
                            try:
                                items_json = match.group(1)
                                items_data = json.loads(items_json)
                                if isinstance(items_data, list):
                                    products.extend(items_data)
                                    metadata['extraction_method'] = 'script_regex'
                                    metadata['total_results'] = len(items_data)
                                    break
                            except json.JSONDecodeError:
                                continue
            
            # Method 4: Look for structured data in HTML attributes
            if not products:
                # Look for product containers with data attributes
                product_containers = soup.find_all(attrs={"data-product-id": True})
                for container in product_containers:
                    try:
                        # Extract product data from data attributes
                        product_data = {
                            "id": container.get("data-product-id"),
                            "displayName": container.get("data-product-name", ""),
                            "price": container.get("data-product-price"),
                            "productPageURL": container.find('a', href=True)['href'] if container.find('a', href=True) else None
                        }
                        
                        # Only add if we have essential data
                        if product_data["id"] and product_data["displayName"]:
                            products.append(product_data)
                    except (AttributeError, KeyError):
                        continue
                
                if products:
                    metadata['extraction_method'] = 'html_attributes'
                    metadata['total_results'] = len(products)
            
            # Method 5: Parse product links and names from HTML structure
            if not products:
                # Look for product links with specific patterns
                product_links = soup.find_all('a', href=re.compile(r'/product-detail/'))
                
                for link in product_links:
                    try:
                        href = link.get('href', '')
                        
                        # Extract product ID from URL
                        id_match = re.search(r'/product-detail/[^/]+/(\d+)', href)
                        product_id = id_match.group(1) if id_match else None
                        
                        # Get product name from link text or aria-label
                        name = (link.get('aria-label', '') or 
                               link.get_text(strip=True) or 
                               link.find('img', alt=True)['alt'] if link.find('img', alt=True) else '')
                        
                        # Clean up name (remove price info, etc.)
                        name = re.sub(r',\s*\$[\d.]+.*$', '', name).strip()
                        
                        if product_id and name:
                            product_data = {
                                "id": product_id,
                                "displayName": name,
                                "productPageURL": href if href.startswith('/') else f"/{href.lstrip('/')}"
                            }
                            
                            # Look for image URL
                            img = link.find('img', src=True)
                            if img:
                                product_data["productImageUrls"] = [{"url": img['src'], "size": "SMALL"}]
                            
                            products.append(product_data)
                    
                    except (AttributeError, KeyError):
                        continue
                
                if products:
                    metadata['extraction_method'] = 'html_links'
                    metadata['total_results'] = len(products)
            
            # Extract pagination info
            pagination = soup.find('nav', attrs={'aria-label': re.compile(r'pagination', re.I)})
            if pagination:
                # Look for next page link
                next_link = pagination.find('a', attrs={'aria-label': re.compile(r'next', re.I)})
                metadata['has_next_page'] = next_link is not None
                
                # Try to extract current page number
                current_page_elem = pagination.find(attrs={'aria-current': 'page'})
                if current_page_elem:
                    try:
                        metadata['current_page'] = int(current_page_elem.get_text(strip=True))
                    except (ValueError, AttributeError):
                        pass
            
        except Exception as e:
            print(f"Error extracting products from HTML: {e}")
        
        return products, metadata
    
    def search_products(self, query: str, max_pages: int = 3, 
                       filters: Optional[Dict[str, str]] = None) -> ProductDiscoveryResult:
        """
        Search for products using URL-based search with HTML parsing.
        
        NOTE: HEB's robots.txt blocks automated access to /search endpoint.
        This method should be used with caution and proper rate limiting.
        Consider using GraphQL API or browser extension instead.
        
        Args:
            query: Search query string
            max_pages: Maximum number of pages to search (default: 3)
            filters: Optional search filters
            
        Returns:
            ProductDiscoveryResult with discovered products
        """
        all_products = []
        search_attempts = []
        confidence = 0.0
        
        # Check robots.txt compliance
        if not self._check_robots_compliance():
            return ProductDiscoveryResult(
                products=[],
                confidence=0.0,
                source="robots_blocked",
                search_query=query,
                timestamp=datetime.now(),
                metadata={
                    "error": "HEB robots.txt blocks automated search access",
                    "robots_url": "https://www.heb.com/robots.txt",
                    "suggestion": "Use GraphQL API or browser extension instead"
                }
            )
        
        try:
            for page in range(1, max_pages + 1):
                search_url = self.construct_search_url(query, page, filters)
                search_attempts.append(f"Page {page}: {search_url}")
                
                try:
                    response = self.session.get(search_url, timeout=30)
                    response.raise_for_status()
                    
                    # Extract products from HTML
                    products_data, metadata = self.extract_products_from_html(response.text)
                    
                    if not products_data:
                        # No products found on this page, stop searching
                        break
                    
                    # Convert raw product data to HEBProduct models
                    page_products = []
                    for product_data in products_data:
                        try:
                            # Ensure required fields are present
                            if not product_data.get('id') or not product_data.get('displayName'):
                                continue
                            
                            # Fill in missing fields with defaults
                            normalized_product = self._normalize_product_data(product_data)
                            
                            # Create HEBProduct instance
                            heb_product = HEBProduct(**normalized_product)
                            page_products.append(heb_product)
                            
                        except Exception as e:
                            print(f"Error creating HEBProduct from data: {e}")
                            continue
                    
                    all_products.extend(page_products)
                    
                    # Calculate confidence based on extraction method and results
                    if metadata['extraction_method'] == 'script_json':
                        confidence = 0.9
                    elif metadata['extraction_method'] == 'script_regex':
                        confidence = 0.8
                    elif metadata['extraction_method'] == 'html_attributes':
                        confidence = 0.7
                    elif metadata['extraction_method'] == 'html_links':
                        confidence = 0.6
                    
                    # Stop if no next page
                    if not metadata.get('has_next_page', False):
                        break
                        
                except requests.exceptions.RequestException as e:
                    search_attempts.append(f"Page {page} failed: {str(e)}")
                    continue
        
        except Exception as e:
            search_attempts.append(f"Search failed: {str(e)}")
        
        # Adjust confidence based on number of results
        if all_products:
            result_factor = min(len(all_products) / 10, 1.0)  # More results = higher confidence
            confidence *= (0.5 + 0.5 * result_factor)
        else:
            confidence = 0.0
        
        return ProductDiscoveryResult(
            products=all_products,
            source="search",
            confidence=confidence,
            search_query=query,
            timestamp=datetime.now()
        )
    
    def _normalize_product_data(self, product_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalize raw product data to match HEBProduct schema.
        
        Args:
            product_data: Raw product data from HTML extraction
            
        Returns:
            Normalized product data dictionary with snake_case field names
        """
        normalized = {
            "id": str(product_data.get("id", "")),
            "store_id": product_data.get("storeId", 477),  # Map camelCase to snake_case
            "display_name": product_data.get("displayName", ""),
            "decoded_display_name": product_data.get("decodedDisplayName"),
            "full_display_name": product_data.get("fullDisplayName"),
            "full_category_hierarchy": product_data.get("fullCategoryHierarchy"),
            "minimum_order_quantity": product_data.get("minimumOrderQuantity", 1),
            "maximum_order_quantity": product_data.get("maximumOrderQuantity", 20),
            "best_available": product_data.get("bestAvailable", False),
            "on_ad": product_data.get("onAd", False),
            "is_new": product_data.get("isNew", False),
            "priced_by_weight": product_data.get("pricedByWeight", False),
            "show_coupon_flag": product_data.get("showCouponFlag", False),
            "in_assortment": product_data.get("inAssortment", True),
            "product_page_url": product_data.get("productPageURL"),
            "product_image_urls": product_data.get("productImageUrls", []),
            "skus": product_data.get("SKUs", product_data.get("skus", [])),
            "carousel_image_urls": product_data.get("carouselImageUrls", [])
        }
        
        # Handle nested objects with snake_case field names
        if "brand" in product_data:
            normalized["brand"] = product_data["brand"]
        
        if "productCategory" in product_data:
            normalized["product_category"] = product_data["productCategory"]
        
        if "inventory" in product_data:
            normalized["inventory"] = product_data["inventory"]
        
        if "productLocation" in product_data:
            normalized["product_location"] = product_data["productLocation"]
        
        if "availability" in product_data:
            normalized["availability"] = product_data["availability"]
        
        if "analyticsProductProperties" in product_data:
            normalized["analytics_product_properties"] = product_data["analyticsProductProperties"]
        
        return normalized
    
    def _convert_to_simple_product(self, product_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Convert raw HEB product data to SimpleProduct format for agent use.
        
        Args:
            product_data: Raw product data from HEB search results
            
        Returns:
            Dictionary with SimpleProduct fields
        """
        # Extract basic info
        simple_product = {
            "id": str(product_data.get("id", "")),
            "name": product_data.get("displayName", ""),
            "category": product_data.get("fullCategoryHierarchy", ""),
            "product_url": product_data.get("productPageURL", "")
        }
        
        # Extract brand
        brand_info = product_data.get("brand", {})
        if isinstance(brand_info, dict):
            simple_product["brand"] = brand_info.get("name", "")
        
        # Extract inventory status
        inventory_info = product_data.get("inventory", {})
        if isinstance(inventory_info, dict):
            simple_product["in_stock"] = inventory_info.get("inventoryState") == "IN_STOCK"
        
        # Extract image URL (prefer SMALL size for performance)
        image_urls = product_data.get("productImageUrls", [])
        if image_urls:
            # Look for SMALL size first, fallback to first available
            small_image = next((img for img in image_urls if img.get("size") == "SMALL"), None)
            if small_image:
                simple_product["image_url"] = small_image.get("url")
            elif image_urls:
                simple_product["image_url"] = image_urls[0].get("url")
        
        # Extract pricing and SKU info
        skus = product_data.get("SKUs", product_data.get("skus", []))
        if skus and isinstance(skus, list):
            first_sku = skus[0]
            simple_product["sku_id"] = first_sku.get("id")
            
            # Get customer friendly size
            simple_product["size"] = first_sku.get("customerFriendlySize", "")
            
            # Extract price (prefer CURBSIDE context, fallback to ONLINE)
            context_prices = first_sku.get("contextPrices", [])
            if context_prices:
                # Look for CURBSIDE price first
                curbside_price = next((cp for cp in context_prices if cp.get("context") == "CURBSIDE"), None)
                online_price = next((cp for cp in context_prices if cp.get("context") == "ONLINE"), None)
                
                price_info = curbside_price or online_price or context_prices[0]
                
                # Get sale price if on sale, otherwise list price
                if price_info.get("isOnSale"):
                    simple_product["price"] = price_info.get("salePrice", {}).get("amount")
                else:
                    simple_product["price"] = price_info.get("listPrice", {}).get("amount")
        
        return simple_product
    
    def search_with_category_filter(self, query: str, category: str) -> ProductDiscoveryResult:
        """
        Search for products with category filtering.
        
        Args:
            query: Search query string
            category: Category filter
            
        Returns:
            ProductDiscoveryResult with category-filtered products
        """
        filters = {"category": category}
        return self.search_products(query, filters=filters)
    
    def get_product_suggestions(self, partial_query: str) -> List[str]:
        """
        Get product search suggestions for partial queries.
        
        Args:
            partial_query: Partial search query
            
        Returns:
            List of suggested search terms
        """
        # This would typically call a suggestions API endpoint
        # For now, return a basic implementation
        suggestions = []
        
        try:
            # Try a search with the partial query to get related terms
            result = self.search_products(partial_query, max_pages=1)
            
            # Extract unique product names as suggestions
            seen_names = set()
            for product in result.products[:10]:  # Limit to top 10
                name = product.display_name.lower()
                words = name.split()
                
                # Add relevant words as suggestions
                for word in words:
                    if (len(word) > 3 and 
                        word not in seen_names and 
                        partial_query.lower() in word.lower()):
                        suggestions.append(word.title())
                        seen_names.add(word)
                        
                        if len(suggestions) >= 5:
                            break
                
                if len(suggestions) >= 5:
                    break
        
        except Exception as e:
            print(f"Error getting suggestions: {e}")
        
        return suggestions


def create_search_discovery(auth_context: Optional[AuthContext] = None) -> HEBSearchDiscovery:
    """
    Create HEB search discovery client.
    
    Args:
        auth_context: Optional authentication context
        
    Returns:
        Configured HEBSearchDiscovery instance
    """
    return HEBSearchDiscovery(auth_context)


def create_authenticated_search_discovery(cookies_string: str, 
                                        device_id: Optional[str] = None) -> HEBSearchDiscovery:
    """
    Create authenticated HEB search discovery client from cookie string.
    
    Args:
        cookies_string: Cookie string from browser
        device_id: Amplitude device ID (extracted from cookies if not provided)
        
    Returns:
        Configured HEBSearchDiscovery instance with authentication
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
    
    return HEBSearchDiscovery(auth_context=auth_context)


# Add the search_products_simple method to the HEBSearchDiscovery class
def _add_simple_search_method():
    """Add the simple search method to HEBSearchDiscovery class."""
    
    def search_products_simple(self, query: str, max_pages: int = 3, 
                              filters: Optional[Dict[str, str]] = None):
        """
        Search for products and return simplified results for agent use.
        
        Args:
            query: Search query string
            max_pages: Maximum number of pages to search (default: 3)
            filters: Optional search filters
            
        Returns:
            SimpleProductDiscoveryResult with simplified product data
        """
        from .models import SimpleProductDiscoveryResult, SimpleProduct
        
        all_products = []
        search_attempts = []
        confidence = 0.0
        source = "html"  # Default to 'html' since we're doing HTML parsing
        metadata = {}
        
        # Check robots.txt compliance
        if not self._check_robots_compliance():
            return SimpleProductDiscoveryResult(
                products=[],
                confidence=0.0,
                source="robots_blocked",
                search_query=query,
                timestamp=datetime.now(),
                metadata={
                    "error": "HEB robots.txt blocks automated search access",
                    "robots_url": "https://www.heb.com/robots.txt",
                    "suggestion": "Use GraphQL API or browser extension instead"
                }
            )
        
        try:
            for page in range(1, max_pages + 1):
                search_url = self.construct_search_url(query, page, filters)
                search_attempts.append(f"Page {page}: {search_url}")
                
                try:
                    # For development: use test data if available
                    if os.getenv('USE_TEST_SEARCH_DATA') == 'true':
                        print("DEBUG: Using test search data from examples/search-props.json")
                        try:
                            import json
                            with open('examples/search-props.json', 'r') as f:
                                search_props = json.load(f)
                            
                            # Simulate HTML with test data
                            test_html = f'<script id="__NEXT_DATA__" type="application/json">{json.dumps(search_props)}</script>'
                            products_data, page_metadata = self.extract_products_from_html(test_html)
                            
                        except Exception as e:
                            print(f"DEBUG: Failed to load test data: {e}")
                            # Fall back to real HTTP request
                            response = self.session.get(search_url, timeout=30)
                            response.raise_for_status()
                            products_data, page_metadata = self.extract_products_from_html(response.text)
                    else:
                        # Real HTTP request
                        response = self.session.get(search_url, timeout=30)
                        response.raise_for_status()
                        products_data, page_metadata = self.extract_products_from_html(response.text)
                    metadata.update(page_metadata)
                    
                    # Map extraction method to valid source values
                    extraction_method = page_metadata.get('extraction_method', 'html')
                    if extraction_method in ['nextjs_layout', 'nextjs_data', 'nextjs_fallback']:
                        source = 'html'  # Next.js extraction is still HTML-based
                    elif extraction_method in ['script_json', 'script_regex']:
                        source = 'html'  # Script extraction is HTML-based
                    else:
                        source = 'html'  # Default to html for any other method
                    
                    if not products_data:
                        break
                    
                    # Convert to SimpleProduct format
                    for product_data in products_data:
                        try:
                            simple_product_data = self._convert_to_simple_product(product_data)
                            simple_product = SimpleProduct(**simple_product_data)
                            all_products.append(simple_product)
                        except Exception as e:
                            print(f"Error creating SimpleProduct: {e}")
                            continue
                    
                    # Calculate confidence based on results
                    if all_products:
                        confidence = min(0.9, len(all_products) / 10.0)
                    
                    # Stop if we have enough products
                    if len(all_products) >= 20:
                        break
                        
                except Exception as e:
                    print(f"Error fetching page {page}: {e}")
                    continue
            
            metadata['search_attempts'] = search_attempts
            metadata['pages_searched'] = min(page, max_pages)
            
        except Exception as e:
            print(f"Search failed: {e}")
            source = "error"
        
        return SimpleProductDiscoveryResult(
            products=all_products,
            confidence=confidence,
            source=source,
            search_query=query,
            timestamp=datetime.now(),
            metadata=metadata
        )
    
    # Add the method to the class
    HEBSearchDiscovery.search_products_simple = search_products_simple

# Call the function to add the method
_add_simple_search_method()


# Utility functions for creating search discovery instances
def create_search_discovery() -> HEBSearchDiscovery:
    """Create an unauthenticated search discovery instance."""
    return HEBSearchDiscovery()


def create_authenticated_search_discovery(cookies_string: str, device_id: str) -> HEBSearchDiscovery:
    """Create an authenticated search discovery instance."""
    from .models import AuthContext
    
    # Parse cookies string
    cookies = {}
    for cookie in cookies_string.split(';'):
        if '=' in cookie:
            key, value = cookie.strip().split('=', 1)
            cookies[key] = value
    
    # Create auth context
    auth_context = AuthContext(
        device_id=device_id,
        cookies=cookies,
        headers={
            "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "accept-language": "en-US,en;q=0.9",
            "amplitude-device-id": device_id,
            "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
        }
    )
    
    return HEBSearchDiscovery(auth_context=auth_context)