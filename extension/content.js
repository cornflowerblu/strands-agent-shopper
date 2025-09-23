/**
 * HEB Shopping Agent - Content Script
 *
 * Handles DOM manipulation on HEB.com and communicates with the local Python server
 * through the background script for AI-powered shopping assistance.
 */

class HEBShoppingAgent {
  constructor() {
    this.serverAvailable = false;
    this.currentProducts = [];
    this.init();
  }

  async init() {
    const agentId = Math.random().toString(36).substr(2, 9);
    console.log(
      `🛒 HEB Shopping Agent initialized on ${window.location.href} (ID: ${agentId})`
    );

    // Store agent ID for debugging
    this.agentId = agentId;

    // Check if server is available
    this.serverAvailable = await this.checkServer();

    if (this.serverAvailable) {
      console.log(`✅ Agent ${agentId} connected to local AI server`);
      this.setupUI();
    } else {
      console.log(`❌ Agent ${agentId} - Local AI server not available`);
      this.showServerError();
    }
  }

  async checkServer() {
    return new Promise((resolve) => {
      chrome.runtime.sendMessage({ action: "checkServer" }, (response) => {
        resolve(response === true);
      });
    });
  }

  setupUI() {
    // Add floating action button for agent controls
    this.createFloatingButton();

    // Enhance search results if on search page
    if (window.location.pathname.includes("/search")) {
      this.enhanceSearchResults();
    }

    // Enhance product pages
    if (window.location.pathname.includes("/product-detail")) {
      this.enhanceProductPage();
    }
  }

  createFloatingButton() {
    const button = document.createElement("div");
    button.id = "heb-agent-button";
    button.innerHTML = "🤖";
    button.title = "HEB Shopping Agent";
    button.style.cssText = `
      position: fixed;
      top: 20px;
      right: 20px;
      width: 50px;
      height: 50px;
      background: #e31837;
      color: white;
      border-radius: 50%;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 24px;
      cursor: pointer;
      z-index: 10000;
      box-shadow: 0 4px 12px rgba(0,0,0,0.3);
      transition: transform 0.2s;
    `;

    button.addEventListener("click", () => this.showAgentPanel());
    button.addEventListener("mouseenter", () => {
      button.style.transform = "scale(1.1)";
    });
    button.addEventListener("mouseleave", () => {
      button.style.transform = "scale(1)";
    });

    document.body.appendChild(button);
  }

  showAgentPanel() {
    // Create or show agent control panel
    let panel = document.getElementById("heb-agent-panel");

    if (!panel) {
      panel = document.createElement("div");
      panel.id = "heb-agent-panel";
      panel.innerHTML = `
        <div class="agent-header">
          <h3>🤖 HEB Shopping Agent</h3>
          <button id="close-panel">×</button>
        </div>
        <div class="agent-content">
          <div class="agent-section">
            <h4>Quick Actions</h4>
            <button id="extract-products">Extract Products</button>
            <button id="smart-search">Smart Search</button>
            <button id="load-grocery-plan">Load Plan</button>
          </div>
          <div class="agent-section">
            <h4>Current Page</h4>
            <div id="page-info">Analyzing...</div>
          </div>
          <div class="agent-section">
            <h4>AI Status</h4>
            <div id="ai-status">Connected ✅</div>
          </div>
        </div>
      `;

      panel.style.cssText = `
        position: fixed;
        top: 80px;
        right: 20px;
        width: 300px;
        background: white;
        border: 1px solid #ddd;
        border-radius: 8px;
        box-shadow: 0 8px 24px rgba(0,0,0,0.2);
        z-index: 10001;
        font-family: Arial, sans-serif;
      `;

      document.body.appendChild(panel);

      // Add event listeners
      panel.querySelector("#close-panel").addEventListener("click", () => {
        panel.style.display = "none";
      });

      panel.querySelector("#extract-products").addEventListener("click", () => {
        this.extractProducts();
      });

      panel.querySelector("#smart-search").addEventListener("click", () => {
        this.performSmartSearch();
      });

      panel
        .querySelector("#load-grocery-plan")
        .addEventListener("click", () => {
          this.loadGroceryPlan();
        });

      // Update page info
      this.updatePageInfo();
    } else {
      panel.style.display = panel.style.display === "none" ? "block" : "none";
    }
  }

