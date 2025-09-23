// Injected script - runs in page context with access to HEB's APIs
console.log('🚀 HEB Shopping Agent injected script loaded');

// Your working GraphQL functions (from the console test)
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

async function testCartSummary() {
    console.log('🛒 Testing cart summary...');
    
    const result = await makeHEBGraphQLRequest(
        'cartEstimated',
        { userIsLoggedIn: true },
        '3520fb627eee75bb3af95250b9617da9276c2b5ba474259a6e6677db83bb93f0'
    );

    if (result.success) {
        // Handle both array and direct response formats
        let cartData;
        if (Array.isArray(result.data) && result.data.length > 0) {
            cartData = result.data[0];
        } else {
            cartData = result.data;
        }
        
        if (cartData && cartData.errors) {
            return { success: false, error: cartData.errors };
        } else if (cartData && cartData.data && cartData.data.cartV2) {
            const cart = cartData.data.cartV2;
            const items = cart.items || [];
            const price = cart.price || {};
            const itemCount = cart.itemCount || {};
            
            return {
                success: true,
                data: {
                    itemCount: itemCount.total || items.length,
                    total: price.total?.amount || 0,
                    subtotal: price.subtotal?.amount || 0,
                    tax: price.tax?.amount || 0,
                    items: items.slice(0, 5).map(item => ({
                        name: item.product?.displayName || 'Unknown',
                        quantity: item.quantity || 0,
                        price: item.itemPrice?.listPrice?.amount || 0
                    }))
                }
            };
        }
    }
    
    return result;
}

async function testAddToCart(productId = '11421025', skuId = '22555800000', quantity = 1) {
    console.log(`🛒 Adding to cart: Product ${productId}, SKU ${skuId}, Qty ${quantity}`);
    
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
        // Handle both array and direct response formats
        let cartData;
        if (Array.isArray(result.data) && result.data.length > 0) {
            cartData = result.data[0];
        } else {
            cartData = result.data;
        }
        
        if (cartData && cartData.errors) {
            return { success: false, error: cartData.errors };
        } else {
            return { 
                success: true, 
                message: `Successfully added product ${productId} to cart!`,
                data: cartData
            };
        }
    }
    
    return result;
}

async function smartAddToCart() {
    console.log('🧠 Intelligent add to cart with full product analysis...');
    
    try {
        // Extract and transform product data from NextJS
        const nextDataScript = document.getElementById('__NEXT_DATA__');
        if (!nextDataScript) {
            return { success: false, error: '__NEXT_DATA__ not found on this page' };
        }
        
        const nextData = JSON.parse(nextDataScript.textContent);
        const product = nextData?.props?.pageProps?.product;
        
        if (!product) {
            return { success: false, error: 'No product data found - not a product page' };
        }
        
        // Check availability
        const inStock = product.inventory?.inventoryState === 'IN_STOCK';
        if (!inStock) {
            return { 
                success: false, 
                error: 'Product is out of stock',
                productName: product.fullDisplayName,
                alternatives: (product.similarProducts || []).filter(p => 
                    p.inventory?.inventoryState === 'IN_STOCK'
                ).slice(0, 3).map(p => ({
                    id: p.id,
                    name: p.displayName || p.fullDisplayName,
                    url: p.productPageURL
                }))
            };
        }
        
        // Find best SKU
        const skus = product.SKUs || [];
        const bestSKU = skus.find(sku => 
            sku.productAvailability?.includes('CURBSIDE_PICKUP')
        ) || skus[0];
        
        if (!bestSKU) {
            return { success: false, error: 'No SKU available for this product' };
        }
        
        // Analyze pricing
        const pricingInsights = [];
        if (bestSKU.contextPrices) {
            const onlinePrice = bestSKU.contextPrices.find(p => p.context === 'ONLINE');
            const curbsidePrice = bestSKU.contextPrices.find(p => p.context === 'CURBSIDE');
            
            if (onlinePrice && curbsidePrice) {
                const onlineAmount = onlinePrice.isOnSale ? onlinePrice.salePrice?.amount : onlinePrice.listPrice?.amount;
                const curbsideAmount = curbsidePrice.isOnSale ? curbsidePrice.salePrice?.amount : curbsidePrice.listPrice?.amount;
                
                if (onlineAmount < curbsideAmount) {
                    pricingInsights.push(`💰 Better price online: ${onlinePrice.listPrice?.formattedAmount}`);
                } else if (curbsideAmount < onlineAmount) {
                    pricingInsights.push(`🏪 Better price in-store: ${curbsidePrice.listPrice?.formattedAmount}`);
                }
            }
            
            // Check for sales
            if (bestSKU.contextPrices.some(p => p.isOnSale)) {
                pricingInsights.push('🔥 Currently on sale!');
            }
        }
        
        console.log('🎯 Product Analysis:');
        console.log(`   Name: ${product.fullDisplayName}`);
        console.log(`   Brand: ${product.brand?.name} ${product.brand?.isOwnBrand ? '(H-E-B Brand)' : ''}`);
        console.log(`   In Stock: ${inStock}`);
        console.log(`   SKU: ${bestSKU.id} (${bestSKU.customerFriendlySize})`);
        console.log(`   Location: ${product.productLocation?.location || 'Unknown'}`);
        
        if (pricingInsights.length > 0) {
            console.log('   Pricing Insights:');
            pricingInsights.forEach(insight => console.log(`     ${insight}`));
        }
        
        // Add to cart
        const cartResult = await makeHEBGraphQLRequest(
            'cartItemV2',
            {
                userIsLoggedIn: true,
                productId: product.id,
                skuId: bestSKU.id,
                quantity: 1
            },
            '04d3d47d318eb4ea06de18b3cbc0583b6ef2ffa06ff906dfde33a8cf6bc8ad7b'
        );
        
        if (cartResult.success) {
            return {
                success: true,
                message: `Added ${product.fullDisplayName} to cart`,
                productData: {
                    id: product.id,
                    name: product.fullDisplayName,
                    brand: product.brand?.name,
                    isOwnBrand: product.brand?.isOwnBrand,
                    location: product.productLocation?.location,
                    size: bestSKU.customerFriendlySize
                },
                pricingInsights: pricingInsights,
                skuUsed: bestSKU.id
            };
        } else {
            return cartResult;
        }
        
    } catch (error) {
        console.error('❌ Error in smart add to cart:', error);
        return { success: false, error: error.message };
    }
}

