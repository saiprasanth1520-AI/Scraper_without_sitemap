import asyncio
import json
from bs4 import BeautifulSoup
import re
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, CacheMode
from proxy import WebshareProxies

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

# Set to store all unique event URLs
all_event_urls = set()

def has_valid_event_schema(html_content):
    """
    Check if HTML content contains any valid Schema.org event types.
    Returns a list of event URLs if found.
    """
    event_urls = []
    soup = BeautifulSoup(html_content, 'html.parser')
    
    # Check for JSON-LD schema
    script_tags = soup.find_all('script', type='application/ld+json')
    for script in script_tags:
        try:
            if not script.string:
                continue
                
            json_data = json.loads(script.string)
            
            # Helper function to recursively extract event URLs
            def extract_events(data):
                extracted = []
                
                # Process dict
                if isinstance(data, dict):
                    # Check if this is an event
                    if '@type' in data:
                        # Handle array of types
                        data_type = data['@type']
                        if isinstance(data_type, list):
                            for dt in data_type:
                                if dt in VALID_EVENT_TYPES and 'url' in data:
                                    extracted.append(data['url'])
                                    break
                        # Handle single type
                        elif data_type in VALID_EVENT_TYPES and 'url' in data:
                            extracted.append(data['url'])
                    
                    # Process nested structures
                    for key, value in data.items():
                        if key != '@type':  # Already processed
                            extracted.extend(extract_events(value))
                
                # Process list
                elif isinstance(data, list):
                    for item in data:
                        extracted.extend(extract_events(item))
                        
                return extracted
            
            # Process the JSON-LD data
            event_urls.extend(extract_events(json_data))
                
        except (json.JSONDecodeError, AttributeError) as e:
            print(f"Error parsing JSON-LD: {e}")
            continue
    
    # Check for Microdata
    for event_type in VALID_EVENT_TYPES:
        # Match both schema.org/Event and schema.org/Event/
        microdata_elements = soup.find_all(attrs={"itemtype": re.compile(f".*schema.org/{event_type}/?$", re.IGNORECASE)})
        for element in microdata_elements:
            # Try to find URL in various ways
            url_prop = element.find(attrs={"itemprop": "url"})
            if url_prop:
                if url_prop.has_attr('content'):
                    event_urls.append(url_prop['content'])
                elif url_prop.has_attr('href'):
                    event_urls.append(url_prop['href'])
                elif url_prop.string:
                    event_urls.append(url_prop.string.strip())
            
            # If no URL found but we have a link in the element, use that
            elif element.name == 'a' and element.has_attr('href'):
                event_urls.append(element['href'])
    
    # Check for RDFa
    for event_type in VALID_EVENT_TYPES:
        # Look for elements with typeof attribute 
        rdfa_elements = soup.find_all(attrs={"typeof": re.compile(f".*{event_type}$", re.IGNORECASE)})
        rdfa_elements.extend(soup.find_all(attrs={"property": re.compile(f".*{event_type}$", re.IGNORECASE)}))
        
        for element in rdfa_elements:
            # Try to find URL in various ways
            url_prop = element.find(attrs={"property": re.compile(".*url$", re.IGNORECASE)})
            if url_prop:
                if url_prop.has_attr('content'):
                    event_urls.append(url_prop['content'])
                elif url_prop.has_attr('href'):
                    event_urls.append(url_prop['href'])
                elif url_prop.string:
                    event_urls.append(url_prop.string.strip())
            
            # If no URL found but we have a link in the element, use that
            elif element.name == 'a' and element.has_attr('href'):
                event_urls.append(element['href'])
    
    # Normalize URLs (remove duplicates and ensure they are absolute)
    unique_urls = []
    for url in event_urls:
        # Ensure URL is a string
        if not isinstance(url, str):
            continue
            
        # Normalize URL
        url = url.strip()
        
        # Only keep http/https URLs
        if url.startswith(('http://', 'https://')):
            unique_urls.append(url)
    
    return list(set(unique_urls))  # Return unique URLs only

