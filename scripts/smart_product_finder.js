// Smart Product Finder - Extracts complete product data from NextJS __NEXT_DATA__
console.log('🧠 Smart HEB Product Finder with NextJS Data');

function extractProductFromNextData() {
    console.log('🔍 Extracting product data from __NEXT_DATA__...');
    
    try {
        // Get the NextJS data script
        const nextDataScript = document.getElementById('__NEXT_DATA__');
        if (!nextDataScript) {
            return { success: false, error: '__NEXT_DATA__ script not found' };
        }
        
        const nextData = JSON.parse(nextDataScript.textContent);
        console.log('✅ Found __NEXT_DATA__');
        
        // Navigate to product data
        const pageProps = nextData?.props?.pageProps;
        if (!pageProps) {
            return { success: false, error: 'No pageProps found' };
        }
        
        // Check if this is a product page
        const product = pageProps.product;
        if (!product) {
            // Maybe it's a category or search page with products
            const products = pageProps.products || pageProps.searchResults?.products || [];
            if (products.length > 0) {
                return extractMultipleProducts(products);
            }
            return { success: false, error: 'No product data found' };
        }
        
        // Extract single product data
        return extractSingleProduct(product);
        
    } catch (error) {
        console.error('❌ Error parsing __NEXT_DATA__:', error);
        return { success: false, error: error.message };
    }
}

function extractSingleProduct(product) {
    console.log('📦 Extracting single product data...');
    
    const result = {
        success: true,
        type: 'single_product',
        product: {
            id: product.id,
            name: product.fullDisplayName || product.displayName,
            description: product.productDescription,
            brand: product.brand?.name,
            isOwnBrand: product.brand?.isOwnBrand,
            category: product.fullCategoryHierarchy,
            inStock: product.inventory?.inventoryState === 'IN_STOCK',
            maxQuantity: product.maximumOrderQuantity,
            minQuantity: product.minimumOrderQuantity || 1,
            pricedByWeight: product.pricedByWeight,
            skus: []
        }
    };
    
    // Extract SKU data
    if (product.SKUs && product.SKUs.length > 0) {
        product.SKUs.forEach(sku => {
            const skuData = {
                id: sku.id,
                size: sku.customerFriendlySize,
                upc: sku.twelveDigitUPC,
                availability: sku.productAvailability || [],
                prices: {}
            };
            
            // Extract pricing for different contexts
            if (sku.contextPrices) {
                sku.contextPrices.forEach(price => {
                    skuData.prices[price.context] = {
                        listPrice: price.listPrice?.amount,
                        salePrice: price.salePrice?.amount,
                        formattedPrice: price.listPrice?.formattedAmount,
                        isOnSale: price.isOnSale,
                        priceType: price.priceType
                    };
                });
            }
            
            result.product.skus.push(skuData);
        });
    }
    
    // Find best SKU for cart operations
    result.product.bestSku = findBestSku(result.product.skus);
    
    console.log(`✅ Extracted product: ${result.product.name}`);
    console.log(`   Product ID: ${result.product.id}`);
    console.log(`   SKUs found: ${result.product.skus.length}`);
    if (result.product.bestSku) {
        console.log(`   Best SKU: ${result.product.bestSku.id} (${result.product.bestSku.size})`);
    }
    
    return result;
}

function extractMultipleProducts(products) {
    console.log(`📦 Extracting ${products.length} products...`);
    
    const result = {
        success: true,
        type: 'multiple_products',
        products: []
    };
    
    products.slice(0, 20).forEach(product => { // Limit to first 20
        const productData = {
            id: product.id,
            name: product.fullDisplayName || product.displayName,
            brand: product.brand?.name,
            category: product.fullCategoryHierarchy,
            inStock: product.inventory?.inventoryState === 'IN_STOCK',
            skus: []
        };
        
        // Extract first SKU if available
        if (product.SKUs && product.SKUs.length > 0) {
            const sku = product.SKUs[0];
            productData.skus.push({
                id: sku.id,
                size: sku.customerFriendlySize,
                availability: sku.productAvailability || []
            });
        }
        
        productData.bestSku = productData.skus[0] || null;
        result.products.push(productData);
    });
    
    console.log(`✅ Extracted ${result.products.length} products`);
    return result;
}

