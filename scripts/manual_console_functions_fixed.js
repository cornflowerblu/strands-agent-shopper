// Fixed HEB Cart Test Functions - Based on actual response format
console.log('🛒 Loading Fixed HEB Cart Test Functions...');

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

// Test cart summary - FIXED for cartV2 response format
async function testCartSummary() {
    console.log('🛒 Testing cart summary...');
    
    const result = await makeHEBGraphQLRequest(
        'cartEstimated',
        { userIsLoggedIn: true },
        '3520fb627eee75bb3af95250b9617da9276c2b5ba474259a6e6677db83bb93f0'
    );

    if (result.success) {
        console.log('✅ Cart summary request successful!');
        
        // Handle both array and direct response formats
        let cartData;
        if (Array.isArray(result.data) && result.data.length > 0) {
            cartData = result.data[0];
        } else {
            cartData = result.data;
        }
        
        if (cartData.errors) {
            console.error('❌ GraphQL errors:', cartData.errors);
        } else if (cartData.data && cartData.data.cartV2) {
            const cart = cartData.data.cartV2;
            const items = cart.items || [];
            const price = cart.price || {};
            const itemCount = cart.itemCount || {};
            
            console.log(`📊 Cart has ${itemCount.total || items.length} items`);
            
            if (price.total) {
                console.log(`💰 Cart total: ${price.total.formattedAmount || '$' + price.total.amount}`);
                console.log(`   Subtotal: ${price.subtotal?.formattedAmount || '$' + (price.subtotal?.amount || 0)}`);
                console.log(`   Tax: ${price.tax?.formattedAmount || '$' + (price.tax?.amount || 0)}`);
            }
            
            if (items.length > 0) {
                console.log('📦 Items in cart:');
                items.forEach((item, i) => {
                    const name = item.product?.displayName || 'Unknown Product';
                    const qty = item.quantity || 0;
                    const price = item.itemPrice?.listPrice?.formattedAmount || 'Price unknown';
                    console.log(`   ${i + 1}. ${name} - ${price} (qty: ${qty})`);
                });
            } else {
                console.log('🛒 Cart is empty');
            }
            
            return cart;
        } else {
            console.warn('⚠️ No cart data in response');
            console.log('Response structure:', cartData);
        }
    } else {
        console.error(`❌ Cart summary failed: ${result.error}`);
    }
    
    return result;
}

// Test add to cart - same as before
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
        
        // Handle both array and direct response formats
        let cartData;
        if (Array.isArray(result.data) && result.data.length > 0) {
            cartData = result.data[0];
        } else {
            cartData = result.data;
        }
        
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
    } else {
        console.error(`❌ Add to cart failed: ${result.error}`);
    }
    
    return result;
}

console.log('✅ Fixed functions loaded! Available commands:');
console.log('   testCartSummary() - Test reading your cart (FIXED for cartV2)');
console.log('   testAddToCart() - Add test item to cart');
console.log('');
console.log('💡 Try: testCartSummary()');