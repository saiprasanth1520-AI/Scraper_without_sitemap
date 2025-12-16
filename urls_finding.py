# Install with pip install firecrawl-py
"""
from firecrawl import FirecrawlApp

app = FirecrawlApp(api_key='fc-07e9b2e54a9a4cfe8778432de632ceaa')

crawl_result = app.crawl_url('https://allevents.in/', params={
'limit': 1000,
'maxDepth': 50,
'scrapeOptions': {
	'formats': ['links'],
  }
})

crawl_result
"""
# Appify
from apify_client import ApifyClient
import json

# Define valid Schema.org event types
VALID_EVENT_TYPES = [
    "Event",
    "BusinessEvent",
    "ChildrensEvent",
    "ComedyEvent",
    "CourseInstance",
    "DanceEvent",
    "DeliveryEvent",
    "EducationEvent",
    "EventSeries",
    "ExhibitionEvent",
    "Festival",
    "FoodEvent",
    "LiteraryEvent",
    "MusicEvent",
    "PublicationEvent",
    "BroadcastEvent",
    "OnDemandEvent",
    "SaleEvent",
    "ScreeningEvent",
    "SocialEvent",
    "SportsEvent",
    "TheaterEvent",
    "VisualArtsEvent",
    "https://schema.org/Event",
    "http://schema.org/Event",
]

# Initialize the ApifyClient with your API token
client = ApifyClient("apify_api_4mzKJaDRuH9MdNGJGhvmflRJfQA0pn2yfGIH")

# Set your target URL
start_url = "https://allevents.in/san-diego/parties"  # Replace with your target URL

print("Starting crawl with pre-navigation hooks for event schema filtering...")