async def process_url(url, proxy_instance=None):
    """
    Process a URL to check for Schema.org event types and extract event URLs.
    Returns a list of event URLs found on the page.
    """
    try:
        browser_config = BrowserConfig(
            headless=True, 
            java_script_enabled=True
        )
        
        # Create base configuration
        base_run_config = CrawlerRunConfig(
            cache_mode=CacheMode.BYPASS,
            page_timeout=60000,  # 60 seconds
        )
        
        # Set up proxy rotation if proxy_instance is available
        current_config = base_run_config
        
        async with AsyncWebCrawler(config=browser_config) as crawler:
            # If proxy_instance is available, get proxy config
            if proxy_instance:
                proxy_config = await proxy_instance.get_proxy_config()
                if proxy_config:
                    # Print the specific proxy details being used
                    print(f"Using proxy for {url}")
                    print(f"  - Proxy server: {proxy_config.server}")
                    print(f"  - Proxy username: {proxy_config.username}")
                    # Clone the config with proxy settings
                    current_config = base_run_config.clone(proxy_config=proxy_config)
                else:
                    print("No proxy available, proceeding without proxy")
            
            # Run the crawler with the configured settings
            result = await crawler.arun(url=url, config=current_config)
            
            if not result.success:
                print(f"Failed to crawl {url}: {result.error_message}")
                return []
            
            html_content = result.html
            event_urls = has_valid_event_schema(html_content)
            
            if event_urls:
                print(f"Found {len(event_urls)} event URL(s) on {url}")
                for event_url in event_urls:
                    print(f"  - {event_url}")
                return event_urls
            else:
                return []
                
    except Exception as e:
        print(f"Error processing {url}: {str(e)}")
        return []

async def find_links_on_page(url, parent_domain=None, proxy_instance=None):
    """
    Find all links on a page to crawl next.
    Returns a list of normalized URLs found on the page.
    Only includes URLs from the same parent domain if parent_domain is provided.
    """
    try:
        browser_config = BrowserConfig(
            headless=True, 
            java_script_enabled=True
        )
        
        # Create base configuration
        base_run_config = CrawlerRunConfig(
            cache_mode=CacheMode.BYPASS,
            page_timeout=60000,  # 60 seconds
        )
        
        # Set up proxy rotation if proxy_instance is available
        current_config = base_run_config
        
        async with AsyncWebCrawler(config=browser_config) as crawler:
            # If proxy_instance is available, get proxy config
            if proxy_instance:
                proxy_config = await proxy_instance.get_proxy_config()
                if proxy_config:
                    print(f"Using proxy for finding links on {url}")
                    print(f"  - Proxy server: {proxy_config.server}")
                    print(f"  - Proxy username: {proxy_config.username}")
                    # Clone the config with proxy settings
                    current_config = base_run_config.clone(proxy_config=proxy_config)
                else:
                    print("No proxy available for finding links, proceeding without proxy")
            
            # Run the crawler with the configured settings
            result = await crawler.arun(url=url, config=current_config)
            
            if not result.success:
                print(f"Failed to find links on {url}: {result.error_message}")
                return []
            
            html_content = result.html
            soup = BeautifulSoup(html_content, 'html.parser')
            links = []
            
            # Find all links on the page
            for a_tag in soup.find_all('a', href=True):
                href = a_tag['href']
                
                # Skip empty, javascript, or anchor links
                if not href or href.startswith(('javascript:', '#', 'mailto:')):
                    continue
                
                # Convert relative URLs to absolute
                if not href.startswith(('http://', 'https://')):
                    from urllib.parse import urljoin
                    href = urljoin(url, href)
                
                # Only include http/https URLs
                if href.startswith(('http://', 'https://')):
                    # Normalize URL - remove fragments and query parameters if desired
                    from urllib.parse import urlparse, urlunparse
                    parsed = urlparse(href)
                    
                    # Optional: Remove fragments to avoid duplicate content
                    # parsed = parsed._replace(fragment='')
                    
                    # Optional: Remove query parameters for cleaner URLs
                    # parsed = parsed._replace(query='')
                    
                    normalized_url = urlunparse(parsed)
                    
                    # If parent_domain is provided, only include URLs from the same domain
                    if parent_domain:
                        link_domain = urlparse(normalized_url).netloc
                        if link_domain != parent_domain:  # Changed from endswith to exact match
                            continue
                    
                    links.append(normalized_url)
            
            return list(set(links))  # Return unique links
                
    except Exception as e:
        print(f"Error finding links on {url}: {str(e)}")
        return []

