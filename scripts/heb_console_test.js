// HEB Cart Test - Run this in the browser console on heb.com
// Make sure you're logged into HEB first!

console.log('🛒 HEB Cart Test - Browser Console');
console.log('================================');

// GraphQL helper function
async function makeHEBGraphQLRequest(operationName, variables, sha256Hash) {
    const payload = [{
        operationName: operationName,
        variables: variables,
        extensions: {
            persistedQuery: {
                version: 1,
                sha256Hash: sha256Hash
            }
        }
    }];

    try {
        const response = await fetch('/graphql', {
            method: 'POST',
            headers: {
                'accept': '*/*',
                'accept-language': 'en-US,en;q=0.9',
                'apollographql-client-name': 'WebPlatform-Solar (Production)',
                'apollographql-client-version': '3fcd8471541656bcf4c8a7ff278038538927acf8',
                'content-type': 'application/json',
                'sec-fetch-dest': 'empty',
                'sec-fetch-mode': 'cors',
                'sec-fetch-site': 'same-origin'
            },
            credentials: 'include',
            body: JSON.stringify(payload)
        });

        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }

        const data = await response.json();
        return { success: true, data: data };

    } catch (error) {
        return { success: false, error: error.message };
    }
}

// Test cart summary
async function testCartSummary() {
    console.log('🛒 Testing cart summary...');
    
    const result = await makeHEBGraphQLRequest(
        'cartEstimated',
        { userIsLoggedIn: true },
        '3520fb627eee75bb3af95250b9617da9276c2b5ba474259a6e6677db83bb93f0'
    );

    if (result.success) {
        console.log('✅ Cart summary request successful!');
        
        if (result.data && result.data.length > 0) {
            const cartData = result.data[0];
            
            if (cartData.errors) {
                console.error('❌ GraphQL errors:', cartData.errors);
            } else if (cartData.data && cartData.data.cartEstimated) {
                const cart = cartData.data.cartEstimated;
                const items = cart.items || [];
                const totals = cart.totals || {};
                
                console.log(`📊 Cart has ${items.length} items`);
                
                if (totals.total) {
                    console.log(`💰 Cart total: $${totals.total.amount}`);
                }
                
                if (items.length > 0) {
                    console.log('📦 Items in cart:');
                    items.forEach((item, i) => {
                        console.log(`   ${i + 1}. ${item.productName || 'Unknown'} (qty: ${item.quantity || 0})`);
                    });
                } else {
                    console.log('🛒 Cart is empty');
                }
                
                // Return cart data for further inspection
                return cart;
            } else {
                console.warn('⚠️ No cart data in response');
            }
        } else {
            console.warn('⚠️ Unexpected response format');
        }
    } else {
        console.error(`❌ Cart summary failed: ${result.error}`);
    }
}

// Test add to cart (CAREFUL!)
async function testAddToCart(productId, skuId, quantity = 1) {
    console.log(`🛒 Testing add to cart: Product ${productId}, SKU ${skuId}, Qty ${quantity}`);
    console.warn('⚠️ WARNING: This will add an item to your actual cart!');
    
    const result = await makeHEBGraphQLRequest(
        'cartItemV2',
        {
            userIsLoggedIn: true,
            productId: productId,
            skuId: skuId,
            quantity: quantity
        },
        '04d3d47d318eb4ea06de18b3cbc0583b6ef2ffa06ff906dfde33a8cf6bc8ad7b'
    );

    if (result.success) {
        console.log('✅ Add to cart request successful!');
        
        if (result.data && result.data.length > 0) {
            const cartData = result.data[0];
            
            if (cartData.errors) {
                console.error('❌ GraphQL errors:', cartData.errors);
            } else {
                console.log('🎉 Item successfully added to cart!');
                console.log('Response:', cartData);
                
                // Refresh cart summary
                setTimeout(() => testCartSummary(), 1000);
            }
        }
    } else {
        console.error(`❌ Add to cart failed: ${result.error}`);
    }
}

// Test navigation
async function testNavigation() {
    console.log('🧭 Testing shop navigation...');
    
    const result = await makeHEBGraphQLRequest(
        'ShopNavigation',
        {},
        '0e669423cef683226cb8eb295664619c8e0f95945734e0a458095f51ee89efb3'
    );

    if (result.success) {
        console.log('✅ Navigation request successful!');
        
        if (result.data && result.data.length > 0) {
            const navData = result.data[0];
            
            if (navData.errors) {
                console.error('❌ GraphQL errors:', navData.errors);
            } else if (navData.data) {
                console.log('📂 Navigation data received');
                console.log('Navigation data:', navData.data);
                return navData.data;
            }
        }
    } else {
        console.error(`❌ Navigation failed: ${result.error}`);
    }
}

// Run initial test
console.log('🚀 Starting tests...');
console.log('💡 Available functions:');
console.log('   - testCartSummary()');
console.log('   - testAddToCart(productId, skuId, quantity)');
console.log('   - testNavigation()');
console.log('');

// Auto-run cart summary
testCartSummary().then(() => {
    console.log('');
    console.log('🎉 Initial test complete!');
    console.log('💡 Try running other functions manually');
});

// Example usage (uncomment to test):
// testAddToCart('11421025', '22555800000', 1);  // Your example product