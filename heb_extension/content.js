// Content script for HEB Shopping Agent Extension
console.log('🛒 HEB Shopping Agent Extension loaded');

// Inject our main script into the page context
function injectScript() {
    const script = document.createElement('script');
    script.src = chrome.runtime.getURL('injected.js');
    script.onload = function() {
        this.remove();
    };
    (document.head || document.documentElement).appendChild(script);
}

// Wait for page to be ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', injectScript);
} else {
    injectScript();
}

// Listen for messages from popup
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
    console.log('Content script received message:', request);
    
    // Forward message to injected script
    window.postMessage({
        type: 'HEB_EXTENSION_MESSAGE',
        action: request.action,
        data: request.data
    }, '*');
    
    // Listen for response from injected script
    const responseListener = (event) => {
        if (event.data && event.data.type === 'HEB_EXTENSION_RESPONSE') {
            window.removeEventListener('message', responseListener);
            sendResponse(event.data.result);
        }
    };
    
    window.addEventListener('message', responseListener);
    
    // Keep message channel open for async response
    return true;
});