# Construct the pre-navigation hook JavaScript code
pre_navigation_hook_code = """
async ({ request, page, session, crawler }) => {
  try {
    // Wait for the page to load
    await page.waitForLoadState('domcontentloaded');
    
    // Define valid event types matching your Python list
    const VALID_EVENT_TYPES = [
      "Event",
      "BusinessEvent",
      "ChildrensEvent",
      "ComedyEvent",
      "CourseInstance",
      "DanceEvent",
      "DeliveryEvent",
      "EducationEvent",
      "EventSeries",
      "ExhibitionEvent",
      "Festival",
      "FoodEvent",
      "LiteraryEvent",
      "MusicEvent",
      "PublicationEvent",
      "BroadcastEvent",
      "OnDemandEvent",
      "SaleEvent",
      "ScreeningEvent",
      "SocialEvent",
      "SportsEvent",
      "TheaterEvent",
      "VisualArtsEvent",
      "https://schema.org/Event",
      "http://schema.org/Event",
    ];
    
    // Extract all event URLs from the page
    const extractedEventUrls = await page.evaluate((validTypes) => {
      // Store all event URLs found
      const eventUrls = new Set();
      
      // Check JSON-LD for event URLs
      const jsonLdScripts = document.querySelectorAll('script[type="application/ld+json"]');
      for (const script of jsonLdScripts) {
        try {
          const jsonData = JSON.parse(script.textContent);
          
          // Check array of items
          if (Array.isArray(jsonData)) {
            for (const item of jsonData) {
              if (item['@type'] && validTypes.includes(item['@type']) && item.url) {
                eventUrls.add(item.url);
              }
            }
          } 
          // Check single object
          else if (typeof jsonData === 'object' && jsonData !== null) {
            if (jsonData['@type'] && validTypes.includes(jsonData['@type']) && jsonData.url) {
              eventUrls.add(jsonData.url);
            }
            
            // Check @graph structure
            if (jsonData['@graph'] && Array.isArray(jsonData['@graph'])) {
              for (const item of jsonData['@graph']) {
                if (item['@type'] && validTypes.includes(item['@type']) && item.url) {
                  eventUrls.add(item.url);
                }
              }
            }
          }
        } catch (e) {
          // Ignore JSON parse errors
          console.log('JSON parse error:', e);
        }
      }
      
      // Check for microdata and RDFa
      for (const eventType of validTypes) {
        // Check microdata
        const microdataElements = document.querySelectorAll(`[itemtype="http://schema.org/${eventType}"], [itemtype="https://schema.org/${eventType}"]`);
        for (const element of microdataElements) {
          const urlElement = element.querySelector('[itemprop="url"]');
          if (urlElement) {
            const url = urlElement.getAttribute('content') || urlElement.getAttribute('href') || urlElement.textContent;
            if (url) eventUrls.add(url);
          }
        }
        
        // Check RDFa
        const rdfaElements = document.querySelectorAll(`[typeof="${eventType}"], [property="schema:${eventType}"]`);
        for (const element of rdfaElements) {
          const urlElement = element.querySelector('[property="schema:url"]');
          if (urlElement) {
            const url = urlElement.getAttribute('content') || urlElement.getAttribute('href') || urlElement.textContent;
            if (url) eventUrls.add(url);
          }
        }
      }
      
      // Convert Set to Array before returning
      return Array.from(eventUrls);
    }, VALID_EVENT_TYPES);
    
    // Check if the page itself has Schema.org event markup
    const hasValidSchema = await page.evaluate((validTypes) => {
      // Check JSON-LD
      const jsonLdScripts = document.querySelectorAll('script[type="application/ld+json"]');
      for (const script of jsonLdScripts) {
        try {
          const jsonData = JSON.parse(script.textContent);
          
          // Check array of items
          if (Array.isArray(jsonData)) {
            for (const item of jsonData) {
              if (item['@type'] && validTypes.includes(item['@type'])) {
                return true;
              }
            }
          } 
          // Check single object
          else if (typeof jsonData === 'object' && jsonData !== null) {
            if (jsonData['@type'] && validTypes.includes(jsonData['@type'])) {
              return true;
            }
            
            // Check @graph structure
            if (jsonData['@graph'] && Array.isArray(jsonData['@graph'])) {
              for (const item of jsonData['@graph']) {
                if (item['@type'] && validTypes.includes(item['@type'])) {
                  return true;
                }
              }
            }
          }
        } catch (e) {
          // Ignore JSON parse errors
        }
      }
      
      // Check for microdata and RDFa
      for (const eventType of validTypes) {
        // Check microdata
        if (document.querySelector(`[itemtype="http://schema.org/${eventType}"]`) || 
            document.querySelector(`[itemtype="https://schema.org/${eventType}"]`)) {
          return true;
        }
        
        // Check RDFa
        if (document.querySelector(`[typeof="${eventType}"]`) || 
            document.querySelector(`[property="schema:${eventType}"]`)) {
          return true;
        }
      }
      
      return false;
    }, VALID_EVENT_TYPES);
    
    // Store extracted event URLs as a userData property
    request.userData = {
      ...request.userData,
      extractedEventUrls: extractedEventUrls
    };
    
    // Log the found event URLs
    if (extractedEventUrls.length > 0) {
      console.log(`Found ${extractedEventUrls.length} event URLs on ${request.url}:`);
      extractedEventUrls.forEach(url => console.log(`- ${url}`));
      
      // Enqueue the found event URLs for crawling
      for (const eventUrl of extractedEventUrls) {
        await crawler.addRequest({
          url: eventUrl,
          userData: { isEventPage: true }
        });
      }
    }
    
    if (!hasValidSchema && extractedEventUrls.length === 0) {
      // If no valid schema found and no event URLs extracted, abort the request
      console.log(`Skipping ${request.url} - No valid event schema or event URLs found`);
      return crawler.addRequest({ ...request, skipNavigation: true });
    }
    
    console.log(`Processing ${request.url} - Valid event schema or event URLs found`);
    // Continue with the request if valid schema found
  } catch (error) {
    console.log(`Error in pre-navigation hook: ${error}`);
    // Continue with the request in case of errors to avoid missing valid pages
  }
}
"""

