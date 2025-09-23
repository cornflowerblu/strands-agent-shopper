// Navigation
fetch("https://www.heb.com/graphql", {
  "headers": {
    "accept": "*/*",
    "accept-language": "en-US,en;q=0.9",
    "amplitude-device-id": "h-a4918af9-e190-4139-b294-5c6f007f76bb",
    "apollographql-client-name": "WebPlatform-Solar (Production)",
    "apollographql-client-version": "3fcd8471541656bcf4c8a7ff278038538927acf8",
    "content-type": "application/json",
    "priority": "u=1, i",
    "sec-ch-ua": "\"Chromium\";v=\"140\", \"Not=A?Brand\";v=\"24\", \"Google Chrome\";v=\"140\"",
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": "\"macOS\"",
    "sec-fetch-dest": "empty",
    "sec-fetch-mode": "cors",
    "sec-fetch-site": "same-origin"
  },
  "referrer": "https://www.heb.com/",
  "body": "{\"operationName\":\"ShopNavigation\",\"variables\":{},\"extensions\":{\"persistedQuery\":{\"version\":1,\"sha256Hash\":\"0e669423cef683226cb8eb295664619c8e0f95945734e0a458095f51ee89efb3\"}}}",
  "method": "POST",
  "mode": "cors",
  "credentials": "include"
});

// Cart
fetch("https://www.heb.com/graphql", {
  "headers": {
    "accept": "*/*",
    "accept-language": "en-US,en;q=0.9",
    "amplitude-device-id": "h-a4918af9-e190-4139-b294-5c6f007f76bb",
    "apollographql-client-name": "WebPlatform-Solar (Production)",
    "apollographql-client-version": "3fcd8471541656bcf4c8a7ff278038538927acf8",
    "content-type": "application/json",
    "priority": "u=1, i",
    "sec-ch-ua": "\"Chromium\";v=\"140\", \"Not=A?Brand\";v=\"24\", \"Google Chrome\";v=\"140\"",
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": "\"macOS\"",
    "sec-fetch-dest": "empty",
    "sec-fetch-mode": "cors",
    "sec-fetch-site": "same-origin"
  },
  "referrer": "https://www.heb.com/",
  "body": "{\"operationName\":\"cartEstimated\",\"variables\":{\"userIsLoggedIn\":true},\"extensions\":{\"persistedQuery\":{\"version\":1,\"sha256Hash\":\"3520fb627eee75bb3af95250b9617da9276c2b5ba474259a6e6677db83bb93f0\"}}}",
  "method": "POST",
  "mode": "cors",
  "credentials": "include"
});


// Cookies
fetch("https://cdn.cookielaw.org/consent/f8c6ff3d-4103-40f8-8b49-cdab1b61a4f6/f8c6ff3d-4103-40f8-8b49-cdab1b61a4f6.json", {
  "headers": {
    "sec-ch-ua": "\"Chromium\";v=\"140\", \"Not=A?Brand\";v=\"24\", \"Google Chrome\";v=\"140\"",
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": "\"macOS\""
  },
  "referrer": "https://www.heb.com/",
  "body": null,
  "method": "GET",
  "mode": "cors",
  "credentials": "omit"
});

