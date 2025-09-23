// HEB Product Data Transformer - Converts NextJS data to ideal agent format
console.log('🔄 HEB Product Data Transformer');

function transformHEBProduct(nextJSProduct) {
    console.log('🔄 Transforming HEB product data...');
    
    if (!nextJSProduct) {
        return { success: false, error: 'No product data provided' };
    }
    
    try {
        const transformed = {
            product: {
                // Basic product info
                id: nextJSProduct.id,
                storeId: nextJSProduct.storeId,
                shoppingContext: nextJSProduct.shoppingContext,
                fullDisplayName: nextJSProduct.fullDisplayName,
                productDescription: nextJSProduct.productDescription,
                productPageURL: nextJSProduct.productPageURL,
                maximumOrderQuantity: nextJSProduct.maximumOrderQuantity,
                minimumOrderQuantity: nextJSProduct.minimumOrderQuantity || 1,
                
                // Status flags
                onAd: nextJSProduct.onAd || false,
                isNew: nextJSProduct.isNew || false,
                bestAvailable: nextJSProduct.bestAvailable || false,
                inAssortment: nextJSProduct.inAssortment || false,
                pricedByWeight: nextJSProduct.pricedByWeight || false,
                isEbtSnapProduct: nextJSProduct.isEbtSnapProduct || false,
                
                // Brand information
                brand: nextJSProduct.brand ? {
                    name: nextJSProduct.brand.name,
                    isOwnBrand: nextJSProduct.brand.isOwnBrand
                } : null,
                
                // Category and location
                fullCategoryHierarchy: nextJSProduct.fullCategoryHierarchy,
                breadcrumbs: nextJSProduct.breadcrumbs || [],
                productLocation: nextJSProduct.productLocation ? {
                    location: nextJSProduct.productLocation.location,
                    availability: nextJSProduct.productLocation.availability
                } : null,
                
                // Inventory status
                inventory: nextJSProduct.inventory ? {
                    inventoryState: nextJSProduct.inventory.inventoryState,
                    inStock: nextJSProduct.inventory.inventoryState === 'IN_STOCK'
                } : null,
                
                // Images
                productImageUrls: nextJSProduct.productImageUrls || [],
                thumbnailImageUrls: nextJSProduct.thumbnailImageUrls || [],
                carouselImageUrls: nextJSProduct.carouselImageUrls || [],
                
                // Safety and nutrition
                safetyWarning: nextJSProduct.safetyWarning,
                ingredientStatement: nextJSProduct.ingredientStatement,
                nutritionLabels: nextJSProduct.nutritionLabels || [],
                lifestyles: nextJSProduct.lifestyles || [],
                
                // Store information
                store: nextJSProduct.store ? {
                    name: nextJSProduct.store.name,
                    storeNumber: nextJSProduct.store.storeNumber,
                    address: nextJSProduct.store.address?.streetAddress
                } : null
            },
            
            // Coupons and promotions
            coupons: nextJSProduct.coupons || [],
            
            // SKU information with enhanced pricing
            SKUs: transformSKUs(nextJSProduct.SKUs || []),
            
            // Related products for substitutions
            similarProducts: transformSimilarProducts(nextJSProduct.similarProducts || []),
            
            // Agent-specific enhancements
            agentRecommendations: generateAgentRecommendations(nextJSProduct)
        };
        
        console.log(`✅ Transformed product: ${transformed.product.fullDisplayName}`);
        console.log(`   In Stock: ${transformed.product.inventory?.inStock}`);
        console.log(`   SKUs: ${transformed.SKUs.length}`);
        console.log(`   Similar Products: ${transformed.similarProducts.length}`);
        
        return { success: true, data: transformed };
        
    } catch (error) {
        console.error('❌ Error transforming product:', error);
        return { success: false, error: error.message };
    }
}