# Configure the crawler with pre-navigation hooks
run_input = {
    "startUrls": [{ "url": start_url }],
    "useSitemaps": False,
    "respectRobotsTxtFile": True,
    "crawlerType": "playwright:adaptive",
    "includeUrlGlobs": [],
    "excludeUrlGlobs": [],
    "keepUrlFragments": False,
    "ignoreCanonicalUrl": False,
    "maxCrawlDepth": 20,
    "maxCrawlPages": 9999999,
    "initialConcurrency": 0,
    "maxConcurrency": 200,
    "initialCookies": [],
    "proxyConfiguration": { "useApifyProxy": True },
    "maxSessionRotations": 10,
    "maxRequestRetries": 5,
    "requestTimeoutSecs": 60,
    "minFileDownloadSpeedKBps": 128,
    "dynamicContentWaitSecs": 10,
    "waitForSelector": "",
    "softWaitForSelector": "",
    "maxScrollHeightPixels": 5000,
    "keepElementsCssSelector": "",
    "removeElementsCssSelector": """nav, footer, script, style, noscript, svg, img[src^='data:'],
[role=\"alert\"],
[role=\"banner\"],
[role=\"dialog\"],
[role=\"alertdialog\"],
[role=\"region\"][aria-label*=\"skip\" i],
[aria-modal=\"true\"]""",
    "removeCookieWarnings": True,
    "expandIframes": True,
    "clickElementsCssSelector": "[aria-expanded=\"false\"]",
    "htmlTransformer": "readableText",
    "readableTextCharThreshold": 100,
    "aggressivePrune": False,
    "debugMode": True,  # Enable debug mode to see detailed logs
    "debugLog": True,
    "saveHtml": False,
    "saveHtmlAsFile": False,
    "saveMarkdown": True,
    "saveFiles": False,
    "saveScreenshots": False,
    "maxResults": 9999999,
    "clientSideMinChangePercentage": 15,
    "renderingTypeDetectionPercentage": 10,
    # Enable pre-navigation hooks
    "customData": {
        "preNavigationHooks": pre_navigation_hook_code
    }
}

# Run the Actor and wait for it to finish
print("Starting Apify crawl with event schema filtering...")
run = client.actor("aYG0l9s7dbB7j3gbS").call(run_input=run_input)

# Process the results
print("Processing results...")
all_event_urls = set()
page_count = 0

for item in client.dataset(run["defaultDatasetId"]).iterate_items():
    page_count += 1
    
    # Extract event URLs from jsonLd data
    if 'metadata' in item and 'jsonLd' in item['metadata']:
        jsonld_data = item['metadata']['jsonLd']
        
        # Process JSON-LD data
        for json_obj in jsonld_data:
            if isinstance(json_obj, list):
                for event in json_obj:
                    if '@type' in event and event['@type'] in VALID_EVENT_TYPES and 'url' in event:
                        all_event_urls.add(event['url'])
                        print(f"Found event: {event['name']} - {event['url']}")
            elif isinstance(json_obj, dict):
                if '@type' in json_obj and json_obj['@type'] in VALID_EVENT_TYPES and 'url' in json_obj:
                    all_event_urls.add(json_obj['url'])
                    print(f"Found event: {json_obj.get('name', 'Unknown')} - {json_obj['url']}")
    
    # Get extracted URLs from userData if available
    if 'crawl' in item and 'userData' in item['crawl'] and 'extractedEventUrls' in item['crawl']['userData']:
        extracted_urls = item['crawl']['userData']['extractedEventUrls']
        for url in extracted_urls:
            all_event_urls.add(url)
            print(f"Extracted event URL: {url}")

print(f"Total pages processed: {page_count}")
print(f"Total unique event URLs found: {len(all_event_urls)}")

# Print all unique event URLs
print("\nAll event URLs:")
for url in sorted(all_event_urls):
    print(url)

# Save to file
with open('event_urls.txt', 'w') as f:
    for url in sorted(all_event_urls):
        f.write(f"{url}\n")
        
print(f"Event URLs saved to event_urls.txt")