async function testNavigation() {
    console.log('🧭 Testing navigation...');
    
    const result = await makeHEBGraphQLRequest(
        'ShopNavigation',
        {},
        '0e669423cef683226cb8eb295664619c8e0f95945734e0a458095f51ee89efb3'
    );

    if (result.success) {
        return { success: true, message: 'Navigation API working!' };
    }
    
    return result;
}

function findProductIds() {
    console.log('🧠 Smart product finder using NextJS data...');
    
    try {
        // First try the smart NextJS approach
        const nextDataScript = document.getElementById('__NEXT_DATA__');
        if (nextDataScript) {
            const nextData = JSON.parse(nextDataScript.textContent);
            const pageProps = nextData?.props?.pageProps;
            
            if (pageProps) {
                // Single product page
                if (pageProps.product) {
                    const product = pageProps.product;
                    const skus = product.SKUs || [];
                    
                    return {
                        success: true,
                        data: {
                            type: 'single_product',
                            productIds: [product.id],
                            skuIds: skus.map(sku => sku.id),
                            found: true,
                            pageType: 'Product Detail',
                            productData: {
                                id: product.id,
                                name: product.fullDisplayName || product.displayName,
                                brand: product.brand?.name,
                                inStock: product.inventory?.inventoryState === 'IN_STOCK',
                                bestSku: skus.find(sku => 
                                    sku.productAvailability?.includes('CURBSIDE_PICKUP')
                                ) || skus[0]
                            }
                        }
                    };
                }
                
                // Multiple products (category/search page)
                const products = pageProps.products || pageProps.searchResults?.products || [];
                if (products.length > 0) {
                    return {
                        success: true,
                        data: {
                            type: 'multiple_products',
                            productIds: products.map(p => p.id),
                            skuIds: products.flatMap(p => (p.SKUs || []).map(sku => sku.id)),
                            found: true,
                            pageType: getPageType(),
                            products: products.slice(0, 20).map(product => ({
                                id: product.id,
                                name: product.fullDisplayName || product.displayName,
                                brand: product.brand?.name,
                                inStock: product.inventory?.inventoryState === 'IN_STOCK',
                                bestSku: (product.SKUs || [])[0]
                            }))
                        }
                    };
                }
            }
        }
        
        // Fallback to pattern matching
        console.log('📄 Falling back to pattern matching...');
        return fallbackPatternSearch();
        
    } catch (error) {
        console.error('❌ Error in smart finder:', error);
        return fallbackPatternSearch();
    }
}

function fallbackPatternSearch() {
    const results = { productIds: new Set(), skuIds: new Set() };
    const pageText = document.documentElement.innerHTML;
    
    // Search for product IDs
    const productPatterns = [
        /"productId":\s*"([^"]+)"/g,
        /"id":\s*"(\d{8,})"[^}]*"__typename":\s*"Product"/g,
        /\/product-detail\/[^\/]+\/(\d+)/g
    ];
    
    productPatterns.forEach(pattern => {
        const matches = [...pageText.matchAll(pattern)];
        matches.forEach(match => results.productIds.add(match[1]));
    });
    
    return {
        success: true,
        data: {
            type: 'pattern_match',
            productIds: Array.from(results.productIds),
            skuIds: Array.from(results.skuIds),
            found: results.productIds.size > 0,
            pageType: getPageType()
        }
    };
}

function getPageType() {
    const pathname = window.location.pathname;
    if (pathname.includes('/product-detail/')) return 'Product Detail';
    if (pathname.includes('/search')) return 'Search Results';
    if (pathname.includes('/category/')) return 'Category Page';
    if (pathname.includes('/cart')) return 'Cart Page';
    return 'Other';
}

// Listen for messages from content script
window.addEventListener('message', async (event) => {
    if (event.data && event.data.type === 'HEB_EXTENSION_MESSAGE') {
        console.log('Injected script received message:', event.data);
        
        let result;
        
        try {
            switch (event.data.action) {
                case 'testCart':
                    result = await testCartSummary();
                    break;
                case 'testNavigation':
                    result = await testNavigation();
                    break;
                case 'testAddCart':
                    const { productId, skuId, quantity } = event.data.data || {};
                    result = await testAddToCart(productId, skuId, quantity);
                    break;
                case 'smartAddCart':
                    result = await smartAddToCart();
                    break;
                case 'findProducts':
                    result = findProductIds();
                    break;
                default:
                    result = { success: false, error: 'Unknown action' };
            }
        } catch (error) {
            result = { success: false, error: error.message };
        }
        
        // Send response back
        window.postMessage({
            type: 'HEB_EXTENSION_RESPONSE',
            result: result
        }, '*');
    }
});

// Make functions available globally for console access too
window.testCartSummary = testCartSummary;
window.testAddToCart = testAddToCart;
window.testNavigation = testNavigation;
window.findProductIds = findProductIds;

console.log('✅ HEB Shopping Agent functions ready!');