def is_url_in_scope(url, domain, base_path=''):
    """
    Check if a URL is within the desired scope (domain and base path).
    
    Args:
        url (str): The URL to check
        domain (str): The domain to restrict to
        base_path (str): The base path to restrict to
        
    Returns:
        bool: True if URL is in scope, False otherwise
    """
    from urllib.parse import urlparse
    
    parsed_url = urlparse(url)
    
    # Check domain
    if parsed_url.netloc != domain:
        return False
    
    # Check path if base_path is specified
    if base_path:
        url_path = parsed_url.path.strip('/')
        if not url_path.startswith(base_path):
            return False
    
    return True

async def crawl_for_events(start_url, max_pages=100, output_file="event_urls_crawl4ai.txt", proxy_api_key=None):
    """
    Crawl starting from the given URL and find pages with Schema.org event types.
    Follow all links from the start URL and pages with event schema.
    Extract event URLs and save them to a text file.
    Only follows links from the same parent domain as the start URL.
    
    Args:
        start_url (str): The URL to start crawling from
        max_pages (int): Maximum number of pages to process
        output_file (str): File to save the extracted event URLs
        proxy_api_key (str): API key for WebshareProxies service
        
    Returns:
        set: Set of event URLs found during crawling
    """
    # Initialize proxy if API key is provided
    proxy_instance = None
    if proxy_api_key:
        proxy_instance = WebshareProxies(api_key=proxy_api_key)
        print(f"Initialized proxy rotation with {proxy_instance.get_available_proxies()} proxies available")
    
    # Extract domain and path components from start URL
    from urllib.parse import urlparse
    parsed_start_url = urlparse(start_url)
    start_domain = parsed_start_url.netloc
    start_path_parts = parsed_start_url.path.strip('/').split('/')
    
    # Get base path components to restrict crawling (e.g., "sandiego/parties")
    base_path = '/'.join(start_path_parts[:2]) if len(start_path_parts) >= 2 else ''
    
    # URLs to crawl
    to_crawl = [start_url]
    # URLs already crawled
    crawled = set()
    # All event URLs found
    all_event_urls = set()
    # Number of pages processed
    pages_processed = 0
    # Count of event pages found
    event_pages_found = 0
    
    print(f"Starting crawl from {start_url} with max pages: {max_pages}")
    print(f"Following focused crawling strategy:")
    print(f"  - Will only follow links from the same domain: {start_domain}")
    print(f"  - Will only follow links with the base path: {base_path if base_path else '(root)'}")
    print(f"  - Will follow all links from the start URL")
    print(f"  - Will follow links from pages that contain Schema.org event markup")
    print(f"  - Will not follow links from pages without event markup")
    print(f"  - Will save all event URLs to {output_file}")
    
    while to_crawl and pages_processed < max_pages:
        # Get the next URL to process from the queue
        current_url = to_crawl.pop(0)
        
        # Skip if already crawled
        if current_url in crawled:
            continue
            
        print(f"\nProcessing {current_url} ({pages_processed + 1}/{max_pages})")
        
        # Process the current URL for events
        event_urls = await process_url(current_url, proxy_instance)
        
        # Add event URLs to the global set
        for event_url in event_urls:
            all_event_urls.add(event_url)
        
        # Count event pages
        if event_urls:
            event_pages_found += 1
            print(f"✓ Found event page: {current_url}")
        else:
            print(f"✗ No events on page: {current_url}")
        
        # Mark as crawled
        crawled.add(current_url)
        pages_processed += 1
        
        # If the current URL is either the start URL or has event markup
        if pages_processed < max_pages and (current_url == start_url or event_urls):
            print(f"  Finding links on page: {current_url}")
            new_links = await find_links_on_page(current_url, start_domain, proxy_instance)
            
            # Filter links to only include those with the required base path
            filtered_links = []
            for link in new_links:
                if is_url_in_scope(link, start_domain, base_path):
                    filtered_links.append(link)
                else:
                    print(f"  Skipping out-of-scope link: {link}")
            
            # Add uncrawled links to the queue
            links_added = 0
            for link in filtered_links:
                if link not in crawled and link not in to_crawl:
                    to_crawl.append(link)
                    links_added += 1
            
            print(f"  Added {links_added} new links to crawl queue")
        else:
            if current_url != start_url and not event_urls:
                print(f"  Not following links from non-event page: {current_url}")
        
        # Progress update
        print(f"Progress: {pages_processed}/{max_pages} pages, {event_pages_found} event pages, {len(all_event_urls)} event URLs found")
        print(f"Queue: {len(to_crawl)} URLs remaining to crawl")
    
    # Print results
    print(f"\nCrawl completed. Processed {pages_processed} pages.")
    print(f"Found {event_pages_found} pages with Schema.org event markup.")
    print(f"Extracted {len(all_event_urls)} unique event URLs.")
    
    # Save to file
    with open(output_file, 'w') as f:
        for url in sorted(all_event_urls):
            f.write(f"{url}\n")
    
    print(f"Event URLs saved to {output_file}")
    
    # Return both the event URLs and the proxy instance for statistics
    return all_event_urls, proxy_instance

