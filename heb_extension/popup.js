// Popup script for HEB Shopping Agent Extension

function logResult(message, type = 'info') {
    const resultsDiv = document.getElementById('results');
    const timestamp = new Date().toLocaleTimeString();
    const color = type === 'error' ? '#dc3545' : type === 'success' ? '#28a745' : '#333';
    
    resultsDiv.innerHTML += `<div style="color: ${color}; margin-bottom: 3px;">[${timestamp}] ${message}</div>`;
    resultsDiv.scrollTop = resultsDiv.scrollHeight;
}

async function sendMessageToTab(action, data = {}) {
    try {
        const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
        
        if (!tab.url.includes('heb.com')) {
            logResult('❌ Please navigate to HEB.com first', 'error');
            return;
        }
        
        logResult(`🔄 ${action}...`, 'info');
        
        const response = await chrome.tabs.sendMessage(tab.id, { action, data });
        
        if (response && response.success) {
            logResult(`✅ ${action} successful!`, 'success');
            
            // Display specific results
            if (action === 'testCart' && response.data) {
                logResult(`📊 Cart: ${response.data.itemCount} items, $${response.data.total}`, 'success');
                if (response.data.items && response.data.items.length > 0) {
                    response.data.items.forEach(item => {
                        logResult(`   • ${item.name} (${item.quantity}x)`, 'info');
                    });
                }
            } else if (action === 'smartAddCart' && response.success) {
                logResult(response.message, 'success');
                
                if (response.productData) {
                    const product = response.productData;
                    logResult(`   📦 ${product.name}`, 'info');
                    logResult(`   🏷️ ${product.brand} ${product.isOwnBrand ? '(H-E-B)' : ''}`, 'info');
                    logResult(`   📏 Size: ${product.size}`, 'info');
                    if (product.location) {
                        logResult(`   📍 ${product.location}`, 'info');
                    }
                }
                
                if (response.pricingInsights && response.pricingInsights.length > 0) {
                    response.pricingInsights.forEach(insight => {
                        logResult(`   ${insight}`, 'success');
                    });
                }
            } else if (action === 'smartAddCart' && !response.success && response.alternatives) {
                logResult(response.error, 'error');
                logResult(`💡 Found ${response.alternatives.length} alternatives:`, 'info');
                response.alternatives.forEach((alt, i) => {
                    logResult(`   ${i + 1}. ${alt.name} (ID: ${alt.id})`, 'info');
                });
            } else if (response.message) {
                logResult(response.message, 'success');
            } else if (response.data) {
                logResult(JSON.stringify(response.data), 'info');
            }
        } else {
            const error = response?.error || 'Unknown error';
            logResult(`❌ ${action} failed: ${error}`, 'error');
        }
        
    } catch (error) {
        logResult(`❌ Error: ${error.message}`, 'error');
    }
}

// Event listeners
document.addEventListener('DOMContentLoaded', () => {
    logResult('🛒 HEB Shopping Agent ready!', 'success');
    logResult('Make sure you\'re on HEB.com and logged in', 'info');
    
    document.getElementById('test-cart').addEventListener('click', () => {
        sendMessageToTab('testCart');
    });
    
    document.getElementById('test-navigation').addEventListener('click', () => {
        sendMessageToTab('testNavigation');
    });
    
    document.getElementById('find-products').addEventListener('click', async () => {
        const response = await sendMessageToTab('findProducts');
        
        if (response && response.success && response.data.found) {
            const productList = document.getElementById('product-list');
            const productSelect = document.getElementById('product-select');
            
            // Clear existing options
            productSelect.innerHTML = '<option value="">Select a product...</option>';
            
            // Add found products (limit to first 20 for UI)
            response.data.productIds.slice(0, 20).forEach((productId, index) => {
                const option = document.createElement('option');
                option.value = productId;
                option.textContent = `Product ${index + 1}: ${productId}`;
                productSelect.appendChild(option);
            });
            
            productList.style.display = 'block';
            logResult(`✅ Found ${response.data.productIds.length} products on ${response.data.pageType}`, 'success');
        }
    });
    
    document.getElementById('add-selected-product').addEventListener('click', () => {
        const productSelect = document.getElementById('product-select');
        const selectedProductId = productSelect.value;
        
        if (!selectedProductId) {
            logResult('❌ Please select a product first', 'error');
            return;
        }
        
        if (confirm(`⚠️ Add product ${selectedProductId} to your actual cart?`)) {
            // Use a default SKU ID or try to find one
            sendMessageToTab('testAddCart', { 
                productId: selectedProductId, 
                skuId: '22555800000', // Default SKU - would need to be found dynamically
                quantity: 1 
            });
        }
    });
    
    document.getElementById('smart-add-cart').addEventListener('click', () => {
        if (confirm('🧠 Smart add current product to cart?\n\nThis will auto-detect the product and SKU from the current page.')) {
            sendMessageToTab('smartAddCart');
        }
    });
    
    document.getElementById('test-add-cart').addEventListener('click', () => {
        if (confirm('⚠️ This will add an item to your actual HEB cart! Continue?')) {
            sendMessageToTab('testAddCart');
        }
    });
});