#!/usr/bin/env python3
"""
Quick example: Generate cart script for common grocery items.
"""

import sys
sys.path.insert(0, '.')

from generate_cart_script import CartScriptGenerator

def generate_example_cart():
    """Generate an example cart script with common items."""
    print("🛒 Generating Example Cart Script")
    print("=" * 40)
    
    generator = CartScriptGenerator()
    
    # Common grocery items to search for
    example_items = [
        ("bananas", 1),
        ("milk", 1),
        ("bread", 1),
        ("eggs", 1),
        ("apples", 2)
    ]
    
    print("🔍 Searching for example grocery items...")
    
    for item, quantity in example_items:
        print(f"\\n--- Searching for {item} ---")
        generator.search_and_add_product(item, quantity, max_results=1)
    
    # Generate the script
    if generator.found_products:
        script_file = generator.generate_cart_script("example_cart.js")
        
        print(f"\\n🎉 Example cart script generated!")
        print(f"📄 File: {script_file}")
        print(f"📦 Items: {len(generator.found_products)} products ready to add")
        
        # Show summary
        print("\\n📋 Products found:")
        for i, product in enumerate(generator.found_products):
            status = "✅" if product['available'] else "❌"
            print(f"   {status} {product['name']} - {product['price_formatted']} ({product['quantity']}x)")
    else:
        print("\\n❌ No products found in example search")

if __name__ == "__main__":
    generate_example_cart()