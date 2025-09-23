# HEB Robots.txt Issue & Solutions

## 🚫 The Problem
HEB's robots.txt blocks automated access to `/search`:
```
Disallow: /search
```

This affects our `search_products_by_query` tool when making direct HTTP requests.

## ✅ Solutions (in order of preference)

### 1. **Browser Extension Approach** (RECOMMENDED)
- Use the browser extension to perform searches
- Extension runs in real browser context (not blocked by robots.txt)
- Extension can extract `__NEXT_DATA__` and send to Python agent
- Most reliable and undetectable

### 2. **GraphQL API Primary** (CURRENT FALLBACK)
- Use HEB's GraphQL API as primary method
- Only fall back to search when GraphQL fails
- GraphQL endpoint not blocked by robots.txt

### 3. **Respectful Automation**
- Add delays between requests (2-3 seconds)
- Use session cookies from real browser
- Rotate user agents
- Respect rate limits

### 4. **Alternative Endpoints**
- Use category pages instead of search
- Use product detail pages for discovery
- Use autocomplete/suggestions endpoints

## 🔧 Implementation Strategy

### Phase 1: Browser Extension Integration
```python
# In agent.py - modify search_products_by_query
@tool
def search_products_by_query(self, query: str, max_pages: int = 3) -> Dict[str, Any]:
    """Search using browser extension if available, fallback to GraphQL."""
    
    # Try browser extension first
    if self.extension_bridge:
        return self.extension_bridge.search_products(query, max_pages)
    
    # Fallback to GraphQL
    if self.product_discovery:
        return self.product_discovery.search_products(query)
    
    # Last resort: direct HTTP (with robots.txt warning)
    return self._direct_search_with_warning(query, max_pages)
```

### Phase 2: Respectful Direct Access
```python
def _direct_search_with_warning(self, query: str, max_pages: int) -> Dict[str, Any]:
    """Direct search with robots.txt compliance warning."""
    
    # Check if we should respect robots.txt
    if not self._user_approved_robots_override():
        return {
            "error": "HEB robots.txt blocks automated search access",
            "suggestion": "Use browser extension or GraphQL API instead",
            "robots_url": "https://www.heb.com/robots.txt"
        }
    
    # Proceed with respectful automation
    return self._respectful_search(query, max_pages)
```

## 🎯 Immediate Action Items

1. **Update search_discovery.py** to handle robots.txt gracefully
2. **Prioritize GraphQL API** for product discovery
3. **Implement browser extension bridge** for search functionality
4. **Add user consent** for robots.txt override
5. **Add rate limiting** and respectful delays

## 📋 Current Status

- ✅ GraphQL API working (not blocked)
- ✅ Browser user agent headers
- ✅ Session cookie support
- ❌ Direct search blocked by robots.txt
- ❌ No browser extension bridge yet
- ❌ No rate limiting implemented

## 🚀 Next Steps

1. Implement browser extension search bridge
2. Add robots.txt compliance checking
3. Enhance GraphQL discovery as primary method
4. Add user consent mechanism for direct access