  updatePageInfo() {
    const pageInfo = document.getElementById("page-info");
    if (!pageInfo) return;

    const path = window.location.pathname;
    let info = "";

    if (path.includes("/search")) {
      const query = new URLSearchParams(window.location.search).get("q");
      info = `Search Results for: "${query}"`;
    } else if (path.includes("/product-detail")) {
      const productName =
        document.querySelector("h1")?.textContent || "Unknown Product";
      info = `Product: ${productName}`;
    } else if (path.includes("/cart")) {
      info = "Shopping Cart";
    } else {
      info = "HEB Home Page";
    }

    pageInfo.textContent = info;
  }

  async extractProducts() {
    console.log("🔍 Extracting products from current page...");
    console.log("Current URL:", window.location.href);
    console.log("Page type:", window.location.pathname);

    const products = [];

    // Try different selectors for product containers
    const productSelectors = [
      '[data-testid="product-tile"]',
      ".product-tile",
      ".product-card",
      "[data-product-id]",
    ];

    for (const selector of productSelectors) {
      const elements = document.querySelectorAll(selector);
      if (elements.length > 0) {
        console.log(
          `Found ${elements.length} products using selector: ${selector}`
        );

        elements.forEach((element, index) => {
          if (index >= 20) return; // Limit to 20 products

          const product = this.extractProductData(element);
          if (product.id && product.name) {
            products.push(product);
          }
        });
        break;
      }
    }

    if (products.length === 0) {
      // Fallback: extract from __NEXT_DATA__
      const nextDataScript = document.getElementById("__NEXT_DATA__");
      if (nextDataScript) {
        try {
          const nextData = JSON.parse(nextDataScript.textContent);
          const pageProps = nextData.props?.pageProps || {};

          // Look for products in the layout structure (matches Python implementation)
          const layout = pageProps.layout;
          if (layout && layout.visualComponents) {
            console.log(
              "Found layout.visualComponents, extracting products..."
            );

            for (const component of layout.visualComponents) {
              if (component.items && Array.isArray(component.items)) {
                console.log(
                  `Found ${component.items.length} items in component`
                );

                component.items.slice(0, 20).forEach((item) => {
                  if (item.id && item.displayName) {
                    // Extract price (prefer CURBSIDE, fallback to ONLINE) - matches Python logic
                    let price = null;
                    if (item.skus && item.skus.length > 0) {
                      const firstSku = item.skus[0];
                      // Debug: uncomment to see price structure
                      // console.log(`Price debug for ${item.displayName}:`, {
                      //   skuId: firstSku.id,
                      //   contextPrices: firstSku.contextPrices,
                      // });

                      if (
                        firstSku.contextPrices &&
                        firstSku.contextPrices.length > 0
                      ) {
                        const contextPrices = firstSku.contextPrices;

                        // Look for CURBSIDE price first, then ONLINE, then any
                        const curbsidePrice = contextPrices.find(
                          (cp) => cp.context === "CURBSIDE"
                        );
                        const onlinePrice = contextPrices.find(
                          (cp) => cp.context === "ONLINE"
                        );
                        const priceInfo =
                          curbsidePrice || onlinePrice || contextPrices[0];

                        // console.log(`Selected price info:`, priceInfo);

                        if (priceInfo) {
                          // Get sale price if on sale, otherwise list price
                          if (
                            priceInfo.isOnSale &&
                            priceInfo.salePrice &&
                            priceInfo.salePrice.amount
                          ) {
                            price = priceInfo.salePrice.amount;
                          } else if (
                            priceInfo.listPrice &&
                            priceInfo.listPrice.amount
                          ) {
                            price = priceInfo.listPrice.amount;
                          }

                          // console.log(`Extracted price: ${price} for ${item.displayName}`);
                        }
                      } else {
                        // Fallback: check for other price fields
                        // console.log(`No contextPrices found, checking other fields for ${item.displayName}`);
                        if (firstSku.price) {
                          price = firstSku.price;
                        } else if (firstSku.amount) {
                          price = firstSku.amount;
                        }
                      }
                    }

                    // Extract image URL (prefer SMALL size)
                    let imageUrl = null;
                    if (
                      item.productImageUrls &&
                      item.productImageUrls.length > 0
                    ) {
                      const smallImage = item.productImageUrls.find(
                        (img) => img.size === "SMALL"
                      );
                      imageUrl = smallImage
                        ? smallImage.url
                        : item.productImageUrls[0].url;
                    }

                    products.push({
                      id: item.id,
                      name: item.displayName,
                      price: price,
                      brand: item.brand?.name,
                      category: item.fullCategoryHierarchy,
                      in_stock: item.inventory?.inventoryState === "IN_STOCK",
                      product_url: item.productPageURL,
                      image_url: imageUrl,
                      size: item.skus?.[0]?.customerFriendlySize,
                      sku_id: item.skus?.[0]?.id,
                    });
                  }
                });

                if (products.length > 0) break; // Found products, stop looking
              }
            }
          }

          // Fallback: try other locations if layout approach didn't work
          if (products.length === 0) {
            const productArrays = [
              pageProps.initialData?.items,
              pageProps.searchResults?.items,
              pageProps.products,
              pageProps.items,
            ].filter(Boolean);

            for (const productArray of productArrays) {
              if (Array.isArray(productArray)) {
                productArray.slice(0, 20).forEach((item) => {
                  if (item.id && item.displayName) {
                    products.push({
                      id: item.id,
                      name: item.displayName,
                      price: item.skus?.[0]?.contextPrices?.[0]?.amount,
                      brand: item.brand?.name,
                      category: item.categoryHierarchy,
                      in_stock: item.inventory?.inventoryState === "IN_STOCK",
                      product_url: item.productPageURL,
                    });
                  }
                });
                break;
              }
            }
          }
        } catch (e) {
          console.error("Error parsing __NEXT_DATA__:", e);
        }
      }
    }

    this.currentProducts = products;
    console.log(`✅ Extracted ${products.length} products:`, products);

    // Update UI with detailed info
    const pageInfo = document.getElementById("page-info");
    if (pageInfo) {
      if (products.length > 0) {
        const sampleProduct = products[0];
        pageInfo.innerHTML = `
          <strong>Extracted ${products.length} products ✅</strong><br>
          <small>Sample: ${sampleProduct.name}</small><br>
          <small>Brand: ${sampleProduct.brand || "N/A"}</small><br>
          <small>Price: $${sampleProduct.price || "N/A"}</small><br>
          <small>Ready for AI processing</small>
        `;
      } else {
        pageInfo.innerHTML = `
          <strong>No products found ❌</strong><br>
          <small>Try navigating to a search results page</small>
        `;
      }
    }

    // Show success notification
    if (products.length > 0) {
      this.showNotification(
        `✅ Extracted ${products.length} products from page`,
        "success"
      );
    } else {
      this.showNotification("❌ No products found on this page", "error");
    }

    return products;
  }