function transformSKUs(skus) {
    return skus.map(sku => {
        const transformedSKU = {
            id: sku.id,
            customerFriendlySize: sku.customerFriendlySize,
            twelveDigitUPC: sku.twelveDigitUPC,
            weightSelectionIncrements: sku.weightSelectionIncrements || [],
            productAvailability: sku.productAvailability || [],
            
            // Enhanced pricing analysis
            pricing: {
                contexts: {},
                bestPrice: null,
                savings: null,
                recommendations: []
            }
        };
        
        // Process context prices (ONLINE vs CURBSIDE)
        if (sku.contextPrices) {
            sku.contextPrices.forEach(priceContext => {
                const contextData = {
                    context: priceContext.context,
                    isOnSale: priceContext.isOnSale,
                    isPriceCut: priceContext.isPriceCut,
                    priceType: priceContext.priceType,
                    listPrice: {
                        amount: priceContext.listPrice?.amount,
                        formatted: priceContext.listPrice?.formattedAmount,
                        unit: priceContext.listPrice?.unit
                    },
                    salePrice: {
                        amount: priceContext.salePrice?.amount,
                        formatted: priceContext.salePrice?.formattedAmount,
                        unit: priceContext.salePrice?.unit
                    },
                    unitPricing: {
                        listPrice: {
                            amount: priceContext.unitListPrice?.amount,
                            formatted: priceContext.unitListPrice?.formattedAmount,
                            unit: priceContext.unitListPrice?.unit
                        },
                        salePrice: {
                            amount: priceContext.unitSalePrice?.amount,
                            formatted: priceContext.unitSalePrice?.formattedAmount,
                            unit: priceContext.unitSalePrice?.unit
                        }
                    }
                };
                
                // Calculate savings
                if (contextData.isOnSale && contextData.listPrice.amount && contextData.salePrice.amount) {
                    contextData.savings = {
                        amount: contextData.listPrice.amount - contextData.salePrice.amount,
                        percentage: Math.round(((contextData.listPrice.amount - contextData.salePrice.amount) / contextData.listPrice.amount) * 100)
                    };
                }
                
                transformedSKU.pricing.contexts[priceContext.context] = contextData;
            });
            
            // Determine best price and recommendations
            const onlinePrice = transformedSKU.pricing.contexts.ONLINE;
            const curbsidePrice = transformedSKU.pricing.contexts.CURBSIDE;
            
            if (onlinePrice && curbsidePrice) {
                const onlineAmount = onlinePrice.isOnSale ? onlinePrice.salePrice.amount : onlinePrice.listPrice.amount;
                const curbsideAmount = curbsidePrice.isOnSale ? curbsidePrice.salePrice.amount : curbsidePrice.listPrice.amount;
                
                if (onlineAmount < curbsideAmount) {
                    transformedSKU.pricing.bestPrice = 'ONLINE';
                    transformedSKU.pricing.savings = {
                        amount: curbsideAmount - onlineAmount,
                        context: 'Buy online to save',
                        percentage: Math.round(((curbsideAmount - onlineAmount) / curbsideAmount) * 100)
                    };
                    transformedSKU.pricing.recommendations.push('💰 Better price online - consider pickup/delivery');
                } else if (curbsideAmount < onlineAmount) {
                    transformedSKU.pricing.bestPrice = 'CURBSIDE';
                    transformedSKU.pricing.savings = {
                        amount: onlineAmount - curbsideAmount,
                        context: 'Buy in-store to save',
                        percentage: Math.round(((onlineAmount - curbsideAmount) / onlineAmount) * 100)
                    };
                    transformedSKU.pricing.recommendations.push('🏪 Better price in-store - consider shopping in person');
                } else {
                    transformedSKU.pricing.recommendations.push('💯 Same price online and in-store');
                }
            }
            
            // Add sale recommendations
            if (onlinePrice?.isOnSale || curbsidePrice?.isOnSale) {
                transformedSKU.pricing.recommendations.push('🔥 Currently on sale!');
            }
        }
        
        return transformedSKU;
    });
}

