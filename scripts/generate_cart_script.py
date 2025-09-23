#!/usr/bin/env python3
"""
Generate JavaScript cart script from product searches.

This tool:
1. Searches for products using our existing search tools
2. Extracts product IDs, SKU IDs, and other cart parameters
3. Generates a JavaScript file you can run in browser console
4. Actually adds items to your HEB cart!
"""

import os
import sys
import json
from datetime import datetime
from typing import List, Dict, Any, Optional

sys.path.insert(0, '.')

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from heb_shopping_agent.search_discovery import create_search_discovery
from heb_shopping_agent.models import HEBProduct, ProductSKU


class CartScriptGenerator:
    """Generates JavaScript cart scripts from product searches."""
    
    def __init__(self):
        """Initialize the generator."""
        self.search_client = create_search_discovery()
        self.found_products: List[Dict[str, Any]] = []
    
    def search_and_add_product(self, query: str, quantity: int = 1, 
                              max_results: int = 3) -> List[Dict[str, Any]]:
        """
        Search for a product and prepare it for cart addition.
        
        Args:
            query: Search query (e.g., "bananas", "organic milk")
            quantity: Quantity to add to cart
            max_results: Maximum number of product options to find
            
        Returns:
            List of product options with cart parameters
        """
        print(f"🔍 Searching for '{query}'...")
        
        try:
            # Search for products
            result = self.search_client.search_products(query, max_pages=2)
            
            if not result.products:
                print(f"❌ No products found for '{query}'")
                return []
            
            print(f"✅ Found {len(result.products)} products")
            
            # Process top results
            product_options = []
            for i, product in enumerate(result.products[:max_results]):
                option = self._extract_cart_params(product, query, quantity)
                if option:
                    product_options.append(option)
                    print(f"   {i+1}. {option['name']} - ${option['price']:.2f}")
            
            self.found_products.extend(product_options)
            return product_options
            
        except Exception as e:
            print(f"❌ Search failed for '{query}': {str(e)}")
            return []
    
    def _extract_cart_params(self, product: HEBProduct, query: str, 
                           quantity: int) -> Optional[Dict[str, Any]]:
        """Extract cart parameters from a product."""
        try:
            # Get the best SKU for cart operations
            best_sku = self._get_best_sku(product)
            if not best_sku:
                return None
            
            # Get price information
            price_info = self._get_price_info(best_sku)
            
            # Check availability
            is_available = self._check_availability(product, best_sku)
            
            return {
                'query': query,
                'name': product.display_name,
                'full_name': product.full_display_name or product.display_name,
                'product_id': product.id,
                'sku_id': best_sku.id,
                'quantity': quantity,
                'size': best_sku.customer_friendly_size,
                'price': price_info['amount'],
                'price_formatted': price_info['formatted'],
                'is_on_sale': price_info['on_sale'],
                'available': is_available,
                'brand': product.brand.name if product.brand else 'Unknown',
                'category': product.full_category_hierarchy or 'Unknown',
                'product_url': product.product_page_url
            }
            
        except Exception as e:
            print(f"⚠️ Error extracting params for {product.display_name}: {str(e)}")
            return None
    
    def _get_best_sku(self, product: HEBProduct) -> Optional[ProductSKU]:
        """Get the best SKU for cart operations."""
        if not product.skus:
            return None
        
        # Prefer SKUs with CURBSIDE pricing
        for sku in product.skus:
            if sku.context_prices:
                for price in sku.context_prices:
                    if price.context == "CURBSIDE":
                        return sku
        
        # Fallback to first SKU with pricing
        for sku in product.skus:
            if sku.context_prices:
                return sku
        
        # Last resort - first SKU
        return product.skus[0]
    
    def _get_price_info(self, sku: ProductSKU) -> Dict[str, Any]:
        """Get price information from SKU."""
        if not sku.context_prices:
            return {
                'amount': 0.0,
                'formatted': 'Price unavailable',
                'on_sale': False
            }
        
        # Use first available price context
        price_context = sku.context_prices[0]
        
        if price_context.is_on_sale:
            amount = price_context.sale_price.amount
            formatted = price_context.sale_price.formatted_amount
        else:
            amount = price_context.list_price.amount
            formatted = price_context.list_price.formatted_amount
        
        return {
            'amount': amount,
            'formatted': formatted,
            'on_sale': price_context.is_on_sale
        }
    
    def _check_availability(self, product: HEBProduct, sku: ProductSKU) -> bool:
        """Check if product/SKU is available."""
        # Check product inventory
        if product.inventory and product.inventory.inventory_state != "IN_STOCK":
            return False
        
        # Check SKU availability
        if sku.product_availability and "OUT_OF_STOCK" in sku.product_availability:
            return False
        
        return True
    
    def generate_cart_script(self, filename: str = "add_to_cart.js") -> str:
        """
        Generate JavaScript file for adding products to cart.
        
        Args:
            filename: Output filename
            
        Returns:
            Path to generated file
        """
        if not self.found_products:
            print("❌ No products found. Search for products first.")
            return ""
        
        # Filter available products
        available_products = [p for p in self.found_products if p['available']]
        unavailable_products = [p for p in self.found_products if not p['available']]
        
        print(f"📝 Generating script with {len(available_products)} available products...")
        
        if unavailable_products:
            print(f"⚠️ Skipping {len(unavailable_products)} unavailable products")
        
        # Generate JavaScript content
        js_content = self._generate_js_content(available_products, unavailable_products)
        
        # Write to file
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(js_content)
        
        print(f"✅ Generated {filename}")
        print(f"📋 Instructions:")
        print(f"   1. Go to https://www.heb.com (make sure you're logged in)")
        print(f"   2. Open Developer Tools (F12) → Console")
        print(f"   3. Copy and paste the contents of {filename}")
        print(f"   4. Press Enter to run")
        
        return filename
    
    def _generate_js_content(self, available_products: List[Dict[str, Any]], 
                           unavailable_products: List[Dict[str, Any]]) -> str:
        """Generate the JavaScript content."""
        
        # Create products array
        products_js = json.dumps(available_products, indent=2)
        unavailable_js = json.dumps(unavailable_products, indent=2)
        
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        js_content = f'''// HEB Cart Script - Generated on {timestamp}
// This script adds products to your HEB cart
// Run this in the browser console on heb.com

console.log('🛒 HEB Cart Script - Generated Products');
console.log('=====================================');

// Available products to add
const productsToAdd = {products_js};

// Unavailable products (for reference)
const unavailableProducts = {unavailable_js};

// GraphQL helper function
async function addToHEBCart(productId, skuId, quantity, productName) {{
    const payload = [{{
        operationName: "cartItemV2",
        variables: {{
            userIsLoggedIn: true,
            productId: productId,
            skuId: skuId,
            quantity: quantity
        }},
        extensions: {{
            persistedQuery: {{
                version: 1,
                sha256Hash: "04d3d47d318eb4ea06de18b3cbc0583b6ef2ffa06ff906dfde33a8cf6bc8ad7b"
            }}
        }}
    }}];

    try {{
        const response = await fetch('/graphql', {{
            method: 'POST',
            headers: {{
                'accept': '*/*',
                'accept-language': 'en-US,en;q=0.9',
                'apollographql-client-name': 'WebPlatform-Solar (Production)',
                'apollographql-client-version': '3fcd8471541656bcf4c8a7ff278038538927acf8',
                'content-type': 'application/json',
                'sec-fetch-dest': 'empty',
                'sec-fetch-mode': 'cors',
                'sec-fetch-site': 'same-origin'
            }},
            credentials: 'include',
            body: JSON.stringify(payload)
        }});

        if (!response.ok) {{
            throw new Error(`HTTP ${{response.status}}: ${{response.statusText}}`);
        }}

        const data = await response.json();
        
        if (data && data.length > 0) {{
            const result = data[0];
            
            if (result.errors) {{
                console.error(`❌ Failed to add ${{productName}}:`, result.errors);
                return {{ success: false, errors: result.errors }};
            }} else {{
                console.log(`✅ Added ${{quantity}}x ${{productName}} to cart`);
                return {{ success: true, data: result.data }};
            }}
        }} else {{
            throw new Error('Unexpected response format');
        }}

    }} catch (error) {{
        console.error(`❌ Error adding ${{productName}}: ${{error.message}}`);
        return {{ success: false, error: error.message }};
    }}
}}

// Add all products function
async function addAllProducts() {{
    console.log(`🚀 Adding ${{productsToAdd.length}} products to cart...`);
    
    const results = [];
    
    for (let i = 0; i < productsToAdd.length; i++) {{
        const product = productsToAdd[i];
        
        console.log(`\\n📦 Adding product ${{i + 1}}/${{productsToAdd.length}}: ${{product.name}}`);
        console.log(`   Price: ${{product.price_formatted}} | Size: ${{product.size}}`);
        
        const result = await addToHEBCart(
            product.product_id,
            product.sku_id,
            product.quantity,
            product.name
        );
        
        results.push({{ product, result }});
        
        // Small delay between requests
        if (i < productsToAdd.length - 1) {{
            await new Promise(resolve => setTimeout(resolve, 500));
        }}
    }}
    
    // Summary
    const successful = results.filter(r => r.result.success);
    const failed = results.filter(r => !r.result.success);
    
    console.log('\\n📊 Summary:');
    console.log(`✅ Successfully added: ${{successful.length}} items`);
    console.log(`❌ Failed to add: ${{failed.length}} items`);
    
    if (failed.length > 0) {{
        console.log('\\n❌ Failed items:');
        failed.forEach(f => {{
            console.log(`   - ${{f.product.name}}: ${{f.result.error || 'Unknown error'}}`);
        }});
    }}
    
    return results;
}}

// Add individual product function
async function addProduct(index) {{
    if (index < 0 || index >= productsToAdd.length) {{
        console.error(`❌ Invalid index. Use 0-${{productsToAdd.length - 1}}`);
        return;
    }}
    
    const product = productsToAdd[index];
    console.log(`📦 Adding: ${{product.name}}`);
    
    return await addToHEBCart(
        product.product_id,
        product.sku_id,
        product.quantity,
        product.name
    );
}}

// Display available products
console.log('\\n📦 Products ready to add:');
productsToAdd.forEach((product, index) => {{
    console.log(`${{index}}: ${{product.name}} - ${{product.price_formatted}} (${{product.quantity}}x)`);
}});

if (unavailableProducts.length > 0) {{
    console.log('\\n⚠️ Unavailable products (skipped):');
    unavailableProducts.forEach((product, index) => {{
        console.log(`   - ${{product.name}} (out of stock)`);
    }});
}}

console.log('\\n🎯 Available commands:');
console.log('   addAllProducts()     - Add all products to cart');
console.log('   addProduct(index)    - Add specific product by index');
console.log('   productsToAdd        - View all products');

console.log('\\n⚠️ WARNING: This will add items to your actual HEB cart!');
console.log('💡 Run addAllProducts() when ready');'''

        return js_content


def main():
    """Main function for interactive product search and script generation."""
    print("🛒 HEB Cart Script Generator")
    print("=" * 40)
    print("This tool searches for products and generates a JavaScript file")
    print("that you can run in your browser to add them to your HEB cart.")
    print()
    
    generator = CartScriptGenerator()
    
    # Interactive product search
    while True:
        print("\\n🔍 Product Search")
        print("-" * 20)
        
        query = input("Enter product to search for (or 'done' to finish): ").strip()
        
        if query.lower() in ['done', 'quit', 'exit', '']:
            break
        
        try:
            quantity = int(input(f"Quantity for '{query}' (default 1): ") or "1")
        except ValueError:
            quantity = 1
        
        # Search and add to list
        generator.search_and_add_product(query, quantity)
    
    # Generate script
    if generator.found_products:
        print("\\n📝 Generating cart script...")
        script_file = generator.generate_cart_script()
        
        if script_file:
            print(f"\\n🎉 Ready to test your cart functionality!")
            print(f"📄 Script saved as: {script_file}")
    else:
        print("\\n❌ No products found. Try different search terms.")


if __name__ == "__main__":
    main()