  extractProductData(element) {
    // Extract product data from DOM element
    const product = {
      id: null,
      name: "",
      price: null,
      brand: null,
      category: null,
      in_stock: true,
      product_url: null,
    };

    // Try to get product ID
    product.id =
      element.getAttribute("data-product-id") ||
      element.getAttribute("data-testid")?.replace("product-tile-", "") ||
      element
        .querySelector("[data-product-id]")
        ?.getAttribute("data-product-id");

    // Try to get product name
    const nameSelectors = [
      "h3",
      "h4",
      ".product-name",
      '[data-testid="product-name"]',
      "a[aria-label]",
    ];
    for (const selector of nameSelectors) {
      const nameElement = element.querySelector(selector);
      if (nameElement) {
        product.name =
          nameElement.textContent?.trim() ||
          nameElement.getAttribute("aria-label")?.trim();
        if (product.name) break;
      }
    }

    // Try to get price
    const priceSelectors = [
      ".price",
      '[data-testid="price"]',
      ".product-price",
    ];
    for (const selector of priceSelectors) {
      const priceElement = element.querySelector(selector);
      if (priceElement) {
        const priceText = priceElement.textContent?.replace(/[^0-9.]/g, "");
        if (priceText) {
          product.price = parseFloat(priceText);
          break;
        }
      }
    }

    // Try to get product URL
    const linkElement = element.querySelector('a[href*="/product-detail"]');
    if (linkElement) {
      product.product_url = linkElement.getAttribute("href");
    }

    return product;
  }

