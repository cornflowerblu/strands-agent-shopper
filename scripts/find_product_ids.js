// Find Product IDs - Run this on HEB product pages to get cart parameters
// Navigate to any HEB product page and run this in console

console.log('🔍 HEB Product ID Finder');
console.log('========================');

// Function to extract product info from current page
function extractProductInfo() {
    console.log('📦 Extracting product info from current page...');
    
    // Try to find product data in various places
    let productData = null;
    
    // Method 1: Look for JSON-LD structured data
    const jsonLdScripts = document.querySelectorAll('script[type="application/ld+json"]');
    for (const script of jsonLdScripts) {
        try {
            const data = JSON.parse(script.textContent);
            if (data['@type'] === 'Product' || data.productID) {
                productData = data;
                console.log('✅ Found product data in JSON-LD');
                break;
            }
        } catch (e) {}
    }
    
    // Method 2: Look for window.__INITIAL_STATE__ or similar
    if (!productData && window.__INITIAL_STATE__) {
        try {
            const state = window.__INITIAL_STATE__;
            // Navigate through the state to find product info
            console.log('🔍 Checking window.__INITIAL_STATE__...');
            console.log(state);
        } catch (e) {}
    }
    
    // Method 3: Look for data attributes
    const productElements = document.querySelectorAll('[data-product-id], [data-sku-id], [data-testid*="product"]');
    if (productElements.length > 0) {
        console.log('✅ Found elements with product data attributes');
        productElements.forEach((el, i) => {
            console.log(`Element ${i}:`, {
                productId: el.dataset.productId,
                skuId: el.dataset.skuId,
                element: el
            });
        });
    }
    
    // Method 4: Look in page source for product IDs
    const pageText = document.documentElement.innerHTML;
    const productIdMatches = pageText.match(/"productId":\s*"([^"]+)"/g);
    const skuIdMatches = pageText.match(/"skuId":\s*"([^"]+)"/g);
    
    if (productIdMatches || skuIdMatches) {
        console.log('✅ Found product IDs in page source:');
        if (productIdMatches) {
            console.log('Product IDs:', productIdMatches.slice(0, 5));
        }
        if (skuIdMatches) {
            console.log('SKU IDs:', skuIdMatches.slice(0, 5));
        }
    }
    
    // Method 5: Check for add to cart buttons
    const addToCartButtons = document.querySelectorAll('[data-testid*="add"], button[class*="add"], button[class*="cart"]');
    if (addToCartButtons.length > 0) {
        console.log('✅ Found add to cart buttons:');
        addToCartButtons.forEach((btn, i) => {
            console.log(`Button ${i}:`, {
                text: btn.textContent.trim(),
                attributes: Array.from(btn.attributes).map(attr => `${attr.name}="${attr.value}"`),
                element: btn
            });
        });
    }
    
    return {
        jsonLdData: productData,
        productElements: Array.from(productElements),
        addToCartButtons: Array.from(addToCartButtons)
    };
}

// Function to monitor network requests for GraphQL calls
function monitorGraphQLRequests() {
    console.log('🕵️ Monitoring GraphQL requests...');
    console.log('💡 Try adding an item to cart manually and watch for the request details');
    
    // Override fetch to intercept GraphQL requests
    const originalFetch = window.fetch;
    window.fetch = function(...args) {
        const [url, options] = args;
        
        if (url.includes('/graphql') && options && options.method === 'POST') {
            console.log('🎯 GraphQL Request Intercepted!');
            console.log('URL:', url);
            
            try {
                const body = JSON.parse(options.body);
                console.log('Request Body:', body);
                
                // Look for cart operations
                if (body.some && body.some(op => op.operationName === 'cartItemV2')) {
                    console.log('🛒 CART OPERATION DETECTED!');
                    const cartOp = body.find(op => op.operationName === 'cartItemV2');
                    console.log('Cart Variables:', cartOp.variables);
                    
                    // Generate JavaScript code
                    const jsCode = `
// Generated cart code for this product:
await addToCart("${cartOp.variables.productId}", "${cartOp.variables.skuId}", ${cartOp.variables.quantity}, "Product Name");
`;
                    console.log('📝 Generated Code:');
                    console.log(jsCode);
                }
            } catch (e) {
                console.log('Body:', options.body);
            }
        }
        
        return originalFetch.apply(this, args);
    };
    
    console.log('✅ GraphQL monitoring active');
    console.log('💡 Now manually add an item to cart to capture the request');
}

// Main function
function findProductIds() {
    console.log('🚀 Starting product ID extraction...');
    
    const info = extractProductInfo();
    
    console.log('\n📋 Extraction Results:');
    console.log('======================');
    
    if (info.jsonLdData) {
        console.log('📦 Product Data:', info.jsonLdData);
    }
    
    if (info.productElements.length > 0) {
        console.log(`🏷️ Found ${info.productElements.length} elements with product data`);
    }
    
    if (info.addToCartButtons.length > 0) {
        console.log(`🛒 Found ${info.addToCartButtons.length} add to cart buttons`);
    }
    
    console.log('\n🎯 Next Steps:');
    console.log('1. Run monitorGraphQLRequests() to watch for cart operations');
    console.log('2. Manually add this item to cart');
    console.log('3. Check console for captured product/SKU IDs');
    
    return info;
}

// Available commands
console.log('\n🎯 Available commands:');
console.log('   findProductIds()           - Extract product info from current page');
console.log('   monitorGraphQLRequests()   - Monitor network requests for cart operations');
console.log('   extractProductInfo()       - Just extract product info');

console.log('\n💡 Navigate to a HEB product page and run findProductIds()!');