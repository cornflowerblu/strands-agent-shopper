// ==UserScript==
// @name         HEB Cart Test Suite
// @namespace    http://tampermonkey.net/
// @version      1.0
// @description  Test HEB cart functionality with UI controls
// @author       You
// @match        https://www.heb.com/*
// @grant        none
// @run-at       document-end
// ==/UserScript==

(function () {
  "use strict";

  console.log("🛒 HEB Cart Test Suite Loaded");

  // Create floating test panel
  function createTestPanel() {
    const panel = document.createElement("div");
    panel.id = "heb-cart-test-panel";
    panel.innerHTML = `
            <div style="
                position: fixed;
                top: 20px;
                right: 20px;
                width: 300px;
                background: #fff;
                border: 2px solid #e60012;
                border-radius: 8px;
                box-shadow: 0 4px 12px rgba(0,0,0,0.15);
                z-index: 10000;
                font-family: Arial, sans-serif;
                font-size: 14px;
            ">
                <div style="
                    background: #e60012;
                    color: white;
                    padding: 10px;
                    font-weight: bold;
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                ">
                    🛒 HEB Cart Test
                    <button id="toggle-panel" style="
                        background: none;
                        border: none;
                        color: white;
                        font-size: 16px;
                        cursor: pointer;
                    ">−</button>
                </div>
                <div id="panel-content" style="padding: 15px;">
                    <div style="margin-bottom: 10px;">
                        <button id="test-cart-summary" style="
                            width: 100%;
                            padding: 8px;
                            margin-bottom: 5px;
                            background: #28a745;
                            color: white;
                            border: none;
                            border-radius: 4px;
                            cursor: pointer;
                        ">Test Cart Summary</button>
                        
                        <button id="test-navigation" style="
                            width: 100%;
                            padding: 8px;
                            margin-bottom: 5px;
                            background: #17a2b8;
                            color: white;
                            border: none;
                            border-radius: 4px;
                            cursor: pointer;
                        ">Test Navigation</button>
                        
                        <button id="test-add-to-cart" style="
                            width: 100%;
                            padding: 8px;
                            margin-bottom: 10px;
                            background: #dc3545;
                            color: white;
                            border: none;
                            border-radius: 4px;
                            cursor: pointer;
                        ">⚠️ Add Test Item</button>
                    </div>
                    
                    <div style="
                        background: #f8f9fa;
                        padding: 8px;
                        border-radius: 4px;
                        font-size: 12px;
                        max-height: 150px;
                        overflow-y: auto;
                    " id="test-results">
                        Ready to test...
                    </div>
                    
                    <div style="margin-top: 10px; font-size: 11px; color: #666;">
                        Check browser console for detailed logs
                    </div>
                </div>
            </div>
        `;

    document.body.appendChild(panel);

    // Toggle panel
    document
      .getElementById("toggle-panel")
      .addEventListener("click", function () {
        const content = document.getElementById("panel-content");
        const button = this;
        if (content.style.display === "none") {
          content.style.display = "block";
          button.textContent = "−";
        } else {
          content.style.display = "none";
          button.textContent = "+";
        }
      });

    return panel;
  }

  // Log to both console and panel
  function logResult(message, type = "info") {
    console.log(message);

    const resultsDiv = document.getElementById("test-results");
    if (resultsDiv) {
      const timestamp = new Date().toLocaleTimeString();
      const color =
        type === "error" ? "#dc3545" : type === "success" ? "#28a745" : "#333";
      resultsDiv.innerHTML += `<div style="color: ${color}; margin-bottom: 3px;">[${timestamp}] ${message}</div>`;
      resultsDiv.scrollTop = resultsDiv.scrollHeight;
    }
  }

  // GraphQL helper function
  async function makeHEBGraphQLRequest(operationName, variables, sha256Hash) {
    const payload = [
      {
        operationName: operationName,
        variables: variables,
        extensions: {
          persistedQuery: {
            version: 1,
            sha256Hash: sha256Hash,
          },
        },
      },
    ];

    try {
      const response = await fetch("/graphql", {
        method: "POST",
        headers: {
          accept: "*/*",
          "accept-language": "en-US,en;q=0.9",
          "apollographql-client-name": "WebPlatform-Solar (Production)",
          "apollographql-client-version":
            "3fcd8471541656bcf4c8a7ff278038538927acf8",
          "content-type": "application/json",
          "sec-fetch-dest": "empty",
          "sec-fetch-mode": "cors",
          "sec-fetch-site": "same-origin",
        },
        credentials: "include",
        body: JSON.stringify(payload),
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const data = await response.json();
      return { success: true, data: data };
    } catch (error) {
      return { success: false, error: error.message };
    }
  }

  // Test functions
  async function testCartSummary() {
    logResult("🛒 Testing cart summary...", "info");

    const result = await makeHEBGraphQLRequest(
      "cartEstimated",
      { userIsLoggedIn: true },
      "3520fb627eee75bb3af95250b9617da9276c2b5ba474259a6e6677db83bb93f0"
    );

    if (result.success) {
      logResult("✅ Cart summary successful!", "success");

      if (result.data && result.data.length > 0) {
        const cartData = result.data[0];

        if (cartData.errors) {
          logResult(
            `❌ GraphQL errors: ${JSON.stringify(cartData.errors)}`,
            "error"
          );
        } else if (cartData.data && cartData.data.cartEstimated) {
          const cart = cartData.data.cartEstimated;
          const items = cart.items || [];
          const totals = cart.totals || {};

          logResult(`📊 Cart has ${items.length} items`, "success");

          if (totals.total) {
            logResult(`💰 Cart total: $${totals.total.amount}`, "success");
          }
        } else {
          logResult("⚠️ No cart data in response", "error");
        }
      }
    } else {
      logResult(`❌ Cart summary failed: ${result.error}`, "error");
    }
  }

  async function testNavigation() {
    logResult("🧭 Testing shop navigation...", "info");

    const result = await makeHEBGraphQLRequest(
      "ShopNavigation",
      {},
      "0e669423cef683226cb8eb295664619c8e0f95945734e0a458095f51ee89efb3"
    );

    if (result.success) {
      logResult("✅ Navigation successful!", "success");
    } else {
      logResult(`❌ Navigation failed: ${result.error}`, "error");
    }
  }

  async function testAddToCart() {
    if (
      !confirm(
        "⚠️ WARNING: This will add an item to your actual HEB cart!\n\nProduct: Test Item\nAre you sure you want to proceed?"
      )
    ) {
      logResult("❌ Add to cart cancelled by user", "info");
      return;
    }

    logResult("🛒 Adding test item to cart...", "info");

    const result = await makeHEBGraphQLRequest(
      "cartItemV2",
      {
        userIsLoggedIn: true,
        productId: "11421025", // Your working example
        skuId: "22555800000", // Your working example
        quantity: 1,
      },
      "04d3d47d318eb4ea06de18b3cbc0583b6ef2ffa06ff906dfde33a8cf6bc8ad7b"
    );

    if (result.success) {
      logResult("✅ Item added to cart!", "success");

      if (result.data && result.data.length > 0) {
        const cartData = result.data[0];

        if (cartData.errors) {
          logResult(
            `❌ GraphQL errors: ${JSON.stringify(cartData.errors)}`,
            "error"
          );
        } else {
          logResult("🎉 Cart addition successful!", "success");

          // Refresh cart summary
          setTimeout(() => testCartSummary(), 1000);
        }
      }
    } else {
      logResult(`❌ Add to cart failed: ${result.error}`, "error");
    }
  }

  // Initialize when page loads
  function initialize() {
    console.log("🔧 Initializing HEB Cart Test Suite...");

    // Check if we're on HEB
    if (!window.location.hostname.includes("heb.com")) {
      console.log("❌ Not on HEB.com, skipping panel creation");
      return;
    }

    // Remove existing panel if any
    const existingPanel = document.getElementById("heb-cart-test-panel");
    if (existingPanel) {
      existingPanel.remove();
    }

    try {
      const panel = createTestPanel();
      console.log("✅ Panel created successfully");

      // Attach event listeners with error handling
      setTimeout(() => {
        try {
          const summaryBtn = document.getElementById("test-cart-summary");
          const navBtn = document.getElementById("test-navigation");
          const cartBtn = document.getElementById("test-add-to-cart");

          if (summaryBtn) summaryBtn.addEventListener("click", testCartSummary);
          if (navBtn) navBtn.addEventListener("click", testNavigation);
          if (cartBtn) cartBtn.addEventListener("click", testAddToCart);

          logResult("🚀 HEB Cart Test Suite ready!", "success");
          logResult("Click buttons above to test functionality", "info");

          console.log("✅ Event listeners attached");
        } catch (e) {
          console.error("❌ Error attaching event listeners:", e);
        }
      }, 500);
    } catch (e) {
      console.error("❌ Error creating panel:", e);

      // Fallback: just make functions available in console
      console.log("📋 Panel failed, but functions are available in console:");
      console.log("   testCartSummary()");
      console.log("   testNavigation()");
      console.log("   testAddToCart()");
    }

    // Always make functions available globally for console use
    window.testCartSummary = testCartSummary;
    window.testNavigation = testNavigation;
    window.testAddToCart = testAddToCart;
    window.makeHEBGraphQLRequest = makeHEBGraphQLRequest;

    console.log("✅ Functions available in console");
  }

  // Multiple initialization strategies
  function tryInitialize() {
    console.log("🚀 HEB Cart Test Suite attempting initialization...");

    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", initialize);
    } else {
      initialize();
    }

    // Backup initialization after 3 seconds
    setTimeout(() => {
      if (!document.getElementById("heb-cart-test-panel")) {
        console.log("🔄 Backup initialization...");
        initialize();
      }
    }, 3000);

    // Another backup after 5 seconds
    setTimeout(() => {
      if (!document.getElementById("heb-cart-test-panel")) {
        console.log("🔄 Final backup initialization...");
        initialize();
      }
    }, 5000);
  }

  // Start initialization
  tryInitialize();
})();