function transformSimilarProducts(similarProducts) {
    return similarProducts.map(product => ({
        id: product.id,
        displayName: product.displayName || product.fullDisplayName,
        fullCategoryHierarchy: product.fullCategoryHierarchy,
        brand: product.brand?.name,
        isOwnBrand: product.brand?.isOwnBrand,
        inStock: product.inventory?.inventoryState === 'IN_STOCK',
        productPageURL: product.productPageURL,
        productLocation: product.productLocation?.location,
        
        // Quick pricing summary for substitution decisions
        pricingSummary: product.SKUs && product.SKUs.length > 0 ? 
            extractQuickPricing(product.SKUs[0]) : null,
        
        // Substitution score (could be enhanced with ML)
        substitutionScore: calculateSubstitutionScore(product)
    }));
}

function extractQuickPricing(sku) {
    if (!sku.contextPrices || sku.contextPrices.length === 0) return null;
    
    const curbsidePrice = sku.contextPrices.find(p => p.context === 'CURBSIDE');
    const onlinePrice = sku.contextPrices.find(p => p.context === 'ONLINE');
    const priceData = curbsidePrice || onlinePrice || sku.contextPrices[0];
    
    return {
        currentPrice: priceData.isOnSale ? priceData.salePrice?.amount : priceData.listPrice?.amount,
        formatted: priceData.isOnSale ? priceData.salePrice?.formattedAmount : priceData.listPrice?.formattedAmount,
        isOnSale: priceData.isOnSale,
        context: priceData.context
    };
}

function calculateSubstitutionScore(product) {
    let score = 0;
    
    // Higher score for in-stock items
    if (product.inventory?.inventoryState === 'IN_STOCK') score += 50;
    
    // Higher score for H-E-B brand (usually good quality/price)
    if (product.brand?.isOwnBrand) score += 20;
    
    // Higher score for items on sale
    if (product.SKUs && product.SKUs.some(sku => 
        sku.contextPrices?.some(price => price.isOnSale))) score += 15;
    
    // Higher score for items in same location
    if (product.productLocation) score += 10;
    
    return Math.min(score, 100); // Cap at 100
}

function generateAgentRecommendations(product) {
    const recommendations = [];
    
    // Stock recommendations
    if (product.inventory?.inventoryState === 'IN_STOCK') {
        recommendations.push({
            type: 'availability',
            message: '✅ In stock and ready to add to cart',
            priority: 'high'
        });
    } else if (product.inventory?.inventoryState === 'OUT_OF_STOCK') {
        recommendations.push({
            type: 'availability',
            message: '❌ Out of stock - check similar products',
            priority: 'high'
        });
    }
    
    // Brand recommendations
    if (product.brand?.isOwnBrand) {
        recommendations.push({
            type: 'brand',
            message: '🏪 H-E-B brand - typically good value',
            priority: 'medium'
        });
    }
    
    // Sale recommendations
    if (product.SKUs?.some(sku => sku.contextPrices?.some(price => price.isOnSale))) {
        recommendations.push({
            type: 'pricing',
            message: '🔥 Currently on sale!',
            priority: 'high'
        });
    }
    
    // Location recommendations
    if (product.productLocation?.location) {
        recommendations.push({
            type: 'location',
            message: `📍 Located: ${product.productLocation.location}`,
            priority: 'low'
        });
    }
    
    // EBT recommendations
    if (product.isEbtSnapProduct) {
        recommendations.push({
            type: 'payment',
            message: '💳 SNAP EBT eligible',
            priority: 'medium'
        });
    }
    
    return recommendations;
}

// Enhanced extraction from NextJS __NEXT_DATA__
function extractAndTransformFromPage() {
    console.log('🧠 Extracting and transforming product from current page...');
    
    try {
        const nextDataScript = document.getElementById('__NEXT_DATA__');
        if (!nextDataScript) {
            return { success: false, error: '__NEXT_DATA__ not found' };
        }
        
        const nextData = JSON.parse(nextDataScript.textContent);
        const product = nextData?.props?.pageProps?.product;
        
        if (!product) {
            return { success: false, error: 'No product data in __NEXT_DATA__' };
        }
        
        return transformHEBProduct(product);
        
    } catch (error) {
        console.error('❌ Error extracting from page:', error);
        return { success: false, error: error.message };
    }
}

