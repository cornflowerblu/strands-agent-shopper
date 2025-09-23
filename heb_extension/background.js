// Background script for HEB Shopping Agent Extension

chrome.runtime.onInstalled.addListener(() => {
    console.log('🛒 HEB Shopping Agent Extension installed');
});

// Handle extension icon click
chrome.action.onClicked.addListener((tab) => {
    if (tab.url.includes('heb.com')) {
        // Extension popup will open automatically
        console.log('Opening HEB Shopping Agent on HEB.com');
    } else {
        // Navigate to HEB.com
        chrome.tabs.update(tab.id, { url: 'https://www.heb.com' });
    }
});