//Product search
fetch("https://www.heb.com/search?q=Celery", {
  "headers": {
    "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
    "accept-language": "en-US,en;q=0.9",
    "priority": "u=0, i",
    "sec-ch-ua": "\"Chromium\";v=\"140\", \"Not=A?Brand\";v=\"24\", \"Google Chrome\";v=\"140\"",
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": "\"macOS\"",
    "sec-fetch-dest": "document",
    "sec-fetch-mode": "navigate",
    "sec-fetch-site": "same-origin",
    "sec-fetch-user": "?1",
    "upgrade-insecure-requests": "1"
  },
  "referrer": "https://www.heb.com/search?q=Celery",
  "body": null,
  "method": "GET",
  "mode": "cors",
  "credentials": "include"
}); //you have to extract the "items" array, that's where all the products are. example: {"__typename":"Product","id":"8539021","storeId":477,"shoppingContext":"CURBSIDE_PICKUP","displayName":"H-E-B Organics Fresh Celery Sticks","decodedDisplayName":"H-E-B Organics Fresh Celery Sticks, 20 oz","fullDisplayName":"H-E-B Organics Fresh Celery Sticks, 20 oz","fullCategoryHierarchy":"Fruit & vegetables/Vegetables/Celery & cucumbers","minimumOrderQuantity":1,"maximumOrderQuantity":20,"bestAvailable":false,"onAd":false,"isNew":false,"pricedByWeight":false,"showCouponFlag":false,"inAssortment":true,"productLocation":{"location":"In Produce on the Front Wall","__typename":"ProductLocation"},"pastPurchaseInfo":null,"purchasePreferenceList":null,"inventory":{"inventoryState":"IN_STOCK","__typename":"Inventory"},"brand":{"name":"H-E-B Organics","isOwnBrand":true,"__typename":"Brand"},"productCategory":{"id":"490020","name":"Fruit & vegetables","__typename":"ProductCategory"},"productImageUrls":[{"url":"https://images.heb.com/is/image/HEBGrocery/prd-small/008539021.jpg","size":"SMALL","__typename":"Image"},{"url":"https://images.heb.com/is/image/HEBGrocery/prd-medium/008539021.jpg","size":"MEDIUM","__typename":"Image"},{"url":"https://images.heb.com/is/image/HEBGrocery/prd-large/008539021.jpg","size":"LARGE","__typename":"Image"}],"productPageURL":"/product-detail/h-e-b-organics-fresh-celery-sticks-20-oz/8539021","SKUs":[{"id":"4122070757","weightSelectionIncrements":[],"contextPrices":[{"context":"ONLINE","isOnSale":false,"isPriceCut":false,"priceType":"EACH","listPrice":{"unit":"each","formattedAmount":"$3.98","amount":3.98,"__typename":"DisplayPrice"},"salePrice":{"unit":"each","formattedAmount":"$3.98","amount":3.98,"__typename":"DisplayPrice"},"unitListPrice":{"unit":"oz","formattedAmount":"$0.20","amount":0.2,"__typename":"DisplayPrice"},"unitSalePrice":{"unit":"oz","formattedAmount":"$0.20","amount":0.2,"__typename":"DisplayPrice"},"__typename":"ItemPrice"},{"context":"CURBSIDE","isOnSale":false,"isPriceCut":false,"priceType":"EACH","listPrice":{"unit":"each","formattedAmount":"$4.18","amount":4.18,"__typename":"DisplayPrice"},"salePrice":{"unit":"each","formattedAmount":"$4.18","amount":4.18,"__typename":"DisplayPrice"},"unitListPrice":{"unit":"oz","formattedAmount":"$0.21","amount":0.21,"__typename":"DisplayPrice"},"unitSalePrice":{"unit":"oz","formattedAmount":"$0.21","amount":0.21,"__typename":"DisplayPrice"},"__typename":"ItemPrice"}],"productAvailability":["IN_STORE","CURBSIDE_PICKUP","CURBSIDE_DELIVERY"],"customerFriendlySize":"20 oz","__typename":"SKU"}],"productPlacementContext":null,"analyticsProductProperties":{"isCrossSell":false,"isEveryDayLowPrice":false,"isLimitedTimeOffer":false,"isOwnBrandUpsell":false,"__typename":"AnalyticsProductProperties"},"availability":{"schedule":null,"unavailabilityReasons":[],"__typename":"Availability"},"carouselImageUrls":["https://images.heb.com/is/image/HEBGrocery/008539021-1"]}

