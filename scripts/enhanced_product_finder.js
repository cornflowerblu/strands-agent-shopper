// Enhanced Product ID Finder - Run this on any HEB page
console.log("🔍 Enhanced HEB Product ID Finder");

function findProductIds() {
  console.log("🔎 Searching for product IDs in multiple locations...");

  const results = {
    productIds: new Set(),
    skuIds: new Set(),
    sources: [],
  };

  // Method 1: Search in page HTML
  const pageText = document.documentElement.innerHTML;

  // Look for various product ID patterns
  const patterns = [
    /"productId":\s*"([^"]+)"/g,
    /"product_id":\s*"([^"]+)"/g,
    /"id":\s*"(\d{8,})"[^}]*"__typename":\s*"Product"/g,
    /\/product-detail\/[^\/]+\/(\d+)/g,
    /data-product-id="([^"]+)"/g,
  ];

  patterns.forEach((pattern, i) => {
    const matches = [...pageText.matchAll(pattern)];
    if (matches.length > 0) {
      matches.forEach((match) => results.productIds.add(match[1]));
      results.sources.push(`Pattern ${i + 1}: ${matches.length} matches`);
    }
  });

  // Look for SKU ID patterns
  const skuPatterns = [
    /"skuId":\s*"([^"]+)"/g,
    /"sku_id":\s*"([^"]+)"/g,
    /"id":\s*"(\d{11,})"[^}]*"__typename":\s*"SKU"/g,
  ];

  skuPatterns.forEach((pattern, i) => {
    const matches = [...pageText.matchAll(pattern)];
    if (matches.length > 0) {
      matches.forEach((match) => results.skuIds.add(match[1]));
      results.sources.push(`SKU Pattern ${i + 1}: ${matches.length} matches`);
    }
  });

  // Method 2: Check current URL
  const url = window.location.href;
  const urlMatch = url.match(/\/product-detail\/[^\/]+\/(\d+)/);
  if (urlMatch) {
    results.productIds.add(urlMatch[1]);
    results.sources.push("URL: Found product ID in current URL");
  }

  // Method 3: Look for data attributes
  const elements = document.querySelectorAll(
    '[data-product-id], [data-sku-id], [data-testid*="product"]'
  );
  if (elements.length > 0) {
    elements.forEach((el) => {
      if (el.dataset.productId) results.productIds.add(el.dataset.productId);
      if (el.dataset.skuId) results.skuIds.add(el.dataset.skuId);
    });
    results.sources.push(`Data attributes: ${elements.length} elements`);
  }

  // Method 4: Check for React/Vue component data
  try {
    // Look for React fiber data
    const reactElements = document.querySelectorAll(
      "[data-reactroot], [data-react-*]"
    );
    reactElements.forEach((el) => {
      const keys = Object.keys(el);
      keys.forEach((key) => {
        if (
          key.startsWith("__reactInternalInstance") ||
          key.startsWith("_reactInternalFiber")
        ) {
          // Could extract data from React components here
          results.sources.push("React: Found React components");
        }
      });
    });
  } catch (e) {}

  // Method 5: Check window objects
  const windowKeys = Object.keys(window);
  const dataKeys = windowKeys.filter(
    (key) =>
      key.includes("product") ||
      key.includes("cart") ||
      key.includes("__INITIAL") ||
      key.includes("__NEXT")
  );

  if (dataKeys.length > 0) {
    results.sources.push(`Window objects: ${dataKeys.join(", ")}`);

    // Try to extract data from these objects
    dataKeys.forEach((key) => {
      try {
        const data = window[key];
        if (data && typeof data === "object") {
          const dataStr = JSON.stringify(data);
          const productMatches = [
            ...dataStr.matchAll(/"productId":\s*"([^"]+)"/g),
          ];
          const skuMatches = [...dataStr.matchAll(/"skuId":\s*"([^"]+)"/g)];

          productMatches.forEach((match) => results.productIds.add(match[1]));
          skuMatches.forEach((match) => results.skuIds.add(match[1]));
        }
      } catch (e) {}
    });
  }

  // Convert Sets to Arrays
  const finalResults = {
    productIds: Array.from(results.productIds),
    skuIds: Array.from(results.skuIds),
    found: results.productIds.size > 0 || results.skuIds.size > 0,
    sources: results.sources,
    currentUrl: window.location.href,
    pageType: getPageType(),
  };

  // Display results
  console.log("📊 Search Results:");
  console.log(`   Product IDs found: ${finalResults.productIds.length}`);
  console.log(`   SKU IDs found: ${finalResults.skuIds.length}`);
  console.log(`   Page type: ${finalResults.pageType}`);

  if (finalResults.productIds.length > 0) {
    console.log("🎯 Product IDs:");
    finalResults.productIds.forEach((id, i) => {
      console.log(`   ${i + 1}. ${id}`);
    });
  }

  if (finalResults.skuIds.length > 0) {
    console.log("🏷️ SKU IDs:");
    finalResults.skuIds.forEach((id, i) => {
      console.log(`   ${i + 1}. ${id}`);
    });
  }

  if (finalResults.sources.length > 0) {
    console.log("📍 Sources:");
    finalResults.sources.forEach((source) => {
      console.log(`   • ${source}`);
    });
  }

  if (!finalResults.found) {
    console.log("💡 Suggestions:");
    console.log("   • Navigate to a specific product page");
    console.log("   • Search for a product and click on it");
    console.log("   • Try a category page with product listings");
    console.log(
      '   • Use known working IDs: productId="11421025", skuId="22555800000"'
    );
  }

  return finalResults;
}

function getPageType() {
  const url = window.location.href;
  const pathname = window.location.pathname;

  if (pathname.includes("/product-detail/")) return "Product Detail Page";
  if (pathname.includes("/search")) return "Search Results";
  if (pathname.includes("/category/")) return "Category Page";
  if (pathname.includes("/cart")) return "Cart Page";
  if (pathname === "/" || pathname === "/home") return "Homepage";

  return "Other Page";
}

// Auto-run the finder
console.log("🚀 Running enhanced product finder...");
const results = findProductIds();

// Make it available globally
window.findProductIds = findProductIds;
window.lastProductSearch = results;

console.log("\n💡 Available commands:");
console.log("   findProductIds() - Run the enhanced finder");
console.log("   lastProductSearch - View last search results");

// If no products found, suggest next steps
if (!results.found) {
  console.log("\n🎯 Quick Test with Known IDs:");
  console.log('   testAddToCart("11421025", "22555800000", 1)');
}