  async performSmartSearch() {
    const query = prompt("Enter search query:");
    if (!query) return;

    console.log(`🔍 Performing smart search for: "${query}"`);

    try {
      const response = await this.sendMessage("searchProducts", {
        query,
        maxResults: 20,
      });

      if (response.error) {
        alert(`Search failed: ${response.error}`);
        return;
      }

      console.log("🤖 AI Search Results:", response);

      // Display results in panel
      const pageInfo = document.getElementById("page-info");
      if (pageInfo) {
        pageInfo.innerHTML = `
          <strong>AI Search Results</strong><br>
          Query: "${query}"<br>
          Found: ${response.products_found} products<br>
          Source: ${response.source}<br>
          <small>Check console for details</small>
        `;
      }
    } catch (error) {
      console.error("Smart search failed:", error);
      alert(`Smart search failed: ${error.message}`);
    }
  }

  async loadGroceryPlan() {
    const planPath = prompt(
      "Enter grocery plan path:",
      "examples/grocery.json"
    );
    if (!planPath) return;

    console.log(`📋 Loading grocery plan: ${planPath}`);

    try {
      const response = await this.sendMessage("loadPlan", { planPath });

      if (response.error) {
        alert(`Plan loading failed: ${response.error}`);
        return;
      }

      console.log("📋 Plan loaded successfully:", response);

      // Update UI
      const pageInfo = document.getElementById("page-info");
      if (pageInfo) {
        pageInfo.innerHTML = `
          <strong>Plan Loaded ✅</strong><br>
          Items: ${response.plan_info.items_count}<br>
          Recipes: ${response.plan_info.recipe_count}<br>
          Session: ${response.session_info.session_id.slice(0, 8)}...<br>
          <button id="start-workflow" style="margin-top: 8px; padding: 4px 8px; background: #28a745; color: white; border: none; border-radius: 4px; cursor: pointer;">🚀 Start Coordinated Workflow</button>
        `;
        
        // Add workflow button handler
        document.getElementById("start-workflow").addEventListener("click", () => {
          this.startCoordinatedWorkflow();
        });
      }
    } catch (error) {
      console.error("Plan loading failed:", error);
      alert(`Plan loading failed: ${error.message}`);
    }
  }