If you follow one of the category links in the graphql API and end up on a category page like this: "https://www.heb.com/category/shop/deli-prepared-food/meat/490017/490059",
then you can look at the HTML and find the URLS to the individual product pages based on the product name. The HTML blocks look like this /* Add <!-- -->H-E-B Deli Oven Roasted Turkey Breast, Custom Sliced<!-- --> to list</span></span></span></button></div><a aria-label="H-E-B Deli Oven Roasted Turkey Breast, Custom Sliced, lb, $12.06 lb." class="Link_link__LFJGw sc-76e61b23-26 fxQOLB" data-component="link" href="/product-detail/h-e-b-deli-oven-roasted-turkey-breast-custom-sliced/3115531"><img class="Image_image__daeDB sc-76e61b23-29 bzKlJJ" alt="H-E-B Deli Oven Roasted Turkey Breast, Custom Sliced" src="https://images.heb.com/is/image/HEBGrocery/prd-small/003115531.jpg?v=1" loading="eager"/> */
you can even follow the image link to see a picture. 

//Add to cart
Whether you're on a category page or a product page, if you want to add to cart you can do that with GraphQL
fetch("https://www.heb.com/graphql", {
  "headers": {
    "accept": "*/*",
    "accept-language": "en-US,en;q=0.9",
    "amplitude-device-id": "h-a4918af9-e190-4139-b294-5c6f007f76bb",
    "apollographql-client-name": "WebPlatform-Solar (Production)",
    "apollographql-client-version": "3fcd8471541656bcf4c8a7ff278038538927acf8",
    "content-type": "application/json",
    "priority": "u=1, i",
    "sec-ch-ua": "\"Chromium\";v=\"140\", \"Not=A?Brand\";v=\"24\", \"Google Chrome\";v=\"140\"",
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": "\"macOS\"",
    "sec-fetch-dest": "empty",
    "sec-fetch-mode": "cors",
    "sec-fetch-site": "same-origin"
  },
  "referrer": "https://www.heb.com/category/shop/deli-prepared-food/meat/490017/490059",
  "body": "[{\"operationName\":\"cartItemV2\",\"variables\":{\"userIsLoggedIn\":true,\"productId\":\"8448514\",\"skuId\":\"26024300000\",\"quantity\":1},\"extensions\":{\"persistedQuery\":{\"version\":1,\"sha256Hash\":\"04d3d47d318eb4ea06de18b3cbc0583b6ef2ffa06ff906dfde33a8cf6bc8ad7b\"}}}]",
  "method": "POST",
  "mode": "cors",
  "credentials": "include"
});

