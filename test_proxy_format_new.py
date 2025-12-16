"""Test script to verify the WebshareProxies proxy formatting for crawl4ai.
This script ensures that the get_proxy_config() method returns correctly
formatted proxy configuration for crawl4ai's run_config.clone() method."""

import asyncio
from proxy import WebshareProxies

async def test_proxy_format():
    """Test the format of the proxy configuration for crawl4ai"""
    # Replace with a valid API key (optional for testing)
    proxy_api_key = "e4zerlmrq7pkkcjd16hyvx85ywnl71c7wobni9i0"
    
    # Initialize WebshareProxies with API key
    proxy_instance = WebshareProxies(api_key=proxy_api_key)
    
    # Test get_proxy method (normal proxy string)
    proxy_string = proxy_instance.get_proxy()
    print(f"Standard proxy string format: {proxy_string}")
    
    # Test get_proxy_config method (object format for crawl4ai)
    proxy_config = await proxy_instance.get_proxy_config()
    
    if proxy_config:
        print(f"\nCrawl4ai proxy config format:")
        print(f"  server: {proxy_config.server}")
        print(f"  username: {proxy_config.username}")
        print(f"  password: {proxy_config.password}")
    else:
        print("\nFailed to get proxy configuration!")
    
    # Verify format that would be used with crawl4ai
    print("\nVerifying proxy format for crawl4ai usage:")
    print("In crawl4ai, this would be used as:")
    print("  current_config = run_config.clone(proxy_config=proxy_config)")
    
    # Check if the format matches what crawl4ai expects
    if proxy_config and hasattr(proxy_config, 'server'):
        print("\n✓ Proxy format is correct for crawl4ai!")
        
        # Additional verification for full credentials
        if hasattr(proxy_config, 'username') and hasattr(proxy_config, 'password'):
            print("✓ Proxy has proper authentication credentials!")
        else:
            print("✗ Proxy is missing authentication credentials!")
    else:
        print("\n✗ Proxy format may not be correct for crawl4ai!")
        print("Expected format: object with server, username, password attributes")

if __name__ == "__main__":
    asyncio.run(test_proxy_format())
