# 🎯 Minimal Working Test Plan

**Goal**: Prove the complete HEB Shopping Agent works end-to-end with minimal features.

## 🏆 **Success Criteria**

✅ **Agent finds a product** (search → match → extract IDs)
✅ **Extension adds to cart** (real browser → real cart)
✅ **User confirms action** (human oversight)
✅ **End-to-end workflow** (Python agent → browser extension → HEB cart)

## 📋 **Phase 1: Core Components (DONE ✅)**

### ✅ **Python Agent Backend**
- [x] Product search functionality
- [x] GraphQL client with cart operations
- [x] Error handling and retry logic
- [x] Data models and validation
- [x] **Task 6.1 Cart functionality COMPLETED**

### ✅ **Browser Extension Frontend**
- [x] Extension manifest and structure
- [x] Content script injection
- [x] GraphQL cart operations in browser context
- [x] **Proven to work with manual console test**

## 🚀 **Phase 2: Minimal Integration (Next Steps)**

### **Step 1: Simple Extension Test (30 minutes)**
**Goal**: Get the browser extension working reliably

**Tasks**:
1. **Install extension** in Chrome
2. **Test cart operations** via extension popup
3. **Verify no bot detection** issues
4. **Document working product IDs**

**Success**: Extension can read cart and add test item

### **Step 2: Agent-Extension Bridge (1 hour)**
**Goal**: Connect Python agent to browser extension

**Tasks**:
1. **Add WebSocket/HTTP server** to Python agent
2. **Extension calls agent** for product search
3. **Agent returns product IDs** to extension
4. **Extension executes cart operations**

**Success**: Agent finds product → Extension adds to cart

### **Step 3: Single Item Workflow (30 minutes)**
**Goal**: Complete end-to-end test with one grocery item

**Tasks**:
1. **Agent searches** for "bananas"
2. **Agent finds best match** and extracts product/SKU IDs
3. **Agent sends to extension** via API
4. **Extension shows confirmation** popup
5. **User clicks "Add to Cart"**
6. **Extension executes** cart operation
7. **Success confirmation** back to agent

**Success**: One grocery item added to cart via full workflow

## 🎯 **Minimal Test Scope**

### **What to Include**:
- ✅ **Single product search** ("bananas")
- ✅ **Basic product matching** (first result)
- ✅ **Simple cart addition** (no substitutions)
- ✅ **User confirmation** (popup button)
- ✅ **Success/failure feedback**

### **What to Skip** (for now):
- ❌ Complex grocery plans
- ❌ Substitution logic
- ❌ Multiple items
- ❌ Recipe mapping
- ❌ Advanced error handling
- ❌ Artifacts generation

## 🛠 **Implementation Plan**

### **Day 1: Extension Polish (2 hours)**
```bash
# 1. Fix extension loading issues
# 2. Test all cart operations
# 3. Create simple UI for testing
# 4. Document working product IDs
```

### **Day 2: Agent-Extension Bridge (3 hours)**
```bash
# 1. Add simple HTTP server to agent
# 2. Extension calls agent API
# 3. Test product search integration
# 4. End-to-end single item test
```

### **Day 3: Polish & Demo (1 hour)**
```bash
# 1. Clean up UI/UX
# 2. Add error handling
# 3. Create demo video
# 4. Document success
```

## 📊 **Success Metrics**

1. **⏱️ Speed**: Complete workflow in < 30 seconds
2. **🎯 Accuracy**: Finds correct product 90%+ of time
3. **🛒 Reliability**: Cart addition works 100% of time
4. **👤 Usability**: User can complete workflow without technical knowledge
5. **🔒 Security**: No bot detection issues

## 🎉 **Demo Scenario**

**"Add Bananas to Cart"**

1. **User opens extension** on HEB.com
2. **User types "bananas"** in search box
3. **Agent finds bananas** (Organic Bananas, $1.98/lb)
4. **Extension shows confirmation**: "Add Organic Bananas to cart?"
5. **User clicks "Yes"**
6. **Extension adds to cart** successfully
7. **User sees success message**: "✅ Added Organic Bananas to cart!"

**Total time**: < 30 seconds
**User effort**: 3 clicks
**Technical complexity**: Hidden from user

## 🚧 **Risk Mitigation**

### **Risk**: Extension doesn't load
**Mitigation**: Test in multiple browsers, fix manifest issues

### **Risk**: Bot detection blocks operations
**Mitigation**: Use real browser session, add human-like delays

### **Risk**: Product search fails
**Mitigation**: Use known working product IDs as fallback

### **Risk**: Agent-extension communication fails
**Mitigation**: Start with simple HTTP API, add WebSocket later

## 📈 **Next Steps After MVP**

1. **Multiple items** support
2. **Substitution logic** integration
3. **Grocery plan** processing
4. **Advanced error handling**
5. **Strands SDK** integration
6. **Production deployment**

---

**🎯 Focus**: Get ONE item working perfectly before adding complexity!**