//Notes
This cookie seems to accompany each request and most likely has my auth
"HEB_AMP_DEVICE_ID=h-a4918af9-e190-4139-b294-5c6f007f76bb; sst=hs:sst:iTm8xJ8qsWOo4yD-GnrRo; sst.sig=7btbZS3uN7gbucGIGQKryGFhOVeplWbCc9dt0CqFGJo; visid_incap_2302070=QxZwr0nYRHCcxMMxCDcIwBCE0WgAAAAAQUIPAAAAAACMcwABsYmza8BOjFtCr+KH; incap_ses_517_2302070=tpAfVsZimTOV7/E1MMEsBxKE0WgAAAAAbHnW2QfqRXNLT0qx8djK5w==; AMP_MKTG_760524e2ba=JTdCJTdE; _ga=GA1.1.1979252474.1758561300; _iidt=gLUnici2g5lpTNOj/9SYKlWFRH50TmJOz/LurNKf5B6X4rg9ZP7eyhB15shVDM59rKSV7NwL8ekhrA==; DYN_USER_ID=15124486125644107979436109; DYN_USER_CONFIRM=78e8e398e73a4bfdfc9f77bf262b125e; CURR_SESSION_STORE=477; USER_SELECT_STORE=true; JSESSIONID=KapzmIml1ddYM3dKn743AiNuBi3rmuaSH1gJDIlS; reese84=3:oZNIcjxo6azyYcSbti1YYw==:N0sptzn+0vujzClw+fzEif/FrllAoJQc6OWE707ZpDyyUZL5B4PydwqpM1QeGBOL128+IXbUzxnZ3dZDhHxmZ6zCaxMvZmp2TjVNFvNy2R3X18/W/FQtqNyScnDfua6nTuBAKZTFiUUJLLU7BMA8Ixphk8zBfBWTzi8bBVgClyV4Ur66ZsFdiqvXV6yy1dghmfgv1wndDLcWtaeT0PeNapFYhYDDsk8GCbJAvHw5mcfeEMpWUtHrQ+K5Q4ZW91wgq87Y2yck0oouGxtgBzoYyKHMUbA7+siWJDPG+kkSNGyURSRekU32R2hmuSRfQIQ6n5rv6IlnXxTSnY9rNpHsJVGfiytfEKkNWw0gDyAlqQ0CijxKoadYEPo2dSGoJypRJeMnKrIJnoO9oerw41tvNDcc31y85YDIRRCaI6lk68OzGDfjOgq4iPg4VNC9Fa79riknUkBjnH+ohQqZVm5BEQCwvjGbod7UJxr9ggkWWhvOYuFQovKnfaBqABySovqw:r/Mn1ur/YoOmszgnYY2PhwYPyIn/2C+2X16DBcc3Y8U=; sat=eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCIsImtpZCI6Ik5RSkZQWW9NVHNUTEdVN0NtcTcwVkhreVp5UlZoSEptMWV5RTUxOEpEZ00ifQ.eyJnaWd5YV91aWQiOiI1ZGM0Zjc4NGViNjc0NzI4OGQwMDYzODg0N2MzNzQ2MyIsInVhaWQiOiJ1bmtub3duIiwianRpIjoiN3V2bmMyalJQZzRKLUdaTjg5WVJqIiwic3ViIjoiMTUxMjQ0ODYxMjU2NDQxMDc5Nzk0MzYxMDkiLCJpYXQiOjE3NTg1NjM2NzYsImV4cCI6MTc1ODU2NTQ3NiwiY2xpZW50X2lkIjoid3d3LmhlYi5jb20iLCJpc3MiOiJwcmQtaGViLWF1dGguaGViLWVjb20taWRwLXByZC5hd3MuaGViLmludGVybmFsIiwiYXVkIjoid3d3LmhlYi5jb20iLCJiaWQiOiJuWWtXblZERE9LXzhJSGhYWFk5c2lqR1Nia2pCMHZPUWxhdUNWVlFNbWkwIiwiYWF0IjoxNzU4NTYxNjEyfQ.fsj2xkQbid2D4kXrFgqzx00g5GQarOiORs9Ln5T4hrZKW8ipMbH8bWjSo33QIlJtxxuNd8jRxj8wkSBKOlanP0EtQAd5WeOGdou2_fBMqJEqlfILTJ47Q3X2HGOOI6h3t5gN4l13LUnEQujoEOKwSVqiSqeObYK4tZq0udq44VKBomK_m7pA8zuj_ctwo4HBz_-VgonCwalYGozpB1rwEU4yxvTkj6Yx_2ryTmaZuABoe5aDRaEex0kYLNmR6P0QijzkZz514_d0m5kNTJYSc0qLK8b2Wj_k-HlY8pCxNYbZ0pyvn9HPM05XcDZfKU4-akFXZwK3sf7PKT3OcTiwpI5uF36AZEiuBZO9MHFTk6FjM570j0MvieLo_VOsIkNqb-mEcGyav3zywl2EPh_qOE_Q0VC3Thuore90psj2HZuMeVtgmesSsCSzLhuxoJ598lwdUmkcSyzf-Rk6M1SFTMFrc2n9lidz6z9_pP_0TiBxaCpEDTdX6Bnlobc00DOm; AWSALB=com1bd+662OF6FIGeRkB+aoL87udQIEjlc737Rsef1UCLo+VAlno0wLK9YsGnPuTjIM8bYzWBdHmqUyeEklRpNtGtEe3g+8hGSebQCPm5+Sn4yAmtWs8kNMs568n; OptanonConsent=isGpcEnabled=0&datestamp=Mon+Sep+22+2025+12%3A54%3A43+GMT-0500+(Central+Daylight+Time)&version=202405.2.0&browserGpcFlag=0&isIABGlobal=false&hosts=&consentId=d4a64c56-d0e8-4199-83e1-f4951f40e628&interactionCount=1&isAnonUser=1&landingPath=NotLandingPage&groups=C0004%3A0&AwaitingReconsent=false; _ga_WKSH6HYPT4=GS2.1.s1758561299$o1$g1$t1758563750$j53$l0$h0; AMP_760524e2ba=JTdCJTIyZGV2aWNlSWQlMjIlM0ElMjJoLWE0OTE4YWY5LWUxOTAtNDEzOS1iMjk0LTVjNmYwMDdmNzZiYiUyMiUyQyUyMnVzZXJJZCUyMiUzQSUyMjE1MTI0NDg2MTI1NjQ0MTA3OTc5NDM2MTA5JTIyJTJDJTIyc2Vzc2lvbklkJTIyJTNBMTc1ODU2MTI5OTE0MSUyQyUyMm9wdE91dCUyMiUzQWZhbHNlJTJDJTIybGFzdEV2ZW50VGltZSUyMiUzQTE3NTg1NjM3NTA2OTYlMkMlMjJsYXN0RXZlbnRJZCUyMiUzQTExMiUyQyUyMnBhZ2VDb3VudGVyJTIyJTNBMCU3RA=="