// Smart cart addition with enhanced product data
async function intelligentAddToCart() {
    console.log('🧠 Intelligent add to cart with full product analysis...');
    
    const productResult = extractAndTransformFromPage();
    
    if (!productResult.success) {
        return { success: false, error: productResult.error };
    }
    
    const product = productResult.data;
    
    // Check if product is available
    if (!product.product.inventory?.inStock) {
        console.log('❌ Product is out of stock');
        
        // Suggest alternatives
        const alternatives = product.similarProducts
            .filter(p => p.inStock)
            .sort((a, b) => b.substitutionScore - a.substitutionScore)
            .slice(0, 3);
        
        return {
            success: false,
            error: 'Product is out of stock',
            alternatives: alternatives,
            message: `Product unavailable. Found ${alternatives.length} alternatives.`
        };
    }
    
    // Find best SKU
    const bestSKU = product.SKUs.find(sku => 
        sku.productAvailability.includes('CURBSIDE_PICKUP')
    ) || product.SKUs[0];
    
    if (!bestSKU) {
        return { success: false, error: 'No SKU available for this product' };
    }
    
    // Provide pricing insights
    const pricingInsights = [];
    if (bestSKU.pricing.bestPrice) {
        pricingInsights.push(`💰 Best price: ${bestSKU.pricing.bestPrice}`);
    }
    if (bestSKU.pricing.savings) {
        pricingInsights.push(`💵 Save ${bestSKU.pricing.savings.percentage}% (${bestSKU.pricing.savings.context})`);
    }
    
    console.log('🎯 Product Analysis:');
    console.log(`   Name: ${product.product.fullDisplayName}`);
    console.log(`   Brand: ${product.product.brand?.name} ${product.product.brand?.isOwnBrand ? '(H-E-B Brand)' : ''}`);
    console.log(`   In Stock: ${product.product.inventory.inStock}`);
    console.log(`   Best SKU: ${bestSKU.id} (${bestSKU.customerFriendlySize})`);
    
    if (pricingInsights.length > 0) {
        console.log('   Pricing Insights:');
        pricingInsights.forEach(insight => console.log(`     ${insight}`));
    }
    
    // Add to cart with the best SKU
    const cartResult = await makeHEBGraphQLRequest(
        'cartItemV2',
        {
            userIsLoggedIn: true,
            productId: product.product.id,
            skuId: bestSKU.id,
            quantity: 1
        },
        '04d3d47d318eb4ea06de18b3cbc0583b6ef2ffa06ff906dfde33a8cf6bc8ad7b'
    );
    
    if (cartResult.success) {
        return {
            success: true,
            message: `Added ${product.product.fullDisplayName} to cart`,
            productData: product,
            pricingInsights: pricingInsights,
            recommendations: product.agentRecommendations
        };
    } else {
        return cartResult;
    }
}

// Make functions available globally
window.transformHEBProduct = transformHEBProduct;
window.extractAndTransformFromPage = extractAndTransformFromPage;
window.intelligentAddToCart = intelligentAddToCart;

console.log('✅ HEB Product Transformer loaded!');
console.log('💡 Available functions:');
console.log('   extractAndTransformFromPage() - Get enhanced product data from current page');
console.log('   intelligentAddToCart() - Smart cart addition with full analysis');
console.log('   transformHEBProduct(product) - Transform raw NextJS product data');

// Auto-run on product pages
if (window.location.pathname.includes('/product-detail/')) {
    console.log('🔄 Auto-analyzing current product...');
    const result = extractAndTransformFromPage();
    if (result.success) {
        console.log('🎉 Product analysis complete! Run intelligentAddToCart() to add with insights.');
        window.currentProductAnalysis = result.data;
    }
}