function findBestSku(skus) {
    if (!skus || skus.length === 0) return null;
    
    // Prefer SKUs with CURBSIDE availability and pricing
    for (const sku of skus) {
        if (sku.availability.includes('CURBSIDE_PICKUP') && sku.prices.CURBSIDE) {
            return sku;
        }
    }
    
    // Fallback to first available SKU
    for (const sku of skus) {
        if (sku.availability.length > 0) {
            return sku;
        }
    }
    
    // Last resort - first SKU
    return skus[0];
}

// Enhanced add to cart function that uses the extracted data
async function smartAddToCart(productData = null) {
    console.log('🛒 Smart add to cart...');
    
    let productId, skuId, productName;
    
    if (productData) {
        // Use provided product data
        productId = productData.id;
        skuId = productData.bestSku?.id;
        productName = productData.name;
    } else {
        // Try to extract from current page
        const extracted = extractProductFromNextData();
        if (extracted.success && extracted.type === 'single_product') {
            productId = extracted.product.id;
            skuId = extracted.product.bestSku?.id;
            productName = extracted.product.name;
        } else {
            return { success: false, error: 'No product data available' };
        }
    }
    
    if (!productId || !skuId) {
        return { 
            success: false, 
            error: `Missing required data: productId=${productId}, skuId=${skuId}` 
        };
    }
    
    console.log(`🎯 Adding to cart: ${productName}`);
    console.log(`   Product ID: ${productId}`);
    console.log(`   SKU ID: ${skuId}`);
    
    // Use the existing GraphQL function
    return await makeHEBGraphQLRequest(
        'cartItemV2',
        {
            userIsLoggedIn: true,
            productId: productId,
            skuId: skuId,
            quantity: 1
        },
        '04d3d47d318eb4ea06de18b3cbc0583b6ef2ffa06ff906dfde33a8cf6bc8ad7b'
    );
}

// Test the smart finder
console.log('🚀 Running smart product finder...');
const smartResults = extractProductFromNextData();

if (smartResults.success) {
    console.log('🎉 Smart extraction successful!');
    
    if (smartResults.type === 'single_product') {
        console.log('📋 Product Details:');
        console.log(`   Name: ${smartResults.product.name}`);
        console.log(`   Brand: ${smartResults.product.brand}`);
        console.log(`   Category: ${smartResults.product.category}`);
        console.log(`   In Stock: ${smartResults.product.inStock}`);
        console.log(`   Product ID: ${smartResults.product.id}`);
        
        if (smartResults.product.bestSku) {
            console.log(`   Best SKU: ${smartResults.product.bestSku.id}`);
            console.log(`   Size: ${smartResults.product.bestSku.size}`);
            
            // Show pricing if available
            const prices = smartResults.product.bestSku.prices;
            if (prices.CURBSIDE) {
                console.log(`   Curbside Price: ${prices.CURBSIDE.formattedPrice}`);
            }
            if (prices.ONLINE) {
                console.log(`   Online Price: ${prices.ONLINE.formattedPrice}`);
            }
        }
        
        console.log('\n🎯 Ready for cart addition!');
        console.log('💡 Run: smartAddToCart()');
        
    } else if (smartResults.type === 'multiple_products') {
        console.log(`📋 Found ${smartResults.products.length} products:`);
        smartResults.products.slice(0, 5).forEach((product, i) => {
            console.log(`   ${i + 1}. ${product.name} (ID: ${product.id})`);
        });
    }
} else {
    console.log(`❌ Smart extraction failed: ${smartResults.error}`);
}

// Make functions available globally
window.extractProductFromNextData = extractProductFromNextData;
window.smartAddToCart = smartAddToCart;
window.smartResults = smartResults;

console.log('\n💡 Available functions:');
console.log('   extractProductFromNextData() - Extract product data from page');
console.log('   smartAddToCart() - Add current product to cart with auto-detected SKU');
console.log('   smartResults - Last extraction results');