# HEB Shopping Agent JSON Schema

## In-Store Shopping Preferences

The HEB Shopping Agent supports items that you prefer to shop for in-store while still including them in your comprehensive shopping plan. This is perfect for items where you want to:

- Inspect quality in person (meats, produce)
- Get custom preparation (deli slicing, butcher cuts)
- Check freshness (bakery items, seafood)
- Make decisions based on appearance (steaks, fish)

### How It Works

Add `"in_store_preference": true` to any grocery item:

```json
{
  "category": "meat",
  "name": "Ribeye Steaks",
  "query": "ribeye steak",
  "target_size": "2 steaks (~12 oz each)",
  "quantity": 2,
  "notes": "Want to see marbling and thickness in person",
  "in_store_preference": true
}
```

### What the Agent Does

For in-store preference items, the agent will:

1. **Research Products**: Still searches HEB's catalog for price estimates and product suggestions
2. **Estimate Costs**: Provides pricing for budgeting purposes
3. **Organize by Department**: Groups items by store department (Meat Market, Deli, Bakery, etc.)
4. **Generate Suggestions**: Lists specific products to look for when shopping in-store
5. **Create Shopping List**: Generates a separate in-store list alongside your cart

### Example Output

The agent generates both:
- **Digital Cart**: Items for online ordering/pickup
- **In-Store List**: Organized by department with suggestions

```
In-Store Shopping List:
├── Meat Market
│   ├── Ribeye Steaks (2 steaks ~12oz each) - Est. $24.99
│   └── Fresh Salmon (1 lb skin-on) - Est. $12.99
├── Deli
│   └── Sliced Prosciutto (0.25 lb paper-thin) - Est. $8.99
└── Bakery
    └── Fresh Sourdough (1 loaf) - Est. $3.99
```

### Benefits

- **Complete Planning**: Nothing gets forgotten, whether online or in-store
- **Smart Budgeting**: Price estimates for all items
- **Efficient Shopping**: Organized by department for logical store navigation
- **Quality Control**: Shop in-person for items where it matters most
- **Flexibility**: Mix online convenience with in-store selection

If add to cart is too hard, then at least assemble a list of products and URLs as a fallback.