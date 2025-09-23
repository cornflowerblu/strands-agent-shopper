// Manual HEB Cart Test Functions - Paste this directly into console
console.log('🛒 Loading HEB Cart Test Functions...');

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
        console.log(`📡 Making GraphQL request: ${operationName}`);
        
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

        console.log(`📊 Response status: ${response.status}`);

        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }

        const data = await response.json();
        console.log(`✅ GraphQL response received for ${operationName}`);
        return { success: true, data: data };

    } catch (error) {
        console.error(`❌ GraphQL request failed for ${operationName}:`, error);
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
    
    return result;
}

// Test add to cart
async function testAddToCart(productId = '11421025', skuId = '22555800000', quantity = 1) {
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
                console.log('Response data:', cartData);
                
                // Refresh cart summary after 1 second
                setTimeout(() => {
                    console.log('🔄 Refreshing cart summary...');
                    testCartSummary();
                }, 1000);
            }
        }
    } else {
        console.error(`❌ Add to cart failed: ${result.error}`);
    }
    
    return result;
}

console.log('✅ Functions loaded! Available commands:');
console.log('   testCartSummary() - Test reading your cart');
console.log('   testAddToCart() - Add test item to cart');
console.log('');
console.log('💡 Try: testCartSummary()');