  async startCoordinatedWorkflow() {
    console.log("🚀 [CONTENT] Starting coordinated workflow...");
    console.log("📊 [CONTENT] Current page URL:", window.location.href);
    
    try {
      // Show progress indicator
      const pageInfo = document.getElementById("page-info");
      if (pageInfo) {
        console.log("📝 [CONTENT] Updating page info with workflow status");
        pageInfo.innerHTML = `
          <strong>🚀 Workflow Running...</strong><br>
          <div style="margin: 8px 0;">
            <div style="background: #f0f0f0; border-radius: 4px; height: 8px;">
              <div id="progress-bar" style="background: #28a745; height: 8px; border-radius: 4px; width: 0%; transition: width 0.3s;"></div>
            </div>
          </div>
          <div id="workflow-status">Initializing workflow orchestrator...</div>
          <button id="cancel-workflow" style="margin-top: 8px; padding: 4px 8px; background: #dc3545; color: white; border: none; border-radius: 4px; cursor: pointer;">Cancel</button>
        `;
      } else {
        console.warn("⚠️ [CONTENT] Page info element not found");
      }

      // Start the coordinated workflow
      console.log("📤 [CONTENT] About to send executeCoordinatedWorkflow message to background");
      const response = await this.sendMessage("executeCoordinatedWorkflow", {});
      console.log("📥 [CONTENT] Received response from background:", response);

      if (response.error) {
        console.error("❌ [CONTENT] Workflow response contains error:", response.error);
        this.showWorkflowError(response.error);
        return;
      }

      console.log("🎉 [CONTENT] Coordinated workflow completed successfully:", response);
      this.showWorkflowResults(response);

    } catch (error) {
      console.error("❌ [CONTENT] Coordinated workflow failed with exception:", error);
      console.error("❌ [CONTENT] Error stack:", error.stack);
      this.showWorkflowError(error.message);
    }
  }

  showWorkflowResults(response) {
    const pageInfo = document.getElementById("page-info");
    if (pageInfo) {
      const result = response.workflow_result || {};
      const sessionSummary = result.session_summary || {};
      
      pageInfo.innerHTML = `
        <strong>🎉 Workflow Complete!</strong><br>
        <div style="margin: 8px 0; padding: 8px; background: #f8f9fa; border-radius: 4px; font-size: 12px;">
          <div><strong>Items:</strong> ${sessionSummary.total_items || 0} total, ${sessionSummary.completed_items || 0} completed</div>
          <div><strong>Success Rate:</strong> ${Math.round(sessionSummary.completion_rate || 0)}%</div>
          <div><strong>Duration:</strong> ${Math.round((result.execution_time?.total_duration_minutes || 0) * 60)}s</div>
          <div><strong>Checkpoints:</strong> ${result.processing_summary?.checkpoints_created || 0}</div>
        </div>
        <button id="view-details" style="margin-top: 4px; padding: 4px 8px; background: #007bff; color: white; border: none; border-radius: 4px; cursor: pointer;">View Details</button>
        <button id="new-workflow" style="margin-left: 4px; padding: 4px 8px; background: #28a745; color: white; border: none; border-radius: 4px; cursor: pointer;">New Plan</button>
      `;
      
      // Add button handlers
      document.getElementById("view-details").addEventListener("click", () => {
        console.log("Full workflow results:", response);
        alert("Check console for detailed workflow results");
      });
      
      document.getElementById("new-workflow").addEventListener("click", () => {
        this.loadGroceryPlan();
      });
    }
  }

  showWorkflowError(error) {
    const pageInfo = document.getElementById("page-info");
    if (pageInfo) {
      pageInfo.innerHTML = `
        <strong>❌ Workflow Failed</strong><br>
        <div style="margin: 8px 0; padding: 8px; background: #f8d7da; border-radius: 4px; font-size: 12px; color: #721c24;">
          ${error}
        </div>
        <button id="retry-workflow" style="margin-top: 4px; padding: 4px 8px; background: #ffc107; color: black; border: none; border-radius: 4px; cursor: pointer;">Retry</button>
        <button id="new-plan" style="margin-left: 4px; padding: 4px 8px; background: #28a745; color: white; border: none; border-radius: 4px; cursor: pointer;">New Plan</button>
      `;
      
      // Add button handlers
      document.getElementById("retry-workflow").addEventListener("click", () => {
        this.startCoordinatedWorkflow();
      });
      
      document.getElementById("new-plan").addEventListener("click", () => {
        this.loadGroceryPlan();
      });
    }
  }

  sendMessage(action, data = {}) {
    console.log(`📤 [CONTENT] Sending message to background: ${action}`, data);
    return new Promise((resolve) => {
      chrome.runtime.sendMessage({ action, ...data }, (response) => {
        console.log(`📥 [CONTENT] Received response for ${action}:`, response);
        if (chrome.runtime.lastError) {
          console.error(`❌ [CONTENT] Chrome runtime error for ${action}:`, chrome.runtime.lastError.message);
        }
        resolve(response);
      });
    });
  }