async def main():
    """
    Main function to run the event URL crawler.
    """
    import argparse
    import time
    from urllib.parse import urlparse
    
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='Crawl for Schema.org event URLs')
    parser.add_argument('--url', type=str, default="https://allevents.in/san-diego/parties",
                        help='Starting URL for crawling')
    parser.add_argument('--max-pages', type=int, default=10,
                        help='Maximum number of pages to crawl')
    parser.add_argument('--output', type=str, default="event_urls_crawl4ai.txt",
                        help='Output file to save event URLs')
    parser.add_argument('--proxy-api-key', type=str, 
                        default="e4zerlmrq7pkkcjd16hyvx85ywnl71c7wobni9i0",
                        help='API key for WebshareProxies service')
    
    args = parser.parse_args()
    
    # Extract domain and base path from start URL
    parsed_start_url = urlparse(args.url)
    start_domain = parsed_start_url.netloc
    start_path_parts = parsed_start_url.path.strip('/').split('/')
    base_path = '/'.join(start_path_parts[:2]) if len(start_path_parts) >= 2 else ''
    
    print(f"Starting crawler with following parameters:")
    print(f"  Start URL: {args.url}")
    print(f"  Parent Domain: {start_domain}")
    print(f"  Base Path: {base_path if base_path else '(root)'}")
    print(f"  Max Pages: {args.max_pages}")
    print(f"  Output File: {args.output}")
    print(f"  Domain Restriction: Only following URLs from {start_domain}")
    print(f"  Path Restriction: Only following URLs with base path '{base_path}'")
    print(f"  Using proxy rotation: {'Yes' if args.proxy_api_key else 'No'}")
    
    # Track execution time
    start_time = time.time()
    
    # Start the crawler
    event_urls, proxy_instance = await crawl_for_events(
        args.url, 
        args.max_pages, 
        args.output,
        args.proxy_api_key
    )
    
    # Calculate execution time
    elapsed_time = time.time() - start_time
    
    # Print summary
    print("\nCrawl Summary:")
    print(f"Total execution time: {elapsed_time:.2f} seconds")
    print(f"Event URLs found: {len(event_urls)}")
    print(f"Event URLs saved to: {args.output}")
    print(f"Domain restriction: Only URLs from {start_domain} were crawled")
    print(f"Path restriction: Only URLs with base path '{base_path}' were crawled")
    
    # Print proxy statistics if we used proxies
    if proxy_instance:
        proxy_instance.print_proxy_stats()
    
    # Print a sample of found URLs
    if event_urls:
        print("\nSample of found event URLs:")
        event_list = sorted(list(event_urls))
        sample_size = min(10, len(event_list))
        for url in event_list[:sample_size]:
            print(url)
        
        if len(event_urls) > sample_size:
            print(f"... and {len(event_urls) - sample_size} more")

if __name__ == "__main__":
    asyncio.run(main())