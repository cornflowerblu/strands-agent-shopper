# HEB Shopping Agent - Extension Setup

## 🚀 **Quick Start Guide**

### **1. Install Dependencies**

```bash
# Install FastAPI and uvicorn for the local server
pip install fastapi uvicorn

# Or install all dependencies
pip install -e ".[server]"
```

### **2. Start the Local Server**

```bash
# Start the AI server (with AWS Bedrock)
python server.py

# Server will run on http://localhost:8000
# API docs available at http://localhost:8000/docs
```

### **3. Install Browser Extension**

#### **Chrome/Edge:**

1. Open `chrome://extensions/`
2. Enable "Developer mode" (top right)
3. Click "Load unpacked"
4. Select the `extension/` folder
5. Extension should appear with 🛒🤖 icon

#### **Firefox:**

1. Open `about:debugging`
2. Click "This Firefox"
3. Click "Load Temporary Add-on"
4. Select `extension/manifest.json`

### **4. Test the Setup**

1. **Check Server Status:**

   ```bash
   curl http://localhost:8000/health
   # Should return: {"server": "healthy", "agent": "ready", ...}
   ```

2. **Open HEB.com:**

   - Navigate to https://www.heb.com
   - You should see a floating 🤖 button (top right)
   - Extension popup should show "🟢 Server Connected"

3. **Test Basic Features:**
   - Click the 🤖 floating button
   - Try "Extract Products" on a search page
   - Try "Smart Search" with a query like "eggs"

## 🔧 **Architecture Overview**

```
Browser Extension          Local Python Server
┌─────────────────┐       ┌──────────────────┐
│  HEB.com DOM    │◄─────►│  FastAPI Server  │
│  - Extract data │       │  - AI Processing │
│  - Cart ops     │       │  - AWS Bedrock   │
│  - User auth    │       │  - Preferences   │
└─────────────────┘       └──────────────────┘
```

### **Communication Flow:**

1. Extension extracts product data from HEB.com DOM
2. Sends data to local server via HTTP API
3. Server processes with AI (Bedrock Nova Pro)
4. Server applies shopping preferences and policies
5. Returns AI recommendations to extension
6. Extension executes cart operations in browser

## 🛠️ **API Endpoints**

### **Server Endpoints:**

- `GET /health` - Server health check
- `POST /api/search` - AI-powered product search
- `POST /api/process-item` - Process item with preferences
- `POST /api/load-plan` - Load grocery plan
- `GET /api/preferences` - Get shopping preferences
- `GET /api/session/status` - Get session status

### **Extension Messages:**

- `checkServer` - Check if server is running
- `searchProducts` - Perform smart search
- `processItem` - Process item with AI
- `loadPlan` - Load grocery plan
- `getPreferences` - Get current preferences

## 🎯 **Usage Examples**

### **1. Smart Product Search**

```javascript
// Extension sends to server:
{
  "action": "searchProducts",
  "query": "organic eggs",
  "maxResults": 20
}

// Server responds with AI-enhanced results:
{
  "status": "success",
  "products_found": 15,
  "source": "graphql_api",
  "products": [...]
}
```

### **2. Process Item with Preferences**

```javascript
// Extension sends extracted products:
{
  "action": "processItem",
  "itemName": "English cucumbers",
  "category": "produce",
  "products": [...],
  "quantity": 3
}

// Server applies AI preferences:
{
  "status": "success",
  "best_match": {...},
  "requires_confirmation": false,
  "preference_applied": true
}
```

## 🔍 **Troubleshooting**

### **Server Issues:**

```bash
# Check if server is running
curl http://localhost:8000/health

# Check AWS credentials
aws sts get-caller-identity --profile rourich

# Check logs
python server.py  # Look for startup errors
```

### **Extension Issues:**

1. **Extension not loading:**

   - Check `chrome://extensions/` for errors
   - Reload extension after code changes

2. **Server connection failed:**

   - Ensure server is running on port 8000
   - Check browser console for CORS errors

3. **No floating button on HEB.com:**
   - Check if content script loaded (browser console)
   - Refresh the HEB.com page

### **Common Fixes:**

```bash
# Restart server with debug logging
python server.py --log-level debug

# Reload extension
# Go to chrome://extensions/ and click reload

# Clear extension storage
# Extension popup → Developer tools → Application → Storage
```

## 🚀 **Next Steps**

1. **Test with Real Grocery Plan:**

   ```bash
   # Load the example plan
   curl -X POST http://localhost:8000/api/load-plan \
     -H "Content-Type: application/json" \
     -d '{"plan_path": "examples/grocery.json"}'
   ```

2. **Try Advanced Features:**

   - Load grocery plan via extension popup
   - Extract products from HEB search results
   - Test preference application with feta/salmon items

3. **Customize Preferences:**
   - Modify `examples/grocery.json` preferences
   - Test different budget modes and substitution policies

## 🎉 **You're Ready!**

The extension and server are now connected. The AI agent can:

- ✅ Extract products from HEB.com pages
- ✅ Apply shopping preferences intelligently
- ✅ Make AI-powered product recommendations
- ✅ Handle confirmation workflows
- ✅ Bypass robots.txt restrictions

Navigate to HEB.com and start shopping with AI assistance! 🛒🤖