  showNotification(message, type = "info") {
    const notification = document.createElement("div");
    const bgColor =
      type === "success" ? "#28a745" : type === "error" ? "#dc3545" : "#007bff";

    notification.style.cssText = `
      position: fixed;
      top: 80px;
      right: 20px;
      background: ${bgColor};
      color: white;
      padding: 12px 16px;
      border-radius: 6px;
      z-index: 10002;
      font-family: Arial, sans-serif;
      font-size: 14px;
      max-width: 300px;
      box-shadow: 0 4px 12px rgba(0,0,0,0.2);
      animation: slideIn 0.3s ease-out;
    `;

    notification.innerHTML = message;
    document.body.appendChild(notification);

    // Auto-hide after 3 seconds
    setTimeout(() => {
      notification.style.animation = "slideOut 0.3s ease-in";
      setTimeout(() => notification.remove(), 300);
    }, 3000);
  }

  showServerError() {
    const errorDiv = document.createElement("div");
    errorDiv.style.cssText = `
      position: fixed;
      top: 20px;
      right: 20px;
      background: #ff4444;
      color: white;
      padding: 15px;
      border-radius: 8px;
      z-index: 10000;
      font-family: Arial, sans-serif;
      max-width: 300px;
    `;
    errorDiv.innerHTML = `
      <strong>⚠️ HEB Shopping Agent</strong><br>
      Local server not available.<br>
      <small>Run: python server.py</small>
    `;

    document.body.appendChild(errorDiv);

    // Auto-hide after 5 seconds
    setTimeout(() => {
      errorDiv.remove();
    }, 5000);
  }

  enhanceSearchResults() {
    // Add AI enhancement buttons to search results
    console.log("🔍 Enhancing search results page");

    // Add "Analyze with AI" button to search bar area
    const searchContainer = document.querySelector(
      '[data-testid="search-bar"]'
    )?.parentElement;
    if (searchContainer) {
      const aiButton = document.createElement("button");
      aiButton.textContent = "🤖 Analyze Results";
      aiButton.style.cssText = `
        margin-left: 10px;
        padding: 8px 16px;
        background: #e31837;
        color: white;
        border: none;
        border-radius: 4px;
        cursor: pointer;
      `;

      aiButton.addEventListener("click", async () => {
        const products = await this.extractProducts();
        if (products.length > 0) {
          alert(
            `Extracted ${products.length} products. Check console for AI analysis.`
          );
        }
      });

      searchContainer.appendChild(aiButton);
    }
  }

  enhanceProductPage() {
    // Add AI analysis to product pages
    console.log("📦 Enhancing product page");

    // Add "Add with AI" button near the regular add to cart button
    const addToCartButton = document.querySelector(
      '[data-testid="add-to-cart"]'
    );
    if (addToCartButton) {
      const aiAddButton = document.createElement("button");
      aiAddButton.textContent = "🤖 Smart Add";
      aiAddButton.style.cssText = `
        margin-left: 10px;
        padding: 12px 24px;
        background: #28a745;
        color: white;
        border: none;
        border-radius: 4px;
        cursor: pointer;
      `;

      aiAddButton.addEventListener("click", () => {
        alert("AI-powered cart addition coming soon!");
      });

      addToCartButton.parentElement.appendChild(aiAddButton);
    }
  }
}

// Prevent multiple initializations
if (!window.hebAgentInitialized) {
  window.hebAgentInitialized = true;

  // Initialize the agent when the page loads
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", () => {
      window.hebAgent = new HEBShoppingAgent();
    });
  } else {
    window.hebAgent = new HEBShoppingAgent();
  }

  console.log("🛒 HEB Shopping Agent content script loaded");
} else {
  console.log("🛒 HEB Shopping Agent already initialized, skipping");
}
