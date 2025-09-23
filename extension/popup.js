/**
 * HEB Shopping Agent - Popup Script
 * 
 * Handles the extension popup interface and controls.
 */

class PopupController {
  constructor() {
    this.serverConnected = false;
    this.init();
  }
  
  async init() {
    console.log('🎛️ Popup controller initialized');
    
    // Check server status
    await this.checkServerStatus();
    
    // Setup event listeners
    this.setupEventListeners();
    
    // Update UI based on current tab
    this.updateForCurrentTab();
  }
  
  async checkServerStatus() {
    try {
      const response = await this.sendMessage('checkServer');
      this.serverConnected = response === true;
      
      this.updateStatusUI();
      this.updateButtonStates();
      
    } catch (error) {
      console.error('Failed to check server status:', error);
      this.serverConnected = false;
      this.updateStatusUI();
    }
  }
  
  updateStatusUI() {
    const statusDiv = document.getElementById('status');
    const statusText = document.getElementById('status-text');
    
    if (this.serverConnected) {
      statusDiv.className = 'status connected';
      statusDiv.innerHTML = '<span>🟢 Server Connected</span><span>Ready</span>';
    } else {
      statusDiv.className = 'status disconnected';
      statusDiv.innerHTML = '<span>🔴 Server Offline</span><span>Run: python server.py</span>';
    }
  }
  
  updateButtonStates() {
    const buttons = document.querySelectorAll('.btn');
    buttons.forEach(button => {
      button.disabled = !this.serverConnected;
    });
  }
  
  setupEventListeners() {
    // Extract products button
    document.getElementById('extract-btn').addEventListener('click', () => {
      this.executeInContentScript('extractProducts');
    });
    
    // Smart search button
    document.getElementById('search-btn').addEventListener('click', () => {
      this.executeInContentScript('performSmartSearch');
    });
    
    // Load plan button
    document.getElementById('plan-btn').addEventListener('click', () => {
      this.executeInContentScript('loadGroceryPlan');
    });
    
    // Preferences button
    document.getElementById('preferences-btn').addEventListener('click', async () => {
      try {
        const response = await this.sendMessage('getPreferences');
        if (response.error) {
          alert(`Error: ${response.error}`);
        } else {
          this.showPreferences(response);
        }
      } catch (error) {
        alert(`Failed to get preferences: ${error.message}`);
      }
    });
  }
  
  async executeInContentScript(functionName) {
    try {
      // Get current active tab
      const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
      
      if (!tab.url.includes('heb.com')) {
        alert('Please navigate to HEB.com first');
        return;
      }
      
      // Execute function in content script
      const results = await chrome.scripting.executeScript({
        target: { tabId: tab.id },
        function: (funcName) => {
          console.log(`Trying to execute: ${funcName}`);
          console.log('Window.hebAgent exists:', !!window.hebAgent);
          
          // Check if agent exists and function is available
          if (window.hebAgent && typeof window.hebAgent[funcName] === 'function') {
            console.log(`Executing ${funcName}...`);
            window.hebAgent[funcName]();
            return { success: true, message: `${funcName} executed` };
          } else {
            console.error(`Function ${funcName} not available`);
            console.log('Available methods:', window.hebAgent ? Object.getOwnPropertyNames(Object.getPrototypeOf(window.hebAgent)) : 'No agent');
            return { success: false, error: `Function ${funcName} not available` };
          }
        },
        args: [functionName]
      });
      
      // Check result
      if (results && results[0] && results[0].result) {
        const result = results[0].result;
        if (!result.success) {
          alert(`Error: ${result.error}`);
          return;
        }
      }
      
      // Close popup after successful action
      window.close();
      
    } catch (error) {
      console.error('Failed to execute in content script:', error);
      alert(`Action failed: ${error.message}`);
    }
  }
  
  async updateForCurrentTab() {
    try {
      const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
      
      // Update UI based on current page
      if (tab.url.includes('heb.com')) {
        // On HEB.com - enable all features
        document.querySelector('.info').innerHTML = `
          <h4>Current Page: HEB.com ✅</h4>
          <ul>
            <li>Extract products from this page</li>
            <li>Perform AI-powered searches</li>
            <li>Load grocery plans for shopping</li>
          </ul>
        `;
      } else {
        // Not on HEB.com
        document.querySelector('.info').innerHTML = `
          <h4>Navigate to HEB.com first</h4>
          <ul>
            <li>Go to <a href="https://www.heb.com" target="_blank">heb.com</a></li>
            <li>Then use the shopping agent features</li>
          </ul>
        `;
      }
    } catch (error) {
      console.error('Failed to update for current tab:', error);
    }
  }
  
  showPreferences(preferences) {
    if (preferences.status !== 'success') {
      alert('No preferences available - load a grocery plan first');
      return;
    }
    
    const explanation = preferences.explanation;
    const prefs = explanation.shopping_preferences;
    const policies = explanation.substitution_policies;
    
    const message = `
Shopping Preferences:
• Store brands: ${prefs.store_brands}
• Budget mode: ${prefs.budget_mode}
• Human approval: ${prefs.human_approval}
• Special notes: ${prefs.special_notes.length} notes

Substitution Policies:
• Brand substitutions: ${policies.brand_substitutions}
• Size variation limit: ${policies.size_variation_limit}
• Always confirm: ${policies.always_confirm_items.join(', ')}

Active preferences: ${preferences.active_preferences_count}
Confirmation triggers: ${preferences.confirmation_triggers}
    `;
    
    alert(message);
  }
  
  sendMessage(action, data = {}) {
    return new Promise((resolve) => {
      chrome.runtime.sendMessage({ action, ...data }, resolve);
    });
  }
}

// Initialize popup when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
  new PopupController();
});

console.log('🎛️ HEB Shopping Agent popup script loaded');