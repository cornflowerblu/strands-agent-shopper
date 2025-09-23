/**
 * HEB Shopping Agent - Background Script
 * 
 * Handles communication between content script and local Python server.
 */

const SERVER_URL = 'http://localhost:8000';

// Check if local server is running
async function checkServerHealth() {
  try {
    const response = await fetch(`${SERVER_URL}/health`);
    const data = await response.json();
    return data.server === 'healthy';
  } catch (error) {
    console.log('Server not available:', error.message);
    return false;
  }
}

// Communicate with local Python server
async function callServer(endpoint, data = null) {
  console.log(`🌐 [BACKGROUND] Calling server endpoint: ${endpoint}`);
  console.log(`📊 [BACKGROUND] Request method: ${data ? 'POST' : 'GET'}`);
  if (data) {
    console.log('📦 [BACKGROUND] Request data:', data);
  }
  
  try {
    const options = {
      method: data ? 'POST' : 'GET',
      headers: {
        'Content-Type': 'application/json',
      }
    };
    
    if (data) {
      options.body = JSON.stringify(data);
    }
    
    console.log(`🔗 [BACKGROUND] Making fetch request to: ${SERVER_URL}${endpoint}`);
    const response = await fetch(`${SERVER_URL}${endpoint}`, options);
    
    console.log(`📡 [BACKGROUND] Server response status: ${response.status} ${response.statusText}`);
    
    if (!response.ok) {
      const errorText = await response.text();
      console.error(`❌ [BACKGROUND] Server error response:`, errorText);
      throw new Error(`Server error: ${response.status} - ${errorText}`);
    }
    
    const responseData = await response.json();
    console.log(`✅ [BACKGROUND] Server response data:`, responseData);
    return responseData;
  } catch (error) {
    console.error('❌ [BACKGROUND] Server communication failed:', error);
    console.error('❌ [BACKGROUND] Error type:', error.constructor.name);
    console.error('❌ [BACKGROUND] Error message:', error.message);
    if (error.stack) {
      console.error('❌ [BACKGROUND] Error stack:', error.stack);
    }
    throw error;
  }
}

// Handle messages from content script
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  console.log('📥 [BACKGROUND] Received message:', request.action, request);
  console.log('📊 [BACKGROUND] Sender tab ID:', sender.tab?.id);
  
  switch (request.action) {
    case 'checkServer':
      checkServerHealth().then(sendResponse);
      return true; // Keep message channel open for async response
      
    case 'searchProducts':
      callServer('/api/search', {
        query: request.query,
        max_results: request.maxResults || 20
      }).then(sendResponse).catch(error => {
        sendResponse({ error: error.message });
      });
      return true;
      
    case 'processItem':
      callServer('/api/process-item', {
        item_name: request.itemName,
        category: request.category,
        quantity: request.quantity,
        target_size: request.targetSize,
        products: request.products,
        notes: request.notes
      }).then(sendResponse).catch(error => {
        sendResponse({ error: error.message });
      });
      return true;
      
    case 'loadPlan':
      callServer('/api/load-plan', {
        plan_path: request.planPath
      }).then(sendResponse).catch(error => {
        sendResponse({ error: error.message });
      });
      return true;
      
    case 'getPreferences':
      callServer('/api/preferences').then(sendResponse).catch(error => {
        sendResponse({ error: error.message });
      });
      return true;
      
    case 'getSessionStatus':
      callServer('/api/session/status').then(sendResponse).catch(error => {
        sendResponse({ error: error.message });
      });
      return true;
      
    case 'executeCoordinatedWorkflow':
      console.log('🚀 [BACKGROUND] Handling executeCoordinatedWorkflow request');
      console.log('🔗 [BACKGROUND] Calling server endpoint: /api/workflow/execute');
      callServer('/api/workflow/execute', {}).then(response => {
        console.log('✅ [BACKGROUND] Server responded successfully:', response);
        sendResponse(response);
      }).catch(error => {
        console.error('❌ [BACKGROUND] Server call failed:', error);
        console.error('❌ [BACKGROUND] Error details:', error.message, error.stack);
        sendResponse({ error: error.message });
      });
      return true;
      
    case 'createWorkflowOrchestrator':
      callServer('/api/workflow/create', {
        max_parallel_items: request.maxParallelItems || 5
      }).then(sendResponse).catch(error => {
        sendResponse({ error: error.message });
      });
      return true;
      
    case 'getWorkflowCheckpoints':
      callServer('/api/workflow/checkpoints', {
        include_resolved: request.includeResolved || false
      }).then(sendResponse).catch(error => {
        sendResponse({ error: error.message });
      });
      return true;
      
    case 'resolveWorkflowCheckpoint':
      callServer('/api/workflow/checkpoint/resolve', {
        checkpoint_id: request.checkpointId,
        response: request.response
      }).then(sendResponse).catch(error => {
        sendResponse({ error: error.message });
      });
      return true;
      
    case 'processItemsParallel':
      callServer('/api/workflow/process-parallel', {
        item_names: request.itemNames,
        max_parallel: request.maxParallel || 5
      }).then(sendResponse).catch(error => {
        sendResponse({ error: error.message });
      });
      return true;
      
    default:
      console.warn('Unknown action:', request.action);
      sendResponse({ error: 'Unknown action' });
  }
});

// Extension startup
chrome.runtime.onStartup.addListener(() => {
  console.log('HEB Shopping Agent extension started');
  checkServerHealth().then(healthy => {
    if (healthy) {
      console.log('✅ Local server is running');
    } else {
      console.log('❌ Local server not available');
    }
  });
});

console.log('HEB Shopping Agent background script loaded');